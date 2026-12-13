**언어:** [English](../../en/tools/sentry.md) | [简体中文](../../zh-CN/tools/sentry.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Sentry MCP 토큰 비용 벤치마크: 79개 도구가 턴 당 90,743 토큰을 태우는 이유(51.1%가 `outputSchema`)

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

Sentry를 Claude Code, Cursor, Codex CLI 또는 Antigravity에 연결하면 에이전트가 저장소 코드 옆에서 바로 프로덕션 스택트레이스, 트레이스 스팬, 경보 규칙, Seer AI 인사이트를 끌어올 수 있습니다. 그러나 [`@sentry/mcp-server`](https://github.com/getsentry/sentry-mcp)에 대한 라이브 로컬 `stdio` 프로브 결과는 50개 도구 벤치마크 전체를 통틀어 가장 가파른 토큰 충격을 보여줍니다. **단 `79`개 도구가 매 턴 `90,743` 토큰(도구 당 평균 `1,149` 토큰)을 소모합니다**.

이는 **Sentry MCP 서버 단 1개가 5개 서버 프로덕션 워크스테이션 전체**(`davinci-resolve`, `libtv`, `chrome-devtools`, `editroom`, `gbrain` 합계 `193`개 도구 = `99,331` 토큰/턴)**와 맞먹는 토큰을 먹어 치우며**, `comfy-mcp`(`39`개 도구 ≈ `19,341` 토큰/턴)의 **`4.69배`**에 달한다는 뜻입니다. 더 놀라운 사실은 **Sentry `90,743` 토큰의 절반 이상(`46,344` 토큰, 즉 `51.1%`)이 `79`개 중 `72`개 도구에 붙은 `outputSchema` 반환 타입 정의에서 발생**하며, 단일 도구 `get_issue_details` 하나만으로도 `outputSchema`가 **`4,837` 토큰**을 차지한다는 점입니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `로컬 워크스테이션 실측` (`local_measured`)
- **검증 근거 (`evidence_ref`):** 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `npx -y @sentry/mcp-server --access-token=sntrys_dummy`
- **결정론적 토큰 계산식:** 압축 UTF-8 JSON 기준 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (본 매트릭스 50개 도구 전체 동일)
- **클라이언트 상한 참고:** `79`개 도구 자체만으로도 Git, 파일시스템, 브라우저 서버를 추가하기 전에 이미 **Cursor의 `40`개 도구 상한(`1.98배`)**을 초과합니다.

| 지표 | 수치 | 엔지니어링 영향 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **79** | 단독으로도 Cursor `40`개 도구 천장의 약 `2배` |
| **원본 스키마 무게 (`raw_tokens`)** | **90,743** 토큰/턴 | Turn 1에 `292,632`바이트 압축 JSON (200k 컨텍스트 창의 `~45%`) |
| **평균 무게 (`avg_tokens_per_tool`)** | **1,149** 토큰/도구 | `davinci-resolve`(`1,075` 토큰, 도구 당 평균)보다도 도구 당 밀도가 높음 |
| **경량화 무게 (`minified_tokens`)** | **29,804** 토큰/턴 | `minify_tool_schema()`로 `outputSchema` 및 메타데이터 제거 시 **-67.2%** — 그러나 `29.8k`는 여전히 너무 무거움 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-99.6%** | `90,743 -> 387` 토큰/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `72/79`개 도구의 `outputSchema`가 `46,344` 토큰(`51.1%`) 차지 |

참조용 5개 서버 워크스테이션(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 → 폴딩 후 `387` 토큰/턴, `-99.6%`**) 옆에 세우면 Sentry(`90,743` 토큰)는 서버 1개만으로 **5개 서버 기준선 전체의 `91.4%`**에 도달합니다.

---

## 왜 Sentry MCP는 턴 당 90,743 토큰을 태울까: `outputSchema` 폭발 및 2계층 덤프

### 1계층: `outputSchema`(`51.1%`) + 깊이 6단계 규칙 및 모니터 입력

`@sentry/mcp-server`의 `90,743` 원본 토큰을 최상위 JSON 키별로 분해하면 정확한 근본 원인이 드러납니다.

- **`outputSchema`: `46,344` 토큰 (`51.1%`)** (`79`개 중 **72개 도구**) — Sentry API 응답 객체(`issue`, `event`, `seer`, `replays`, `suspectCommit`, `sideQuests` 등)를 그대로 비추는 방대한 JSON Schema 미러.
- **`inputSchema`: `34,148` 토큰 (`37.6%`)** (`79`개 도구 합산) — 깊이 5/6단계 경보 규칙, 메트릭 모니터, 트레이스 검색 스키마가 주도.
- **`description`: `5,648` 토큰 (`6.2%`)** (`~71` 토큰/도구).
- **`annotations`: `1,710` 토큰 (`1.9%`)**, **`title`: `422` 토큰**, **`name`: `408` 토큰**, **`_meta`: `62` 토큰** (2개 도구).

`minify_tool_schema()`는 `inputSchema` 계약을 `100%` 유지한 채 `outputSchema`, `annotations`, `title`, `_meta`, `$schema` 메타데이터를 벗겨내므로 경량화만으로 Sentry를 **-67.2%**(`90,743 -> 29,804` 토큰) 줄입니다. 하지만 **`79`개 도구의 `29,804` 토큰은 여전히 매 턴 200k 창의 약 15%를 태우며** Cursor의 40개 제한을 위반합니다. BM25 지연 폴딩(`hardfence mcp-diet` → `387` 토큰/턴, `-99.6%`)만이 `outputSchema` 무게와 `29.8k` `inputSchema` 카탈로그를 동시에 소멸시킬 수 있습니다.

#### `@sentry/mcp-server` 가장 무거운 상위 5+ 도구 (`top_heavy_tools`)

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 비대화 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `get_issue_details` | **5,295** | **308** | `inputSchema`는 `321` 토큰뿐인데 **`outputSchema` 단독으로 `4,837` 토큰(`91.3%`, `16,322`자)** 차지(11개 중첩 반환 객체 `issue`, `relatedIssues`, `event`, `seer`, `codeLocation`, `suspectCommit`, `replays`, `externalIssues`, `aiConversations`, `suggestedActions`, `sideQuests`) |
| 2 | `get_alert_rule` | **2,966** | **279** | `outputSchema` = `2,513` 토큰 vs `inputSchema` = `333` 토큰 |
| 3 | `get_issue_activity` | **2,304** | **257** | `outputSchema` = `1,957` 토큰 vs `inputSchema` = `258` 토큰 |
| 4 | `get_agent_conversation_details` | **2,209** | **332** | `outputSchema` = `1,705` 토큰 vs `inputSchema` = `345` 토큰 |
| 5 | `update_alert_rule` | **2,207** | **1,033** | **이중 비대화**: 깊이 6단계 `inputSchema`(`1,241` 토큰: `triggers`, `actionFilters`, `addProjectSlugs` 등) **+** `outputSchema`(`786` 토큰) |

상위 5개 바로 뒤에도 `~2,000` 토큰급 도구 5개가 줄지어 있습니다: `get_replay_details`(`2,084` 원본 / `451` 경량화), `search_traces`(`2,058` / `694`, 깊이 5), `create_alert_rule`(`2,003` / `809`, 깊이 6), `update_metric_monitor`(`1,977` / `954`, 깊이 6), `create_metric_monitor`(`1,956` / `923`, 깊이 6). 일반적인 버그 수정 루프에서 로컬 에러 재현이나 테스트 재실행으로 6분을 기다리면 5분 Prompt Cache TTL이 만료되므로, 1계층이 폴딩되지 않은 한 다음 프롬프트에서 `90,743` 토큰이 다시 과금됩니다.

### 2계층: 스택트레이스, 브레드크럼, 트레이스 및 리플레이 JSON 덤프

Sentry는 **2계층(`tools/call` 응답)**에서도 똑같이 치명적입니다. `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details`, `get_profile_details`로 실제 프로덕션 에러를 조회하면 깊게 중첩된 스택 프레임, 소스 컨텍스트 줄, 요청 헤더, 브레드크럼, Seer/스팬 트리가 반환됩니다. 일단 대화 기록에 추가되면 이 수 킬로바이트짜리 JSON 덤프는 컴팩션까지 매 코드 수정 턴마다 재전송됩니다.

---

## Sentry MCP 대상 6대 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속(Cursor 40개 제한이나 Codex CLI 지원 불가); 2계층 스택트레이스 압축 없음 |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 조절 가능한 압축 + `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 네이티브 Rust/PyO3/napi-rs 의존성 필요; 오프라인 세션 재전송 과금 감사나 캐시 붕괴 포렌식 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 BM25 절감(`40`개 상한 우회) | 상시 실행 데몬 + 격리 워크플로가 운영 부담 추가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글(예: 경보/메트릭 모니터 CRUD 숨김)이 있는 Namespace/Workspace | 수동 토글/분할에 의존 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부 턴 당 자동 BM25 폴딩 불가; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마를 폴딩하지 않음**—1계층 폴더 아래에 적층하지 않으면 Sentry의 `90,743` 토큰(`outputSchema` `46,344`)이 여전히 처음부터 로드됨 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | Sentry **99.6%**(`90,743 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(Sentry 원격 HTTP/OAuth `mcp.sentry.dev/mcp` 프록시 불가); **Python >=3.11** 필수; 무손실 JSON 인코딩 대신 **`16KB`(`16,384 B`) 하드 절단** |

### 원격 Sentry HTTP/OAuth (`mcp.sentry.dev`) vs 로컬 `stdio` (`@sentry/mcp-server`)

Sentry는 로컬 `stdio` 서버(`npx -y @sentry/mcp-server --access-token=...`)와 원격 호스팅 HTTP/OAuth MCP 서버(`https://mcp.sentry.dev/mcp`)를 모두 제공합니다. `hardfence mcp-diet`는 **현재 `stdio` 전용**이며 Streamable HTTP나 OAuth 플로우를 처리하지 않으므로, 원격 호스팅 Sentry 엔드포인트를 쓰는 팀은 **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, 또는 Claude 전용 환경이라면 **Anthropic `defer_loading`**을 써야 합니다. 반대로 로컬 `stdio` `@sentry/mcp-server`를 실행하는 팀은 외부 의존성 `0`개로 `hardfence mcp-diet`에서 `-99.6%` 1계층 압축(`90,743 -> 387` 토큰/턴)과 거대 스택트레이스/브레드크럼 덤프의 `16KB` 자동 절단을 얻을 수 있으며, `16KB`–`50KB` 미만의 반복 트레이스/이벤트 JSON 배열을 무손실 압축하고 싶다면 하단에 **Terse**를 적층할 수 있습니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

Sentry의 `outputSchema` 비대화가 주원인인지 2계층 스택트레이스 덤프가 주원인인지 감사하세요.

```bash
# 1. 활성 stdio MCP 스키마 오프라인 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 소모량 귀속 분석 (스키마 프리픽스 vs 트레이스/스택트레이스 재전송)
uvx hardfence autopsy --days 7
```

**실전 Sentry 도입 플레이북:**
1. **Cursor / Claude Code / Codex / Antigravity에서 로컬 `stdio` (`npx -y @sentry/mcp-server`) 사용:** **`hardfence mcp-diet`**로 감싸(`90,743 -> 387` 토큰/턴, `-99.6%`) `46,344` 토큰의 `outputSchema`를 전량 제거하고, Cursor `40`개 도구 상한을 우회하며, 폭주하는 트레이스 덤프를 `16KB`에서 제한하세요.
2. **Sentry 원격 호스팅 HTTP/OAuth MCP (`mcp.sentry.dev`) 사용:** **Atlassian Labs `mcp-compressor`** 또는 **`mcpproxy-go`**(Claude Code에서는 Anthropic `defer_loading: true` 가능)를 배포하세요.
3. **`16KB` 절단으로 필요한 프레임이 잘리면 안 되는 긴 다중 스팬 트레이스·이벤트 목록 조사:** 1계층 프록시 뒤에 **`Terse`**를 적층하거나, 2만 자 초과 복구 가능 응답을 지원하는 `mcp-compressor --shrinkfit`을 사용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `@sentry/mcp-server`는 79개 도구에 불과한데도 90,743 토큰(도구 당 평균 1,149 토큰 — 5개 서버 워크스테이션 전체와 맞먹는 수준)을 소모하나요?
라이브 `stdio` 프로브에서 **Sentry의 `90,743` 토큰 점유량 중 `46,344` 토큰(`51.1%`)이 `79`개 중 `72`개 도구에 포함된 `outputSchema` 정의에서 발생**했습니다. 예를 들어 `get_issue_details` 하나만 해도 원본 **`5,295` 토큰** 중 **`4,837` 토큰(`91.3%`)**이 11개 중첩 반환 객체(`issue`, `event`, `seer`, `replays`, `suspectCommit` 등)를 다루는 `outputSchema`이며, `inputSchema`는 `321` 토큰에 불과합니다.

### 2. 왜 `minify_tool_schema()`는 Sentry를 `90,743`에서 `29,804` 토큰(`-67.2%`)으로 줄이는데도 `29,804`가 여전히 너무 큰가요?
`minify_tool_schema()`는 `inputSchema`를 `100%` 보존하면서 `outputSchema`, `annotations`(`1,710` 토큰), `title`(`422` 토큰), `_meta` 및 중복 메타데이터를 제거해 즉시 `60,939` 토큰을 덜어냅니다. 하지만 여전히 `79`개 도구에 걸친 깊이 5/6단계 `inputSchema` 파라미터(`update_alert_rule` `1,033` 경량화 토큰, `update_metric_monitor` `954` 경량화 토큰) `29,804` 토큰이 매 턴 200k 창의 약 15%를 태우고 Cursor의 40개 제한을 넘깁니다. `mcp_discover` + `mcp_invoke`(`387` 토큰, `-99.6%`)로 폴딩해야 양쪽 Turn-1 비대화를 모두 제거할 수 있습니다.

### 3. Sentry 스택트레이스, 브레드크럼, 트레이스, 리플레이가 2계층 컨텍스트를 터뜨리는 것을 어떻게 막나요?
먼저 엄격한 필터나 limit 없이 `get_issue_details`, `get_event_stacktrace`, `get_issue_breadcrumbs`, `search_issue_events`, `get_trace_details`, `get_replay_details`를 무제한 호출하지 않도록 지시하세요. 둘째, `stdio` Sentry를 **`hardfence mcp-diet`**(페이지네이션 힌트와 함께 `16KB` / `16,384 B` 하드 상한 강제)나 **`mcp-compressor --shrinkfit`**(2만 자 초과 복구 가능 절단) 뒤에 감싸거나, **`Terse`**를 적층해 반복 JSON 스팬/프레임 배열을 `40%–80%+` 무손실 압축하세요.

### 4. Sentry MCP에서 언제 `mcp-compressor` / `mcpproxy-go`를 고르고 언제 `hardfence mcp-diet`를 고르나요?
Python `>=3.11` 환경에서 `@sentry/mcp-server`를 로컬 `stdio`로 실행하면서 외부 의존성 0개, 고정 `387` 토큰 폴딩(`-99.6%`), 오프라인 `token-autopsy` 과금 진단을 원한다면 **`hardfence mcp-diet`**를 선택하세요. `hardfence`는 현재 `stdio` 전용이므로 Sentry의 원격 호스팅 HTTP/OAuth MCP 엔드포인트(`mcp.sentry.dev`)에 연결할 때는 **`mcp-compressor`** 또는 **`mcpproxy-go`**를 선택해야 합니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [GitHub MCP (`48,589` 토큰)](../tools/github.md) · [Cloudflare MCP (`55,112` 토큰)](../tools/cloudflare.md) · [Linear MCP (`77,477` 토큰)](../tools/linear.md)
