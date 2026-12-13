[English](../../en/tools/aws.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# AWS MCP（`awslabs/mcp` — `aws-api-mcp-server`）Token 消耗评测：提示词手册膨胀、Monorepo 蔓延与批处理返回雪崩

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的作者（MIT 开源协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）。下文对所有同类方案均如实列出优势与适用边界，也坦诚写明 `hardfence` 的真实短板：目前仅支持本地 `stdio`（无 Web GUI、无远程 Streamable HTTP 或 OAuth 代理）、硬性要求 Python `>=3.11`，且对超长返回体采用 `16KB`（`16,384` 字节）硬截断而非无损 JSON 压缩。所有指标均可通过 `uvx hardfence mcp-audit` 在本地离线复核。

> **数据来源边界——公开仓库实查估算（`public_repo_extracted`）**：由于云端基础设施 MCP 需要真实云账号凭证才能发起鉴权调用，本文全部 AWS 数据均提取自开源仓库 [`awslabs/mcp`](https://github.com/awslabs/mcp)（commit `6c9aade7988bd352dd7a77427e60efbc087e078a`，文件路径 `src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`），并严格使用 `hardfence` 确定性 Token 估算公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算，而非本机带云凭证的实时探针输出。

---

## 核心结论与评测快照

表面上看，`aws-api-mcp-server` 显得极其“克制”。与按 API 动作逐个注册上百个工具的云厂商不同，AWS Labs 将整个 AWS CLI 能力收敛在 **3 个元工具** 背后：`suggest_aws_commands`、`call_aws` 与 `get_execution_plan`。

然而，这 **3 个工具每轮仍固定吞掉 `2,266` 个原始 Token**——单工具平均体积高达 **`755` Token**，是 [Azure MCP](../tools/azure.md)（`368` tok/工具）和 [Cloudflare MCP](../tools/cloudflare.md)（`320` tok/工具）平均单工具体积的两倍以上。更值得注意的是，仅对 Schema 执行确定性精简（`minify_tool_schema()`），就能直接砍掉 **85.4%** 的体积（`2,266 → 331` Token）。这说明 `aws-api-mcp-server` 的冷启动税几乎全部来自**冗长的提示词工程说明书**，而不是复杂参数结构。

| 指标项 | 实查数值 | 说明 |
|---|---:|---|
| **数据来源边界** | `公开仓库实查估算` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **注册工具数（`tools/list`）** | `3` | `suggest_aws_commands`、`call_aws`、`get_execution_plan` |
| **原始每轮 Schema 开销** | `2,266` tok/轮 | 每次冷启动及缓存失效时全量注入 |
| **单工具平均体积** | `755` tok | 云基础设施组中单工具提示词密度最高 |
| **精简后 Schema 体积** | `331` tok | 仅剥离冗长说明即可压缩 **`-85.4%`** |
| **折叠代理开销（`hardfence mcp-diet`）** | `387` tok/轮 | `mcp_discover` + `mcp_invoke` 固定微内核（`-82.9%`） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose`, `Deep schemas` | 3 次重复废弃声明 + 内嵌 CLI 操作手册 |

这里必须把单 Server 账本算清：如果 `.mcp.json` 里**只挂了** `aws-api-mcp-server` 一个服务，用 `hardfence mcp-diet` 折叠可将开销从 `2,266 → 387` tok/轮（**`-82.9%`**，每轮净省 `1,879` Token），但 `387` Token 微内核其实比单纯精简后的 `331` Token 多出 `56` Token，还会多一次发现调用。因此，单独为这 3 个工具架设代理的边际收益有限；`mcp-diet` 真正的威力体现在**多服务云原生叠加场景**——当 `aws-api-mcp-server` 与同仓的 `aws-iac-mcp-server`（`8` 工具、`4,770` Token）、[Kubernetes MCP](../tools/kubernetes.md)（默认 `23` 工具、`7,094` Token）、[Azure MCP](../tools/azure.md)（`133` 工具、`48,933` Token）和 [Cloudflare MCP](../tools/cloudflare.md)（`172` 工具、`55,112` Token）同时挂载时，折叠代理才能把整个栈锁死在 `387` Token/轮。参考我们 5 个常驻服务的真实工作站基准（`davinci-resolve` `37`/`39,780`、`libtv` `70`/`38,413`、`chrome-devtools` `33`/`9,165`、`editroom` `44`/`8,502`、`gbrain` `9`/`3,471`，合计 **`193` 工具 = `99,331` tok/轮**），经 `hardfence mcp-diet` 折叠后同样稳定在 **`387` tok/轮（`-99.6%`）**。

---

## 架构特征、废弃公告与 `top_heavy_tools` 明细

`aws-api-mcp-server` 全部 3 个工具的精确 Token 拆账如下：

| 工具名称 | 原始 Token | 精简后 Token | 精简降幅 | 核心膨胀成因 |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89.9%` | `3,000` 字符提示词手册 + 9 条自然语言查询示例 |
| `call_aws` | `907` | `152` | `-83.2%` | `2,791` 字符语法规范、Shell 禁令与 `anyOf` 联合类型 |
| `get_execution_plan` | `424` | `85` | `-80.0%` | `1,305` 字符工作流强制指令 + 废弃声明头部 |
| **合计（`3` 个工具）** | **`2,266`** | **`331`** | **`-85.4%`** | **描述性长文案占原始体积 85% 以上** |

直接审查提取出的 `server.py` Schema 快照，可以确认三个关键工程细节：

1. **3 个工具全部重复粘贴同一段 `DEPRECATION NOTICE`**：`suggest_aws_commands`、`call_aws` 与 `get_execution_plan` 的开头一字不差地塞进了相同的 3 行废弃声明，提示 `aws-api-mcp-server` 已进入开发尾声，并要求模型在对话结束时提醒用户查看 `src/aws-api-mcp-server/MIGRATION.md`、迁移至新版 AWS MCP Server。这段声明在每一轮上下文中被重复计费 3 次。
2. **把操作手册直接写进 `description`**：`suggest_aws_commands` 的入参明明只有一个 `query` 字符串（`maxLength: 2000`），描述字段却长达 `3,000` 字符，塞满了 `IMPORTANT`、`DO NOT use`、`Best practices`、`CRITICAL: Query Granularity`、4 步 EC2/EBS 拆解示范以及 **9 条完整示例查询**；`call_aws` 也用了 `2,791` 字符反复叮嘱单命令模式、批处理数组模式、`--region *` 规则以及禁用管道符 `|`、`grep`、`awk`、`>`、`$()` 等 Shell 限制，同时用 `anyOf[string, array<string>]` 和 `anyOf[integer, null]` 包装参数。
3. **`awslabs/mcp` Monorepo 的隐性叠加效应**：团队在实战中很少只挂 `aws-api-mcp-server`。同一仓库里还包含 `aws-iac-mcp-server`（`8` 个工具、**`4,770` 原始 Token**）、`ccapi-mcp-server`（`14` 个工具）以及几十个按服务拆分的独立 Server（IAM、EKS、S3、Lambda、CloudWatch、CDK）。只要多挂两三个同仓服务，初始工具数很快突破 25 个、Schema 体量跃升至上万 Token。

---

## 两层成本机制：为什么仅 3 个工具依然会烧穿上下文？

### 第一层：前缀缓存击穿与多服务叠加税
因为单个 `aws-api-mcp-server` 只有 `2,266` Token，很多工程师容易低估它的影响。但在真实 DevOps 工作流中，第一层成本会在两个环节放大：
- **前缀扰动导致的缓存连坐**：只要你在配置中增删或重启同仓任意 AWS 子服务（如 `aws-iac-mcp-server`），整个客户端的工具列表前缀就会改变，导致此前缓存的数万 Token 全部失效并重新写入。
- **等待部署收敛触发 5 分钟 TTL 过期**：执行 CloudFormation/Terraform 变更、等待 EKS 节点就绪或排查告警间隔往往超过 5 分钟。一旦超过缓存窗口，下一次状态轮询就会按未命中全额写入全部云基础设施 Schema。

### 第二层：`tools/call` 返回体雪崩（`--region *` 与批处理数组）
`aws-api-mcp-server` 真正危险的出血点在 **第二层（`tools/call` 返回载荷）**。`call_aws` 的工具描述明确要求模型：
- 跨区域排查时优先使用 `--region *`，一条命令扫遍账号内**所有已启用区域**；
- 尽量将多条独立 AWS CLI 命令打包成数组一次性批处理执行。

这一设计减少了模型往返轮次，却极易在单次调用里制造数据炸弹。哪怕只执行一次不带过滤器的 `aws ec2 describe-instances --region *`、拉取整套 IAM 策略或 CloudWatch 日志，单次返回就能轻松达到 **20KB–100KB 以上**的深层嵌套 JSON。这些 JSON 一旦写进对话历史，就会在后续每一轮追问中反复重播，直到触发上下文压缩或直接挤爆窗口。

---

## 6 套 MCP 省 Token 方案公平对比表

针对 AWS 与多云运维场景，当前主流的 6 套方案在底层路径和适用边界上差异明显：

| 方案名称 | 主攻层级 | 协议与运行依赖 | 支持传输协议 | 核心机制与暴露接口 | 实测 / 公开节省幅度 | 面向 AWS 团队的真实短板 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层：Schema | 闭源；Anthropic API / Claude Code（`0` 本地进程） | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 初始约省 **~85%** | 绑定 Claude 生态，无法用于 Cursor / Codex CLI / Antigravity；不压缩 Layer 2 返回 JSON |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 第一层：Schema | Apache-2.0；Rust 核心 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`；4 档压缩 + 可选 `--shrinkfit`（>2 万字符） | 初始省 **70%–97%** | 依赖本地编译态二进制；无历史会话账单尸检或缓存雪崩排查能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层：Schema + 安全 | MIT；Go 单二进制守护进程 + 内置 Web UI | `stdio`, `streamable-http`, `sse` | BM25 检索（`retrieve_tools`、`describe_tool`、`call_tool_read`、`call_tool_write`、`call_tool_destructive`）+ TPA 防投毒 + SARIF | 高比例削减（突破 40/128 工具上限） | 常驻守护进程与隔离审批较重；无 Layer 2 无损 JSON 结构化压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层：工作区隔离 | MIT；Node.js + Docker Compose + 数据库 + Web GUI | `stdio`, `streamable-http`, `sse` | 按 Namespace / Workspace 隔离服务组，支持单工具开关与描述覆盖 | 取决于人工工作区拆分粒度 | 需运行 Docker 与数据库；同一工作区内部不做自动 BM25 折叠；上游提示维护节奏放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** | 第二层：工具返回体 | MIT；Python（`terse-mcp==0.52.2`）透明代理 | `stdio` | 无损结构化编码（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；大 JSON 省 **40%–80%+** | **完全不折叠**初始 Schema；有一次性格式引导开销，须与第一层折叠工具叠加 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT；纯 Python `>=3.11` 标准库（`0` 外部依赖、`0` 联网 AST 审计） | `stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25，`minify_tool_schema()`，`16KB` 硬截断 + `token-autopsy` | 5 项工作站降 **99.6%**（`99,331 → 387`）；单 AWS 降 **82.9%** | **仅支持 `stdio`**（无 Web UI、HTTP 或 OAuth）；要求 Python `>=3.11`；`16KB` 硬截断会丢弃超长尾部行 |

### 各方案在 AWS 场景中的真实优劣势
- **什么时候 `Terse` 更合适**：AWS CLI 返回的 `Reservations`、`Instances`、`SecurityGroups` 和 `Tags` 存在海量重复键名。`Terse` 能在保留 100% ARN 与标签字段的前提下将响应体积压小 **40%–80%+**；相比之下，`hardfence` 的 `16KB` 截断会直接截掉尾部实例记录，要求配合 `--query` 或分页二次查询。
- **什么时候 `mcp-compressor` 或 `mcpproxy-go` 胜出**：如果你按 `MIGRATION.md` 迁移到了远程 Streamable HTTP / OAuth 服务端点，或者混用了大量社区 IaC MCP 并需要区分读写与破坏性操作（`call_tool_destructive`）及防 TPA 投毒隔离，`mcp-compressor` 的 HTTP/OAuth 能力与 `mcpproxy-go` 的安全门禁显然比纯 `stdio` 的 `hardfence` 更适配。
- **什么时候 `hardfence` 更合适**：当你在 Cursor、Claude Code、Codex CLI 之间切换使用本地 `stdio` 版 AWS、IaC、Kubernetes 与 Git MCP，追求零外部 PyPI 依赖把整套栈锁死在 `387` tok/轮，并想用 `token-autopsy` 复盘是缓存失效还是长输出烧钱时，`hardfence` 最轻量可控。

---

## 60 秒本地自测与场景选型建议

无需上传任何配置或 AWS 凭证，可在本地终端用 60 秒摸清真实消耗：

```bash
# 1. 扫描本地 stdio MCP 配置的冷启动 Schema 体积
uvx hardfence mcp-audit

# 2. 拆解过去 7 天的会话账单（区分 Schema、大返回体与缓存击穿）
uvx hardfence autopsy --days 7

# 3. 对多服务 stdio 栈一键启用/还原 387-token 折叠代理
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### AWS 工程团队选型对照表
1. **只单独启用 `aws-api-mcp-server`（3 个工具）**：不必强行套第一层折叠代理，优先用 AWS CLI `--query`（JMESPath）与 `max_results` 控住返回体，需要无损压缩大 JSON 时叠加 **Terse**。
2. **本地同时挂载 `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes / Cloudflare（`stdio`）**：使用 **`hardfence mcp-diet`**（或 **`mcp-compressor`**）将整套栈压至 `387` tok/轮，并在重型查询链路下层叠加 **Terse**。
3. **团队 100% 绑定 Claude Code**：直接启用原生 **Anthropic Tool Search（`defer_loading: true`）**，零额外进程。
4. **使用远程 HTTP/OAuth AWS 网关或接入未审计社区工具**：选择 **`mcp-compressor`**（Streamable HTTP + `--shrinkfit`）或 **`mcpproxy-go`**（TPA 隔离与高危写操作审批）。
5. **需要可视化后台隔离生产运维与日常编码**：使用 **MetaMCP** 按 Workspace 分组切换，避免闲置时长期背负云端工具定义。

---

## 常见问答（FAQ）

### 1. 为什么 `aws-api-mcp-server` 只有 3 个工具，平均每个却高达 755 Token？
因为其 `2,266` Token 中有超过 **85%** 是写进 `description` 里的提示词手册：3 个工具全部重复粘贴了相同的 3 行 `DEPRECATION NOTICE`，`suggest_aws_commands` 附带 9 条完整自然语言示例和粒度规则（`3,000` 字符），`call_aws` 附带批处理与 Shell 禁令说明（`2,791` 字符）。只做 `minify_tool_schema()` 就能压到 `331` Token（`-85.4%`）。

### 2. 只有 `aws-api-mcp-server` 一个服务时，有必要用折叠代理吗？
单挂这 3 个工具时，`hardfence mcp-diet` 虽然能从 `2,266` 降到 `387` tok/轮（`-82.9%`），但 `387` Token 微内核略高于单纯精简后的 `331` Token，且会增加一次发现步骤。折叠代理的真正收益出现在它与 `aws-iac-mcp-server`（`4,770` Token）、`ccapi-mcp-server`（`14` 工具）或 Kubernetes / Azure / Cloudflare 并存时。

### 3. AWS MCP 最容易在什么环节发生 Layer 2 上下文爆炸？
主要来自 `call_aws` 描述里明确鼓励的 `--region *`（跨全区域并发查询）和命令行数组批处理。一旦对 EC2 实例、IAM 策略或 CloudWatch 日志执行无过滤全区域拉取，单次返回轻松突破 20KB–100KB，随后每一轮对话都会重复计费该历史片段。

### 4. `aws-api-mcp-server` 还会继续迭代吗？
根据本次提取的 commit（`6c9aade7988bd352dd7a77427e60efbc087e078a`）源码，全部 3 个工具描述开头都已标明 `DEPRECATION NOTICE: The AWS API MCP server is entering end of development`，并引导用户参照 `src/aws-api-mcp-server/MIGRATION.md` 迁移至新版 AWS MCP Server。

---

## 相关评测延伸阅读
- [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- [浏览器、开发与云基础设施 MCP Token 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP（`Azure/azure-mcp`）Token 消耗评测](../tools/azure.md)
- [Cloudflare MCP（`cloudflare/mcp-server-cloudflare`）Token 消耗评测](../tools/cloudflare.md)
- [Kubernetes MCP（`containers/kubernetes-mcp-server`）Token 消耗评测](../tools/kubernetes.md)
