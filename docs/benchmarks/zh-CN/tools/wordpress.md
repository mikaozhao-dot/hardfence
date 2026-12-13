# WordPress MCP（`docdyhr/mcp-wordpress`）Token 消耗实测：73 个扁平 REST 工具为什么省不下小字，如何直降 96.3%？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [评测索引](../index.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [数据库与办公 SaaS 横评](../roundups/data-office-mcp-token-benchmark.md)

> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议，PyPI `hardfence v1.1.3`，Official MCP Registry `io.github.mikaozhao-dot/hardfence`）。为了保证这篇评测真正能帮到工程团队，下文对所有竞品均如实列出其优势与适用边界，对自家工具也同样写明短板（仅支持本地 `stdio`、要求 Python `3.11+`、超 `16KB` 返回体执行硬截断且无 Web UI 或远程 HTTP 代理），并提供可本地离线复现的审计命令（`uvx hardfence mcp-audit`）。

WordPress 生态极其鲜明地展示了两种截然不同的 MCP 架构路线。在对社区热门实现 `docdyhr/mcp-wordpress`（`mcp-wordpress@4.2.20`）进行 **公开仓库实查估算** 时，它将 REST 接口一对一平铺暴露为 **73 个独立工具**，每轮对话冷启动固定占用 **10,384 Token**——即便每个工具的均值并不算高（仅 **142 Token/工具**）。

更值得注意的技术反差是：由于这 `73` 个工具本身没有长篇大论的提示词，**单纯压缩描述文本几乎无效**（最小化后仍高达 `8,623` Token，仅降 **17.0%**）。真正能压平账单的只有结构折叠：要么改用官方 GPL-2.0 协议的三元工具架构 `WordPress/mcp-adapter`，要么用 `hardfence mcp-diet` 把 `docdyhr/mcp-wordpress` 折叠为 **387 Token/轮**（降幅 **96.3%**）。

---

## 数据来源与核心估算指标

