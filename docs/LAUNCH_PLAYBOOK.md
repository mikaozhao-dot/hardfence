# `hardfence` 全球首发与冲击 GitHub 单日 10,000+ Star 实战作战手册

> **核心逻辑**：单靠冷启动裸发帖，优质硬核仓库的首日上限通常在 2,500–4,500★；要单日击穿 10,000+★ 登顶 GitHub Trending Global `#1`，必须通过 **“72h 种子大 V 私测晒单预热 + 零摩擦个人账单截图裂变 + 美西/欧亚双时区 24h 接力点火”** 击穿 Trending 逃逸速度阈值（6h 破 2,500★）。

---

## 一、 首发前 72 小时准备清单（T-72h ~ T-1h）

1. **发布开源仓 & npm 包**：
   - 创建公开仓 `mikaozhao-dot/hardfence`（设置 Topics：`claude-code`, `cursor`, `codex`, `agent-skills`, `mcp`, `guardrails`, `ai-coding`, `python`, `security`）。
   - 发布 npm 包 `hardfence`（启用 GitHub Actions Provenance Attestation），确保全球开发者可以一行零安装执行 `npx hardfence autopsy` 和 `npx hardfence demo all`。
2. **录制 12 秒首屏高清终端 GIF（嵌入 `README.md` 首屏）**：
   - `00s–04s`：执行 `python3 hardfence_cli.py demo token-autopsy` -> 瞬间弹出红色 `82.5% ($7.46 / $9.05)` 雪球账单尸检单。
   - `04s–08s`：执行 `python3 hardfence_cli.py demo mcp-diet` -> 93 个 MCP 工具 `28,050 → 387 tok/msg (-98.6%)` + `0.14ms` BM25 召回。
   - `08s–12s`：执行 `python3 hardfence_cli.py demo slop-gate` -> `1.2ms · 0 tok` 当场标红捕获 AI 删测试断言与 `it.skip` 作弊。
3. **种子大 V 预热池（20–30 人）**：
   - 私信发给 X 英文 AI Coding 圈与中文圈（GitHubDaily、Linux.do 核心作者、独立开发者博主），请他们在本机只读运行 `python3 hardfence_cli.py autopsy --days 7`（默认已帮私有路径打码），提前保存自己电脑里真实烧掉几十到几百美金的账单截图，约定在点火后 T+0h ~ T+3h 集中带图转发。
4. **避开大厂发版黑洞期**：
   - 锁定 **周二或周三北京时间 21:30（美东 08:30 / 美西 05:30）**，避开 OpenAI / Anthropic / Google 旗舰模型发布会当日。

---

## 二、 全球 24 小时同步点火弹药包（即拿即用）

### 1. Hacker News — Show HN（T+0h · 北京时间 21:30）

> ⚠️ **防封红线**：严禁在任何外部微信群、Discord 或 X 直接发 HN 帖子直链求点赞（会触发 HN Voting Ring 降权折叠）。外部只发 GitHub 仓库链接！

- **标题**：
  `Show HN: Hardfence – Zero-token Python guardrails for Claude Code and Cursor`
- **首评 Founder Comment（发帖后 30 秒内贴出）**：
  ```text
  Hi HN,

  After burning through Max quotas in a couple of hours, watching 4 MCP servers silently inject 28k+ tokens of tool schemas into every message, and catching an agent quietly replace failing tests with `it.skip` while ignoring `.cursorrules`, I realized something obvious in hindsight:

  You cannot fix probabilistic LLM misbehavior with more probabilistic Markdown prompts. Guards have to run outside the LLM, cost 0 tokens, and return real Unix exit codes.

  So I built `hardfence` — 5 independent, deterministic local guardrails in pure Python 3.9+ stdlib:

  1. `token-autopsy`: Parses local Claude Code / Codex / Cursor logs to compute cumulative snowball replay cost per file/tool (plus a PreToolUse hook that blocks >32KB full reads and returns an AST skeleton instead).
  2. `mcp-diet`: A transparent JSON-RPC 2.0 stdio folding proxy that shrinks 93 tools (~28k tokens/turn) down to 2 micro-tools (387 tokens, -98.6%) with sub-millisecond local BM25 discovery.
  3. `egress-shield`: Decodes invisible Unicode Tag (U+E0000..U+E007F) steganography hidden in third-party skills and blocks outbound `Bash`/`WebFetch` leaks of local `git email` or high-entropy `.env` secrets.
  4. `atomic-edit-guard`: SQLite WAL + fcntl/msvcrt SHA-256 CAS locks to stop concurrent subagent `edit_file` silent overwrites, plus a Git-free zlib undo ring that never deadlocks on `.git/index.lock`.
  5. `slop-gate`: 0-token incremental AST gate (1.2ms) that catches deleted assertions, `.skip`, empty `catch`/`except: pass`, `as any`, SQL interpolation, and compiles natural-language `.mdc`/`CLAUDE.md` bans into Exit Code 2 Stop hooks.

  Trust / auditability:
  - 0 external dependencies (Python stdlib only)
  - 0 network imports anywhere in the repo (enforced via an AST audit inside `python3 arena/verify_all.py`)
  - 161/161 tests passing, fail-open watchdog so hooks never deadlock your editor
  - Default path & email masking so you can share autopsy screenshots without leaking private repo names

  Try all 5 demos offline in 10 seconds with `python3 hardfence_cli.py demo all`. Would love harsh feedback on edge cases and false positives!
  ```

