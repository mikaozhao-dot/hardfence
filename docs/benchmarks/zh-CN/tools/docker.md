[English](../../en/tools/docker.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Docker MCP Token 消耗评测：19 个工具每轮 3,232 Token，为什么真正的杀手在第二层日志倾泻？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地基准指标均可通过 `uvx hardfence mcp-audit` 离线复现。

和动辄七八万 Token 的 Linear（`77,477` tok）或近五万的 Azure（`48,933` tok）相比，社区常用的 `ckreiling/mcp-server-docker` 乍看之下非常克制：**19 个工具、原始 `tools/list` 体积仅 3,232 Token/轮**。那为什么在容器排查和本地微服务联调中，Docker MCP 依然经常把 AI 代理的上下文迅速打穿？

直接拆解仓库提取出的完整 Schema 可以看清两件反常识的事实：第一，**Docker MCP 几乎没有冗长文档可以压缩（精简仅降 `2.5%`），48.0% 的体积纯靠 3 个复制粘贴的容器 Pydantic `anyOf` 嵌套定义撑起**；第二，单独折叠 Docker 省下的 `2,845` Token 并不算惊人，**真正危险的是多服务叠加税，以及 `fetch_container_logs(tail="all")` 和 `list_containers(all=True)` 引发的第二层上下文爆炸。**

---

## 数据来源边界与估算总览

- **数据来源边界**：**`公开仓库实查估算`**（`public_repo_extracted`）
- **核验依据（`evidence_ref`）**：[`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker)（commit `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`）
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| 估算指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **19** 个 | 远低于 Cursor `40` 与 OpenAI/VS Code `128` 工具上限 |
| **原始 Schema 体积（`raw_tokens`）** | **3,232** tok/轮 | `23,868` 字节原始 JSON 定义，来自 Pydantic 模型自动导出 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **170** tok/个 | 体积集中分布于 3 个容器创建/重建工具（每个 `495–544` tok） |
| **精简后体积（`minified_tokens`）** | **3,151** tok/轮 | `minify_tool_schema()` 仅省 **`-2.5%`**（`-81` tok），几乎无文字水分可挤 |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 通过 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-88.0%** | `3,232 -> 387` tok/轮（单挂可省 `2,845` tok/轮） |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas` | 深层 Pydantic `anyOf[..., null]` 联合类型嵌套 |

### 诚实评估：单挂 Docker vs. 全栈叠加

必须实事求是地说：如果你的 `.mcp.json` 里**只挂了 Docker 一个服务**，`3,232` Token 在 200k 上下文窗口里并不算极端（折叠省 `2,845` tok/轮，`-88.0%`）。但真实开发工作站从来不是单打独斗——参考我们 5 服务基准工作站（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合计 **193 工具 = 99,331 tok/轮 → 折叠后 387 tok/轮，`-99.6%`**；另加本地 `comfy-mcp` `39` 工具 ≈ `19,341` tok/轮），当 Docker 与 `kubernetes`（`7,094`）、`github`、`linear`（`77,477`）或 `azure`（`48,933`）同时常驻时，统一折叠把全栈底盘压死在 `387` Token 才真正体现价值——外加它附带的 `16KB` 返回截断护栏。

---

## 为什么 Docker MCP 会出现这种结构？两层成本拆解

### 第一层：`48.0%` 体积来自 3 个重复的 Pydantic 容器 Schema

逐个检查 `src/mcp_server_docker/server.py` 提取出的 19 个工具 Schema，就能明白为什么 `minify_tool_schema()` 对 Docker 几乎失效（仅降 `-2.5%`）：

1. **零框架冗余元数据**：不同于 FastMCP 或 TypeScript SDK 服务，`ckreiling/mcp-server-docker` 的 `19/19` 个工具均**不含** `outputSchema`、`annotations` 或 `_meta` 字段；全部 19 个工具的 `description` 文本加起来也只有 **`170` Token**。
2. **三个复制粘贴的容器工具占了 `48.0%`（`1,550 / 3,232`）**：`recreate_container`（`544` tok）、`run_container`（`511` tok）与 `create_container`（`495` tok）逐字重复着同一套 Pydantic 生成的 `anyOf: [{type: ...}, {type: "null"}]` 可空包装结构（覆盖 `name`、`entrypoint`、`command`、`network`、`environment`、`ports`、`volumes`、`labels`）。仅 `ports` 一个参数就嵌套了 **4 层结构**（`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`）。
3. **压缩失效、只能折叠**：由于参数本身就是深层 JSON Schema 约束而非废话文案，常规去冗余压缩几乎无从下手，只有通过代理折叠才能把 `3,232` Token 压进 `387` Token。

#### `ckreiling/mcp-server-docker` 最重的前 5 个工具（Top Heavy Tools）

| 排名 | 工具名 | 原始 Token | 精简后 Token | 结构原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | 重复完整 Pydantic 容器参数树（4 层 `ports` `anyOf` + `environment` + `volumes` + `labels`）及 `container_id` |
| 2 | `run_container` | **511** | **511** | 与 `create_container` 几乎完全一致的多层 `anyOf[..., null]` 定义，精简可删减 `0` tok |
| 3 | `create_container` | **495** | **495** | 同套深层容器创建 Schema，精简可删减 `0` tok |
| 4 | `list_images` | **208** | **177** | `filters` 嵌套 `anyOf` 对象（`dangling`、`label`、`reference`）与 `all`/`name` 参数 |
| 5 | `create_network` | **162** | **162** | `driver`、`internal`、`labels`、`options` 多组可空 Pydantic 字段 |

### 第二层：`fetch_container_logs(tail="all")` 与 `list_containers(all=True)` 的账单炸弹

在 Docker 排障会话里，**第二层（`tools/call` 返回体）才是真正的 Context 杀手**：
- **`fetch_container_logs`**：一旦模型传入 `tail="all"` 或很大的行数（如 `5000`），崩溃服务的巨型堆栈日志、高频健康检查记录与 ANSI 转义字符会瞬间灌入会话历史。
- **`list_containers(all=True)` / `list_images(all=True)`**：在积累了大量已退出容器和悬空镜像层的工作站上，未分页的全量 JSON 列表会塞进几十 KB 重复键名，并在后续每一轮继续重播。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地进程）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需展开 | 初始降约 **~85%** | 仅限 Claude 生态；**对 `fetch_container_logs` 第二层巨型日志倾泻没有任何截断保护** |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 / napi-rs / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，可选 `--shrinkfit`（>20,000 字符截断恢复） | 初始省 **70%–97%** | 含原生编译依赖；无离线非 MCP 会话账单尸检与缓存雪崩诊断 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 单二进制（+ Web UI）；`stdio`, `streamable-http`, `sse` | BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔离 | 多服务叠加显著降维 | 仅为一个 19 工具的本地 Docker 服务常驻 Go 守护进程略偏重；不做 Layer 2 无损 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | Workspace 分组隔离与单工具开关 | 取决于人工拆分粒度 | **自举悖论**：本身重度依赖 Docker + DB；工作区内部不做自动折叠；上游 README 提示维护放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | 适合压缩 `list_containers` / `list_images` 结构化数组，**对非结构化纯文本日志省流有限**，且不减第一层 Schema |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25 + `16KB`（`16,384 B`）截断护栏 + `token-autopsy` | Docker 估算 `3,232 -> 387`（**-88.0%**）；5 服务工作站 **-99.6%** | **仅支持 `stdio`**（无 Web UI、无 HTTP/OAuth）；要求 **Python >=3.11**；超 `16KB` 硬截断会裁掉长日志/长列表尾部内容 |

### Docker 场景选型判断

- 如果你主要防 **`fetch_container_logs` 日志瞬间撑爆上下文**，`hardfence mcp-diet` 的 `16KB` 硬截断或 `mcp-compressor --shrinkfit`（>20k 字符兜底）最有效；`defer_loading` 与 `MetaMCP` 都不会限制返回体积。
- 如果你需要**完整无损查看大型 `list_containers` / `list_images` 数组**，可在 Layer 1 折叠代理下叠加 **Terse**。

---

## 60 秒本地自测与落地建议

```bash
# 1. 离线扫描本地 stdio MCP 全栈（Docker + K8s + GitHub 等）Schema 体积
uvx hardfence mcp-audit

# 2. 排查过去 7 天会话到底烧在 Schema 缓存失效还是容器日志重播
uvx hardfence autopsy --days 7
```

**Docker 实战三条建议：**
1. **单独使用 Docker MCP**：不必盲目上重型网关，重点是在提示词或工作流里约束 `fetch_container_logs` 传 `tail=100`（严禁 `"all"`）、`list_containers` 默认 `all=False`；或用 `hardfence mcp-diet` 开启 `16KB` 返回护栏。
2. **与 `kubernetes` / `aws` / `github` / `linear` 多服务混挂**：直接把整套本地 `stdio` 工具链收进 **`hardfence mcp-diet`**（全栈合计固定 `387` tok/轮）或 **`mcp-compressor`**。
3. **高频拉取大型容器/镜像列表 JSON**：在折叠代理下叠加 **Terse** 实现无损压紧。

---

## 高频问答（FAQ）

### 1. Docker MCP 只有 3,232 Token，还值得专门做折叠吗？
如果只运行 Docker 一个服务，折叠后省 `2,845` Token/轮（`3,232 -> 387`，`-88.0%`），收益确实属于轻量级；真正让它值得折叠的是两个现实场景：一是与 `kubernetes`、`aws`、`linear` 等多服务并跑时消除叠加税，二是借助 `mcp-diet` 的 `16KB` 硬截断护栏防止 `fetch_container_logs` 把整屏容器日志灌进上下文。

### 2. 为什么 `minify_tool_schema()` 对 Docker 几乎没效果（只降了 2.5%）？
因为 `ckreiling/mcp-server-docker` 本身没有 `outputSchema`、`annotations` 或 `_meta` 噪音，19 个工具的描述文字合计仅 `170` Token。它 `48.0%`（`1,550 / 3,232`）的体积集中在 `recreate_container`、`run_container` 和 `create_container` 三个工具重复的 Pydantic 深层 `anyOf[..., null]` 校验结构里，精简器不能破坏参数类型约束，因此只能靠代理按需折叠。

### 3. Docker MCP 最容易在第二层（`tools/call`）踩什么坑？
主要有两个：`fetch_container_logs(tail="all")` 把崩溃服务的几万行堆栈打入对话历史，以及在旧开发机上运行 `list_containers(all=True)` 返回几十个已退出容器的全量 JSON 元数据。这些输出会在后续每一轮对话中重复计费。

### 4. 本文的 Docker 数据是怎么测算出来的？
属于**公开仓库实查估算（`public_repo_extracted`）**：直接从 `ckreiling/mcp-server-docker` 仓库 commit `57a7df208fdc2362505835f670e53c66f3717c48` 的 `src/mcp_server_docker/server.py` 提取完整 Pydantic 工具 Schema，再按统一公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 离线算得。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具评测**：[Kubernetes MCP（7,094 tok）](../tools/kubernetes.md) · [AWS MCP（2,266 tok）](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
