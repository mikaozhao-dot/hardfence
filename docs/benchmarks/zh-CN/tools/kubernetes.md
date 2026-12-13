[English](../../en/tools/kubernetes.md) | [50 个 MCP 实测总表](../roundups/50-mcp-token-benchmark.md) | [开发与云基础设施横评](../roundups/dev-cloud-mcp-token-benchmark.md) | [目录索引](../index.md)

# Kubernetes MCP Token 消耗评测：23 个默认工具每轮 7,094 Token，可选工具集与 API 对象膨胀拆解

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)（MIT 协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`）的作者。下文对所有同类方案均如实列出优势、局限与开源链接，对 `hardfence` 自身短板亦不做回避；所有本地基准指标均可通过 `uvx hardfence mcp-audit` 离线复现。

`containers/kubernetes-mcp-server` 是用 Go 编写的高性能 Kubernetes MCP Server，支持集群资源检索、Pod 日志排查、节点指标查询与清单变更。按其默认配置（仅启用 `["core", "config"]` 两个工具集），它注册了 **23 个工具、原始 `tools/list` 开销 7,094 Token/轮**；一旦开启 `helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp` 等可选工具集，工具数会直接再暴增 **43+ 个（总计 66+ 个）**——不仅瞬间突破 Cursor 的 `40` 工具上限，更危险的是第二层调用返回的 `managedFields`、`last-applied-configuration` 与无上限 `pods_log` 日志流。

---

## 数据来源边界与估算总览

- **数据来源边界**：**`公开仓库实查估算`**（`public_repo_extracted`）
- **核验依据（`evidence_ref`）**：[`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server)（commit `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`）
- **确定性 Token 测算公式**：`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **工具集范围说明**：本次提取的是 `pkg/config/config.go` 默认开启的 `["core", "config"]`（`23` 个工具）；若开启可选工具集（`helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`），将额外增加 `43+` 个工具。

| 估算指标 | 数值 | 工程含义 |
| :--- | ---: | :--- |
| **注册工具数（`tool_count`）** | **23** 个 | 默认 `["core", "config"]`；开启可选工具集后可达 `66+` 个（越过 Cursor 40 上限） |
| **原始 Schema 体积（`raw_tokens`）** | **7,094** tok/轮 | `31,754` 字节原始 JSON 定义，未含可选工具集 |
| **单工具平均体积（`avg_tokens_per_tool`）** | **308** tok/个 | 根级与字段级重复说明及正则校验占比较高 |
| **精简后体积（`minified_tokens`）** | **3,818** tok/轮 | 即便无 `outputSchema`，`minify_tool_schema()` 仍砍掉 **`-46.2%`** |
| **折叠代理微内核（`folded_tokens`）** | **387** tok/轮 | 通过 `hardfence mcp-diet` 折叠为 `mcp_discover` + `mcp_invoke` |
| **首轮 Schema 总降幅（`reduction_pct`）** | **-94.5%** | `7,094 -> 387` tok/轮（开启可选工具集后降幅更大） |
| **膨胀诊断标签（`bloat_tags`）** | `Verbose prose` | 根级/属性级重复说明与分页参数长段复用 |

在真实云原生研发工作站里，Kubernetes 从不单独运行——正如我们 5 服务基准工作站实测（`davinci-resolve` 37/39,780、`libtv` 70/38,413、`chrome-devtools` 33/9,165、`editroom` 44/8,502、`gbrain` 9/3,471 合计 **193 工具 = 99,331 tok/轮 → 折叠后 387 tok/轮，`-99.6%`**；外加 `comfy-mcp` `39` 工具 ≈ `19,341` tok/轮），`kubernetes`（默认 `7,094` tok，全开工具集约 `20k+`）常与 `docker`、`aws`、`azure`、`github` 叠在一起，迅速抬高首轮上下文底盘。

---

## 为什么 Kubernetes MCP 这么吃上下文？两层成本拆解

### 第一层：根级与属性级双重重复 + 分页说明大段复用

拆解 `23` 个默认 Go 工具 Schema 会发现一个很典型的现象：`containers/kubernetes-mcp-server` 的 `23/23` 个工具**完全没有** `outputSchema`、`annotations` 或 `_meta` 元数据，但 `minify_tool_schema()` 依然一口气削掉了 **`46.2%`（`7,094 -> 3,818` Token）**，原因有二：

1. **根级（`depth=0`）与 `properties.*`（`depth=1`）逐字重复 `description` 和 `pattern` 正则**：在 `events_list`、`namespaces_list`、`nodes_log`、`nodes_top`、`pods_list`、`resources_list` 等工具中，Schema 生成器把参数描述和复杂校验正则（例如 `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`）既挂在了 `inputSchema` 根节点上，又原封不动保留在 `properties.*` 内部。
2. **7 个列表工具大段复用 `fieldSelector`、`limit` 与 `continue` 文档（`description` 合计 `1,273` tok）**：`events_list`、`namespaces_list`、`pods_list`、`pods_list_in_namespace`、`pods_top`、`nodes_top`、`resources_list` 反复粘贴大段 `fieldSelector` 支持字段列表、`limit`（含 `max_backend_response_bytes` 警告）与 `continue` 分页游标说明。
3. **可选工具集的 40 工具悬崖**：一旦把 `helm`、`metrics`、`logs`、`traces`、`tekton`、`otelcol` 等全部打开，总工具数突破 `66+`，立即撞上 Cursor 的 `40` 工具上限。

#### `containers/kubernetes-mcp-server`（默认 `core` + `config`）最重的前 5 个工具

| 排名 | 工具名 | 原始 Token | 精简后 Token | 结构膨胀原因 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | 根级/属性级重复 `pattern` 与说明 + `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` 长文档 |
| 2 | `pods_top` | **545** | **278** | 根级与属性级正则及说明双重重复 + `all_namespaces`/`namespace`/`name`/`label_selector` 参数 |
| 3 | `pods_list_in_namespace` | **521** | **257** | 重复粘贴 `fieldSelector` 支持字段列表与 `limit`/`continue` 分页说明 |
| 4 | `pods_list` | **519** | **221** | 全集群查询版，同样大段复用 `fieldSelector`/`labelSelector`/`limit`/`continue` 文本 |
| 5 | `events_list` | **477** | **220** | 根级重复 `namespace` 说明 + 11 个 `fieldSelector` 支持字段说明 + 分页段落 |

### 第二层：`managedFields`、`last-applied-configuration` 与日志倾泻（`nodes_log` `tailLines: 0` / `pods_log` `tail`）

比 Schema 更致命的是第二层返回体膨胀：
- **K8s 资源对象自带巨型元数据**：调用 `pods_list`、`pods_list_in_namespace`、`pods_get` 或 `resources_list` 返回的原生 Kubernetes 资源对象，默认塞满 `metadata.managedFields`（体积常常比容器配置本身还大）、`status.conditions` 以及整份 `kubectl.kubernetes.io/last-applied-configuration` 注解。一次列出 `50` 个 Pod 就可能注入 `40,000–120,000+` Token。
- **无上限拉取与全量日志**：Schema 自己都明确提示 `limit: 0` 或省略 `limit` 会尝试拉全量（*“fails if the response exceeds max_backend_response_bytes”*）；日志方面，`nodes_log` 通过 `tailLines` 控制行数且传入 `tailLines: 0` 会拉取**全部历史日志**，而 `pods_log` 使用 `tail` 参数（`Optional, default: 100`）——若给 `nodes_log` 传入 `tailLines: 0` 或给 `pods_log` 传入过大的 `tail` 值，几秒钟就能把几 MB 的 kubelet 或 CrashLoopBackOff 日志灌进上下文并轮轮重播。

---

## 6 套主流 MCP 省 Token 方案公平对比

| 方案名称 | 核心治理层 | 开源协议与出处 | 运行依赖与传输协议 | 工作机制与暴露接口 | 实测 / 公开降幅 | 真实短板与适用边界 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search**（`defer_loading`） | 第一层：Schema | 专有方案（[Anthropic 官方文档](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)） | Anthropic API / Claude Code 服务端（`0` 本地进程）；`managed-api`, `mcp_toolset` | 标记 `defer_loading: true`，服务端按需展开 | 初始降约 **~85%** | 仅限 Claude 生态；**无法拦截 `pods_list` / `pods_log` 第二层巨型输出** |
| **Atlassian Labs `mcp-compressor`** | 第一层：Schema | Apache-2.0（[`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)） | Rust 核心 + PyO3 / napi-rs / Rust CLI；`stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`，可选 `--shrinkfit`（>20,000 字符截断恢复） | 初始省 **70%–97%** | 含原生编译依赖；支持集群内远程 HTTP 端点是亮点；无离线会话账单尸检 |
| **`mcpproxy-go`** | 第一层：Schema + 安全 | MIT（[`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)） | Go 单二进制（+ Web UI）；`stdio`, `streamable-http`, `sse` | BM25（`retrieve_tools`, `describe_tool`, `call_tool_*`）+ TPA 投毒隔离 | 绕过 40/128 上限，多服务显著降维 | 守护进程与审批流运维偏重；不做 Layer 2 无损 JSON 压缩 |
| **MetaMCP** | 第一层：工作区隔离 | MIT（[`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)） | Node.js + Docker Compose + 数据库 + Web GUI；`stdio`, `streamable-http`, `sse` | Namespace / Workspace 隔离与单工具开关 | 取决于人工拆分粒度 | 依赖 Docker/DB；工作区内部不做自动折叠；上游 README 提示维护放缓 |
| **Terse** | **第二层：返回体** | MIT（[`inth3shadows/terse`](https://github.com/inth3shadows/terse)） | Python（`terse-mcp==0.52.2`）透明 `stdio` 代理 | 无损结构化序列化（`__terse_dict__` + `__terse_table__`）+ 跨调用增量 | GitHub API 省 **59.1%**；冗长 JSON 省 **40%–80%+** | 极适合压紧 `pods_list` / `events_list` 重复 JSON 数组，但**不折叠第一层 Schema**，对纯文本 `pods_log` 收益有限 |
| **`hardfence`**（`mcp-diet` + `token-autopsy`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | MIT（[`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)） | 纯 Python `>=3.11` 标准库（`0` 外部依赖，AST 审计 `0` 联网）；`stdio` | `mcp_discover` + `mcp_invoke`（`387` tok/轮），`<0.2ms` BM25 + `minify_tool_schema()` + `16KB` 截断护栏 + `token-autopsy` | K8s 估算 `7,094 -> 387`（**-94.5%**）；5 服务工作站 **-99.6%** | **仅支持 `stdio`**（无法代理部署在集群内的远程 HTTP/SSE K8s MCP）；要求 **Python >=3.11**；超 `16KB` 硬截断而非 Terse 无损序列化 |

### 本地 `kubeconfig` `stdio` vs. 集群内远程 HTTP

`containers/kubernetes-mcp-server` 既可以跑在本地 `stdio` 模式（读取本机 `~/.kube/config`），也可以部署在堡垒机或集群内暴露 Streamable HTTP/SSE：
- **本地 `stdio` 模式**：`hardfence mcp-diet` 零依赖把 `23` 个（乃至 `66+` 个）工具折叠为 `387` tok/轮（`-94.5%`），并用 `16KB` 截断挡住 `pods_list` / `pods_log` 失控倾泻；如需无损查看超大 Pod 列表，可在其下叠加 **Terse**。
- **集群内远程 HTTP/SSE 模式**：`hardfence` 目前仅支持 `stdio`，请直接选用原生支持 HTTP/SSE 的 **Atlassian Labs `mcp-compressor`**（配合 `--shrinkfit`）或 **`mcpproxy-go`**。

---

## 60 秒本地自测与降本清单

```bash
# 1. 离线扫描本地 stdio MCP 全栈体积（确认是否意外开启了 K8s 全部可选工具集）
uvx hardfence mcp-audit

# 2. 排查过去 7 天账单究竟烧在 Schema 缓存击穿还是 pods_list / pods_log 大返回体
uvx hardfence autopsy --days 7
```

**Kubernetes MCP 实战控费三条线：**
1. **按需开启工具集**：若日常无需 `tekton`、`kcp`、`otelcol` 或 `alertmanagement`，保持默认 `["core", "config"]`（`23` 工具、`7,094` tok）而非全量 `66+` 工具。
2. **严控第二层参数**：强制要求代理在调用 `pods_list`、`events_list` 时传入 `limit`（如 `20–50`）与 `labelSelector`/`fieldSelector`；在 `pods_log` 限制 `tail`（默认 `100`，避免传入过大数值），在 `nodes_log` 严格设置 `tailLines`（如 `100`，严禁传 `0`）。
3. **叠加防线**：本地 `stdio` 工作站用 **`hardfence mcp-diet`** 压死首轮底盘与 `16KB` 截断；远程 HTTP 端点选用 **`mcp-compressor`**；需要完整结构化列表时叠加 **Terse**。

---

## 高频问答（FAQ）

### 1. Kubernetes MCP 连 `outputSchema` 都没有，为什么 `minify_tool_schema()` 还能砍掉 46.2%（7,094 → 3,818）？
因为 `containers/kubernetes-mcp-server` 的 Schema 生成器在 `inputSchema` 根节点（`depth=0`）和 `properties.*`（`depth=1`）两层重复输出了完全相同的 `description` 与校验 `pattern` 正则，并且在 `events_list`、`pods_list`、`resources_list` 等 7 个工具里大段复制 `fieldSelector`、`limit` 和 `continue` 分页说明。精简后可省 `46.2%`，再通过 `mcp-diet` 折叠至 `387` Token 则实现 `-94.5%`。

### 2. 如果把 Kubernetes MCP 的可选工具集全打开，工具数和体积会变成多少？
本文的 `23` 工具（`7,094` Token）对应 `pkg/config/config.go` 默认的 `["core", "config"]`。如果额外启用 `helm`、`metrics`、`logs`、`traces`、`alertmanagement`、`tekton`、`otelcol`、`kcp`，会再多出 `43+` 个工具，总数突破 `66+` 个，直接越过 Cursor 的 `40` 工具上限。

### 3. 为什么即使折叠了 Schema，用 Kubernetes MCP 排查线上故障还是很快耗尽上下文？
主要因为第二层返回体（`tools/call`）：Kubernetes 原生资源包含冗长的 `metadata.managedFields`、`status.conditions` 与 `last-applied-configuration` 注解，同时 `limit: 0`、`nodes_log(tailLines=0)` 或过大的 `pods_log(tail=...)` 值（默认 `100`）会一次性返回全集群对象或数 MB 日志。建议配合参数限流、`16KB` 截断护栏（`mcp-diet` / `--shrinkfit`）或 `Terse` 无损压缩。

### 4. `hardfence` 支持接入部署在 K8s 集群内的远程 HTTP MCP 吗？
目前不支持。`hardfence` 的 `mcp-diet` 代理仅支持本地 `stdio` 传输并要求 Python `>=3.11`，适合本地挂载 `kubeconfig` 运行 `kubernetes-mcp-server`。若连接远程 Streamable HTTP 或 SSE 端点，请选用 `Atlassian Labs mcp-compressor` 或 `mcpproxy-go`。

---

## 相关评测与延伸阅读
- **全集总表**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **分类横评**：[浏览器、开发与云基础设施 MCP 横评](../roundups/dev-cloud-mcp-token-benchmark.md)
- **同组工具评测**：[Docker MCP（3,232 tok）](../tools/docker.md) · [AWS MCP（2,266 tok）](../tools/aws.md) · [Azure MCP（48,933 tok）](../tools/azure.md)
