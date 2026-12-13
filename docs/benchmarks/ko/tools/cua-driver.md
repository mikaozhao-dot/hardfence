**언어:** [English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# CUA Driver MCP(`cua-driver`) 토큰 소비 벤치마크: 63개 도구 63,122 토큰/턴, 클라이언트 캐시가 스키마의 33.7%를 숨기는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence))의 개발자(저자)입니다. 아래에 등장하는 모든 대안 솔루션(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 실제 아키텍처, 강점, 한계를 기준으로 공정하게 평가했으며, `hardfence` 자체의 제약 사항(현재 `stdio` 전용, Python `>=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 압축 대신 `16KB` / `16,384`바이트 하드 절단 적용)도 투명하게 공개합니다. 모든 로컬 스키마 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

> **데이터 출처 경계 — 로컬 워크스테이션 실측(`local_measured`):** 아래 모든 지표는 `cua-driver mcp`를 `stdio`로 직접 실행한 **로컬 워크스테이션 실측** 결과이며(라이브 `63`개 도구 = `63,122` 원본 토큰, Antigravity 워크스테이션 정규화 캐시 스냅샷 `41,836` 토큰과 투명하게 비교), `hardfence`의 결정론적 토큰 추정식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`으로 산출했습니다.

---

## 핵심 요약 및 벤치마크 스냅샷

`cua-driver`는 macOS 접근성 트리(Accessibility Tree), 픽셀 좌표 입력, 윈도우/앱 생명주기, 가상 디스플레이(`agent_display`), 커서 배지, 궤적 녹화 및 내장 브라우저 브리지를 제어하는 네이티브 데스크톱 Computer Use 자동화 서버로 **총 `63`개 도구**를 노출합니다. 이 방대한 제어 범위에는 막대한 1계층(Layer 1) 비용이 따릅니다. `cua-driver mcp` 라이브 `stdio` 프로브는 **첫 턴(Turn 1)에 `63,122` 원본 스키마 토큰**을 방출하며(**도구 당 평균 `1,002` 토큰**), 이는 `Firecrawl MCP`(`52,954` 토큰)를 넘어 [Playwright MCP](../tools/playwright.md)(`6,049` 토큰), [Chrome DevTools MCP](../tools/chrome-devtools.md)(`9,165` 토큰), [Filesystem MCP](../tools/filesystem.md)(`16`개 도구 = `5,769` 토큰)를 모두 합친 것보다 약 3배나 큽니다.

`cua-driver`의 단 1개 도구인 `get_window_state`만으로도 **`3,995` 토큰**을 차지하여, 5개 서버 상주 워크스테이션 기준선(`davinci-resolve` `37`개 / `39,780`, `libtv` `70`개 / `38,413`, `chrome-devtools` `33`개 / `9,165`, `editroom` `44`개 / `8,502`, `gbrain` `9`개 / `3,471` — **총 `193`개 도구 = `99,331` 토큰/턴 → 폴딩 후 `387` 토큰/턴, `-99.6%`**)에서 `gbrain`의 전체 `9`개 도구(`3,471` 토큰)보다 무겁습니다. 다행히 `cua-driver` 스키마의 **55% 이상**이 `outputSchema`, 운영 매뉴얼성 `description` 및 커스텀 메타데이터로 구성되어 있어, `hardfence mcp-diet` 뒤에 폴딩하면 `63,122` 토큰 전체가 **`387` 토큰/턴(`-99.4%`)**으로 압축됩니다.

| 측정 지표 | 실측 수치 | 엔지니어링 맥락 |
|---|---:|---|
| **데이터 출처** | `로컬 워크스테이션 실측` | 라이브 `cua-driver mcp` `stdio` 프로브(`63`개 도구) |
| **노출 도구 수(`tools/list`)** | `63` | 네이티브 OS 앱/윈도우, GUI 입력, 클립보드, 커서, 내장 브라우저, 녹화, 매크로 |
| **원본 초기 스키마 세금(라이브 `stdio`)** | `63,122` 토큰/턴 | `outputSchema`, `annotations`, `risk`, `capabilities` 포함 전체 와이어 페이로드 |
| **Antigravity 정규화 캐시 스냅샷** | `41,836` 토큰/턴 | 클라이언트가 `outputSchema`, `annotations`, `risk`, `capabilities`를 제거(`-33.7%`) |
| **도구 당 평균 토큰(`avg_tokens_per_tool`)** | `1,002` 토큰 | 카테고리 2에서 `firecrawl`(`1,358`)과 `sentry`(`1,149`) 다음으로 높은 밀도 |
| **경량화 스키마 토큰(`minified_tokens`)** | `19,211` 토큰 | `minify_tool_schema()`로 장문 설명 및 출력/메타데이터 제거 시 **`-69.6%`** |
| **폴딩 프록시 토큰(`hardfence mcp-diet`)** | `387` 토큰/턴 | **`-99.4%`**(`mcp_discover` + `mcp_invoke` 마이크로커널) |
| **감지된 비대화 태그(`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16,089` 토큰 `outputSchema` + `15,323` 토큰 `description` 산문 |

---

## 라이브 프로브 vs 클라이언트 캐시 차이 및 `top_heavy_tools` 상세 분석

### 라이브 `cua-driver mcp`(`63,122`)와 Antigravity 캐시(`41,836`)가 2.1만 토큰 차이나는 이유
라이브 `cua-driver mcp` `tools/list` 응답과 Antigravity 워크스테이션 MCP 캐시를 모두 감사하면, 클라이언트 캐시 파일만 보고 MCP 오버헤드를 추정할 때 엔지니어가 자주 놓치는 격차를 정확히 규명할 수 있습니다.

- **라이브 `stdio` `tools/list`(`63,122` 토큰):** `63`개 도구 전반에 걸쳐 전체 MCP 명세 필드를 모두 전송합니다.
  - **`outputSchema`(`34/63`개 도구):** `16,089` 토큰(전체 스키마의 `25.5%`)
  - **`description` 산문(`63/63`개 도구):** `15,323` 토큰(`24.3%`)
  - **`annotations`(`63/63`개 도구):** `1,728` 토큰(`2.7%`)
  - **`risk`(`63/63`개 도구):** `1,629` 토큰(`2.6%`)
  - **`capabilities` 메타데이터(`63/63`개 도구):** `817` 토큰(`1.3%`)
  - **`deprecated` 플래그(`3/63`개 도구) + JSON 키/프레이밍 및 `inputSchema`→`parameters` 정규화:** `142` 토큰(`0.2%`) + `881` 토큰(`1.4%`, 주요 4개 메타데이터 블록 외 합계 `1,023` 토큰)
- **Antigravity 정규화 캐시(`41,836` 토큰):** 캐시된 `63`개 도구 JSON(`get_window_state.json` 등)을 전수 점검하면 Antigravity가 정의를 `['name', 'description', 'parameters']`로 정규화하면서 저장·전달 전 `outputSchema`, `annotations`, `risk`, `capabilities`, `deprecated`를 제거함을 확인할 수 있습니다(`16,089 + 1,728 + 1,629 + 817 + 142 + 881 = 21,286` 토큰 제거, 즉 `63,122 - 41,836 = 21,286`과 정확히 일치). 따라서 원본 `tools/list`를 그대로 전달하는 표준 클라이언트나 커스텀 API 하네스는 **`63,122` 토큰** 전액을 부담하며, Antigravity조차 폴딩 없이는 콜드 스타트마다 **`41,836` 토큰**을 소비합니다.

### 가장 무거운 상위 5개 도구(`top_heavy_tools`)

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 절감률 | 주요 스키마 비대화 원인 |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3,995` | `685` | `-82.9%` | `20`개 입력 속성(`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements` 등); `description` = `996` 토큰; `outputSchema` = `1,120` 토큰 |
| 2 | `start_session` | `2,428` | `809` | `-66.7%` | `5`개 입력 속성(`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); 장문 설명 + `outputSchema` = `593` 토큰 |
| 3 | `drag` | `2,263` | `761` | `-66.4%` | `17`개 입력 속성(`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542` 토큰; `outputSchema` = `606` 토큰 |
| 4 | `click` | `2,218` | `704` | `-68.3%` | `18`개 입력 속성(`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451` 토큰; `outputSchema` = `606` 토큰 |
| 5 | `hotkey` | `2,179` | `579` | `-73.4%` | `12`개 입력 속성; `description` = `656` 토큰; `outputSchema` = `606` 토큰 |

상위 5개 외에도 `start_recording`(`1,175` 토큰 설명)과 `run_steps`(`1,145` 토큰 설명)는 매크로 DSL 문법, 좌표 스케일링, 폴백 휴리스틱을 설명하는 방대한 매뉴얼을 내장하고 있습니다. 전체 `63`개 도구(`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5개 `agent_cursor` 도구, 11개 `browser_*` 브리지 도구, 녹화/재생 및 세션/매크로 헬퍼)에 대해 `minify_tool_schema()`만 실행하면 `63,122 → 19,211` 토큰(`-69.6%`)으로 줄지만 여전히 2만 토큰 가까이가 노출되며, `387` 토큰/턴(`-99.4%`)으로 폴딩해야 온전히 해소됩니다.

---

## 2계층 비용 메커니즘: 6.3만 첫 턴 세금 vs 접근성 트리 + 스크린샷 눈덩이

### 1계층: 63개 도구 상한 돌파와 다중 서버 결합 붕괴
`cua-driver`는 단독으로 **`63`개 도구**와 **`63,122` 토큰**(Antigravity 캐시 기준으로도 `41,836` 토큰)을 등록하여 **혼자서도 Cursor의 40개 도구 제한을 즉시 초과**하며, 첫 턴에 200k 컨텍스트 창의 약 1/3을 잠식합니다. 여기에 [Filesystem MCP](../tools/filesystem.md)(`16`개 도구 / `5,769` 토큰) 같은 개발 도구 또는 5개 상주 워크스테이션 기준선(`193`개 도구 = `99,331` 토큰/턴)과 함께 마운트하면, 5분 이상의 GUI 관찰 대기나 병렬 서브에이전트 생성 시마다 막대한 캐시 쓰기가 반복 발생합니다.

### 2계층: `tools/call` 접근성 트리 및 Base64 스크린샷 눈덩이 효과
GUI 자동화에서는 모든 "관찰 → 행동 → 재관찰" 루프마다 **2계층(`tools/call`)** 비용이 누적됩니다.
- **필터 없는 트리 덤프:** `full_output: true`(최대 `2,000`개 UI 노드)나 `tree_format: "both"`(Markdown과 구조화 JSON 요소 동시 반환)로 `get_window_state`를 호출하면 한 스텝에만 수만 토큰이 쏟아집니다. 마찬가지로 필터 없이 `list_windows`나 `get_desktop_state`를 호출하면 백그라운드의 모든 무관한 창 크롬까지 끌어옵니다.
- **인라인 Base64 스크린샷:** `screenshot_out_file` 없이 `include_screenshot: true`를 전달하면 수 킬로바이트짜리 Base64 PNG 페이로드가 메시지 배열에 직접 주입되어 이후 모든 턴에서 비전 토큰 과금이 증폭됩니다.

**`cua-driver` 내장 2계층 제어 장치:** 다행히 `cua-driver` 설계자들은 `get_window_state` 기본값에 강력한 토큰 위생 장치를 내장했습니다.
- 기본값으로 **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25`, **`include_screenshot: false`**를 강제합니다.
- 매 클릭 후 전체 창 트리를 다시 읽지 않도록 증분 UI diff를 위한 **`since: "latest"`**(또는 `<snapshot_id>`)를 지원합니다.
- 특정 버튼, 입력창, 메뉴만 격리하는 **`query`** 부분 문자열 필터링을 지원합니다.
- 시각 검증 이미지를 채팅 기록에 Base64로 넣지 않고 디스크에 기록하도록 **`screenshot_out_file`** + `max_dimension` / `max_image_dimension`을 제공합니다.

---

## 데스크톱 GUI 자동화를 위한 6대 솔루션 공정 비교 매트릭스

| 솔루션 | 주요 타깃 | 라이선스 / 런타임 | 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | `cua-driver` 적용 시 솔직한 한계 (트레이드오프) |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | 상용 독점; Anthropic API / Claude Code(프록시 프로세스 `0`개) | `managed-api`, `mcp_toolset` | `defer_loading: true` + 서버 측 정규식 / BM25(`tool_search_tool_bm25_20251119`) | 초기 약 **~85%** 절감 | Claude 전용(Codex CLI, Cursor, Antigravity 데스크톱 에이전트 지원 불가); 2계층 diff/절단 제어 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 단계별 압축 + 옵션 `--shrinkfit`(>20k 문자) | 초기 **70%–97%** 절감 | 네이티브 바이너리 필요; `--shrinkfit`이 2만 자 초과 AX 트리를 제한하지만 오프라인 `token-autopsy` 캐시 포렌식 부재 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | MIT; 컴파일된 Go 단일 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | `kill_app`, `run_script` 같은 파괴적 GUI 액션 승인 게이트에는 유용하나 데몬 구성이 무거움; 2계층 무손실 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 격리 | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 도구별 토글 및 메타데이터 오버라이드가 가능한 격리된 Namespace/Workspace | 워크스페이스 분할 세분화 수준에 의존 | 코딩 워크스페이스에서 `cua-driver`를 격리할 수는 있으나 GUI 워크스페이스 내부에서는 63개 도구가 전부 로드됨; Docker/DB 필요; 유지보수 지연 보고 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 응답 본문 | MIT; Python(`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 절감 0%**(`63,122` 토큰 첫 턴 세금 그대로 유지); JSON AX 요소 배열 조회 시 1계층 폴더 하단에 적층해야 효과적 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`) | `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 상한 + `token-autopsy` | `cua-driver` **`99.4%`**(`63,122 → 387`); 5개 서버 기준선 **`99.6%`**(`99,331 → 387`) | **`stdio` 전용**(Web UI, HTTP, OAuth 미지원); Python `>=3.11` 필수; `since: "latest"`/`query` 미사용 시 초대형 AX 덤프가 `16KB` 하드 상한에서 절단됨 |

---

## 60초 CLI 자체 진단 및 시나리오별 도입 가이드

현재 워크스테이션이 `cua-driver`에서 `63,122` 토큰을 지불하는지 `41,836` 토큰을 지불하는지 오프라인으로 확인하고 2계층 트리 덤프 누수를 점검하세요.

```bash
# 1. 라이브 stdio 스키마 무게 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 비용 귀속 분석 (Turn-1 스키마 vs AX 트리 재전송)
uvx hardfence autopsy --days 7

# 3. cua-driver의 63개 도구를 387 토큰/턴으로 폴딩 (즉시 복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 시나리오별 결정 가이드
1. **브라우저 전용 작업(네이티브 macOS Finder, DaVinci 또는 시스템 대화상자 불필요):** `cua-driver`의 `63`개 OS 표면을 로드하는 대신 [Playwright MCP](../tools/playwright.md)(`25`개 도구 / `6,049` 토큰) 또는 [Chrome DevTools MCP](../tools/chrome-devtools.md)(`33`개 도구 / `9,165` 토큰)를 우선 사용하세요.
2. **Cursor, Codex CLI, Antigravity, Claude Code에서 네이티브 GUI 자동화:** 반드시 **`hardfence mcp-diet`**(`63,122 → 387` 토큰/턴, **`-99.4%`**) 또는 **`mcp-compressor`**로 `cua-driver mcp`를 감싸고, 호출 규칙에 `since: "latest"`, `query`, `tree_format: "markdown"`, `screenshot_out_file` 사용을 고정하세요.
3. **Claude Code 단독 환경:** 별도 미들웨어 없이 **Anthropic Tool Search(`defer_loading: true`)**를 활용하세요.
4. **`kill_app` / `run_script` 실행 전 승인이 필요한 고보안 공용 호스트:** **`mcpproxy-go`**(`call_tool_destructive` 게이트) 또는 **MetaMCP**의 도구별 토글을 적용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `cua-driver mcp`는 `stdio` `tools/list`에서 63,122 원본 토큰을 보고하는데 Antigravity 캐시 스냅샷은 41,836 토큰만 표시하나요?
라이브 `cua-driver mcp`는 `63`개 도구 전체에 걸쳐 완전한 MCP 메타데이터를 방출합니다. 여기에는 `outputSchema`(`34/63`개 도구, `16,089` 토큰), `annotations`(`1,728` 토큰), `risk` 객체(`1,629` 토큰), `capabilities`(`817` 토큰), `deprecated`(`3/63`개 도구, `142` 토큰), 그리고 JSON 키/프레이밍 및 `inputSchema`→`parameters` 정규화 차이(`881` 토큰, 주요 4개 블록 외 합계 `1,023` 토큰, 총 차액 `21,286` 토큰)가 포함됩니다. Antigravity는 캐시를 정규화할 때(`name`, `description`, `parameters`) 이러한 비핵심 필드를 제거해 `41,836` 토큰으로 저장하는 반면, 서버 원본 카탈로그를 그대로 전달하는 `stdio` 클라이언트는 `63,122` 토큰을 전부 부담합니다.

### 2. 왜 `get_window_state` 하나만 3,995 토큰이며 `hardfence mcp-diet`는 `cua-driver`에서 얼마나 절감하나요?
`get_window_state`에는 `20`개의 입력 파라미터(`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements` 등), `996` 토큰의 설명용 `description` 산문, `1,120` 토큰의 `outputSchema`가 집약되어 있어 단일 도구가 `gbrain`의 전체 `9`개 도구(`3,471` 토큰)보다 무겁습니다. `hardfence mcp-diet` 뒤에 `cua-driver`를 폴딩하면 `63`개 도구 전체가 `387` 토큰짜리 `mcp_discover` + `mcp_invoke` 마이크로커널로 대체됩니다(**`-99.4%`**).

### 3. `since: "latest"`, `query`, `screenshot_out_file`은 네이티브 GUI 자동화 중 2계층 컨텍스트 폭발을 어떻게 막아주나요?
`since: "latest"`를 전달하면 매 턴 250개 이상의 노드를 다시 보내는 대신 이전 `get_window_state` 스냅샷 이후 변경된 UI 요소만 반환하며, `query`는 직렬화 전 부분 문자열로 트리를 필터링하고, `screenshot_out_file`(시각 검사가 불필요할 때는 `include_screenshot: false` 유지)은 Base64 이미지 토큰이 대화 기록에 주입되는 것을 원천 차단합니다.

### 4. 언제 `cua-driver`(63,122 토큰) 대신 `playwright`(6,049 토큰)나 `chrome-devtools`(9,165 토큰)를 써야 하나요?
결정론적 헤드리스 웹 테스트나 폼 자동화에는 [Playwright MCP](../tools/playwright.md)를, 실시간 브라우저 DOM/CSS/콘솔/네트워크 디버깅에는 [Chrome DevTools MCP](../tools/chrome-devtools.md)를 사용하세요. 초기 토큰이 `85%–90%` 적게 들고 OS 창 포커스 없이 안정적인 DOM 셀렉터를 제공합니다. `cua-driver`는 브라우저 전용 API가 닿지 않는 네이티브 macOS 데스크톱 앱, 시스템 파일 선택기, 하이브리드 GUI 워크플로우에만 투입하는 것이 효율적입니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- [브라우저, 개발 및 클라우드 인프라 MCP 토큰 비교](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP 토큰 벤치마크](../tools/playwright.md)(`25`개 도구 = `6,049` 토큰/턴)
- [Chrome DevTools MCP 토큰 벤치마크](../tools/chrome-devtools.md)(`33`개 도구 = `9,165` 토큰/턴)
- [Filesystem MCP 토큰 벤치마크](../tools/filesystem.md)(`16`개 도구 = `5,769` 토큰/턴)
