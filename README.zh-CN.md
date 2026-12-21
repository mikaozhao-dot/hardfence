<div align="center">

# `hardfence`

**软提示词总被 AI 阳奉阴违。给你的 AI 编程 Agent 装上零 Token 消耗的确定性本地硬护栏。**

[![PyPI](https://img.shields.io/pypi/v/hardfence?style=flat-square&color=ff6b35)](https://pypi.org/project/hardfence/)
[![Tests](https://img.shields.io/badge/tests-303%20tests-2ea44f?style=flat-square)](#运行测试与静态检查)
[![Dependencies](https://img.shields.io/badge/外部依赖-0%20(纯%20Python%20标准库)-blue?style=flat-square)](#零信任与零遥测自证)
[![Network](https://img.shields.io/badge/护栏指定网络库显式导入-0-00b894?style=flat-square)](#零信任与零遥测自证)
[![Tokens](https://img.shields.io/badge/消耗%20LLM%20Token-0-ff7675?style=flat-square)](#五大确定性硬护栏)
[![License](https://img.shields.io/badge/license-MIT-lightgrey?style=flat-square)](LICENSE)

*原生兼容 **Claude Code** · **Cursor** · **Codex CLI** · **Antigravity**（`.agents/skills`）*  
*Open-Core 旗舰单仓，五把零依赖确定性手术刀——**个人本地 CLI 与全部 5 大护栏永久 MIT 开源免费**，团队级 CI 强门禁与桌面实时监控按需升级。*

[English](README.md) · [简体中文](README.zh-CN.md) · [开源版 vs Pro / 团队版](#开源版-vs-pro-桌面版--团队云端版) · [赞助与企业私有化](#商业赞助与企业私有化落地)

---

> **Sponsors 赞助位**：*即将开放首期席位 —— [预约 README 顶部黄金赞助位](https://github.com/mikaozhao-dot/hardfence/issues/new?template=sponsor-enterprise.yml)，直达全球高付费意愿 AI 编程开发者。*

<br/>

<img src="assets/hardfence-demo.gif" alt="hardfence 12 秒核心护栏实景演示：账单尸检、MCP 瘦身 98.6%、反屎山与隐写查杀" width="900"/>

[Hardfence Arena · 查看测试复盘和逐项结果](https://mikaozhao-dot.github.io/hardfence/arena/zh.html)

</div>

## Hardfence 1.2.0 桌面版

[Windows x64](https://github.com/mikaozhao-dot/hardfence/releases/download/v1.2.0/Hardfence-Windows-x64.zip) · [macOS Universal](https://github.com/mikaozhao-dot/hardfence/releases/download/v1.2.0/Hardfence-macOS-universal.zip) · [SHA-256](https://github.com/mikaozhao-dot/hardfence/releases/download/v1.2.0/SHA256SUMS.txt)

免费桌面版支持简体中文和英文。面板每 15 秒读取一次本机账本，显示五项护栏、近 30 天趋势、最近活动和节省估算。点击「查看示例」可以预览下图效果，不会写入本机账本。下图使用模拟数据，费用默认按每百万输入 Token 3 美元估算，实际支出以供应商账单为准。

![Hardfence 桌面版示例数据](https://raw.githubusercontent.com/mikaozhao-dot/hardfence/v1.2.0/assets/dashboard-zh.png)

- **Windows** 完整解压后双击 `Hardfence.exe`，保留同目录的 `_internal` 文件夹。已包含 Python。
- **macOS 13 及以上** 支持 Apple 芯片和 Intel。解压后打开 `Hardfence.app`，需安装 Homebrew 或 python.org 提供的 Python 3.11 及以上版本。点击 Dock 图标可将窗口带回主屏。
- **安装说明** Windows 版未签名，Mac 版使用本地签名，尚未公证。若系统拦截，可以通过 `hardfence dashboard` 在本机回环地址打开英文网页版。两个桌面应用均无需启动网页服务器。
- **升级说明** 面板直接读取 `~/.hardfence/savings_ledger.jsonl`，护栏和命令行需单独安装。已安装 Claude Code 钩子的用户可运行 `hardfence add atomic-edit-guard egress-shield --client claude --scope user` 并重启 Claude Code。请按原安装范围和选用的护栏调整参数，重装前检查自定义技能目录。

编辑防撞会检查上次读取后是否发生变更，两个写入同时通过检查后仍可能冲突。命令输出替换依赖客户端支持，无法撤回已经发生的操作。

---

## 为什么纯 Markdown 提示词已经救不了你的账单和代码库？

你不可能靠再塞 500 行概率性的 Markdown 规则，去根治一个概率性模型的失控：

1. **大文件反复进入上下文**。读入整个锁文件或冗长的测试日志后，后续轮次可能重复处理这些内容，增加用量。
2. **工具描述占用上下文**。一台开发机的 5 个 MCP 服务共提供 193 个工具，完整描述估算约 99,331 个 Token。实际加载量取决于客户端。
3. **隐写木马与静默泄密**：第三方社区 Skill 可能在空白处隐藏肉眼不可见的 **Unicode Tag (`U+E0000..U+E007F`) 提示词木马**；Agent 出境请求也可能悄悄夹带你的本机 `git email` 或 `.env` 密钥。
4. **多 Agent 并发静默丢代码**：两个子代理同时修改同一文件，两头都返回 `OK`，但后落盘的悄悄抹掉了先写好的关键修复；传统靠 `git stash` 做快照一遇脏树就死锁。
5. **AI 讨好型作弊 & `.mdc` 规则失忆**：明明在 `.cursor/rules/*.mdc` 或 `CLAUDE.md` 里三令五申禁止 `any` 和裸 `fetch`，一到复杂任务 AI 就阳奉阴违，甚至为了跑绿单测**偷偷删断言、加 `it.skip`、写裸 `except: pass`**。

**`hardfence` 的核心哲学：把门禁搬出大模型外部。** 100% Python 3.11+ 纯标准库、**消耗 0 个 LLM Token**、**本地守卫逻辑（不包括上游进程）**、真 Unix **`Exit Code 2`** 硬阻断（外加尽力而为的 Fail-Open 看门狗）。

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

以下命令用于本机检查。运行 `mcp-audit` 前请先确认配置可信，它可能启动上游进程。分享截图前请检查敏感信息。

```bash
# 1. 3 秒尸检你过去 7 天的本地 Claude Code / Codex / Cursor 真实账单
python3 hardfence_cli.py autopsy --days 7

# 2. 估算已配置 MCP 服务的工具描述大小
python3 hardfence_cli.py mcp-audit

# 3. 全量审计已安装的第三方 Skills / Cursor Rules 是否藏有隐写木马
python3 hardfence_cli.py attest

# 4. 0 Token 扫描当前 git diff 抓出 AI 删测试、吞异常与违规代码
python3 hardfence_cli.py check

# 5. 查看本地护栏记录的 Token 和费用节省估算
python3 hardfence_cli.py stats --days 30
```

---

## 五大确定性硬护栏

| # | Skill 名称 | 直击的一线血泪痛点 | 确定性本地引擎 | 实测跑分战报 |
| :-: | :--- | :--- | :--- | :--- |
| **1** | **[`token-autopsy`](skills/token-autopsy/SKILL.md)** | Max 额度几小时见底、一天烧掉几十刀不知道烧在哪 | 本地 JSONL/SQLite 雪球复利计费归因 + `PreToolUse` >32KB AST 骨架硬切片 + `.claudeignore` 自动补丁 | 32 轮模拟样例中，**82.5% 为估算浪费**（`$7.46/$9.05`）；50.4KB 样例切片后估算减少 **~94% Token** |
| **2** | **[`mcp-diet`](skills/mcp-diet/SKILL.md)** | 完整工具描述可能占用大量上下文 | 零修改上游的 JSON-RPC 2.0 `stdio` 透明折叠代理（仅暴露 2 个微工具）+ `<0.2ms` 本地 BM25 按需召回 | **193 个工具的 Schema 估算量从 99,331 降至 387 Token（减少 99.6%）** *(离线 93 工具靶场：28,050 → 387，-98.6%)* |
| **3** | **[`egress-shield`](skills/egress-shield/SKILL.md)** | 第三方 Skill 隐写注入投毒、CLI 悄悄外发邮箱与 `.env` 密钥 | Unicode Tag 逐字解码还原器 + 本机 `git email`/`.env` 指纹与香农熵 `PreToolUse` 防火墙 | 精准定位 `L12:C88` 解码 62 字符隐藏木马；**4/4** 出境外泄硬拦截 |
| **4** | **[`atomic-edit-guard`](skills/atomic-edit-guard/SKILL.md)** | 多 Agent 并发 `edit_file` 静默覆盖丢代码、Git 脏树死锁 | 跨平台 `fcntl`/`msvcrt` + SQLite WAL SHA-256 乐观锁 + 脱离 Git 的 zlib 秒级 Undo 环 + `.env`/MR 模板护甲 | 双进程并发竞争 **0 丢码**；含 `.git/index.lock` 脏树单步撤回仅 **0.48 ms** |
| **5** | **[`slop-gate`](skills/slop-gate/SKILL.md)** | AI 负责拉屎人类擦屁股、偷删单测加 `.skip`、`.mdc` 形同虚设 | 0-Token 增量 AST + 词法状态机门禁 + 中英文 `.mdc`/`CLAUDE.md` 软规则硬化编译器（`Stop` Hook） | **1.2 ms · 0 Token** 当场抓获全部 **10/10** 作弊与屎山违规 |

---

## Claude Code 的三层凭据防护

即使最终回答只有“文件存在”，上一次工具结果里也可能带着密钥。我们用 Claude Code 2.1.329、模拟密钥和本机模拟端点复测，仅做事前检查或事后只返回 `decision: "block"` 时，下一次请求仍含模拟密钥。整段替换后，该请求不再含模拟密钥，普通输出保持原样。

1. **执行前**，`PreToolUse` 检查 Bash、WebFetch、WebSearch 和 MCP 工具参数中的可疑外发行为。
2. **执行后**，成功的 Bash 调用由 [PostToolUse](https://code.claude.com/docs/en/hooks#posttooluse-decision-control) 扫描标准输出和错误输出。命中凭据特征时，通过 `updatedToolOutput` 整段替换交给模型的结果。失败调用、其他工具、旧客户端、特征漏检和钩子超时仍可能暴露原文。已发生的外发和此前的遥测记录无法撤回。
3. **诱饵被使用后**，可选的 [Canarytokens AWS Keys](https://docs.canarytokens.org/guide/aws-keys-token.html) 服务会在诱饵凭据被用于 AWS API 时告警。单纯打印不会触发外部告警。可[配置本地指纹](skills/egress-shield/SKILL.md#optional-canarytokens-setup)区分已登记的诱饵，Hardfence 不会联网验证。

升级后，用持久安装的 Python 环境执行 `hardfence add egress-shield --client claude --scope project` 刷新钩子，然后重启 Claude Code。原来安装在用户级的请用 `--scope user`。

## 透明口径声明：真实生产机实测 vs 离线可复现靶场

为了杜绝“拿理想演示数据当普遍收益”的水分，我们明确区分两类数据：

1. **离线靶场（Synthetic Fixtures，标有 `DEMO`）**：内置在 `skills/*/fixtures/` 中，供任何人在无本地历史日志或断网环境下 10 秒复现（如 32 轮模拟误读 `pnpm-lock.yaml` 会话显示 `82.5%` 浪费、93 工具模拟 MCP 显示 `-98.6%`）。
2. **雪球归因保守口径与真实机实测**：
   - `token-autopsy` 对图片负载按实际视觉 tile（~1,600 tokens）计费，绝不把 PNG Base64 字节虚算成文本 Token；
   - 一次 30 天的开发机日志分析覆盖 23 个会话、2,123 轮对话。按本工具的归因方法，大文件和冗长日志占估算费用的 **3.15%（$20.65 / $655.40）**。实际账单变化需要配对实验验证。
   - 另一项测量汇总 5 个 MCP 服务的 193 个工具。完整工具描述估算为 99,331 Token，代理入口描述为 387 Token。99.6% 仅描述这两组 Schema 的大小差异，未计入后续发现、调用、缓存和重试。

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

本地审计覆盖 Hardfence 的 Python 模块、入口脚本和测试。

1. **0 第三方依赖**：纯 Python 3.11+ 标准库（`package.json` 也为 0 `dependencies`），断网环境照常 100% 运行。
2. **显式导入检查**。`arena/verify_all.py` 分开检查护栏和浏览器面板的网络导入。英文网页版使用本机回环地址。
3. **默认隐私脱敏**：输出截图前自动掩码私有目录、邮箱与密钥片段，保护你的公司内网隐私。
4. **Fail-Open 看门狗**：`core/safe_runner.py` 遇到受控异常或超时会放行 Exit 0；线程回退可抑制迟到的协作式决策，但不能取消任意副作用，也不保证硬实时期限。

---

静态 AST 检查并非运行时网络测量。用户配置的 MCP 上游子进程可以联网、继承环境变量并产生费用；发现工具不是授权边界。Schema Token 降幅不等于实际账单节省。详见 [英文工程审计报告](docs/ENGINEERING_AUDIT_2026-12-13.md)。

## 运行测试与静态检查

`hardfence check` 默认检查相对 `HEAD` 的改动及未被忽略的未跟踪文本文件。加 `--staged` 可单独检查暂存区。JS/TS 测试新增 `it.only`、`test.only`、`describe.only`、`fit` 或 `fdescribe` 时，命令返回退出码 2。`hardfence verify` 对 Hardfence 自带的每组测试检查最低数量，计入平台跳过项，无法识别等量替换。


```bash
python3 arena/verify_all.py
```

在 macOS 上用 Python 3.12 验证 1.2.0 时的摘要如下。不同平台可能跳过不适用的测试。
```text
[PASS] Explicit import audit: 0 forbidden network import(s)
TOTAL: 303/303 TESTS PASSED | Skips: 0 | Demos OK: 5/5 | Runtime network / provider usage: not measured
```

---

## 开源版 vs Pro 桌面版 / 团队云端版

**Open-Core 永久承诺**：全部 5 个本地确定性护栏（`token-autopsy`、`mcp-diet`、`egress-shield`、`atomic-edit-guard`、`slop-gate`）对个人开发者**永久 MIT 开源、本地护栏无遥测、功能完整**。商业版本专注于解决**桌面端实时监控、自动省钱路由、以及企业研发团队不可绕过的 CI 强合规需求**。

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
