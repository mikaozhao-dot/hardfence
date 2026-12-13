[English](../../en/tools/figma.md)

# Figma MCP（`GLips/Figma-Context-MCP`）Token 消耗深度评测：为什么只有 1,141 Token 的极简 Schema，依然在第二层疯狂爆仓？

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 协议；PyPI：`hardfence v1.1.3`；Official MCP Registry：`io.github.mikaozhao-dot/hardfence`；GitHub：[`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)）。为保持绝对客观，下文不仅公平对比全部 6 套方案，还会明确指出在“单独只挂 Figma MCP”的场景下 `hardfence` 的第一层收益极其有限；所有本地数据均可通过 `uvx hardfence mcp-audit` 离线复现。

如果只看第一层冷启动 Schema 开销，[`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP)（`figma-developer-mcp`）几乎是本评测矩阵 50 款工具里最克制的一个：在本机 `stdio` 实测下，它只暴露 **2 个工具**，原始 Schema 合计仅 **1,141 tokens/轮**（单工具均值 **570 tokens**）。

也正因如此，我们必须给出一条非常坦诚的结论：**如果你的工作区里只单独挂载了 Figma MCP，第一层 Schema 折叠的 ROI 很低**——把 `1,141` 压到 `387`（`-66.1%`）每轮只省下 **754 tokens**，反而多一次 `mcp_discover` 往返；Figma MCP 真正的上下文杀手几乎全部集中在 **第二层（`tools/call`）**：`get_figma_data` 无界深度遍历与实例覆盖链倾倒出的巨型 UI 节点树 JSON。

---

## 一、数据来源边界与核心实测指标

| 指标维度 | 核验数值 / 来源说明 |
| :--- | :--- |
| **数据来源标注** | **本机实测**（`local_measured`） |
| **证据引用（`evidence_ref`）** | Local stdio probe（`mcp_probe.probe_server`）：`npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **暴露工具数（`tool_count`）** | **2 个工具** |
| **原始 Schema 开销（`raw_tokens`）** | **1,141 tokens/轮**（单工具均值 **570 tokens**） |
| **压缩后 Schema（`minified_tokens`）** | **541 tokens**（占原始体积 **`47.4%`**，削减 `52.6%`） |
| **按需折叠后（`hardfence mcp-diet`）** | **387 tokens/轮**（较原始体积 **`-66.1%`**） |
| **膨胀诊断标签（`bloat_tags`）** | `Deep schemas`（深层嵌套结构） |
| **Token 统一估算公式** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`（`hardfence` `schema_minifier.py`） |

> **核验边界说明**：本文中的 `figma` 数据属于**本机实测**，是在 macOS 工作站直接启动 `figma-developer-mcp` 抓取真实 `tools/list` 返回后计算得出。

---

## 二、第一层拆账：单兵收益有限 vs. 多工具栈“零边际税”

在实测抓回的 `figma.json` 中，仅有的 2 个工具体积构成如下：

| 排名 | 工具名 | 原始 Token | 压缩后 Token | 保留比例 | 结构说明 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45.5%` | 嵌套 `nodes[]` 数组项含 8 个属性（`nodeId`、`imageRef`、`gifRef`、`fileName`、`needsCropping`、`cropTransform` 二维变换矩阵、`requiresImageDimensions`、`filenameSuffix`）+ 正则约束 + `draft-07` 元数据 |
| 2 | `get_figma_data` | **338** | **176** | `52.1%` | 仅 3 个参数（`fileKey`、`nodeId`、`depth`）；第一层极小，但第二层杀伤力极大 |

### 什么时候该对 Figma 做第一层折叠？什么时候没必要？
- **单独运行 Figma MCP 时没必要折腾**：从 `1,141` 压至 `387` 只省 `754` tokens/轮，省下的额度还不够抵消首次多一次发现调用的提示词开销，远不如达芬奇、Unity 这类 30k–40k 大户收益显著。
- **混装在多 MCP 创作/开发工作站时收益显著**：在真实开发或动效交接中，Figma 往往和前端调试、引擎工具一起运行。在我们的 5 项常驻工作站实测基准中（`davinci-resolve` 37 / `39,780`、`libtv` 70 / `38,413`、`chrome-devtools` 33 / `9,165`、`editroom` 44 / `8,502`、`gbrain` 9 / `3,471`），**193 个工具合计已占 99,331 tok/轮**（折叠后 **387 tok/轮，`-99.6%`**），再加上 `comfy-mcp`（**39 工具 ≈ 19,341 tok/轮**，v0.10.0 实探 `17,510` tok）或 [Unity MCP](../tools/unity.md)（`32,856` tok），前缀早已拥挤。此时将 Figma 并入 `mcp-diet` 共享同一套 `387`-token 微内核，等于 **以 0 边际 Schema 成本把 Figma 挂进工作站**。

---

## 三、第二层成本拆解：`get_figma_data` 才是真正的上下文杀手

别被 `get_figma_data` 仅有 **338 tokens** 的温和外表骗了。实查 `figma.json` 可以看到两个直接引爆 **第二层（`tools/call`）返回体** 的设计细节：

1. **Schema 明确“劝退”模型主动传 `depth` 参数**：
   `get_figma_data.inputSchema.properties.depth.description` 原文写道：
   > `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."`
   正因为工具描述要求模型“除非用户明确要求否则不要传 `depth`”，只要用户贴了一张整页或复杂设计稿链接，AI 默认就会触发 **无界递归遍历**。
