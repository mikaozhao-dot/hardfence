[English](../../en/tools/premiere-pro.md) | [视频与创作类横评](../roundups/video-mcp-token-benchmark.md) | [50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md) | [评测索引](../index.md)

# Adobe Premiere Pro MCP Token 实测：283 个工具、38,042 Token，以及全量模式与搜索模式的真实代价

> 证据边界：Schema Token 为 tools/list 工具目录或折叠接口的确定性估算，不等于实测账单或每轮实际用量。缓存、发现调用、工具响应、额外轮次和价格影响真实费用。本地守卫无需模型推理；配置的 MCP 上游进程可能联网或产生费用。工具发现不是授权边界。默认 16 KiB 上限仅适用于序列化调用结果 JSON，不含 RPC 外壳、发现响应或上游内存。详见方法说明。 [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **利益相关说明**：我是开源项目 `hardfence` 的作者（MIT 开源协议，PyPI：`hardfence v1.1.3`，Official MCP Registry：`io.github.mikaozhao-dot/hardfence`，[GitHub](https://github.com/mikaozhao-dot/hardfence)）。下文所有基准数字均来自可本地复现的 `tools/list` 实测抓包；文章对 `hardfence` 的短板（目前仅支持 `stdio`、要求 Python >=3.11、无 Web UI 与远程 HTTP/OAuth 代理、对超长返回体采用 `16KB` 硬截断而非无损 JSON 压缩）及所有同类方案的优缺点均如实披露。

通过 MCP（Model Context Protocol）让 AI 编码或剪辑助手直接操控 **Adobe Premiere Pro**，可以把粗剪拼接、音频闪避（Ducking）和 `.mogrt` 图形模板字幕叠加上传为确定性的自动化流水线。但当团队把 `hetpatel-11/Adobe_Premiere_Pro_MCP` 切换到完整工具集模式并挂入日常后期工作站时，第一轮冷启动上下文就会在几秒内失控。

**数据来源边界**：**本机实测** —— 通过本地 `stdio` 探针（`mcp_probe.probe_server` 实跑 `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp`）采集完整 `tools/list` Schema，并严格使用 `hardfence` 确定性公式 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 计算。

---

## 核心实测指标与工作站基线背景

| 指标项 | 实测数值 | 说明与边界 |
| :--- | :---: | :--- |
| **数据来源标注** | **本机实测** | 本地 `stdio` 真实进程 `tools/list` 抓取 |
| **取证命令 (`evidence_ref`)** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP`（`full` 全量模式） |
| **注册工具数 (`full` 模式)** | **283 个** | 默认搜索模式下仅暴露 **5 个**元工具（**839** 原始 Token） |
| **原始 Schema 开销 / 轮** | **38,042 tok/轮** | 全量模式下每轮对话固定注入系统前缀 |
| **单工具平均体积** | **134 tok** | 被 168 个极简扩展桩（Stub）拉低均值 |
| **精简压缩后 (`minified`)** | **29,280 tok**（−23.0%） | 剥离描述文本后，嵌套结构字段仍占近 3 万 Token |
| **`hardfence mcp-diet` 折叠后** | **387 tok/轮** | 收敛为 `mcp_discover` + `mcp_invoke` 双工具微内核 |
| **首层冷启动降幅** | **99.0%** | `38,042 → 387` tok/轮 |
| **膨胀诊断标签** | `Deep schemas`, `Redundant enums`, `Metadata noise` | 复合广告编排工具与长枚举选项叠加 |

在真实剪辑生产中，Premiere Pro 很少单独挂载。以我们这台日常视频生产工作站的 5 项常驻基准为例：`davinci-resolve`（37 工具 = `39,780` tok/轮）、`libtv`（70 工具 = `38,413` tok/轮）、`chrome-devtools`（33 工具 = `9,165` tok/轮）、`editroom`（44 工具 = `8,502` tok/轮）与 `gbrain`（9 工具 = `3,471` tok/轮），**5 项合计 193 个工具 = 99,331 tok/轮**，经 `hardfence mcp-diet` 折叠后仅 **387 tok/轮（-99.6%）**。若同时开启本机 `comfy-mcp`（**39 个工具 ≈ 19,341 tok/轮**，本地 `v0.10.0` 实测 `17,510`）与全量版 Premiere Pro（`+38,042` tok/轮），还没发出第一句剪辑指令，冷启动开销就已冲破 **15.6 万 Token**。

---

## 深度 Schema 架构拆解：283 个工具、168 个极简桩与 CEP/ExtendScript 文件往返

只看 `134` Token 的单工具均值，很容易误以为 `adobe-premiere-pro-mcp` 很轻量（远低于 `davinci-resolve` 的 37 工具 / 39,780 Token、均值 `1,075` 或 `after-effects` 的 `390`）。
逐行剖析抓取到的 5,924 行 Schema 快照后，会发现截然不同的工程真相：

1. **CEP 面板心跳 + 基于文件的 ExtendScript 往返通信**：`verify_premiere_connection` 会检测 Premiere Pro 是否启动并等待 **CEP 面板** MCP Bridge 心跳。在底层通信上，单次编辑动作依赖基于文件的 IPC 往返触发 ExtendScript——这正是 `add_to_timeline_batch`（`578` 原始 / `232` 精简）在 Schema 文档中明确强调“单次 ExtendScript 循环比逐片段文件往返快约 50 倍”的原因；`apply_audio_effect_to_all_clips` 也采用同样思路，在一次 ExtendScript 调用中批量给整条序列添加音频效果，避免引发 `N` 次 MCP 往返。
2. **自带搜索门面 vs. 全量模式越界风险**：即使在 `PREMIERE_MCP_TOOLSET=full`（283 个工具、`38,042` Token）实测快照中，排在前三位的工具本身就是一个内置的按需检索门面：`search_tools`（支持 BM25 与忽略大小写正则检索工具名/描述/分类/参数名）、`get_tool_schema` 与 `invoke_tool`。在默认搜索模式下，服务器仅暴露 **5 个元工具（839 原始 Token）**，从而保护客户端不被工具数量上限卡死；而一旦为了直连调用开启 `full` 模式，**283 个工具**会直接击穿 Cursor 的 40 工具上限（超 **7 倍**）以及 OpenAI 的 128 函数上限（超 **2.2 倍**）。
3. **168 个扩展桩拉低均值、掩盖重型复合工具**：283 个工具中，整整 **168 个**是以 `"Premiere Pro expanded operation: ..."` 开头的极简定义，且参数体仅保留 `"additionalProperties": {}`（如 `set_uniform_scale`、`freeze_frame`、`nest_clips`、`consolidate_and_transfer`）。正是这 168 个轻量桩把整体平均值压低到 `134` tok，而真正负责高阶编排的复合工具则塞满了嵌套对象与枚举。
4. **写进 Schema 的 Premiere 引擎硬限制与绕行方案**：
   - **`detect_silence` 必须外调 `ffmpeg`**：Schema 明确记录 Premiere ExtendScript API 完全没有读取音频电平或 RMS 响度的接口（所有原生音频工具只能写音量、不能读音量）。因此 `detect_silence` 在 Node 侧通过 `child_process` 调用本机 `ffmpeg` 的 `silencedetect` 滤镜完成检测，再由 `split_clip`、`ripple_delete` 或 `razor_timeline_at_time` 执行剪断。
   - **纯文本标题强依赖 `.mogrt` 模板**：`add_text_overlay`（`601` 原始 / `422` 精简）说明 Premiere 无法仅凭纯字符串凭空生成标题图层，必须传入 `.mogrt` 文件路径（`mogrtPath`），再向 `AE.ADBE Text` 属性注入最多 4 组文本字段（`text` 至 `text4`）。

### `adobe-premiere-pro-mcp`（`full` 模式）最耗费 Token 的 Top 5 工具

| 排名 | 工具名称 | 原始 Token | 精简后 Token | 膨胀根因 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1,272** | **873** | 嵌套 `clipPlan` 数组、MOGRT 文本槽位、转场枚举、`applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1,140** | **732** | 多素材时间线编排计划、节奏控制与音视频配置结构 |
| 3 | `add_text_overlay` | **601** | **422** | 强制 `mogrtPath`、4 路文本映射、定位与时间参数 |
| 4 | `add_to_timeline_batch` | **578** | **232** | 单轮 ExtendScript 批处理所需的片段 placement 对象数组 |
| 5 | `setup_ducking` | **500** | **334** | 封装 `add_audio_keyframes`，每个 `duckingWindows` 自动计算 4 个关键帧 |

---

## 两层成本解剖：第一层 Schema 税与第二层返回体雪球

### 第一层：为什么自带 5 工具搜索模式后，跨服务折叠依然关键？
在 `full` 模式下，仅靠剥离说明文字的精简压缩（`38,042 → 29,280`，仅降 **23.0%**）无法消除嵌套参数树与大数量工具带来的结构体积。

若单挂 Premiere 默认搜索模式（`839` Token），压力看似不大；但一旦工作站同时挂载 DaVinci Resolve（`39,780` tok）、After Effects（`22,250` tok）、LibTV（`38,413` tok）等服务，各 Server 自带的检索门面彼此独立、无法合并，仍会造成多套元工具叠加与大户裸奔。`hardfence mcp-diet` 将所有本地 `stdio` MCP Server（包括 Premiere、Resolve、AE、浏览器等）统一收敛到同一个 **387 Token** 微内核（`mcp_discover` + `mcp_invoke`），无论后端挂了多少个软件，首轮基础税始终锁定在 `387` Token。更关键的是，在等待 Media Encoder 导出或重启 CEP 面板超过 5 分钟导致 Prompt Caching 过期失效时，再也不用重新为数万乃至十余万 Token 的前置 Schema 买单。

### 第二层：运行时返回体膨胀（`tools/call`）
进入实质剪辑后，`list_project_items`（尤其开启 `includeBins: true` 与 `includeMetadata: true` 时）、`list_sequence_tracks`（返回所有音视频轨、片段 GUID 与效果属性）以及 `apply_audio_effect_to_all_clips` 返回的逐片段状态数组，会持续写入对话历史并在后续每一轮重播，迅速推高长会话上下文水位。

---

## 6 款主流 MCP 省 Token 方案公平对比

不同架构的方案解决不同层面的瓶颈，下表基于公开仓库与实测特征进行客观对比：

| 方案名称 | 核心治理层级 | 客户端与传输支持 | 核心机制与实测节省 | 突出优势 | 真实短板与局限 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 第一层（Schema） | 仅限 Claude API / Claude Code | 服务端正则/BM25 延迟加载；初始省约 **85%** | 零本地代理进程；原生守护 Claude 前缀缓存边界 | 绑定 Anthropic 生态，无法用于 Cursor/Codex/Antigravity；不压 Layer 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | 第一层（Schema） | 通用（`stdio` / Streamable HTTP / SSE / OAuth） | Rust 核心（`get_tool_schema` + `invoke_tool`）+ `--shrinkfit`（>2万字符）；省 **70%–97%** | 支持远程 HTTP/SSE/OAuth 与本地 `stdio`；压缩档位可调 | 依赖 Rust/PyO3/napi-rs 编译组件；无离线会话账单尸检能力 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 第一层 + 安全隔离 | 通用（`stdio` / HTTP / SSE） | Go 守护进程 + BM25（`retrieve_tools` 等）+ TPA 投毒隔离 | 兼顾工具投毒（TPA）隔离与 SARIF 扫描；突破 40/128 工具上限 | 守护进程与审批面板对个人 PR 剪辑师偏重；不做无损 JSON 返回压缩 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 第一层（工作区隔离） | 通用（`stdio` / HTTP / SSE） | Docker/Node.js + 数据库 + Web UI 工作区切换 | 可视化分离“视频后期”与“代码开发”MCP 组 | 同一工作区内部不做自动单轮 BM25 折叠；上游仓库提示维护放缓 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **第二层（返回体）** | 通用 `stdio` 客户端 | 无损紧凑序列化（`__terse_dict__` + `__terse_table__`）；GitHub JSON 省 **59.1%**，冗余 JSON 省 **40%–80%+** | 无损压缩 `list_project_items` 等大型数组；可与 Layer 1 折叠器叠加 | **不压缩初始 Schema**，单独使用不降冷启动税；有一次性格式说明开销 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)**（`1.1.3`，*作者项目*） | 第一层 + `16KB` 截断 + 审计 | 通用 `stdio` 客户端 | 纯 Python >=3.11 标准库 `<0.2ms` BM25（`387` tok/轮）+ `16KB`（`16,384 B`）硬截断 + `token-autopsy`；PR 降 **99.0%**（5 项基准降 **99.6%**） | 零外部依赖、AST 审计 0 联网；集折叠与离线缓存失效排查于一体 | **仅支持 `stdio`**（无 Web UI、无 HTTP/OAuth）；强依赖 **Python >=3.11**；超长返回做硬截断而非 Terse 式无损结构编码 |

---

## 60 秒本地自测与选型建议

无需猜测消耗来源，先用两行离线命令确认是 Schema 冷启动还是返回体滚雪球在烧额度：

```bash
# 1. 保持 Premiere Pro 与 CEP 面板开启，本地只读扫描所有 MCP Schema 体积
uvx hardfence mcp-audit

# 2. 回溯近 7 天会话日志，定位 Prompt 缓存失效与超大返回体来源
uvx hardfence autopsy --days 7
```

- **若 `mcp-audit` 显示 `premiere-pro` 处于 `38,042` tok（`full` 模式）**：仅用单个 PR 服务时可切回默认 5 工具搜索模式（`839` tok）；若同时挂载 AE、达芬奇或 ComfyUI，建议用 `hardfence mcp-diet`、`mcp-compressor` 或 `mcpproxy-go` 统一折叠。
- **若 `autopsy` 指出工程素材树频繁撑爆上下文**：在 Layer 1 折叠代理下叠加 `Terse`，或限制 `list_project_items` 的递归深度。

### 场景选型决策矩阵

| 实际工作流场景 | 推荐方案 | 核心理由 |
| :--- | :--- | :--- |
| **纯 Claude Code + 单挂 Premiere Pro** | PR 默认搜索模式（`839` tok）或 Anthropic `defer_loading` | 零额外进程，轻松避开工具上限 |
| **多软件混剪工作站（PR + AE + 达芬奇 + ComfyUI）** | `hardfence mcp-diet`（`387` tok/轮）或 `mcp-compressor` | 把全部本地 `stdio` 工具收敛到单一口径，消除缓存过期大额重写 |
| **超长多轨工程，频繁拉取工程箱与轨道 JSON** | Layer 1 折叠代理 + **Terse** 串联 | 首层压至数百 Token，同时无损压缩 Layer 2 大数组 |
| **同时连接远程 HTTP/OAuth 服务或需要投毒隔离** | `mcp-compressor` 或 `mcpproxy-go` | 补齐远程传输协议与第三方插件安全隔离 |

---

## 常见问题 FAQ

### 1. 为什么 Premiere Pro MCP 单工具均值只有 134 Token，总开销却高达 38,042 Token？
因为 `full` 模式下的 283 个工具里有 **168 个**是极简扩展桩（描述均为 `"Premiere Pro expanded operation: ..."` 且 `additionalProperties: {}`），拉低了算术平均值；而 `build_brand_spot_from_mogrt_and_assets`（`1,272` tok）与 `assemble_product_spot`（`1,140` tok）等复合工具叠加后总量达 `38,042` tok，且工具总数直接超出 Cursor 40 个和 OpenAI 128 个的上限。

### 2. Premiere Pro MCP 自带 5 工具搜索模式（839 Token），为什么还需要 `mcp-diet`（387 Token）？
单开 Premiere 时自带搜索模式已够用；但当工作站同时开启达芬奇（`39,780` tok）、AE（`22,250` tok）和 LibTV（`38,413` tok）时，各服务自建的检索门面无法互通。`hardfence mcp-diet` 能把整台工作站的所有 `stdio` 服务统一折叠进同一个 `387` Token 的微内核（`mcp_discover` + `mcp_invoke`）。

### 3. 如果 Premiere Pro 的 CEP 面板没打开，审计和折叠还能跑通吗？
实际剪辑执行离不开 Premiere Pro 与 CEP 面板心跳（`verify_premiere_connection` 会等待就绪）；但 `uvx hardfence mcp-audit` 只对 MCP 服务端执行本地 `tools/list` 探测与静态计费，不上传任何工程文件或密钥。

### 4. 为什么 `detect_silence` 需要调用本机 `ffmpeg` 而不是直接读 Premiere 音频轨电平？
因为 Premiere ExtendScript API 仅提供写入增益与关键帧的接口（如 `adjust_audio_levels`、`setup_ducking`），原生完全不支持读取音频电平或 RMS 数据。因此服务端用本机 `ffmpeg` 的 `silencedetect` 滤镜定位静音区间，再交由 ExtendScript 执行分割与波纹删除。

---

## 相关评测与索引导航

- **总榜旗舰篇**：[50 个 MCP 工具实测总表](../roundups/50-mcp-token-benchmark.md)
- **所属分类横评**：[视频与创作类 MCP Token 横评](../roundups/video-mcp-token-benchmark.md)
- **同分类后期工具评测**：[Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **中文总索引**：[简体中文评测索引](../index.md)
