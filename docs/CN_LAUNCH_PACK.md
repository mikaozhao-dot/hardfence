# `hardfence` 国内全平台首发定稿文案总包（即拿即用）

> **统一防弹叙事底线**：
> - 绝不宣称“首创 MCP 压缩”，主动致敬 Atlassian `mcp-compressor` / `caveman` / `gstack`；
> - 主打无对手组合定位：**「别人各自只管一件事，`hardfence` 把编程 Agent 最流血的五大失控面一次性收进同一套 0 依赖、0 外联、0 Token、Unix Exit Code 硬拦的本地物理控制面」**；
> - 透明口径：显式区分 **真实开发机实测（5 个真实 MCP 193 工具 99,331 → 387 tok/轮 = -99.6%；30 天 23 个真实 Claude Code 会话 2,123 轮日志复盘）** 与 **离线可复现靶场（`uvx hardfence demo all`）**；
> - 所有国内平台流量 100% 导回 GitHub 主仓：`https://github.com/mikaozhao-dot/hardfence`（PyPI：`https://pypi.org/project/hardfence/`）。

---

## 一、 Linux.do / V2EX (`分享创造`) 首发实测帖

### 标题
> 我实测本机 5 个官方 MCP 每轮吃掉 99,331 Token！用纯 Python 标准库写了套五位一体 0-Token 硬护栏 `hardfence`（MIT 开源 / 已上 PyPI）

### 正文
最近重度用 Claude Code / Cursor / Codex 写项目，踩遍了 2026 年 AI 编程最痛的 5 个坑：

1. **MCP 冷启动智商税爆炸**：我拉了下自己电脑里真实装的 5 个 MCP Server（`chrome-devtools` 33 工具、`davinci-resolve` 37 工具、`editroom` 44 工具、`gbrain` 9 工具、`libtv` 70 工具）——合计 **193 个工具，光 JSON Schema 每发一句话就先吞掉 99,331 Token**。
2. **上下文雪球与 Cache 塌方**：跑了下过去 30 天 23 个真实 Claude Code 会话（2,123 轮 / 414.9M tokens），揪出 14 次 Prompt Cache 塌方和 3 次 480k 上下文 Compaction 失忆；如果是在 JS/TS 仓库里误读一次 `pnpm-lock.yaml` 或 80KB `pytest -vv` 日志，后续几十轮雪球复利直接烧干额度。
3. **第三方 Skill 隐写与静默泄密**：社区装的 `.md` / `.mdc` 规则空白处可以藏肉眼完全看不见的 Unicode Tag (`U+E0000..U+E007F`) 提示词木马；Agent 跑 `Bash`/`WebFetch` 也可能悄悄夹带本机 `git email` 或 `.env` 密钥。
4. **多 Agent 并发 `edit_file` 静默丢代码**：两个子代理同时改一个文件，两头都返回 `OK`，后落盘的把先修好的安全逻辑直接抹了；传统靠 `git stash` 做快照遇到脏树或 `.git/index.lock` 就死锁。
5. **`.cursorrules` / `CLAUDE.md` 选择性失忆 + AI 讨好型作弊**：规则写得再严，对话一长 AI 照样阳奉阴违，甚至为了跑绿单测偷偷删 `expect()`、把测试改成 `it.skip`、写裸 `except Exception: pass`。

先叠个甲、致敬前人：单点工具市面上已经有了，比如 Atlassian 的 `mcp-compressor` / `RAG-MCP` 专做 MCP 压缩、`caveman`/`ponytail` 专管输出精简、`gstack` 专管工程流。**我绝不吹“首创 MCP 压缩”，`hardfence` 的真正价值是：别人各自只管一件事，我把这 5 个失控面一次性收进同一套 0 依赖、0 外联、0 Token、Unix Exit Code 2 硬拦的本地物理控制面**，且跨 **Claude Code / Cursor / Codex / Antigravity** 四端，支持全装也支持单装任意 1 个 Skill：

- **`token-autopsy`**：本地日志雪球账单尸检（按视觉 tile 计费不虚算 PNG 字节，默认自动给私有路径打隐私码）+ `PreToolUse` 拦截 >32KB 全量 `Read` 返回 AST 骨架。
- **`mcp-diet`**：零修改上游的 JSON-RPC 2.0 `stdio` 透明折叠代理 + `<0.2ms` 本地 BM25 召回，将我本机 193 个真实工具从 **99,331 → 387 tok/轮（实砍 99.6%）**。
- **`egress-shield`**：逐字解码隐藏在第三方 Skill 中的 Unicode Tag 隐写木马 + `PreToolUse` 出境防泄密防火墙。
- **`atomic-edit-guard`**：SQLite WAL + `fcntl`/`msvcrt` SHA-256 乐观锁拦截并发写冲突 + 脱离 Git 的 zlib 微快照环（含 `.git/index.lock` 脏树实测 **0.48ms** 秒级 Undo）。
- **`slop-gate`**：**1.2ms · 0 Token** 增量 AST 门禁，专抓删断言 / `it.skip` / 吞异常 / SQL 拼接，并把 `.mdc` / `CLAUDE.md` 软禁令硬化编译成过不了就不许交卷的 `Stop` 钩子。