2. **嵌套组件实例覆盖链（Instance Override Chains）**：
   `nodeId` 不仅支持 `1234:5678`，还支持分号拼接的深层实例覆盖路径（例如 `I5666:180910;1:10515;1:10336`）。真实商业设计稿里层层嵌套的 Auto Layout 容器、颜色/描边/阴影数组、字体样式与矢量节点，单次返回轻松达到数万 Token，随后在每一轮写 React/CSS 或 Unity UI Toolkit 代码时持续在对话历史里重播。

### 三步防爆实战规范
1. **强制锁定 URL `nodeId` + 显式浅层 `depth`**：永远不要只传 `fileKey` 拉整份设计文件；先用 `depth: 2` 摸清页面骨架，再按子组件 `nodeId` 逐块细读。
2. **用 `Terse` 对 Figma 节点树做无损压缩**：Figma JSON 中 `children`、`layout`、`fills`、`strokes`、`style` 等键名高度重复，**Terse** 的 `__terse_dict__` / `__terse_table__` 可在不丢失任何色号与像素尺寸的前提下将返回体压小 **40%–80%+**。
3. **用 `hardfence` `16KB` 截断当最后一道熔断器**：若模型失手拉取整页，[`hardfence`](https://github.com/mikaozhao-dot/hardfence) 的 `16KB`（`16,384 B`）硬截断护栏能防止单次返回直接冲垮 200k 上下文窗口——代价是尾部节点会被截断提示改查局部 `nodeId`，不如 Terse 能无损保留全量树。

---

## 四、6 套主流 MCP 省 Token 方案公平横评

| 方案名称 | 核心治理层级 | 支持客户端与传输协议 | 对 Figma MCP 的实际价值 | 真实短板与前置门槛 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)**（`defer_loading`） | 第一层：Schema | 仅 Anthropic API 与 Claude Code | 仅在挂载大量 MCP 时有折叠意义；**完全管不住 `get_figma_data` 大返回** | 绑定 Claude 生态；无第二层 JSON 压缩 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)**（`v0.40.3`，Apache-2.0） | 第一层 + 可选超长截断 | 全客户端（`stdio`、`streamable-http`、`sse`、OAuth） | 多工具站第一层省 `70%–97%` + **可选 `--shrinkfit`**（>20k 字符可恢复截断） | 依赖 Rust/PyO3/napi-rs 原生编译包；无离线历史会话尸检 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)**（MIT） | 第一层 + 安全隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | 适合企业多工具栈 BM25 聚合与 TPA 投毒隔离 | 常驻 Go 守护进程与 Web UI 对单用 Figma 过重；不做第二层无损压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)**（MIT） | 工作区级物理隔离 | 全客户端（`stdio`、`streamable-http`、`sse`） | 可把 Figma 划进前端专属 Workspace；**无法缩小 `get_figma_data` 返回 JSON** | 需 Docker/Node.js + 数据库；无单轮折叠与第二层压缩；上游维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)**（`terse-mcp==0.52.2`，MIT） | **第二层：返回体** | 任意 `stdio` 客户端（可串联叠加） | **单用 Figma 时 ROI 最高**：对 `get_figma_data` 节点树无损压缩 **40%–80%+** | 不折叠第一层 Schema（单挂 Figma 仅 1,141 tok 时影响小，多工具栈需叠加折叠代理） |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`mcp-diet` + `token-autopsy`，MIT，`v1.1.3`）*(作者项目)* | 第一层 + `16KB` 截断 + 审计 | 任意 `stdio` MCP 客户端 | 多工具栈内 **0 边际税**（共享 `387` tok/轮，单用 `-66.1%`）+ **`16KB` 防爆熔断** + 会话账单尸检 | **仅支持 `stdio`**（无 Web UI/HTTP/OAuth）；强制 **Python >=3.11**；`16KB` 硬截断会裁掉超长节点尾部而非 Terse 无损压缩 |