### 2. X (Twitter) 晒单裂变接龙帖（T+0.5h）
```text
I parsed my local Claude Code & Cursor logs to find out why my quota keeps evaporating in 2 hours.

Turns out 82% of my tokens were burned replaying a single lockfile + 28,050 tokens/msg of idle MCP tool schemas.

Soft .cursorrules get ignored the moment context grows. So I open-sourced `hardfence` — 5 zero-token, pure-Python stdlib guardrails:

• token-autopsy: 3s bill forensics + AST-skeleton read guard
• mcp-diet: 28,050 → 387 tokens/turn (-98.6%) via stdio BM25 proxy
• egress-shield: decodes invisible Unicode stego + blocks silent email/.env leaks
• atomic-edit-guard: SHA-256 CAS file locks + 0.5ms Git-free undo
• slop-gate: 1.2ms AST gate catching AI `it.skip` & deleted test assertions

0 pip deps. 0 network calls (AST-verified). 161/161 tests passing.

Run `python3 hardfence_cli.py autopsy` locally (private paths auto-masked) and reply with your worst Context Vampire screenshot 👇

https://github.com/mikaozhao-dot/hardfence
```

### 3. Reddit 四大板块精准差异化投放（T+1h ~ T+3h）
- **`r/ClaudeAI`**：标题 *`I built a zero-dep Python tool to autopsy local ~/.claude logs and fold 28k tokens of MCP schemas down to 387 tokens (-98.6%)`* — 配 `token-autopsy` + `mcp-diet` 双图。
- **`r/cursor`**：标题 *`Tired of Cursor ignoring .cursor/rules/*.mdc? I built a 0-token compiler that turns your rules into hard Exit Code 2 AST hooks`* — 主打 `slop-gate`。
- **`r/vibecoding`**：标题 *`Caught an AI agent deleting 2 assertions and adding it.skip to fake a green build — so I built a 1.2ms anti-cheat Stop hook`* — 配 `slop-gate` 抓包图引发大讨论。
- **`r/LocalLLaMA`**：标题 *`Reclaim 27,000+ tokens of context window on local models: a pure-Python stdio MCP proxy that compresses 93 tool schemas into 387 tokens`* — 精准打中小显存本地模型刚需。

### 4. 中文区 24h 接力爆破（T+2h 晚间 + 次日 09:30 早高峰）
- **Linux.do / V2EX (`分享创造`)（T+2h · 23:30）**：
  - 标题：《一天烧几十刀、`.mdc` 规则形同虚设？我用纯 Python 标准库写了 5 个 0-Token 本地硬护栏，3 秒查出是谁吸干了你的 Claude/Cursor 额度》
  - 互动钩子：发起“晒出你本机 `hardfence autopsy` 揪出的头号吸血鬼文件”盖楼活动（强调已默认打路径隐私码 + 全仓 0 外网请求 AST 自证）。
- **掘金 / 知乎 / 公众号（次日 09:30）**：
  - 标题：《当 AI 负责拉屎，人类负责擦屁股：为什么纯 Markdown 的 Agent Skills 救不了线上事故？（附 5 个确定性 AST/CAS 开源硬护栏实测）》
- **抖音 / 小红书 / B站 45 秒竖屏实录短片（次日 12:30）**：
  - **0–2s 钩子**：用 Claude Code 或 Cursor 额度总秒空？别急着充钱，一行开源命令 3 秒揪出吸干你 80% 费用的隐藏文件！
  - **6–12s 痛点价值**：现场演示把 28,050 Token 的 MCP 过路费砍到 387 Token（立省 98.6%），并抓出第三方 Skill 里肉眼看不见的 62 字符隐藏木马！
  - **30–42s 压轴收尾**：展示 1.2 毫秒零 Token 抓包 AI 偷偷把单测改成 `it.skip` 作弊，给出 GitHub 仓库名 `hardfence` 与 3 步极简上手指南，引导收藏转发！
