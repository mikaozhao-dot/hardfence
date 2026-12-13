# GBrain MCP Token 实测评测：3,471 Token、`parameters` 结构拆解与 5 项常驻基准对照

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [评测总索引](../index.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板，并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

GBrain MCP 在多服务协同的 AI 工作站中承担“持久化项目知识库与跨会话记忆”职责。单看它自身，接口规模相当克制：**9 个工具**合计 **3,471 tokens/轮**；但真实生产环境下，GBrain 极少单独运行——它通常与剪辑、浏览器调试和时间轴辅助工具常驻挂载，共同构成 **193 个工具 = 99,331 tokens/轮** 的工作站基线。经过 `hardfence mcp-diet` 折叠后，整套 5 服务基线降至 **387 tokens/轮（-99.6%）**。

---

## 数据来源与核心实测指标

| 评估维度 | 实测数值 | 说明 |
| :--- | :--- | :--- |
| **数据来源** | **本机实测** | Antigravity 工作站本地 MCP 缓存（共 9 份工具 JSON 定义） |
| **注册工具数** | **9 个** | `context_pack`、`correct`、`delta`、`entity`、`forget`、`recall`、`remember`、`request_tools`、`synthesize` |
| **原始 Schema 体积（第一层）** | **3,471 tokens / 轮** | 单工具平均 **386 tokens** |
| **仅做 Schema 精简压缩** | **3,095 tokens / 轮** | 仅削减 **-10.8%**，精简文档收益极低 |
| **折叠后开销（`mcp-diet`）** | **387 tokens / 轮** | 单体降幅 **88.9%**（融入 5 服务栈后总降幅 **-99.6%**） |
| **主要膨胀标签** | `Deep schemas` | **85.4%**（`2,963` tok）集中在 `parameters` 参数结构树 |

### 在 5 项常驻工作站基线中的真实位置

由于知识库记忆服务几乎在所有编程、脚本撰写和后期制作会话中保持常驻，GBrain 的 `3,471` Token 会与更重型的媒体及浏览器服务叠加写入首轮系统前缀：

| MCP Server | 在工作站管线中的职责 | 工具数 | 每轮原始 Schema 开销 | 单工具平均体积 |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | 达芬奇时间轴、媒体池与调色节点控制 | 37 | 39,780 | 1,075 |
| `libtv` | 分镜生成、角色资产与画布自动化 | 70 | 38,413 | 549 |
| `chrome-devtools` | 网页素材抓取与发布后台调试 | 33 | 9,165 | 278 |
| `editroom` | 非编剪辑辅助与轨道批处理 | 44 | 8,502 | 193 |
| `gbrain` | 项目知识库与跨会话记忆检索 | 9 | 3,471 | 386 |
| **5 项合计（常驻基线）** | **日常默认常驻生产栈** | **193** | **99,331** | **515** |

将这 5 个常驻服务统一接入 `hardfence mcp-diet` 后，193 个工具的首轮固定开销从 **99,331** 直接压平至 **387 tokens/轮（-99.6%）**。

---

## 第一层 Schema 诊断：为什么精简描述几乎砍不动 GBrain？

逐一拆解 9 个工具的原始 JSON 定义，可以发现 GBrain 与[Obsidian MCP](../tools/obsidian.md) 这类“长文档啰嗦型”服务有本质区别：

1. **描述极简，体积几乎全在 `parameters` 字段（占比 85.4%）：** 常规 MCP 普遍将参数树放在 `inputSchema` 键下，而 GBrain 的工作站缓存采用 `parameters` 键承载参数结构，这部分占用了 **2,963 tokens（85.4%）**；所有 9 个工具的 `description` 文本合计仅 **369 tokens**（平均每工具仅约 41 tokens）。同时参数树最大嵌套达 **7 层**，包含 **12 组枚举（45 个枚举值）**。因为原本就没有多余注释可删，单纯做结构精简只能把体积从 `3,471` 压到 `3,095` tokens（**-10.8%**）；只有通过按需折叠把空闲工具藏到 `387` tokens 背后，才能真正省下 **88.9%** 的首轮上下文。
2. **自带 `request_tools` 分级按需展开：** GBrain 在 9 个核心工具中专门设计了 `request_tools`（`142` tokens），支持通过 `tools` 列表或 `surface` 参数动态申请扩展面。这本身就印证了一点：哪怕只有 9 个核心记忆动词，也不适合把全量子面能力在第一轮全塞给模型。

### GBrain MCP 体积最高的 5 个工具

| 工具名称 | 原始 Token | 规范化精简后 Token | 主要膨胀成因 |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | 实体/事实写入参数嵌套较深，且附带多组类型与作用域枚举 |
| `context_pack` | **632** | 576 | 多槽位上下文打包预算、待办线索与热点事实过滤参数 |
| `recall` | **613** | 587 | 检索模式、时间窗口、实体过滤与多维排序枚举 |
| `correct` | **474** | 435 | 修订目标定位、替代断言对象与置信度字段 |
| `delta` | **337** | 310 | 游标/时间戳增量范围与变更类型过滤参数 |

*（其余 4 个工具分别为 `entity` `258`、`forget` `155`、`request_tools` `142`、`synthesize` `124`。）*

---

## 第二层风险：运行时返回体膨胀（`tools/call`）

对于仅有 9 个工具的知识库服务，中后段的返回体滚雪球往往比首轮 Schema 更伤上下文：

- **`context_pack` 实体卡打包过载：** 在项目初期直接拉取宽泛的 `context_pack`，会一次性塞入多张实体卡片、未结事项与高频事实，并在后续每一轮对话中反复重播。
- **未限定范围的 `recall` 检索：** 不带实体标识或主题过滤器的宽泛 `recall` 调用，容易拉回跨数十次历史会话的冗余片段。
- **`synthesize` 多页综合输出：** 调用 `synthesize` 汇总跨页面引用结论时，单次返回很容易突破 `8KB–20KB`。

**第二层落地方案：** 在能用 `entity` 定向读取或游标式 `delta` 查增量的场景下，优先不要直接触发全量 `context_pack` 或 `synthesize`；同时保持 `mcp-diet` 的 **16KB** 硬截断护栏开启，防止单次超长综合结果挤爆历史上下文。

---

## 6 款主流 MCP 省 Token 方案客观对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 `Tool Search`** | `defer_loading` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法跨 Cursor / Codex / Antigravity 复用，不压返回体 |
| **Atlassian `mcp-compressor`** | Rust 核心元工具代理 + 分级压缩 | 第一层：Schema | 省 **70%–97%** Schema | Rust / Python / TS 编译依赖 | 通用（支持 `stdio` / HTTP / OAuth） | 仅做代理层压缩，缺离线会话账单与缓存雪崩尸检 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 隔离 | 第一层：Schema + 安全 | 按需检索显著削减首轮集 | 编译态 Go 守护进程 + Web UI | 通用 | 常驻守护进程对轻量个人工作站偏重，不压返回体 |
| **MetaMCP** | 可视化网关 + 工作区物理隔离 | 工作区级隔离 | 取决于人工拆分粒度 | Docker / Node.js + 后端数据库 | 通用（集中分发） | 不在活跃工作区内部做逐轮 BM25 自动折叠 |
| **Terse** | 无损紧凑结构编码（`__terse_dict__`） | **第二层：返回体** | 冗余 JSON 压小 **40%–80%+** | Python `terse-mcp` 透明代理 | 通用 `stdio`（可叠加） | **不压缩初始 Schema**，单独用无法消减 `3,471` 税 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** *(作者)* | 本地 `<0.2ms` BM25 折叠 + 截断 + 尸检 | 第一层 + 16KB 截断 + 审计 | GBrain 省 **88.9%**（5 服务省 **99.6%**） | Python 3.11+ 标准库（0 外部依赖） | 通用标准 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP），非 Terse 无损编解码 |

### 针对 GBrain 的真实选型取舍

- **仅使用 Claude Code 或 Anthropic API：** 原生开启 `defer_loading` 最省心，零本地进程即可保留前缀缓存边界；但不覆盖 Cursor 或 Codex CLI，也不拦截大返回体。
- **同时挂载远程企业 HTTP/OAuth 网关：** 若你的知识工作流同时连接云端 [Confluence MCP](../tools/confluence.md)，Atlassian `mcp-compressor` 在 Streamable HTTP、OAuth 与 `--shrinkfit`（>20,000 字符截断）上更顺手。
- **混用多款未审查社区 MCP：** 若担心第三方工具描述投毒，选用 `mcpproxy-go` 可获得 BM25 折叠加 TPA 隔离能力。
- **追求图形化工作区开关：** MetaMCP 适合通过网页界面把知识库组与代码研发组拆开，但不能替代工作区内部的动态折叠。
- **高频拉取重复 JSON 列表：** 若对返回体无损保留要求极高，可在折叠代理内层叠加 `Terse`（`terse-mcp`）。
- **纯本地多客户端零依赖栈：** `hardfence` 的 `mcp-diet` 能把 GBrain（9 工具、**3,471** tokens）及其所在的 5 服务工作站（193 工具、**99,331** tokens）统一压平到 **387 tokens/轮（-99.6%）**。**如实说明短板：** 目前 `mcp-diet` 仅支持本地 `stdio` 传输（无 Web UI、不支持远程 HTTP/OAuth 代理），强制依赖 **Python 3.11+**，且对超过 **16KB** 的返回体采用硬截断加分页提示，而非 Terse 式的无损结构化编码。

---

## 60 秒本地自测与决策指南

在修改任何客户端配置前，先用纯离线、零联网命令核查本地真实占用的首轮 Token：

```bash
uvx hardfence mcp-audit
```

接着审计过去 7 天的真实会话日志，确认账单主要烧在首轮 Schema 前缀还是 `context_pack` / `synthesize` 的返回体滚雪球：

```bash
uvx hardfence autopsy --days 7
```

- **如果只单独挂载 GBrain（`3,471` tok/轮）：** 折叠后降幅 **88.9%**，在多子代理并发场景收益明显；单会话低轮次下可优先优化 `synthesize` 粒度。
- **如果 GBrain 位于多服务常驻栈中（如 5 服务 `193` 工具合计 `99,331` tok/轮）：** 应立即通过 `mcp-diet`（`387` tok/轮，**-99.6%**）、`mcp-compressor` 或 `defer_loading` 对整个 `.mcp.json` 栈统一折叠，每轮立省近十万输入 Token。

---

## 常见问题解答（FAQ）

### 1. GBrain 只有 9 个工具（3,471 tokens），还有必要做 Schema 折叠吗？
如果完全孤立运行，3,471 tokens 属于中等体积；但它的单工具均值高达 **386 tokens**，已是 [Obsidian MCP](../tools/obsidian.md)（181 tok/工具）的两倍以上。更重要的是 GBrain 往往作为常驻底座与其他重型工具并存（如 5 服务合计 **193 个工具 = 99,331 tokens/轮**），纳入统一的 **387-token** `mcp-diet` 微内核后，GBrain 的边际首轮开销几乎降为零。

### 2. 为什么精简 Schema 只让 GBrain 下降 10.8%（3,471 → 3,095）？
因为 GBrain 的 `description` 本身只有 `369` tokens，在全部 **3,471** tokens 中真正占大头的是 **85.4%（`2,963` tokens）** 的 `parameters` 参数树与 12 组枚举约束。删减空白与注释无法缩减必填参数结构，必须依靠按需发现才能消减空闲工具开销。

### 3. GBrain 自带的 `request_tools` 能否替代外部折叠代理？
`request_tools` 仅负责 GBrain 内部扩展面的渐进加载，9 个核心工具（`3,471` tokens）依然会在第一轮全量注入，且无法折叠同机挂载的 [Notion MCP](../tools/notion.md)（`23,921` tok）等外部服务，跨服务降本仍需外层代理。

### 4. 如何避免 `context_pack` 和 `synthesize` 在会话中段撑爆上下文？
优先使用 `entity` 定向查询或游标边界明确的 `delta` 拉取增量变化，仅在需要跨页综合时调用 `synthesize`，并保持 `mcp-diet` 的 **16KB** 截断护栏处于开启状态。

---

## 相关评测与索引导航

- **旗舰总表：** [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评：** [数据库、知识库与办公协作 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- **同类别工具评测：** [Obsidian MCP](../tools/obsidian.md) · [Notion MCP](../tools/notion.md) · [Confluence MCP](../tools/confluence.md)
- **评测总目录：** [评测总索引](../index.md)
