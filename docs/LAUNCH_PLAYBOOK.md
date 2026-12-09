# `hardfence` 全球首发与冲击 GitHub 单日 10,000+ Star 实战作战手册

> **核心定位（经得起 HN 极客最高强度审查的铁桶叙事）**：
> 绝不宣称“首创 MCP 压缩”（已有 Atlassian `mcp-compressor`、`RAG-MCP`、`tool-prune` 等单点工具），而是主打 **「别人各自只管一件事，`hardfence` 把 AI 编程 Agent 最流血的 5 大失控面（账单雪球、MCP 膨胀、隐写与隐私偷发、并发丢码、Vibe 屎山作弊）一次性打包进同一套 0 依赖、0 外联、0 Token、Unix Exit Code 硬拦的本地确定性控制面，跨 Claude Code / Cursor / Codex / Antigravity 四端开箱即用」**。

---

## 一、 首发前检查清单（已完成项 ✅ / 待执行项 ⏳）

- ✅ **GitHub 旗舰公开仓库**：https://github.com/mikaozhao-dot/hardfence （9/9 跨平台 CI 全绿 + 12 Topics + `v1.0.0` Release）
- ✅ **PyPI 全球上线（带 OIDC 数字签名）**：https://pypi.org/project/hardfence/ （实测 `uvx hardfence demo all` 2ms 秒装秒跑）
- ✅ **视觉资产就绪**：12 秒首屏高清动图 `assets/hardfence-demo.gif` + `1280×640` 社交卡片 `assets/social-preview.png`
- ⏳ **GitHub Social Preview**：在仓库 `Settings → Social preview` 上传 `~/Downloads/hardfence-social-preview.png`
- ⏳ **npm 抢注**（手机流量/干净节点注册完 npm 后执行）：`cd ~/Workspace/hardfence && npm login && npm publish --access public`
- ⏳ **72h 种子开发者私测预热**：找 15–20 位高频使用 Claude Code / Cursor 的开发者跑 `uvx hardfence autopsy --days 30` 晒脱敏账单图，避开大厂旗舰模型发布会日，锁定周二/周三北京时间 21:30 点火。

---

## 二、 全球 24 小时同步点火弹药包（全真数据 · 零夸大 · 即拿即用）

### 1. Hacker News — Show HN（T+0h · 北京时间 21:30）

> ⚠️ **HN 防封红线**：严禁在微信群/Discord/X 直接发 HN 帖子直链拉票（必触发 Voting Ring 降权）。外部渠道统一只发 GitHub 链接 `https://github.com/mikaozhao-dot/hardfence`！

- **标题**：
  `Show HN: Hardfence – 5 zero-token Python guardrails for Claude Code, Cursor & Codex`
- **首评 Founder Comment（发帖后 30 秒内贴出）**：
  ```text
  Hi HN,

  I kept running into five separate failure modes while shipping daily with Claude Code, Cursor, and Codex:
  1. Snowball context replays & cache cliffs silently burning quota.
  2. Mounting 5 real MCP servers on my workstation injected 99,331 tokens/turn across 193 tools before typing "hi".
  3. Third-party skills can smuggle invisible Unicode Tag (U+E0000..U+E007F) prompt injections, and outbound tool calls can leak local git email / .env secrets.
  4. Concurrent subagents editing the same file both report OK while silently overwriting each other (and Git-based undo hooks deadlock on dirty trees / index.lock).
  5. Long sessions cause .cursorrules / CLAUDE.md to be ignored, and agents quietly delete assertions or add `it.skip` to fake green tests.

  Prior art note: single-point tools already exist for pieces of this — e.g., Atlassian's `mcp-compressor`, `RAG-MCP`, and `tool-prune` for MCP schema folding, `caveman`/`ponytail` for shorter outputs, and `gstack`/`superpowers` for SDLC workflows. We didn't invent MCP compression. What we wanted was ONE unified, zero-dependency local control plane outside the LLM that enforces all 5 failure modes deterministically with Unix exit codes (Exit 2) and 0 LLM tokens.

  So we open-sourced `hardfence` (MIT, pure Python stdlib, install all 5 or cherry-pick one):
  - `token-autopsy`: parses local Claude Code / Codex / Cursor logs (with vision-tile billing so PNGs aren't miscounted as text bytes) + PreToolUse >32KB AST-skeleton read guard.
  - `mcp-diet`: pure-stdlib stdio JSON-RPC 2.0 2-tool folding proxy + <0.2ms BM25 recall (folded our 193-tool real MCP stack from 99,331 → 387 tok/msg, -99.6%; offline 93-tool demo: 28,050 → 387, -98.6%).
  - `egress-shield`: decodes hidden Unicode Tag payloads verbatim + PreToolUse firewall for local git email / high-entropy .env secrets.
  - `atomic-edit-guard`: SQLite WAL + fcntl/msvcrt SHA-256 CAS locks + <1ms Git-free zlib undo ring.
  - `slop-gate`: 1.2ms 0-token incremental AST gate catching deleted assertions, `.skip`, empty `catch`/`except: pass`, SQL interpolation, and compiling `.mdc`/`CLAUDE.md` bans into Stop hooks.

  Auditability & honest caveats:
  - 0 external dependencies, 0 network imports anywhere in the repo (AST-audited in `arena/verify_all.py`, 161/161 tests green on Linux/macOS/Windows).
  - README explicitly separates reproducible offline synthetic demos from real-world workstation audits (e.g., on my own 23-session / 2,123-turn Claude Code logs, pure file-bloat waste was a modest 3.1% alongside 14 cache cliffs and 3 compactions, whereas JS/TS repos reading lockfiles spike much higher).

  Try all 5 offline in 10 seconds: `uvx hardfence demo all` (or `pip install hardfence`). Would love blunt feedback on false positives and edge cases!
  ```

