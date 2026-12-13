**语言：** [English](../../en/tools/filesystem.md) | 简体中文 · **导航：** [评测索引](../index.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP Token 消耗实测：5,769 初始 Schema 背后，为什么第二层文件重播才是真正账单杀手？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、适用边界与开源链接，对 `hardfence` 自身局限亦不做回避；所有本地实测数据均可通过 `uvx hardfence mcp-audit` 离线复现。

从表面数据看，官方参考实现 [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) 似乎是所有常用开发类 MCP 里最轻量、最克制的一个：在本机 `stdio` 实测中，它的 **`16` 个工具每轮仅消耗 `5,769` Token（平均 `361` tok/工具）**——远远低于 `sentry`（`90,743` tok）和 `github`（`48,589` tok）。

但把 `@modelcontextprotocol/server-filesystem` 放进显微镜下，它却精准折射出 MCP 成本优化里**最容易被忽略的两条铁律**。第一，在第一层（`tools/list`）上，这 `5,769` Token 里居然有超过一半不是入参定义，而是大段 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）与 `title`（`71` tok），导致 `minify_tool_schema()` 一刀下去就砍掉 **`-67.7%`**（降至 `1,863` Token），再经 `mcp-diet` 折叠直降至 **`387` Token（`-93.3%`）**。第二，它是全矩阵中最典型的**「第一层温和、第二层暴雷」**样本——一次没有限制行数的 `read_text_file`、一次返回 base64 的 `read_media_file`，或一次未加排除目录的 `directory_tree`，就能把几十 KB 到数 MB 的文本直接钉死在多轮上下文历史里反复重播。

---

## 数据来源边界与实测总览

- **数据来源边界**：**`本机实测`**（`local_measured`）
- **核验依据（`evidence_ref`）**：Local stdio probe (`mcp_probe.probe_server`): `npx -y @modelcontextprotocol/server-filesystem /tmp`
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（针对紧凑 UTF-8 JSON 计算，全矩阵 50 篇统一口径）
- **历史残留工具提示**：虽然总计仅有 `16` 个工具，目录中仍保留着已弃用的重复工具 `read_file`（原始 `302` / 精简后 `150` Token，描述明确写着 *"DEPRECATED: Use read_text_file instead."*），与新版 `read_text_file`（`401` / `157` Token）同时暴露。

| 实测指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **16** 个 | 单独挂载不会触发 Cursor `40` 或 OpenAI `128` 上限 |
| **原始 Schema 体积（`raw_tokens`）** | **5,769** tok/轮 | `19,634` 字节紧凑 JSON 在第 1 轮注入系统前缀 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **361** tok/个 | 高于 `github`（`308`），主要被说明文字和返回 Schema 拉高 |
| **精简后体积（`minified_tokens`）** | **1,863** tok/轮 | `minify_tool_schema()` 降幅高达 **-67.7%**，剥离大量非入参元数据 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 经 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-93.3%** | 从 `5,769` 降至 `387` tok/轮 |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Metadata noise` | 非入参元数据（`3,035` tok）反超 `inputSchema`（`2,259` tok） |

对照工作站多服务基准（`davinci-resolve` 37 / 39,780、`libtv` 70 / 38,413、`chrome-devtools` 33 / 9,165、`editroom` 44 / 8,502、`gbrain` 9 / 3,471，**5 项合计 193 个工具 = 99,331 tok/轮 → 折叠后 `387` tok/轮，`-99.6%`**），`filesystem` 的首轮占比仅 `5.8%`，也不到 `comfy-mcp`（`39` 个工具 ≈ `19,341` tok/轮）的三分之一——但只要和重型开发 MCP 并行，它的冷启动税与第二层文件雪球依然不可小觑。

---

## 为什么 Filesystem MCP 会悄悄烧穿会话？元数据占比与第二层重播雪球

### 第一层：为什么仅靠 Schema 精简就能砍掉 `-67.7%`（`5,769 -> 1,863` Token）？

按顶层键拆解 `@modelcontextprotocol/server-filesystem` 的 `5,769` Token：
- **`inputSchema`：`2,259` Token（占比 `39.2%`）**——`path`、`head`、`tail`、`edits`、`pattern`、`excludePatterns` 本身相当简洁。
- **`description`：`1,503` Token（占比 `26.1%`）**——平均每个工具近 `94` Token 的行为指引与弃用提示。
- **`outputSchema`：`1,024` Token（占比 `17.8%`）**——详尽声明返回块结构，例如 `read_media_file` 光 `outputSchema` 就占去了一半以上体积。
- **`annotations`：`437` Token（`7.6%`）** + **`title`：`71` Token（`1.2%`）** + **`name`：`68` Token（`1.2%`）**。

四项非入参字段合计 **`3,035` Token（`52.6%`）**，比 `inputSchema` 本身还要大。正因如此，只剥离非入参冗余的 `minify_tool_schema()` 就能砍掉 **-67.7%（`5,769 -> 1,863`）**，而 `hardfence mcp-diet` 进一步把全套 16 个工具（含已弃用的 `read_file`）压进 `387` Token（`-93.3%`）。

#### `@modelcontextprotocol/server-filesystem` 最重的前 5 个工具（Top Heavy Tools）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 核心膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | 深度 3 层（`path`、`edits` 数组 `{oldText, newText}`、`dryRun`）叠加长篇行为约束与 `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | 深度 2 层（`path`、`excludePatterns`、`depth`）+ 树状 JSON 返回契约 |
| 3 | `search_files` | **499** | **170** | 深度 2 层文件通配参数（`path`、`pattern`、`excludePatterns`）+ `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | **`outputSchema` 单项高达 `229` Token（超 51%）**，而 `inputSchema` 仅 `88` Token；调用时返回 base64 音画块 |
| 5 | `read_text_file` | **401** | **157** | `path`、`head`、`tail` 入参叠加 `outputSchema` 与说明文本（并与 `302`/`150` 的弃用工具 `read_file` 并存） |

### 第二层：多轮上下文雪球（`read_text_file`、`directory_tree`、`read_media_file`）

在真实开发任务里，Filesystem MCP 真正导致 API 账单失控或 200k 上下文爆仓的是 **第二层（`tools/call` 返回体重播）**：
1. **无切片全量读文件**：对 `package-lock.json`、`.map` sourcemap、打包后的 `.min.js` 或几千行自动生成文件调用 `read_text_file`（不传 `head`/`tail`）或 `read_multiple_files`，单次就能往对话历史里灌入数万 Token。
2. **Base64 媒体大块**：`read_media_file` 直接把图片/音频转为 base64 文本块塞进 MCP 返回体。
3. **未排除构建目录的目录树**：调用 `directory_tree` 或 `search_files` 时忘传 `depth` 或 `excludePatterns: ["node_modules", ".git", "dist"]`，瞬间倾泻上千条节点 JSON。

这些返回体一旦进入会话历史，后续每一轮追问都要被反复重播，并迅速诱发上下文压缩与 Prompt Cache 失效。为此，**`hardfence` 的双层防护与 `Terse` 各自扮演明确角色**：
- **`mcp-diet`（`16KB` 截断护栏）**：对经 `mcp_invoke` 返回的所有结果强制执行 **`16KB`（`16,384 B`）上限**，超长时附带 `head`/`tail`/`depth` 或分页提示，阻止大文件瞬间淹没上下文。
- **`token-autopsy`（`autopsy --days 7`、`--fix` 与 `32KB` Read-Guard）**：扫描历史会话日志定位 `lockfile`/`sourcemap`/`minified`/`large_file` 重播大户，支持 `--fix` 自动修补 `.claudeignore`/`.cursorignore`；其 PreToolUse `read_guard_hook`（`32KB` / `32,768 B` 阈值，超限返回 `<500` Token / 最多 `1,650` 字符的 AST 符号骨架）针对客户端原生读取工具及 `read_file`（`read`、`read_file`、`view_file`、`fileread`、`cat`），而通过 MCP 调用 `read_text_file` 或 `mcp_invoke` 时则由 `mcp-diet` 的 `16KB` 护栏与显式 `head`/`tail`/`depth` 参数把关。
- **`Terse`**：对未触及截断线的结构化 JSON 返回（如 `directory_tree`、`list_directory_with_sizes`）可无损压缩 **`40%–80%+`**，但对纯文本源码或 base64 二进制块无效。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地代理）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需展开 | 初始降约 **~85%** | 仅限 Anthropic/Claude Code；**完全不管第二层大文件与目录树返回体膨胀** |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 Python / napi-rs TS / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，多级压缩 + `--shrinkfit`（>20,000 字符） | 初始省 **70%–97%** | 含原生编译依赖；无离线会话重播账单尸检与 `.claudeignore` 自动修补 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | 编译型 Go 单二进制（+ 内嵌 Web UI）；`stdio`, `streamable-http`, `sse` | 本地 BM25 + TPA 投毒隔离与 SARIF 扫描 | BM25 大幅降维 | 若本机仅挂载 `filesystem`（`5,769` tok），常驻 Go 守护进程略显偏重；无 Layer 2 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | 按 Workspace 物理隔离与单工具开关（可手动关掉弃用的 `read_file`） | 取决于人工开关粒度 | 依赖 Docker/数据库栈；不做自动按需折叠，也不拦截 Layer 2 大文件读取 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`） | 冗长 JSON 省 **40%–80%+**；GitHub API **59.1%** | 只压缩 `directory_tree` 等结构化 JSON，**无法压缩纯文本文件与 base64**，也不折叠初始 Schema |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮）+ `16KB` 截断 + `token-autopsy` + `32KB` Read-Guard 与 `.claudeignore` 修补 | Filesystem 降 **-93.3%**（`5,769 -> 387`）；5 服务工作站 **-99.6%** | **仅支持 `stdio`**（无 Web UI/HTTP）；需 **Python >=3.11**；`16KB`（`16,384 B`）硬截断要求超长文件改用 `head`/`tail` 分段读取 |

### 什么时候折叠 `filesystem` 性价比高，什么时候是“杀鸡用牛刀”？

坦诚算一笔账：如果你的客户端里**只挂了 `@modelcontextprotocol/server-filesystem` 这一个 MCP 服务**（`16` 工具、`5,769` tok），且跑在本身就有内置文件工具的 Claude Code / Cursor 里，那么把 `5,769` 折成 `387` 每轮省 `5,382` Token，收益往往不如先跑一次 `uvx hardfence autopsy --days 7` 堵住 lockfile/sourcemap 重播漏斗。只有当你同时挂载了 `github`、`sentry`、`docker` 或 `linear` 等多套工具时，把 `filesystem` 一并纳管进 `mcp-diet` 才能同时收口第一层总量并启用 `16KB` 读取护栏。

---

## 60 秒本地自测与选型落地建议

先分辨你的文件类 Token 消耗究竟来自 Schema 还是 Layer 2 大文件重播：

```bash
# 1. 只读扫描本地 stdio MCP 的 tools/list 体积（0 联网）
uvx hardfence mcp-audit

# 2. 复盘过去 7 天会话日志中 lockfile / sourcemap / 大文件引发的重播雪球
uvx hardfence autopsy --days 7
```

**Filesystem 场景快速选型：**
1. **Claude Code / Cursor 原生文件工具已够用**：先运行 `uvx hardfence autopsy --days 7` 排查历史大文件重播并修补 `.claudeignore`/`.cursorignore`，不必盲目重复挂载 `filesystem` MCP。
2. **多 `stdio` 服务并行（如 `github` + `sentry` + `filesystem`）**：全部收口到 **`hardfence mcp-diet`**（固定 `387` tok/轮，带 `16KB` 截断保护）。
3. **需读取大型 Monorepo 目录树 JSON 且不能截断**：叠加 **`Terse`** 压缩 `directory_tree` 返回结构，或使用 **`mcp-compressor --shrinkfit`**，并显式传入 `depth` 与 `excludePatterns`。

---

## 高频问答（FAQ）

### 1. `@modelcontextprotocol/server-filesystem` 只有 16 个工具、5,769 Token（折叠后 `387`，`-93.3%`），为什么依然经常导致账单爆炸？
因为它的主战场在 **第二层（`tools/call` 返回体雪球）**。一次没加 `head`/`tail` 的 `read_text_file`、一次返回 base64 数据的 `read_media_file`，或一次未设 `excludePatterns` 的 `directory_tree` 就会把几十 KB 到数 MB 写入会话历史，并在随后的每一轮对话中反复重播。

### 2. 为什么仅仅执行 Schema 精简就能让 `filesystem` 暴降 `-67.7%`（`5,769 -> 1,863` Token）？
在 `filesystem` 的 `5,769` Token 中，文字 `description`（`1,503` tok）、`outputSchema`（`1,024` tok）、`annotations`（`437` tok）与 `title`（`71` tok）合计高达 `3,035` Token，超过了 `inputSchema` 本身（`2,259` tok）。`minify_tool_schema()` 剥离这些非入参元数据即可立省 `67.7%`，而 `mcp-diet` 再把包括已弃用 `read_file`（`302` tok）在内的全部 16 个工具折叠为 `387` Token（`-93.3%`）。

### 3. `mcp-diet` 的 `16KB` 截断、`token-autopsy` 的 `32KB` Read-Guard 与 `.claudeignore` 修补以及 `Terse` 是如何配合的？
三者覆盖不同边界：**`mcp-diet`** 在 `mcp_invoke` 层卡死 `16KB`（`16,384 B`）响应上限并提示 `head`/`tail`/`depth` 分片；**`token-autopsy`** 负责 `--days 7` 账单尸检、`--fix` 修补 `.claudeignore`/`.cursorignore`，并通过 `32KB` AST 骨架 Read-Guard 拦截原生 `read`/`read_file`/`view_file`/`fileread`/`cat` 读取超大源码或锁文件；**`Terse`** 则负责把未超限的 `directory_tree` 等 JSON 返回体无损压缩 `40%–80%+`（但不压缩纯文本源码和 base64）。

### 4. 如果只用 `filesystem` 一个 MCP，值得为了省 `-93.3%` 上折叠代理吗？
如果只有 `filesystem` 这一个低负担工具且会话较短，多一次 `mcp_discover` 回合未必划算，优先用 `token-autopsy` 管住第二层文件重播即可；但只要它与 `github`、`sentry`、`docker` 等重型服务共同挂载，或需要频繁拉起子代理，把 `filesystem` 一并放入 `mcp-diet`（`387` tok/轮）就能同步享受零增量 Schema 开销与 `16KB` 截断防线。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具实测**：[GitHub MCP（48,589 tok）](../tools/github.md) · [Docker MCP（3,232 tok）](../tools/docker.md) · [Chrome DevTools MCP（9,165 tok）](../tools/chrome-devtools.md)