**怎么自证不偷隐私？**
1. **0 第三方依赖**（纯 Python 3 标准库），断网照跑；
2. **全仓 0 网络库导入**（CI 内置 Python AST 静态审计，强制证明全仓零 `urllib`/`socket`/`http`/`requests` 导入）；
3. **161/161 单元测试在 Linux / macOS / Windows 9 矩阵全绿**，自带 Fail-Open 超时看门狗绝不死锁编辑器。

**10 秒离线体验（免克隆，已上 PyPI）**：
```bash
uvx hardfence demo all
# 或 pip install hardfence
```

- GitHub（欢迎点个 Star 支持！）：https://github.com/mikaozhao-dot/hardfence
- PyPI：https://pypi.org/project/hardfence/

**盖楼玩法**：有装 Claude Code / Cursor 的佬友可以跑一句 `uvx hardfence autopsy --days 30`（默认已帮私有路径打码），欢迎在评论区晒一下你电脑里揪出的头号吸血鬼文件或 Cache 塌方次数，遇到任何误报欢迎直接提 Issue 拍砖！

---

## 二、 阮一峰《科技爱好者周刊》(`ruanyf/weekly`) 投稿定稿

### Issue 标题
> 【开源工具自荐】hardfence：给 Claude Code / Cursor / Codex 装上 5 个零 Token 消耗的确定性本地硬护栏

### Issue 正文
- **项目地址**：https://github.com/mikaozhao-dot/hardfence
- **PyPI 主页**：https://pypi.org/project/hardfence/
- **开源协议**：MIT
- **一句话介绍**：一套纯 Python 标准库（0 外部依赖、0 网络请求）的本地确定性护栏套件，把 AI 编程 Agent 的五大失控面——上下文雪球烧钱、MCP 工具 Schema 膨胀、第三方 Skill 隐写与隐私偷发、多 Agent 并发写丢代码、以及 AI 删测试/无视 `.cursorrules` 作弊——统一用 Unix Exit Code `2` 在大模型外部硬拦截，消耗 0 个 LLM Token。
- **实测亮点**：
  1. 实测 5 个真实官方 MCP（193 个工具）冷启动 Schema 税高达 `99,331 tok/轮`，经 `mcp-diet` 本地 BM25 折叠代理可压至 `387 tok/轮`（-99.6%），所有工具按需毫秒召回；
  2. `egress-shield` 可逐字解码藏在 Markdown 空白处肉眼不可见的 Unicode Tag (`U+E0000..U+E007F`) 隐写木马；
  3. `slop-gate` 耗时仅 `1.2ms`（0 Token）即可在 `Stop` Hook 当场拦下 AI 偷偷删断言、加 `it.skip`、写裸 `except: pass` 等讨好型作弊；
  4. 全仓内置 AST 静态审计保证 0 网络外联，161 项单测在 Linux / macOS / Windows 全部通过，一行 `uvx hardfence demo all` 可 10 秒离线体验全部 5 个模块。
- **预览图**：`https://raw.githubusercontent.com/mikaozhao-dot/hardfence/main/assets/hardfence-demo.gif`

---

## 三、 HelloGitHub (`521xueweihan/HelloGitHub` · `submit-cn.yaml`) 投稿定稿

- **Issue 标题**：`[开源推荐] hardfence：给 AI 编程助手装上 5 个零 Token 消耗的确定性本地硬护栏`
- **项目地址**：`https://github.com/mikaozhao-dot/hardfence`
- **类别**：`Python`
- **项目标题**（≤50 字）：`给 AI 编程 Agent 装上 5 把零 Token 本地硬护栏`
- **项目描述**（32–256 字符，实测 148 字）：
  > 一款纯 Python 标准库实现、零外部依赖的开源工程护栏工具集，适配 Claude Code、Cursor、Codex 与 Antigravity。它将账单雪球尸检、MCP 工具描述折叠、第三方 Skill 隐写查杀与出境防泄密、并发文件乐观锁、反 AI 删测试作弊 AST 门禁五合一，全部在 LLM 外部以毫秒级零 Token 硬拦截，让开发者和团队安心驾驭 AI 写代码。
- **亮点**：
  1. **五位一体零 Token 控制面**：区别于只做单一功能的工具（如单点 MCP 压缩或纯 Prompt 规则），一次性收口 AI 编程最痛的五大失控面，支持全家桶安装或按需单装任意 1 个 Skill；
  2. **极致透明与零外联自证**：0 第三方依赖、内置全仓 AST 静态审计确保 0 网络库导入，161 项单测跨 Ubuntu/macOS/Windows 全绿；
  3. **真实震撼的量化效果**：实测将 5 个真实 MCP（193 工具）冷启动税从 99,331 tok/轮压缩至 387 tok/轮（-99.6%），1.2ms 抓包 AI `it.skip`/删断言作弊，0.48ms 实现脱离 Git 永不死锁的微快照 Undo；
  4. **10 秒零克隆上手**：已上架 PyPI，一行 `uvx hardfence demo all` 即可本地离线体验全部 5 大引擎。