| 指标项 | 估算数值 | 口径与证据说明 |
| :--- | :--- | :--- |
| **数据来源** | **公开仓库实查估算** | 基于公开代码仓库与发布包产物静态提取 `tools/list` Schema |
| **目标仓库** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress`（commit `1c04144a2ed83a4a5896dd18b2bea42629f9f42a`，`mcp-wordpress@4.2.20` `dist/tools/index.js`） |
| **注册工具总数** | `73` 个 | 扁平 REST 端点工具集（已超出 Cursor 的 40 工具上限） |
| **原始冷启动 Schema** | `10,384` tok/轮 | 顶层 `description` 占 `2,584`、`inputSchema` 占 `6,405`、含 `9` 个 `title` 元数据字段 |
| **单工具平均体积** | `142` tok | 单工具精悍，但 73 个工具叠加形成典型工具蔓延（`Tool sprawl`） |
| **最小化压缩后体积** | `8,623` tok/轮 | `minify_tool_schema()` 仅压减 **17.0%**，说明剥离文字救不了工具数量过多 |
| **折叠后微内核开销** | **`387`** tok/轮 | 经 `mcp_discover` + `mcp_invoke` 折叠后总降幅达 **96.3%** |
| **核心膨胀标签** | `Redundant enums`、`Tool sprawl` | 73 个 REST 接口平铺 + 文章/页面/评论状态枚举反复重复 |

---

## 第一层账单拆解：为什么 WordPress 压缩描述只省 17.0%，必须靠折叠？

与 [Shopify Dev MCP](./shopify.md)（靠 1.3 万字手册膨胀，精简文字立降 76.4%）完全不同，`docdyhr/mcp-wordpress` 的病根在于**横向端点蔓延**：

1. **按 REST 接口拆出 73 个平铺工具**：`dist/tools/index.js` 将站点操作拆成 `11` 个 `wp_seo_*`、`6` 个 `wp_performance_*`、`7` 个 `wp_list_*`、6 个文章工具、7 个评论工具、6 个页面工具、6 个用户工具、5 个媒体工具、5 个分类工具、5 个标签工具、4 个缓存工具、3 个鉴权工具与 3 个应用密码工具。全库共 `178` 个参数字段（最大深度 `5`），`inputSchema` 结构本身就占了 `6,405` Token（`61.7%`），描述只占 `2,584` Token。
2. **文章状态枚举反复出现（`15` 组枚举共 `70` 个值）**：`wp_create_post`、`wp_update_post`、`wp_list_posts` 以及页面/评论相关工具一遍遍重复定义文章状态枚举（如 `publish`、`draft`、`pending`、`private`、`future`）。
3. **跨过客户端数量红线**：`73` 个工具已经**直接突破 Cursor 40 工具硬上限**，即使只占 1 万出头 Token，也会导致多服务器混用时部分工具被静默截断。通过折叠代理降到 2～5 个元工具，可同时解决上下文账单与工具数量限制。
4. **与官方 `WordPress/mcp-adapter` 的架构对比**：官方 GPL-2.0 仓库 `WordPress/mcp-adapter` 从根源上避开了平铺膨胀，只暴露 **3 个元工具**（`mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability`）按需发现能力——这与 `hardfence mcp-diet` 从外部代理层实现的按需加载思路不谋而合。

### `docdyhr/mcp-wordpress` 体积 Top 5 重型工具

| 工具名称 | 原始 Token | 最小化压缩后 Token | 主要膨胀成因 |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | 文章正文/元数据入参 + 重复的状态、评论开关与 Ping 枚举 |
| `wp_update_post` | `581` | `367` | 镜像复制创建参数 + 目标 `id` 与分类标签数组校验 |
| `wp_list_posts` | `456` | `282` | 分页、日期区间、作者/分类过滤条件与排序字段枚举 |
| `wp_list_users` | `271` | `120` | 角色与上下文过滤参数（且缺少 `per_page` 分页限制） |
| `wp_switch_auth_method` | `265` | `229` | 多鉴权方式切换结构说明（应用密码、JWT、Cookie 等） |

---

## 第二层风险：19 个读工具缺分页 + Gutenberg HTML 全文轰炸

就算第一层只剩 387 Token，WordPress 在第二层 `tools/call` 阶段仍有极高的上下文爆炸风险：

- **19 个读取/列表工具缺少 `per_page`/`page` 上限参数**：Schema 实查显示，`wp_list_users`、`wp_list_plugins`、`wp_list_themes`、`wp_search_site`、`wp_get_post_revisions`、`wp_get_page_revisions` 以及 `wp_seo_site_audit` 在入参定义中**没有分页条数约束**。遇到插件多、历史修订版本上百条的成熟站点，一次查询就会倾泻出整份未分页数组。
- **渲染后 HTML 与 Gutenberg 区块注释（`wp_list_posts`、`wp_get_post`、`wp_get_post_revisions`）**：WordPress REST 默认返回体同时打包原始文本与渲染后 HTML（`content.rendered`、`excerpt.rendered`）、大量 `<!-- wp:... -->` 古腾堡区块标记、SEO 插件字段与 `_links` 超媒体节点，极易在历史消息里滚雪球。
- **后台核验停顿击穿缓存**：编辑文章或刷新缓存后切去浏览器预览超过 5 分钟，Prompt 缓存 TTL 过期就会让这批 HTML 历史在下一轮全额重计。

### 第二层实操降本建议

1. **对支持分页的接口严控 `per_page`（`5`～`10`）与 `status`**：调用 `wp_list_posts` 时切忌使用默认大分页，优先按状态与日期筛选。
2. **克制调用无分页全量接口**：把 `wp_get_post_revisions`、`wp_search_site` 和 `wp_seo_site_audit` 当作按需排障工具，不要当作每轮起手巡检。
3. **官方三元工具或折叠代理二选一**：若站点已运行支持 WordPress Abilities API 的环境，可评估 GPL-2.0 的 `WordPress/mcp-adapter`；若使用即开即用的 `docdyhr/mcp-wordpress`（`stdio`），则用 `hardfence mcp-diet` 把 `10,384 → 387` Token 并启用 `16KB` 截断护栏，需无损压缩大列表 JSON 时可叠加 **Terse**。

---

## 6 套主流 MCP 省 Token 方案横向对比

| 方案名称 | 核心技术路线 | 治理层级 | Schema / 返回体节省幅度 | 运行环境依赖 | 跨客户端通用性 | 核心局限 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic 原生 Tool Search** | 官方 `defer_loading: true` 按需延迟加载 | 第一层：Schema | 初始省约 **85%** | **0 额外代理** | 仅限 Claude API / Claude Code | 无法跨 Cursor / Codex 复用，也不压减 `wp_list_posts` HTML 返回体 |
| **Atlassian Labs `mcp-compressor`** | Rust 核心元工具代理 + 多级压缩 | 第一层 + 可选 `--shrinkfit` | 省 **70%–97%** Schema | Rust/Python/TS 原生包 | 通用 | 专注代理压缩，缺少本地会话历史重播尸检能力 |
| **`mcpproxy-go`** | Go 本地守护进程 + BM25 + TPA 防投毒 | 第一层 + 安全隔离 | 按需发现大幅降初始体积 | Go 守护进程 + Web UI | 通用 | 轻松绕过 Cursor 40 工具上限，但个人轻度建站部署守护进程偏重 |
| **MetaMCP** | Docker + Web UI 按 Workspace 分组隔离 | 工作区级物理隔离 | 取决于人工分组粒度 | Node.js + Docker + 数据库 | 通用 | 建站工作区内若仍挂满 73 个 WordPress 工具则单轮依旧膨胀 |
| **Terse** | 无损结构化编码压缩 JSON 返回体 | **第二层：返回体** | 大 JSON 压小 **40%–80%+**（GitHub 实测 59.1%） | Python `terse-mcp` 透明代理 | 通用 `stdio`（可串联） | **不压缩初始 Schema**，仍会触发 Cursor 40 工具数上限 |
| **`hardfence` (`mcp-diet` + `token-autopsy`)** | `<0.2ms` 标准库 BM25 折叠 + `16KB` 截断 + 会话尸检 | 第一层 + 截断 + 审计 | WordPress 降 **96.3%**（`10,384 → 387`）；5 项工作站基准 `193` 工具 `99,331 → 387`（**-99.6%**） | Python `3.11+` 标准库（0 外部依赖） | 通用 `stdio` | 仅支持 `stdio`（无 Web UI / 远程 HTTP 代理），超 `16KB` 做硬截断而非无损编码 |

### 对 `hardfence` 在 WordPress 场景下的坦诚边界说明

- **传输模式与运行时约束**：`hardfence mcp-diet` 仅支持本地 `stdio`（如封装 `npx -y mcp-wordpress`）且依赖 Python `3.11+`，没有 Web UI，也不能充当远程 Streamable HTTP / OAuth 网关；若多团队共享远程 WordPress MCP，请改用 **Atlassian `mcp-compressor`**、**`mcpproxy-go`** 或 **MetaMCP**。
- **超长 HTML 返回体截断**：面对返回超过 `16KB` 富文本/Gutenberg 区块的文章列表，`hardfence` 会截断并提示分页缩小范围，不做 **Terse** 式的无损字段压缩。

---

## 60 秒本地自测与落地建议

```bash
# 1. 检测本地 WordPress MCP 是否已触发 1 万+ Token 前缀或 40 工具限制（0 联网）
uvx hardfence mcp-audit

