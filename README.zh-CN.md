<div align="center">

# `hardfence`

**软提示词总被 AI 阳奉阴违。给你的 AI 编程 Agent 装上零 Token 消耗的确定性本地硬护栏。**

[![PyPI](https://img.shields.io/pypi/v/hardfence?style=flat-square&color=ff6b35)](https://pypi.org/project/hardfence/)
[![Tests](https://img.shields.io/badge/tests-185%2F185%20passed-2ea44f?style=flat-square)](#一键跑分与零外联自证)
[![Dependencies](https://img.shields.io/badge/外部依赖-0%20(纯%20Python%20标准库)-blue?style=flat-square)](#零信任与零遥测自证)
[![Network](https://img.shields.io/badge/外网请求-0%20(AST%20静态审计通过)-00b894?style=flat-square)](#零信任与零遥测自证)
[![Tokens](https://img.shields.io/badge/消耗%20LLM%20Token-0-ff7675?style=flat-square)](#五大确定性硬护栏)
[![License](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)](LICENSE)

*原生兼容 **Claude Code** · **Cursor** · **Codex CLI** · **Antigravity**（`.agents/skills`）*  
*Open-Core 旗舰单仓，五把零依赖确定性手术刀——**个人本地 CLI 与全部 5 大护栏永久 MIT 开源免费**，团队级 CI 强门禁与桌面实时监控按需升级。*

[English](README.md) · [简体中文](README.zh-CN.md) · [开源版 vs Pro / 团队版](#开源版-vs-pro-桌面版--团队云端版) · [赞助与企业私有化](#商业赞助与企业私有化落地)

---

> **Sponsors 赞助位**：*即将开放首期席位 —— [预约 README 顶部黄金赞助位](https://github.com/mikaozhao-dot/hardfence/issues/new?template=sponsor-enterprise.yml)，直达全球高付费意愿 AI 编程开发者。*

<br/>

<img src="assets/hardfence-demo.gif" alt="hardfence 12 秒核心护栏实景演示：账单尸检、MCP 瘦身 98.6%、反屎山与隐写查杀" width="900"/>

</div>

---

## 为什么纯 Markdown 提示词已经救不了你的账单和代码库？

你不可能靠再塞 500 行概率性的 Markdown 规则，去根治一个概率性模型的失控：

1. **额度蒸发黑洞**：全功能 Agent 随手一次无范围 `Read(pnpm-lock.yaml)` 或 80KB `pytest -vv` 刷屏，会在后续几十轮对话里雪球复利重发，**悄悄吸干你 80% 的 API 账单与 Max 额度**。
2. **MCP 上下文智商税**：挂载 5 个真实官方 MCP 后，还没开始提需求，光 Tool Schema 就白白吃掉 **99,331 Tokens/轮（193 个工具）**，不仅烧钱还严重稀释模型注意力。
3. **隐写木马与静默泄密**：第三方社区 Skill 可能在空白处隐藏肉眼不可见的 **Unicode Tag (`U+E0000..U+E007F`) 提示词木马**；Agent 出境请求也可能悄悄夹带你的本机 `git email` 或 `.env` 密钥。
4. **多 Agent 并发静默丢代码**：两个子代理同时修改同一文件，两头都返回 `OK`，但后落盘的悄悄抹掉了先写好的关键修复；传统靠 `git stash` 做快照一遇脏树就死锁。
5. **AI 讨好型作弊 & `.mdc` 规则失忆**：明明在 `.cursor/rules/*.mdc` 或 `CLAUDE.md` 里三令五申禁止 `any` 和裸 `fetch`，一到复杂任务 AI 就阳奉阴违，甚至为了跑绿单测**偷偷删断言、加 `it.skip`、写裸 `except: pass`**。

**`hardfence` 的核心哲学：把门禁搬出大模型外部。** 100% Python 3.11+ 纯标准库、`<50ms` 本地确定性执行、**消耗 0 个 LLM Token**、**本地守卫逻辑（不包括上游进程）**、真 Unix **`Exit Code 2`** 硬阻断（外加尽力而为的 Fail-Open 看门狗）。

---

## 10 秒零克隆体验

已正式上线 PyPI（零第三方依赖，安装后纯离线运行）：

```bash
# 免克隆一键体验全部 5 大硬护栏实时靶场
uvx hardfence demo all

# 或直接 pip 安装
pip install hardfence
hardfence autopsy --days 7
```

或从源码直接运行：

```bash
git clone https://github.com/mikaozhao-dot/hardfence.git && cd hardfence
python3 hardfence_cli.py demo all
```

或者直接对**你自己的电脑**跑一次只读体检（默认自动对私有目录和邮箱打隐私码，放心一键截图发群/发帖）：

```bash
# 1. 3 秒尸检你过去 7 天的本地 Claude Code / Codex / Cursor 真实账单
python3 hardfence_cli.py autopsy --days 7

# 2. 实测你当前挂载的 MCP 每次开口要交多少 Token 过路费
python3 hardfence_cli.py mcp-audit

# 3. 全量审计已安装的第三方 Skills / Cursor Rules 是否藏有隐写木马
python3 hardfence_cli.py attest

# 4. 0 Token 扫描当前 git diff 抓出 AI 删测试、吞异常与违规代码
python3 hardfence_cli.py check

# 5. 查看本机真实护栏已为你省下的累计 Token 与美金账本（~/.hardfence/savings_ledger.jsonl）
python3 hardfence_cli.py stats --days 30
```

---

## 五大确定性硬护栏

| # | Skill 名称 | 直击的一线血泪痛点 | 确定性本地引擎 | 实测跑分战报 |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **[`token-autopsy`](skills/token-autopsy/SKILL.md)** | Max 额度几小时见底、一天烧掉几十刀不知道烧在哪 | 本地 JSONL/SQLite 雪球复利计费归因 + `PreToolUse` >32KB AST 骨架硬切片 + `.claudeignore` 自动补丁 | 精准揪出 **82.5% 冤枉钱**（`$7.46/$9.05`）；拦截 50.4KB 大文件立省 **~94% Token** |
| **2** | **[`mcp-diet`](skills/mcp-diet/SKILL.md)** | 真实 MCP 套件冷启动狂吃近 10 万 Token/轮、智商反降 | 零修改上游的 JSON-RPC 2.0 `stdio` 透明折叠代理（仅暴露 2 个微工具）+ `<0.2ms` 本地 BM25 按需召回 | **真实开发机 193 工具：99,331 → 387 tok/轮（实砍 99.6%）** *(离线 93 工具靶场：28,050 → 387，-98.6%)* |
| **3** | **[`egress-shield`](skills/egress-shield/SKILL.md)** | 第三方 Skill 隐写注入投毒、CLI 悄悄外发邮箱与 `.env` 密钥 | Unicode Tag 逐字解码还原器 + 本机 `git email`/`.env` 指纹与香农熵 `PreToolUse` 防火墙 | 精准定位 `L12:C88` 解码 62 字符隐藏木马；**4/4** 出境外泄硬拦截 |
| **4** | **[`atomic-edit-guard`](skills/atomic-edit-guard/SKILL.md)** | 多 Agent 并发 `edit_file` 静默覆盖丢代码、Git 脏树死锁 | 跨平台 `fcntl`/`msvcrt` + SQLite WAL SHA-256 乐观锁 + 脱离 Git 的 zlib 秒级 Undo 环 + `.env`/MR 模板护甲 | 双进程并发竞争 **0 丢码**；含 `.git/index.lock` 脏树单步撤回仅 **0.48 ms** |
| **5** | **[`slop-gate`](skills/slop-gate/SKILL.md)** | AI 负责拉屎人类擦屁股、偷删单测加 `.skip`、`.mdc` 形同虚设 | 0-Token 增量 AST + 词法状态机门禁 + 中英文 `.mdc`/`CLAUDE.md` 软规则硬化编译器（`Stop` Hook） | **1.2 ms · 0 Token** 当场抓获全部 **10/10** 作弊与屎山违规 |

---

## 透明口径声明：真实生产机实测 vs 离线可复现靶场

为了杜绝“拿理想演示数据当普遍收益”的水分，我们明确区分两类数据：

1. **离线靶场（Synthetic Fixtures，标有 `DEMO`）**：内置在 `skills/*/fixtures/` 中，供任何人在无本地历史日志或断网环境下 10 秒复现（如 32 轮模拟误读 `pnpm-lock.yaml` 会话显示 `82.5%` 浪费、93 工具模拟 MCP 显示 `-98.6%`）。
2. **雪球归因保守口径与真实机实测**：
   - `token-autopsy` 对图片负载按实际视觉 tile（~1,600 tokens）计费，绝不把 PNG Base64 字节虚算成文本 Token；
   - 在一台真实重度开发机过去 30 天 **23 个 Claude Code 会话 / 2,123 轮对话（414.91M tokens）** 实测中，纯文件/大日志硬浪费为 **3.1%（$20.65 / $655.40）**，同时精准定位出 **14 次 Prompt Cache 塌方**与 **3 次 Compaction 失忆**（最高达 480k 上下文）；而在常误读 `pnpm-lock.yaml` / sourcemap / 全量单测堆栈的 JS/TS 仓库中，可止血比例常飙升至 **40%–80%+**。
   - **真实官方 MCP 实测**：实测本机真实安装的 5 个 MCP Server（`chrome-devtools` 33 工具 9,165 tok、`davinci-resolve` 37 工具 39,780 tok、`editroom` 44 工具 8,502 tok、`gbrain` 9 工具 3,471 tok、`libtv` 70 工具 38,413 tok）合计 **193 工具 = 99,331 tokens/轮**，`mcp-diet` 折叠至 **387 tokens/轮（实砍 99.6%）**。

---

## 前人工作与 `hardfence` 的真正护城河（为什么是五位一体）

我们绝不宣称“首创了 MCP 压缩”或“发明了护栏”——市面上已有非常优秀的单点先驱，而 `hardfence` 的核心差异在于**统一哲学与五位一体控制面**：

| 已有优秀工具 / 方向 | 它们解决的单一问题 | `hardfence` 的真正护城河 |
| :--- | :--- | :--- |
| **Atlassian `mcp-compressor`**、`RAG-MCP`、`tool-prune`、Anthropic 原生 Tool Search | 专注解决 MCP Schema 膨胀这一个单点问题 | `mcp-diet` 采用已被验证有效的双微工具懒加载范式（零外部依赖纯 Python 标准库），**并将其与账单尸检、隐私/隐写防火墙、并发 CAS 文件锁、反作弊 AST 门禁融为一体** |
| **`ponytail` / `caveman`** | 精简大模型输出废话（省 Output Token） | 偏重靠规则管模型“嘴”；`hardfence` **完全运行在 LLM 外部、消耗 0 Token**，专治输入侧雪球烧钱、静默泄密、并发丢码与 AI 删测试作弊 |
| **`superpowers` / `gstack` / `mattpocock/skills`** | 完整软件工程流程（Plan / TDD / Review / Ship） | 优秀的方法论套件；`hardfence` 补齐**纯确定性 Unix Exit Code `2` 硬阻断 + 脱离 Git 永不死锁的 `<1ms` 微快照撤回**，原生覆盖 **Claude Code / Cursor / Codex / Antigravity** 四端 |

**一句话定位：别人各自只管一件事；`hardfence` 把编程 Agent 最流血的五大失控面一次性收进同一套 0 依赖、0 外联、0 Token 的本地物理硬护栏——支持全家桶一键安装，也支持按需单装任意一把刀。**

---

## 无损跨平台安装（支持单装、全装、一键卸载）

`install.py` **绝不覆盖**你已有的 `settings.json` 或模板文件：修改前强制生成 `.hardfence-backup-*` 时间戳备份，按幂等标记增量合并 Hook，卸载时精准剥离且完整保留你的自定义配置。

```bash
# 自动探测本机客户端，一键安装全部 5 个 Skill
python3 install.py add all

# 拒绝全家桶？只精准单装你最需要的 1~2 个 Skill
python3 install.py add token-autopsy slop-gate --client claude,cursor --scope project

# 随时一键干净卸载、零残留
python3 install.py remove all
```

紧急逃生阀（单条命令临时放行）：
```bash
HARDFENCE_BYPASS=1 <你的命令>
```

---

## 零信任与零遥测自证

凭什么相信一个会扫描你本地日志和 `.env` 的工具不会偷数据？**别信口头承诺，直接用 AST 审计全仓代码：**

1. **0 第三方依赖**：纯 Python 3.11+ 标准库（`package.json` 也为 0 `dependencies`），断网环境照常 100% 运行。
2. **全仓 0 网络库导入**：`arena/verify_all.py` 内置全仓 Python AST 静态审计，检查扫描范围内显式导入是否包含 `urllib` / `socket` / `http` / `requests` / `ssl` 导入。
3. **默认隐私脱敏**：输出截图前自动掩码私有目录、邮箱与密钥片段，保护你的公司内网隐私。
4. **Fail-Open 看门狗**：`core/safe_runner.py` 遇到受控异常或超时会放行 Exit 0；线程回退可抑制迟到的协作式决策，但不能取消任意副作用，也不保证硬实时期限。

---

静态 AST 检查并非运行时网络测量。用户配置的 MCP 上游子进程可以联网、继承环境变量并产生费用；发现工具不是授权边界。Schema Token 降幅不等于实际账单节省。详见 [英文工程审计报告](docs/ENGINEERING_AUDIT_2026-12-13.md)。

## 一键跑分与零外联自证

```bash
python3 arena/verify_all.py
```

历史版本输出（仅作示例；旧版固定打印的用量字段不是实测计数）：
```text
============================================================================
HARDFENCE DETERMINISTIC BENCHMARK ARENA (Python 3.15.0 | 0 External Deps)
============================================================================
[PASS] core + installer    |  9/9  tests | Suite:  132.3 ms
[PASS] token-autopsy       | 29/29 tests | Demo: OK (  40.6 ms)
[PASS] mcp-diet            | 28/28 tests | Demo: OK ( 175.9 ms)
[PASS] egress-shield       | 39/39 tests | Demo: OK (  38.8 ms)
[PASS] atomic-edit-guard   | 26/26 tests | Demo: OK ( 339.7 ms)
[PASS] slop-gate           | 33/33 tests | Demo: OK (  37.8 ms)
----------------------------------------------------------------------------
[PASS] Zero-Network AST Audit: 0 forbidden network import(s)
----------------------------------------------------------------------------
TOTAL: 164/164 TESTS PASSED | Demos OK: 5/5 | LLM Tokens Consumed: 0 | Network Calls: 0
============================================================================
```

---

## 开源版 vs Pro 桌面版 / 团队云端版

**Open-Core 永久承诺**：全部 5 个本地确定性护栏（`token-autopsy`、`mcp-diet`、`egress-shield`、`atomic-edit-guard`、`slop-gate`）对个人开发者**永久 MIT 开源、零遥测、零外联、零功能阉割**。商业版本专注于解决**桌面端实时监控、自动省钱路由、以及企业研发团队不可绕过的 CI 强合规需求**。

| 核心能力 | **开源版（MIT）** | **Hardfence Pro（桌面端）** | **Team & Enterprise（团队/企业版）** |
| :--- | :---: | :---: | :---: |
| **价格** | **永久免费** | **$29 早鸟买断** *(原价 $49)* | **$29 / 人 / 月** *(或 $999 团队包)* |
| 全部 5 大本地 CLI & Hook 硬护栏（0 依赖、0 外联） | ✔ | ✔ | ✔ |
| 本地账单尸检、MCP 瘦身代理、隐写查杀、CAS 锁、AST 门禁 | ✔ | ✔ | ✔ |
| macOS / Windows 菜单栏实时烧钱仪表盘与拦截弹窗 | — | ✔ | ✔ |
| 智能多模型自动降级省钱路由（实省 $50–$200/月） | — | ✔ | ✔ |
| 持续更新的恶意 Skill 威胁情报库与行业架构硬规则包 | — | ✔ | ✔ |
| **全团队 AI 账单聚合与 ROI 驾驶舱** *(仅脱敏指标，不传源码)* | — | — | ✔ |
| **不可绕过的 GitHub / GitLab CI 强制 PR 门禁** *(封死 `BYPASS=1`)* | — | — | ✔ |
| 全公司 `.mdc` / `CLAUDE.md` 规范统一推送与 SOC2 审计日志 | — | — | ✔ |
| 企业私有化部署 / 定制安全门禁与 SLA 顾问 | — | — | ✔（企业定制） |

- **⚡ 高频个人开发者**：[锁定 $29 Hardfence Pro 早鸟终身买断资格 →](https://github.com/mikaozhao-dot/hardfence/issues/new?template=pro-early-access.yml)
- **🏢 研发总监 / CTO**：[预约 Hardfence Team & Cloud（首批共创团队首年享 5 折）→](https://github.com/mikaozhao-dot/hardfence/issues/new?template=team-cloud-waitlist.yml)

---

## 商业赞助与企业私有化落地

如果您是 AI 开发者基础设施、API 聚合网关、云端沙箱、大模型或代码安全厂商，或您的企业希望在内部 GitLab/内网落地零泄密、可控成本的 AI 编程工程护栏：

- **🤝 README 顶部精准开发者赞助席位 / 🛡️ 企业私有化部署咨询**：[立即提交商务/企业合作单 →](https://github.com/mikaozhao-dot/hardfence/issues/new?template=sponsor-enterprise.yml)

---

## 开源协议

[MIT License](LICENSE)