- **图片**：`https://raw.githubusercontent.com/mikaozhao-dot/hardfence/main/assets/hardfence-demo.gif`

---

## 四、 稀土掘金 / 知乎 / 公众号深度长文大纲与开头定稿

### 标题
> 99,331 Token 一句话还没发就蒸发？为什么单点工具救不了失控的 AI Agent（附纯 Python 零依赖开源实现）

### 正文核心结构（可直接展开发布）
1. **开篇实锤震撼数据**：实测本机 5 个官方 MCP（193 工具）冷启动 Schema 税 `99,331 tok/轮` + 30 天 23 个真实 Claude Code 会话 2,123 轮复盘（坦诚分享修掉 PNG Base64 字节误算坑后，如何区分真浪费 vs 视觉 tile 计费，赢得技术读者深度信任）。
2. **反共识核心论点**：为什么 `.cursorrules` 和 `CLAUDE.md` 在长上下文里必然失效？——**你不可能用概率性的 Markdown 说教，去约束一个概率性模型。真正的护栏必须运行在 LLM 外部、消耗 0 Token、返回真实的 Unix Exit Code `2`。**
3. **五把确定性手术刀深度架构拆解**（配终端实录截图）：
   - `token-autopsy`：雪球复利计费公式 + `PreToolUse` >32KB AST 骨架切片；
   - `mcp-diet`：坦诚致敬 Atlassian `mcp-compressor`，拆解 0 依赖 JSON-RPC 2.0 `stdio` 双微工具代理与 `<0.2ms` 内存 BM25；
   - `egress-shield`：现场演示肉眼完全看不见的 Unicode Tag (`U+E0020..U+E007E`) 62 字符隐写木马是如何被逐字解码还原的；
   - `atomic-edit-guard`：SQLite WAL + `fcntl`/`msvcrt` CAS 乐观锁如何终结并发 `edit_file` 丢代码，及脱离 Git Index 的 0.48ms Undo 环；
   - `slop-gate`：1.2ms 增量 AST 如何抓包 `TEST_SABOTAGE`（删断言/`it.skip`）并把 `.mdc` 软规则编译成硬铁律。
4. **零外联自证 & 团队落地延伸**：展示全仓 AST 0 网络库审计代码；文末自然过渡——个人本地 MIT 永久免费，团队需要不可绕过的 GitLab/GitHub CI 强门禁与全公司 AI 账单看板，可直接前往仓库 `Team Waitlist` / 企业私有化入口联系。

---

## 五、 小红书高收藏图文定稿（配 `~/Downloads/hardfence_xhs_cards/` 6 张 `3:4` 卡片）

### 标题（20 字内高点击）
> 99331 Token 一句话就没？开源 5 把 AI 护栏

### 正文
用 Claude Code / Cursor 写代码，是不是总觉得额度莫名其妙秒空、规则写了 AI 照样无视，甚至偷偷把跑不通的单测改成 skip？😤

我实测了自己电脑上 5 个真实 MCP 插件（193 个工具）：还没开始干活，光工具说明每发一句话就要白交 **99,331 Token** 过路费！

干脆用纯 Python 标准库开源了一套五位一体硬护栏 **`hardfence`**（MIT 永久免费，已上 GitHub & PyPI）：
✅ **mcp-diet**：不改一行 MCP 代码，把 193 工具的 99,331 Token 折叠成 387 Token（立省 **99.6%**），本地 BM25 0.14ms 按需秒召回（坦诚致敬 Atlassian `mcp-compressor` 思路，我们把它和下面 4 把刀打成了一整套！）
✅ **token-autopsy**：3 秒尸检本地账单日志，>32KB 大文件直接拦截并返回函数骨架，防止雪球复利烧额度
✅ **egress-shield**：一眼解码藏在第三方 Skill 空白处肉眼看不见的隐写木马，硬拦偷发邮箱和密钥
✅ **atomic-edit-guard**：多 Agent 并发改同一文件 0 丢码，脱离 Git 永不死锁，0.48ms 秒级撤回
✅ **slop-gate**：1.2 毫秒、0 Token 抓包 AI 偷删断言 / 加 `it.skip` / 吞异常，把 `.cursorrules` 变成过不了就不许交卷的硬铁律

🔒 怕工具偷隐私？全仓 **0 外部依赖 + 0 网络请求**（内置 AST 代码审计自证），161 项单测在 Mac / Win / Linux 全绿！

👇 10 秒体验（图 6 有完整 3 步速查卡，先收藏防走丢）：
`uvx hardfence demo all`
GitHub / PyPI 直接搜：`hardfence`

#AI编程 #效率神器 #ClaudeCode #Cursor #开源项目 #程序员日常 #AI工具 #MCP
