[English](../../en/tools/azure.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Azure MCP（`Azure/azure-mcp`）Token 消耗评测：133 个工具、40.1% 重复鉴权样板与客户端上限击穿

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文对所有同类方案均如实列出优势与适用边界，也坦诚写明 `hardfence` 的真实短板：目前仅支持本地 `stdio`（无 Web GUI、无远程 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且对超长返回体执行 `16KB`（`16,384` 字节）硬截断而非无损 JSON 压缩。所有指标均可通过 `uvx hardfence mcp-audit` 在本地离线复核。

> **数据来源边界——公开仓库实查估算（`public_repo_extracted`）**：鉴于在线调用 Azure MCP 需要已授权的 Azure 订阅凭证，本文全部数值均提取自上游公开仓库 [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp)（commit `54f04ab1ade20b4adc4955cffea0833788307596`，路径 `areas/*/src/*/Commands/**/*Command.cs`、`*Setup.cs` 与 `*OptionDefinitions.cs`），并严格采用 `hardfence` 确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 测算，非带凭证本机实时探针输出。

---

## 核心结论与评测快照

当以完整操作模式（`--mode all`，由 `CommandFactoryToolLoader` 加载）启动 [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) 时，它会一次性向 AI 客户端暴露横跨 **32 个 Azure 服务域的 `133` 个独立工具**（覆盖 `storage`、`keyvault`、`loadtesting`、`monitor`、`mysql`、`postgres`、`appconfig`、`kusto`、`deploy`、`servicebus`、`sql`、`workbooks`、`cosmos`、`foundry`、`redis`、`search` 等）。

这 **`133` 个工具在第一轮就会吞掉 `48,933` 个原始 Token**——单工具平均 `368` Token，直接占据标准 200k 上下文窗口的近四分之一。更致命的是，`133` 个工具数量会同时**击穿 Cursor 的 40 工具上限、OpenAI 的 128 函数上限以及 VS Code 的 128 工具上限**。微软之所以在默认配置中提供 `namespace` 模式（`ServerToolLoader`）将命令折叠为约 32 个命名空间路由工具，正是为了规避 128 工具硬限制。

| 指标项 | 实查数值 | 说明 |
|---|---:|---|
| **数据来源边界** | `公开仓库实查估算` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **注册工具数（`--mode all`）** | `133` | 覆盖 `32` 个 Azure 服务域（`namespace` 模式降至 ~32 路由） |
| **原始每轮 Schema 开销** | `48,933` tok/轮 | 直接击穿 Cursor 40 及 OpenAI / VS Code 128 上限 |
| **单工具平均体积** | `368` tok | 大量重复的订阅与鉴权参数拉高平均体积 |
| **精简后 Schema 体积** | `26,976` tok | 剥离文案后仅降 `-44.9%`，`133` 个工具总数依然超限 |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | `mcp_discover` + `mcp_invoke` 固定微内核（**`-99.2%`**） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 仅 3 个公共参数重复定义就浪费 `19,645` Token（`40.1%`） |

---

放到真实工作站维度来看：我们此前对 5 个常驻服务（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`）的真实工作站基准合计是 **`193` 工具 = `99,331` tok/轮**（折叠后 `387` tok/轮，`-99.6%`）。也就是说，仅仅开启一个 `--mode all` 的 Azure MCP，就已经烧掉了整套 5 服务工作站近一半的冷启动额度——一旦再同时挂上 [Cloudflare MCP](../tools/cloudflare.md)（`55,112` Token）、[Kubernetes MCP](../tools/kubernetes.md)（`7,094` Token）或 [AWS MCP](../tools/aws.md)（`2,266` Token），上下文空间瞬间见底。

---

## 架构特征、`namespace` 模式权衡与 `top_heavy_tools` 明细

`Azure/azure-mcp`（`--mode all`）中体积最大的前 5 个工具如下，集中体现了“字符串内嵌 JSON Schema”与“监控查询多维参数”两类膨胀病灶：

| 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1,397` | `309` | `-77.9%` | 在 `state.description` 字符串中直接嵌入完整原始 JSON Schema |
| `azmcp_deploy_architecture_diagram_generate` | `1,188` | `582` | `-51.0%` | 工作区扫描长指令 + 多字段应用拓扑输入参数 |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42.4%` | 压测配置复杂参数 + 公共鉴权与订阅字段重复 |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53.0%` | KQL 查询提示文案 + 工作区与资源参数 + 公共字段 |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25.6%` | 指标过滤/聚合定义 + 重复选项样板字段 |

顺着提取出的 C# 命令源码与 JSON Schema 往下查，能看到四个非常具体的工程真相：

1. **全量体积的 `40.1%`（`19,645` Token）在重复粘贴同一个 3 件套**：由于每个子命令都各自完整展开了公共 CLI 选项，`resource-group` 在 **`132/133` 个工具**里重复出现，`auth-method`（`'credential'`、`'key'`、`'connectionString'`）在 **`128/133` 个工具**里重复出现，`subscription` 在 **`115/133` 个工具**里重复出现。光这三个完全相同的属性定义，就在目录中白白烧掉了 **`19,645` 个 Token**。
2. **字符串里硬塞整份 JSON Schema**：在 `azmcp_cloudarchitect_design` 中，`state` 参数的类型明明是 `"string"`，它的 `description` 却直接内嵌了一份完整的嵌套 JSON Schema 字符串（包含 `architectureComponents`、`architectureTiers`、`requirements.explicit/implicit/assumed`、`confidenceFactors`），把单个工具推到了 `1,397` 原始 Token（精简后 `309`）。
3. **`--mode all` 与默认 `namespace` 模式的真实取舍**：Azure MCP 默认 `ServerToolLoader` 会把 133 个命令压缩进 ~32 个命名空间路由工具以躲开 VS Code 的 128 工具墙。这解决了客户端报错问题，但代价是仍要在初始上下文里常驻 ~32 个路由工具，且模型在进入二级命名空间前无法直接搜索叶子工具参数。相比之下，`hardfence mcp-diet` 等 BM25 折叠代理直接索引全部 133 个原子工具的完整签名，同时把每轮固定前置体积锁死在 **`387` Token（`-99.2%`）**。
4. **为什么只做 `minify_tool_schema()` 救不了 Azure MCP**：虽然确定性精简把 `48,933` 压到了 `26,976` Token（`-44.9%`），但每轮 2.7 万 Token 依然沉重，且 **`133` 个工具数量一个没少**——Cursor（`40` 上限）和 OpenAI/VS Code（`128` 上限）照样拒载或截断。

---

## 两层成本机制：Schema 重复税与遥测大返回体

### 第一层：客户端工具数红线与缓存失效雪崩
在 Azure 运维任务中，第一层痛点不仅在于贵，还在于“不可用”：
- **硬性截断风险**：在 Cursor 或 OpenAI 兼容客户端里挂载 `--mode all` 时，`storage`（15）、`keyvault`（10）、`monitor`（8）、`loadtesting`（8）、`mysql`（8）、`postgres`（8）等大量工具要么报错失败，要么被强制裁剪。
- **5 分钟缓存 TTL 过期反噬**：创建 Cosmos DB 账户、跑 Load Testing 压测或等待 `azd up` 部署往往超过 5 分钟。缓存一过期，下一轮任何简单追问都会触发近 4.9 万 Token 的全量 Cache Write。

### 第二层：`tools/call` 遥测与列表返回体雪崩
一旦开始调用查询类工具，第二层返回体膨胀会迅速接管上下文消耗：
- **`azmcp_deploy_app_logs_get`**：默认 **`limit: 200` 行日志**，其自身 Schema 描述甚至主动提醒模型调整 `limit`，*“以避免拉取的日志触及 Token 上限”*。
- **`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query` 与 `azmcp_kusto_*`**：未设边界的 KQL 查询和时间序列指标数组单次即可返回数十 KB 的嵌套表格 JSON。
- **`azmcp_cosmos_database_container_item_query` 与 `azmcp_role_assignment_list`**：宽范围权限列表或未做字段投影的 Cosmos 文档查询会向对话历史注入海量元数据，并在后续每一轮持续重播。

---

## 6 套 MCP 省 Token 方案公平对比表

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 Azure 团队的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始约省 **~85%** | 仅限 Claude 生态；无法跨端解决 Cursor 40 / OpenAI 128 工具上限；不压 Layer 2 返回体 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；可调压缩档位 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖原生编译二进制；缺乏离线非 MCP 会话账单尸检与缓存失效分析 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | BM25 检索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例 BM25 削减（彻底绕过 40/128 上限） | 常驻守护进程与隔离审批链条偏重；无 Layer 2 无损 JSON 压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker Compose + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离服务组，支持单工具开关与覆盖 | 取决于人工工作区拆分粒度 | 需维护 Docker 与数据库；**同一 Azure 工作区内不做单轮自动折叠**；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：工具返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **0%** 第一层折叠（133 个工具和 48,933 Token 原封不动）；须叠在折叠代理之下 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 截断 + `token-autopsy` | Azure 实查降 **`99.2%`**（`48,933 → 387`）；5 项工作站降 **`99.6%`**（`99,331 → 387`） | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截断会裁掉超长 KQL/Cosmos 尾部行 |

### Azure 团队如何客观权衡取舍
- **单靠 MetaMCP 解决不了 Azure 内部膨胀**：把 Azure 划进独立 Workspace 确实能防止它污染日常编码环境，但一旦切进 Azure Workspace，133 个 `--mode all` 工具依旧全量加载，仍会触发 40/128 墙。
- **什么时候 `mcp-compressor` 与 `mcpproxy-go` 比 `hardfence` 更强**：如果你们企业通过远程 Streamable HTTP / SSE 接入带 Entra ID / OAuth 鉴权的 Azure MCP 托管端点，或者需要 `mcpproxy-go` 的 TPA 工具防投毒隔离和写/破坏性操作分离审批（`call_tool_destructive`），支持 HTTP 与 OAuth 的 `mcp-compressor` 或 `mcpproxy-go` 是更稳妥的选择，纯 `stdio` 的 `hardfence` 无法代理远程 HTTP 网关。
- **什么时候选 `hardfence` + `Terse` 组合**：如果你在本地用 `stdio` 跑 `azure-mcp` 搭配 Kubernetes、AWS 或 Git，希望零依赖把 `48,933` Token 直接压平到 `387` tok/轮（`-99.2%`）并绕开 Cursor 40 与 VS Code 128 上限，选 `hardfence mcp-diet`；若业务频繁读取完整 KQL 日志或 Cosmos JSON 数组且不能接受 `16KB` 截断丢行，在底层叠加 **Terse** 即可实现无损返回压缩。

---

## 60 秒本地自测与选型矩阵

```bash
# 1. 离线估算每个本地 stdio MCP Server 的冷启动开销（0 联网）
uvx hardfence mcp-audit

# 2. 分析近 7 天真实会话究竟是 Schema 税还是 KQL/日志返回体烧穿了额度
uvx hardfence autopsy --days 7

# 3. 将 133 工具的 stdio 目录折叠至 387 tok/轮（支持随时一键还原）
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Azure 场景选型清单
1. **在 Cursor（40 工具上限）或 OpenAI / VS Code（128 上限）中使用 `azure-mcp --mode all`**：必须前置一层折叠代理（**`hardfence mcp-diet`**、**`mcpproxy-go`** 或 **`mcp-compressor`**），否则可直接切回 `--mode namespace`。
2. **使用远程 HTTP / OAuth 托管版 Azure MCP**：选择 **`mcp-compressor`** 或 **`mcpproxy-go`**。
3. **高频执行 `azmcp_monitor_*`、`azmcp_kusto_*` 或 `azmcp_cosmos_*` 大表格查询**：在第一层折叠代理之下叠加 **Terse**，将重复 JSON 键名无损压缩 40%–80%+。
4. **纯 Claude Code 单一客户端**：直接启用 **Anthropic Tool Search（`defer_loading: true`）**。
5. **本地 `stdio` 多云栈、追求零外部依赖与会话账单尸检**：选用 **`hardfence`**（`mcp-diet` + `token-autopsy`）。

---

## 常见问答（FAQ）

### 1. 为什么 `Azure/azure-mcp` 展开后会有 48,933 Token？
在 `--mode all` 下，`CommandFactoryToolLoader` 会注册横跨 32 个 Azure 服务的 `133` 个独立操作。其中有高达 **`40.1%`（`19,645` Token）** 纯粹消耗在 `resource-group`（`132/133`）、`auth-method`（`128/133`）与 `subscription`（`115/133`）这三个相同参数的百余次重复定义上；此外，`azmcp_cloudarchitect_design`（`1,397` Token）等工具还在字符串描述里硬编码了整份 JSON Schema。

### 2. Azure MCP 的 `namespace` 模式和代理折叠有什么区别？
默认 `namespace` 模式（`ServerToolLoader`）把 133 个子命令聚合成约 32 个命名空间路由工具，主要是为了避开 VS Code 的 128 工具墙。但它依然需要在初始提示词里保留 ~32 个路由定义，且必须经过二次路由才能看到叶子参数；而 BM25 代理折叠（如 `hardfence mcp-diet`）直接把所有 133 个叶子工具纳入检索，同时将冷启动总开销锁死在 **`387` Token/轮（`-99.2%`）**。

### 3. 仅靠精简 Schema 文案（`minify_tool_schema`）够用吗？
不够。精简虽然能把 `48,933` 压到 `26,976` Token（`-44.9%`），把 `azmcp_cloudarchitect_design` 从 `1,397` 降到 `309`，但仍然保留了全部 **133 个工具**，Cursor（40）和 OpenAI/VS Code（128）依然无法直接全量挂载，且每轮仍要白交近 2.7 万 Token。

### 4. Azure MCP 哪些工具最容易触发 Layer 2 上下文爆炸？
`azmcp_deploy_app_logs_get`（默认拉取 `limit: 200` 行日志）、`azmcp_monitor_resource_log_query`、`azmcp_monitor_metrics_query`、`azmcp_kusto_*`、`azmcp_cosmos_database_container_item_query` 以及 `azmcp_role_assignment_list`。务必显式限制 `limit` 与时间范围，或结合 `Terse` 与 `16KB` 截断护栏控制返回体。

---

## 相关评测延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [浏览器、开发与云基础设施 MCP Token 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP（`awslabs/mcp`）Token 消耗评测](../tools/aws.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗评测](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）Token 消耗评测](../tools/kubernetes.md)
