**언어:** [English](../../en/tools/linear.md) | [简体中文](../../zh-CN/tools/linear.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Linear MCP 토큰 비용 벤치마크: 198개 도구가 턴 당 77,477 토큰을 태우는 이유와 99.5% 절감 방법

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

AI 코딩 에이전트를 Linear에 직접 연결하면 스프린트 분류, 이슈 세분화, 릴리스 추적, 엔지니어링 문서 업데이트가 닫힌 루프 워크플로로 전환됩니다. 하지만 팀이 인기 서버인 `@tacticlaunch/mcp-linear`를 Claude Code, Cursor, Codex CLI 또는 Antigravity에 연결하자마자 두 가지 뼈아픈 현실에 부딪힙니다. **이슈를 단 하나도 조회하기 전부터 매 대화 턴이 `77,477` 토큰의 정적 `tools/list` 스키마 오버헤드로 시작되며**, Cursor의 `40`개 도구 상한이나 OpenAI/VS Code의 `128`개 함수 상한처럼 엄격한 도구 수 제한이 있는 클라이언트는 카탈로그를 거부하거나 조용히 잘라냅니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `로컬 워크스테이션 실측` (`local_measured`)
- **검증 근거 (`evidence_ref`):** 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `LINEAR_API_TOKEN=... npx -y @tacticlaunch/mcp-linear`
- **결정론적 토큰 계산식:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (본 매트릭스의 모든 벤치마크에 동일 적용)
- **서버 변형 참고:** 아래 측정치는 `@tacticlaunch/mcp-linear`(`198`개 도구) 기준입니다. 더 가볍거나 호스팅된 대안은 점유량이 크게 다릅니다. [`jerhadf/linear-mcp-server`](https://github.com/jerhadf/linear-mcp-server)는 핵심 이슈 도구 `5`개만 노출하며, Linear의 공식 호스팅 MCP는 `https://mcp.linear.app/mcp`에서 원격 HTTP로 실행됩니다.

| 지표 | 수치 | 비고 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **198** | Cursor `40`개 도구 상한(`4.95배`) 및 OpenAI/VS Code `128`개 상한(`1.55배`) 초과 |
| **원본 스키마 무게 (`raw_tokens`)** | **77,477** 토큰/턴 | 사용자 입력 전 Turn 1에 `583,744`바이트 원본 UTF-8 JSON 전송 |
| **평균 무게 (`avg_tokens_per_tool`)** | **391** 토큰/도구 | 도구 설명문보다 응답 스키마가 무게를 견인 |
| **경량화 무게 (`minified_tokens`)** | **29,473** 토큰/턴 | `minify_tool_schema()` 적용 시 `-62.0%`, 그러나 여전히 `tools/list`에 `198`개 도구 노출 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-99.5%** | `77,477 -> 387` 토큰/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | `outputSchema` 단독으로 원본 무게의 `50.3%` 차지 |

`77,477` 토큰/턴의 규모를 가늠해 보면, 참조용 5개 서버 크리에이티브/개발 워크스테이션(`davinci-resolve` `37`개 도구 / `39,780` 토큰, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471`)에서는 5개 서버 전체가 **총 193개 도구 = 99,331 토큰/턴**(폴딩 후 `387` 토큰/턴, `-99.6%`)입니다. `@tacticlaunch/mcp-linear` 하나만 마운트해도 **5개 서버 전체 예산의 78%**를 소비하며, 단독 측정한 `comfy-mcp` 서버(`39`개 도구 ≈ `19,341` 토큰/턴)의 `4배`에 달합니다.

---

## 왜 Linear는 턴 당 77,477 토큰을 태울까: 2계층 비용 분해

### 1계층: `tools/list` 스키마 비대화와 메타데이터 중복

`@tacticlaunch/mcp-linear`의 원본 `tools/list` 페이로드를 검사하면 흔치 않은 원인이 드러납니다. 대부분의 비대한 MCP 서버는 여러 문단에 걸친 프롬프트 엔지니어링 docstring 때문이지만, `@tacticlaunch/mcp-linear`에서는 198개 도구 전체의 도구 설명을 합쳐도 **2,749 토큰**(도구 당 약 14 토큰)에 불과합니다. 진짜 `77,477` 토큰 폭발은 세 가지 구조적 원인에서 나옵니다.

1. **`198/198`개 도구 전부의 `outputSchema` (`38,938` 토큰 — 원본 무게의 `50.3%`):** 표준 LLM 도구 호출 루프는 주로 인자를 채우기 위해 `inputSchema`만 참조함에도, 모든 도구가 중첩 반환 객체, 상태 필드, 타임스탬프 래퍼를 묘사하는 방대한 JSON `outputSchema`를 선언합니다.
2. **`198/198`개 도구 전부의 `annotations` (`5,435` 토큰 — 원본 무게의 `7.0%`):** 모든 도구가 `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` 블록을 반복합니다. 둘을 합쳐 `outputSchema` + `annotations`만으로 입력 파라미터 정의 전에 **44,373 토큰(`57.3%`)**을 소비합니다.
3. **19개 이상 도메인 확산 및 깊은 필터 트리 (`24`개 이상 관리 표면):** 카탈로그는 `Issue`(`33`개 도구), `Project`(`18`), `Customer`(`14`), `Document`(`13`), `Initiative`(`13`), `Team`(`12`), `OAuth`(`10`, `linear_createManagedOAuthApplication` 및 시크릿 로테이션 엔드포인트 포함), `Cycle`(`7`), `Webhook`(`6`), `Roadmap`(`5`), `Release` / `ReleasePipeline`, `AuditEvents`까지 망라합니다. 대부분의 코딩 세션은 4–6개의 이슈/댓글 도구만 건드리지만 매 턴 OAuth 애플리케이션 관리와 고객 등급 CRUD까지 부담합니다.

#### `@tacticlaunch/mcp-linear` 가장 무거운 상위 5개 도구

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 주요 구조적 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `linear_searchIssues` | **2,098** | **731** | 7방향 `dates` 객체(`due`, `created`, `updated`, `started`, `completed`, `autoClosed`, `triaged`) 각각에 `{after, before, on}` 하위 스키마를 반복 내장한 `7,305`바이트 스키마 |
| 2 | `linear_updateDocument` | **1,134** | **455** | 전체 `outputSchema` 미러 + 다중 필드 문서 메타데이터 및 Markdown 본문 파라미터 |
| 3 | `linear_createManagedOAuthApplication` | **1,016** | **556** | 관리형 OAuth 스코프 배열, 콜백 URI 검증, 장황한 출력 계약 |
| 4 | `linear_createDocument` | **971** | **380** | 중첩된 프로젝트/이니셔티브/팀 연결 필드 + 전체 문서 `outputSchema` |
| 5 | `linear_getDocuments` | **920** | **301** | 페이지네이션, 필터 술어, 중첩 문서 목록 `outputSchema` |

왜 제공자의 **Prompt Caching**이 이 비용을 지워주지 못할까요? 캐싱이 빠른 연속 턴을 할인해 주긴 하지만, 엔지니어링 워크플로는 브랜치 전환, CI 실행 또는 로컬 테스트 대기(5분 캐시 TTL 초과), 서브에이전트 생성(각각 `77,477` 토큰 프리픽스를 콜드 스타트), 컨텍스트 컴팩션 도달 등으로 5분 TTL을 반복해서 깨뜨려 캐시 미적용 입력이나 캐시 쓰기 과금을 유발합니다. 게다가 `198`개 활성 도구 스키마가 모델의 주의력 창 안에 남아 파라미터 정확도를 떨어뜨리고 클라이언트 상한(Cursor `40`, OpenAI/VS Code `128`)을 초과합니다.

### 2계층: `tools/call` 응답 눈덩이 효과

에이전트가 이슈나 문서를 조회하는 순간 **2계층**이 작동합니다. 제한 없는 `linear_searchIssues`, `linear_getIssues`, `linear_getProjectIssues`, `linear_getDocuments` 호출은 전체 Markdown 설명, 중첩된 담당자/생성자 객체, 상태 메타데이터, 라벨 배열, 댓글 이력이 모두 담긴 GraphQL 기반 JSON 배열을 반환합니다. 메시지 기록에 추가된 모든 페이로드는 컴팩션 전까지 **이후 매 턴마다 재전송**됩니다. 단 3번의 간단한 분류 호출(`searchIssues` -> `getIssueById` -> `getComments`)만으로도 `15,000–40,000` 토큰의 끈적한 대화 기록이 쌓입니다.

---

## 6대 MCP 토큰 절감 도구 공정 비교

적절한 완화책 선택은 MCP 클라이언트 조합, 전송 방식(`stdio` vs 호스팅 HTTP), 그리고 1계층 스키마와 2계층 JSON 페이로드 중 무엇이 청구서를 지배하는지에 달려 있습니다.

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | 서버 측 Anthropic API / Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속(Cursor, Codex CLI, Antigravity 미지원); 2계층 응답 압축 없음 |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 단계별 압축 + 옵션 `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 네이티브 Rust/PyO3/napi-rs 바이너리 의존성 필요; 오프라인 비-MCP 세션 과금 감사나 캐시 붕괴 포렌식 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 초기 BM25 절감(`40`/`128` 상한 우회) | 상시 실행 데몬 + 격리 승인 워크플로가 운영 부담 추가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글과 통합 엔드포인트를 갖춘 Namespace/Workspace로 서버 격리 | 수동 분할/토글에 의존 | Docker/Node.js + DB 필요; 워크스페이스 내부 턴 당 자동 BM25 폴딩 없음; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 호출 간 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마를 폴딩하지 않음**(1계층 폴더와 적층하지 않으면 198개 Linear 도구와 `77,477` 토큰이 그대로 선로드됨) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` Okapi BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | Linear **99.5%**(`77,477 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(Web UI, Streamable HTTP, `mcp.linear.app/mcp`용 OAuth 프록시 미지원); **Python >=3.11** 필수; Terse 무손실 직렬화 대신 **`16KB`(`16,384 B`) 하드 절단** |

### Linear에서 대안 도구가 `hardfence`보다 나은 경우

전송 방식과 기능 경계를 실용적으로 판단해야 합니다.
- 팀이 로컬 `stdio`(`npx @tacticlaunch/mcp-linear`) 대신 Linear의 **공식 호스팅 HTTP MCP(`https://mcp.linear.app/mcp`)**에 OAuth로 연결한다면, `mcp-diet`는 엄격히 `stdio` 전용이므로 `hardfence`가 이를 프록시할 수 없습니다. 이 경우 **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, 또는 Claude 전용이라면 **Anthropic `defer_loading`**을 사용하세요.
- `@tacticlaunch/mcp-linear`를 `stdio`로 유지하면서 `16KB`에서 잘리면 끝부분 이슈를 놓치는 무거운 `linear_searchIssues` 쿼리를 실행한다면, **1계층 폴더(`mcp-diet` 또는 `mcp-compressor`) 아래에 Terse를 적층**해 반복되는 이슈 JSON 키를 `40%–80%+` 무손실 압축하세요.

---

## 60초 CLI 자체 진단 및 도입 가이드

설정을 바꾸기 전에 라이브 MCP 구성을 오프라인으로 먼저 측정하세요.

```bash
# 1. 설정된 로컬 stdio MCP 서버의 읽기 전용 감사 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 소모량 귀속 분석 (스키마 vs 도구 페이로드 vs 캐시 절벽)
uvx hardfence autopsy --days 7
```

**실전 Linear 도입 플레이북:**
1. **기본적인 이슈 조회/생성/댓글만 필요하다면:** 198개 도구의 `@tacticlaunch/mcp-linear` 대신 5개 도구의 `jerhadf/linear-mcp-server`로 전환하거나, **MetaMCP**의 도구별 토글로 미사용 관리 도메인(OAuth/Customer/Initiative)을 비활성화하세요.
2. **Cursor나 OpenAI/VS Code(`40` / `128` 상한) 안에서 전체 198개 도구 표면이 필요하다면:** `@tacticlaunch/mcp-linear`를 **`hardfence mcp-diet`**, **`mcpproxy-go`** 또는 **`mcp-compressor`** 뒤로 감싸 `198`개 도구(`77,477` 토큰)를 `2`개의 검색/호출 도구(`mcp-diet` 기준 `387` 토큰, `-99.5%`)로 축소하세요.
3. **Linear 호스팅 HTTP/OAuth 엔드포인트 (`mcp.linear.app/mcp`) 사용 중:** **`mcp-compressor`** 또는 **`mcpproxy-go`**(Claude Code에서는 **`defer_loading: true`**)를 선택하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 Linear MCP는 Cursor의 40개 도구 제한과 OpenAI의 128개 함수 제한에 걸리나요?
`@tacticlaunch/mcp-linear`는 `19+`개 제품 도메인(이슈·사이클부터 관리형 OAuth 애플리케이션, 고객 요청까지)에 걸쳐 `198`개 고유 도구를 등록합니다. 이는 Cursor의 `40`개 도구 천장의 거의 `5배`이며 OpenAI/VS Code의 `128`개 함수 제한보다 `70`개나 많습니다. BM25 지연 프록시(`hardfence mcp-diet`, `mcpproxy-go`, `mcp-compressor`)로 서버를 감싸면 클라이언트에는 `2–5`개 메타 도구만 노출되어 이 하드 제한을 깔끔하게 우회합니다.

### 2. 왜 `outputSchema`가 Linear MCP 토큰 무게의 절반 이상을 차지하나요?
`@tacticlaunch/mcp-linear` 로컬 프로브에서 `198/198`개 도구 전부가 총 `38,938` 토큰(전체 `77,477` 토큰 페이로드의 `50.3%`)에 달하는 전체 JSON `outputSchema` 정의를 포함하며, 추가로 `annotations`가 `5,435` 토큰(`7.0%`)을 차지합니다. 표준 MCP 도구 호출은 인자 검증에 `inputSchema`만 사용하므로 `minify_tool_schema()`로 `outputSchema`와 `annotations`를 제거하면 62%(`77,477 -> 29,473`)가 줄어들며, 남은 `29k` 턴 당 세금까지 없애려면 `198`개 도구 전부를 `mcp_discover` + `mcp_invoke`(`387` 토큰) 뒤로 폴딩해야 합니다.

### 3. `jerhadf/linear-mcp-server`나 공식 `https://mcp.linear.app/mcp`도 77,477 토큰을 소모하나요?
아니요. `77,477` 토큰 수치는 로컬에서 프로빙한 `@tacticlaunch/mcp-linear`(`198`개 도구)에 해당합니다. `jerhadf/linear-mcp-server`는 핵심 도구 `5`개만 노출하며, `https://mcp.linear.app/mcp`의 Linear 공식 서버는 더 좁은 공식 도구 표면을 가진 원격 Streamable HTTP를 사용합니다. 정확한 변형별 수치는 항상 본인 설정에서 `uvx hardfence mcp-audit`를 실행해 확인하세요.

### 4. Linear의 공식 호스팅 HTTP MCP에도 `hardfence`를 쓸 수 있나요?
현재로서는 직접 사용할 수 없습니다. `hardfence`의 `mcp-diet` 프록시는 `stdio` 전용이며 로컬 명령 실행(`npx -y @tacticlaunch/mcp-linear`)이 가능한 Python `>=3.11` 환경이 필요합니다. `https://mcp.linear.app/mcp` 같은 원격 HTTP/OAuth 엔드포인트에는 Atlassian Labs `mcp-compressor`, `mcpproxy-go`, 또는 Anthropic 네이티브 `defer_loading`을 사용하세요.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [Jira MCP (`22,490` 토큰)](../tools/jira.md) · [GitHub MCP](../tools/github.md) · [Sentry MCP](../tools/sentry.md)