# 2. 审计过去 7 天会话，排查是否因 wp_list_posts 全文返回造成上下文雪崩
uvx hardfence autopsy --days 7
```

- **内容站 + 独立站联合管线**：把 `docdyhr/mcp-wordpress`（`73` 工具、`10,384` tok）与 [Shopify Dev MCP](./shopify.md)（`5` 工具、`7,459` tok）、[Stripe MCP](./stripe.md)（`22` 工具、`6,357` tok）合并装入 `mcp-diet`，可将 **100 个上游工具（`24,200` Token）** 一键收口到 **387 Token/轮**。

---

## 常见问题解答（FAQ）

### Q1：为什么 WordPress MCP 精简描述文本后只下降了 17.0%？
因为 `docdyhr/mcp-wordpress` 的单个工具平均只有 `142` Token，文字描述本来就不算长，真正占体积的是 `73` 个独立接口各自携带的 `inputSchema`（合计 `6,405` Token）。解决工具蔓延必须靠 **折叠代理**（`10,384 → 387`，降 **96.3%**) 或采用官方 3 元工具架构。

### Q2：73 个工具直接挂载在 Cursor 里会出什么问题？
会直接超过 Cursor 默认 40 个活跃工具的上限，导致后半部分工具不可见或被忽略。用 `hardfence mcp-diet`、`mcpproxy-go` 或 **Atlassian `mcp-compressor`** 折叠为 2～5 个元工具后，可彻底绕开该限制。

### Q3：`docdyhr/mcp-wordpress` 与官方 `WordPress/mcp-adapter` 有什么本质差异？
`docdyhr/mcp-wordpress` 通过 npm 一键对接标准 WordPress REST API，平铺暴露 `73` 个具体工具（`10,384` Token）；而官方 `WordPress/mcp-adapter`（GPL-2.0）仅暴露 `mcp-adapter-discover-abilities`、`get-ability-info`、`execute-ability` 3 个元工具，自带渐进式按需发现机制。

### Q4：WordPress MCP 里哪些调用最容易瞬间挤爆对话窗口？
重点防范缺少 `per_page` 上限的 19 个读工具（如 `wp_list_users`、`wp_list_plugins`、`wp_get_post_revisions`、`wp_seo_site_audit`），以及不加条数限制拉取带全量 Gutenberg HTML 正文的 `wp_list_posts`。

---

## 相关评测与索引导航

- [评测首页（简体中文）](../index.md)
- [50 个 MCP 工具实测总表（旗舰横评）](../roundups/50-mcp-token-benchmark.md)
- [数据库、知识库与办公 SaaS 类 MCP 横评](../roundups/data-office-mcp-token-benchmark.md)
- 同类工具评测：[Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