---

## 五、60 秒本地自测与场景选型建议

```bash
# 1. 排查你当前的工具栈里，Figma 是小头还是正被其他重型 MCP 拖垮
uvx hardfence mcp-audit

# 2. 追溯近 7 天会话：核实 Token 究竟烧在 get_figma_data 返回体还是缓存失效
uvx hardfence autopsy --days 7
```

| 你的 Figma MCP 实际场景 | 推荐选型组合 |
| :--- | :--- |
| **只挂 Figma 一个 MCP**（`1,141` tok），主做复杂组件切图与代码还原 | **Terse**（无损压缩第二层节点树）+ 显式传入局部 `nodeId` 与 `depth` |
| **Figma + 前端/游戏/动效全家桶**（`Chrome DevTools`、`Unity`、`AE`、`GitHub`） | **第一层折叠代理（`hardfence mcp-diet` / `mcp-compressor`）+ `Terse`** 串联 |
| **零依赖本地 `stdio` 防止模型失手拉整份设计文件** | **`hardfence`**（`16KB` 硬截断护栏 + `token-autopsy` 账单审计） |
| **远程 HTTP/SSE 设计网关且需要超长返回可恢复截断** | **`Atlassian mcp-compressor --shrinkfit`** |

---

## 六、高频问答（FAQ）

### 1. 如果我本机只开一个 Figma MCP，还有必要套 `hardfence mcp-diet` 吗？
单纯为了省第一层 Schema 没必要。把 `1,141` 压到 `387` 每轮只省 `754` tokens，却要多一次 `mcp_discover` 发现步骤。只有当你同时挂了 `unity`（`32,856`）、`chrome-devtools`（`9,165`）等大户想共享 `387` tok/轮微内核，或者需要 `16KB` 硬熔断防止爆仓时，才值得把 Figma 一起并入 `mcp-diet`。

### 2. 为什么只有 2 个工具，`download_figma_images`（`803` tok）却比 `get_figma_data`（`338` tok）大一倍多？
因为 `download_figma_images` 在 `nodes[]` 数组里嵌套定义了 8 个图片导出与裁剪矩阵字段（含 `cropTransform` 二维数组与多条正则校验规则），而 `get_figma_data` 的入参只有 `fileKey`、`nodeId` 和 `depth` 三个字段。

### 3. 既然 `get_figma_data` 的 Schema 只有 338 tokens，为什么还原设计稿时上下文还是几轮就满？
因为其 `depth` 参数描述明确写着“除非用户要求否则不要使用”，加上 `nodeId` 支持 `I5666:180910;1:10515;1:10336` 这类多层实例覆盖路径，模型在未限深的情况下一次调用就会把整块画板的样式与节点树 JSON 全部写进对话历史并轮轮重播。

### 4. 处理 Figma 的大体积返回值，`Terse` 和 `hardfence` 怎么配合？
如果需要**完整无损保留大型组件树的每一个子节点与样式属性**，**Terse**（40%–80%+ 无损压缩）是最佳拍档；如果希望给所有本地 `stdio` 工具加上 **不可突破的 `16KB` 熔断上限与离线 `token-autopsy` 复盘**，则用 **`hardfence`**（或将两者串联）。

---

## 相关阅读与内链导航
- [50 个 MCP 工具实测总表（旗舰总集）](../roundups/50-mcp-token-benchmark.md)
- [视频与创意设计 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP Token 评测](../tools/unity.md)
- [After Effects MCP Token 评测](../tools/after-effects.md)
- [Blender MCP Token 评测](../tools/blender.md)
- [简体中文评测索引](../index.md)