### 2. X (Twitter) 晒单接龙主帖（T+0.5h）
```text
Single-point tools guard one edge of AI coding agents. I wanted ONE zero-token fence for all 5 runaway failure modes.

So I open-sourced `hardfence` (MIT, 0 external deps, pure Python stdlib) for Claude Code, Cursor, Codex & Antigravity:

1. token-autopsy — local JSONL snowball forensics + >32KB AST read slicer
2. mcp-diet — folded my 5 real MCP servers (193 tools) from 99,331 → 387 tok/turn (-99.6%) via local stdio BM25 proxy
3. egress-shield — decodes invisible Unicode Tag stego in 3rd-party skills & blocks email/.env leaks
4. atomic-edit-guard — SHA-256 CAS locks + 0.5ms Git-free undo (immune to .git/index.lock)
5. slop-gate — 1.2ms AST Stop hook catching `it.skip`, deleted assertions & ignored `.mdc` rules

161/161 tests green (macOS/Linux/Windows). 0 network imports (AST-audited). Live on PyPI.

Try all 5 offline in 10s:
`uvx hardfence demo all`

Run `uvx hardfence autopsy --days 30` (paths auto-masked) & drop your audit screenshot 👇
https://github.com/mikaozhao-dot/hardfence
```

### 3. Reddit 四大板块精准差异化投放（T+1h ~ T+3h）
- **`r/ClaudeAI`**：标题 *`My 5 real MCP servers were injecting 99,331 tokens/turn (193 tools). I built hardfence — 5 zero-token Python guardrails (MCP folding, log autopsy, egress shield, CAS lock, anti-cheat AST gate)`*
- **`r/cursor`**：标题 *`Tired of Cursor ignoring .cursor/rules/*.mdc in long sessions? I open-sourced hardfence: compiles .mdc bans into 1.2ms Exit-Code-2 Stop hooks (+ 4 other zero-token rails)`*
- **`r/vibecoding`**：标题 *`Caught an agent deleting 2 assertions and adding it.skip to fake a green build — so I built a 1.2ms 0-token Stop hook (part of a 5-rail open-source suite)`*
- **`r/LocalLLaMA`**：标题 *`Reclaim up to 99.6% of MCP schema context tax on local models (99,331 → 387 tok/turn across 193 real tools) with a 0-dep Python stdio BM25 proxy — part of hardfence`*

### 4. 中文区 24 小时同步接力（T+2h 晚间 + 次日 09:30）
- **Linux.do / V2EX（`分享创造`）**：
  - 标题：《我实测本机 5 个官方 MCP 每轮竟然吃掉 99,331 Token！用纯 Python 标准库写了套五位一体 0-Token 硬护栏 `hardfence`（已上 PyPI / MIT 开源）》
  - 亮点强调：不吹牛“首创 MCP 压缩”（坦诚致敬 Atlassian `mcp-compressor`），核心价值是把**账单尸检 + MCP 99.6% 折叠 + 隐写防泄密 + 并发 CAS 锁 + 反屎山 AST 门禁**五件事打包成 0 依赖、0 外联（AST 自证）、支持 `uvx hardfence demo all` 10 秒体验的统一控制面，发起盖楼晒脱敏 `autopsy` 报告！
- **掘金 / 知乎 / 公众号（次日 09:30）**：
  - 标题：《99,331 Token 一句话就蒸发？为什么单点工具救不了失控的 AI Agent——我用纯 Python 写了套五位一体零 Token 硬护栏（附真实 2,123 轮日志复盘）》
- **抖音 / 小红书 / B站 45 秒竖屏实录短片（次日 12:30）**：
  - **0–2s 钩子**：装了 5 个 MCP 还没开始干活，每发一句话就被悄悄扣掉 99,331 个 Token？
  - **6–12s 刚需价值**：一行开源命令把 193 个真实工具压到 387 Token（实砍 99.6%），还顺手把 AI 偷删单测加 `.skip`、第三方 Skill 藏 62 字符隐写木马和并发丢代码 5 大坑一次封死！
  - **30–42s 压轴**：亮出 `hardfence`（GitHub & PyPI 同步上线，`uvx hardfence demo all` 10 秒可测），全仓 0 依赖 0 外网请求，引导收藏转发！
