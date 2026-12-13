**언어:** [English](../../en/tools/cloudflare.md) | [简体中文](../../zh-CN/tools/cloudflare.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) 토큰 소비 벤치마크: 172개 도구, 스키마 주도 비대화 및 Code Mode 진화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, GitHub 링크를 기준으로 공정하게 평가합니다. `hardfence` 자체의 제약으로, 현재 엄격히 `stdio` 전용(Web GUI, 원격 Streamable HTTP, OAuth 프록시 미지원)이며 Python `>=3.11`이 필요하고 무손실 JSON 직렬화 대신 `16KB`(`16,384`바이트) 하드 응답 절단 상한을 적용한다는 점을 투명하게 밝힙니다. 모든 스키마 점유량은 `uvx hardfence mcp-audit`로 오프라인 감사가 가능합니다.

> **데이터 출처 경계 — 공개 저장소 스키마 추출(`public_repo_extracted`):** 라이브 Cloudflare MCP 워커는 계정 토큰과 원격 OAuth 세션을 필요로 하므로, 본 벤치마크의 모든 지표는 업스트림 [`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare) 저장소의 커밋 `a21972e219289337731a066befb5c66886b9ce7b`(`apps/*/src/tools/*.tools.ts` + `apps/demo-day/src/demo-day.app.ts` + `packages/mcp-common/src/shared-tools/*.tools.ts`)에서 직접 추출해 `hardfence`의 결정론적 토큰 추정식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`으로 계산했습니다.

---

## 핵심 요약 및 벤치마크 스냅샷

[`cloudflare/mcp-server-cloudflare`](https://github.com/cloudflare/mcp-server-cloudflare)의 모든 도메인 워커를 합산하면, 전체 Cloudflare 스위트는 Workers, KV, R2, D1, DNS/Zones, Hyperdrive, Containers, Browser Rendering, Radar, DEX, AI Gateway, AutoRAG, Audit Logs, Logpush, GraphQL, URL Scanner에 걸친 **172개 도구**를 노출합니다.

이 **172개 도구 카탈로그는 턴 당 `55,112` 원본 토큰**(**도구 당 평균 `320` 토큰**)을 태워 **Cursor의 40개 도구 상한(4.3배)**과 **OpenAI/VS Code의 128개 도구 제한(1.34배)**을 모두 초과합니다. 결정적으로 Cloudflare의 비대화는 수다스러운 docstring이 주범이 **아닙니다**. `get_http_data`는 설명이 **29자**뿐인데도 깊은 중첩 배열 스키마, 카탈로그 전반의 **`584`개 enum 항목**(단일 enum 최대 `47`개 항목), 그리고 중복된 Zod 생성 스키마 메타데이터 때문에 **`1,496` 원본 토큰**을 소모합니다.

| 지표 | 수치 | 비고 |
|---|---:|---|
| **데이터 출처** | `공개 저장소 스키마 추출` | `cloudflare/mcp-server-cloudflare` @ `a21972e219289337731a066befb5c66886b9ce7b` |
| **노출 도구 수(`tools/list`)** | `172` | 모든 도메인 워커 앱 + 공용 도구 합산 |
| **원본 초기 스키마 세금** | `55,112` 토큰/턴 | 40개 도구(Cursor) 및 128개 도구(OpenAI / VS Code) 상한 돌파 |
| **도구 당 평균 토큰(`avg_tokens_per_tool`)** | `320` 토큰 | 중첩 배열, 584개 enum 항목 및 중복 루트 설명으로 상승 |
| **경량화 스키마 토큰(`minified_tokens`)** | `30,560` 토큰 | `-44.5%`, 그러나 여전히 172개 도구 및 >30k 토큰/턴 유지 |
| **폴딩 프록시 토큰(`hardfence mcp-diet`)** | `387` 토큰/턴 | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (**`-99.3%`**) |
| **감지된 비대화 태그(`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 29자 설명조차 ~1,500 토큰에 도달 |

워크스테이션 맥락에서 5개 서버 참조 테스트베드(`davinci-resolve` `37`/`39,780`, `libtv` `70`/`38,413`, `chrome-devtools` `33`/`9,165`, `editroom` `44`/`8,502`, `gbrain` `9`/`3,471`)는 **`193`개 도구 = `99,331` 토큰/턴**에서 **`387` 토큰/턴(`-99.6%`)**으로 폴딩되었습니다. 전체 `cloudflare/mcp-server-cloudflare` 스위트 하나만으로도 그 5개 서버 스택의 절반 이상을 차지하며, 주목할 점은 Cloudflare 자체도 API 접근을 **2개 도구 Code Mode 파사드**로 접는 새 [`cloudflare/mcp`](https://github.com/cloudflare/mcp) 서버를 도입해 이 확장 한계를 인정했다는 사실입니다.

---

## 아키텍처, Code Mode 맥락 및 `top_heavy_tools` 상세 분석

`cloudflare/mcp-server-cloudflare`에서 가장 무거운 상위 5개 도구는 왜 짧은 설명이 더 이상 가벼운 스키마를 보장하지 못하는지 잘 보여줍니다.

| 도구명 | 원본 토큰 | 경량화 후 토큰 | 경량화 증감 | 설명 길이 | 주요 비대화 메커니즘 |
|---|---:|---:|---:|---:|---|
| `query_worker_observability` | `1,997` | `745` | `-62.7%` | `1,597`자 | ClickHouse 스타일 JSON 쿼리 예시 + 깊은 `query` 스키마 |
| `get_bots_data` | `1,506` | `694` | `-53.9%` | `148`자 | 13개 중첩 필터 배열(`bot*`, `asn`, `dimension`) + 거대 enum |
| `get_http_data` | `1,496` | `558` | `-62.7%` | **`29`자** | 9개 속성에 걸친 깊은 배열/객체 파라미터 트리 + enum 목록 |
| `get_netflows_data` | `1,477` | `503` | `-65.9%` | `151`자 | 11개 중첩 Radar 파라미터(`product`, `normalization`, `dimension` 등) |
| `observability_keys` | `1,385` | `486` | `-64.9%` | `344`자 | 중첩된 `keysQuery` 객체 + 필터/키셋 enum 정의 |

추출된 TypeScript/Zod 스키마를 검사하면 네 가지 구체적인 비대화 원인이 드러납니다.

1. **장황한 산문 없는 구조적 스키마 비대화:** `get_http_data`는 파라미터 트리가 깊으면 간결한 도구 요약으로도 토큰을 아끼지 못한다는 증거입니다. 단 `29`자짜리 설명만으로 9개의 배열 및 enum 속성(`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`)이 정의를 `1,496` 원본 토큰(`558` 경량화)까지 부풀립니다. 카탈로그 전체에서 enum은 **`584`개 항목**(단일 enum 최대 길이 **`47`**)을 차지하며, Radar 엔드포인트는 17–34개 도구 전반에 동일한 위치 파라미터 설명을 반복 복사합니다.
2. **46개의 중복 루트 `inputSchema.description` 문자열:** **172개 도구 중 46개**(`auditlogs_by_account_id`, `search`, `ai_search` 등)에서 루트 `inputSchema.description`이 마지막 속성의 설명(예: `"Pagination cursor for fetching the next set of results."` 또는 `"Query to search for. Can be a URL, a title, or a snippet."`)을 토씨 하나 안 틀리고 중복 기재하여, 동일한 JSON 객체 안에서 똑같은 텍스트에 두 번 과금합니다.
3. **도구 수 상한과 경량화의 한계:** `minify_tool_schema()`를 돌리면 `55,112 → 30,560` 토큰(`-44.5%`)으로 줄지만 여전히 `tools/list`에 **172개 도구**와 Turn 1마다 **30,500+ 토큰**이 남습니다. Cursor(`40`개 도구)도 OpenAI/VS Code(`128`개 도구)도 디스커버리 프록시, 워커별 분리, 또는 Cloudflare의 새 2-도구 Code Mode 서버 없이는 분할되지 않은 전체 스위트를 등록조차 할 수 없습니다.
4. **왜 `cloudflare/mcp`가 2-도구 Code Mode로 이동했는가:** Cloudflare의 새 `cloudflare/mcp` 아키텍처는 1계층 프록시 폴딩과 정확히 같은 통찰에 수렴합니다. 매 프롬프트 프리픽스에 172개 엔드포인트 스키마를 덤프하는 대신, 작고 고정된 도구 표면(Code Mode의 `search` + `execute`, `387` 토큰/턴의 `mcp_discover` + `mcp_invoke`와 유사)만 노출하는 것입니다.

---

## 2계층 비용 메커니즘: Radar Enum vs HAR 및 HTML 페이로드

### 1계층: 다중 워커 확산과 캐시 미스 승수
팀들은 보통 Cloudflare 워커를 [AWS MCP](../tools/aws.md), [Azure MCP](../tools/azure.md) 또는 [Docker MCP](../tools/docker.md)와 짝지어 씁니다. `cloudflare/mcp-server-cloudflare` 앱의 일부(Workers + Browser Rendering + Radar + Audit Logs)만 마운트해도 순식간에 40+개 도구와 15k–30k 토큰을 넘깁니다. Workers 빌드, DNS 전파 확인, Browser Rendering 크롤링을 기다리며 5분만 멈추면 프롬프트 캐시가 만료되어 다음 턴에 초기 스키마 블록 전체가 재과금됩니다.

### 2계층: `tools/call` 페이로드 눈덩이 (`get_url_scan_har`, `auditlogs_by_account_id`, `query_worker_observability`)
에이전트가 Cloudflare의 관측성 또는 브라우저 도구를 호출하면 2계층이 1계층보다 훨씬 빠르게 컨텍스트를 폭파합니다.
- **Browser Rendering & URL Scanner:** `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `get_url_scan_har`는 한 번의 호출로 전체 DOM 트리, Base64 에셋, 전체 HTTP Archive(HAR) 트레이스를 쏟아내어 단숨에 수십~수백 킬로바이트를 넘깁니다.
- **Audit Logs & Worker Logs:** `auditlogs_by_account_id`는 호출 당 최대 **`1000`**개 레코드 `limit`을 허용하며, `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs`, `get_post`는 컴팩션 전까지 매 턴 재전송되는 거대한 JSON 로그 배열, 번들된 워커 스크립트, 전체 HTML 페이로드를 반환합니다.

---

## Cloudflare MCP 워크플로를 위한 6대 솔루션 공정 비교 매트릭스

| 솔루션 | 주요 타깃 | 라이선스 / 런타임 | 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | Cloudflare 팀 기준 솔직한 한계 (트레이드오프) |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | 상용 독점; Anthropic API / Claude Code(프록시 프로세스 `0`개) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Claude API / Claude Code에 종속; Cursor 40 또는 OpenAI 128 제한 미해결; 2계층 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 조절 가능한 압축 + 옵션 `--shrinkfit`(>20k자) | 초기 **70%–97%** 절감 | 네이티브 Rust/PyO3/napi-rs 바이너리 필요; 오프라인 세션 과금 감사나 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | MIT; 컴파일된 Go 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감(`40`/`128` 상한 깔끔히 우회) | 데몬 + 격리 워크플로로 운영 무게 추가; 2계층 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 격리된 Namespace/Workspace + 도구별 토글 및 메타데이터 오버라이드 | 수동 워커 분할 세분화 수준에 의존 | Docker/DB 필요; Cloudflare 워크스페이스 내 **턴 당 BM25 폴딩 없음**; 유지보수 지연 보고 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | MIT; Python(`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 절감 0%**(172개 도구와 55,112 토큰 모두 초기에 유지); 1계층 폴더 뒤에 적층 필수 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`) | `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 절단 + `token-autopsy` | Cloudflare **`99.3%`**(`55,112 → 387`); 5개 서버 기준선 **`99.6%`**(`99,331 → 387`) | **`stdio` 전용**(Cloudflare의 원격 OAuth/Streamable HTTP 엔드포인트 직접 래핑 불가); Python `>=3.11`; `16KB` 하드 절단 |

### 핵심 전송 참고: 원격 Cloudflare OAuth vs 로컬 `stdio`
많은 Cloudflare MCP 앱이 **OAuth를 사용하는 원격 Streamable HTTP / SSE 워커**(`mcp-remote` 또는 직접 원격 URL)로 실행됩니다. 이 차이가 어떤 최적화 도구가 동작하는지를 직접 결정합니다.
- **`hardfence`(`stdio` 전용) 주의사항:** `hardfence`는 로컬 `stdio` 서버(`.mcp.json`의 `"command"` 항목)만 지원하므로 로컬 `stdio` 서버를 실행하거나 `mcp-remote` 서브프로세스로 브리지할 때는 깔끔하게 동작하지만, **원격 Streamable HTTP를 네이티브로 종단하거나 OAuth 플로우를 직접 처리할 수는 없습니다**.
- **`mcp-compressor`와 `mcpproxy-go`가 앞서는 지점:** 둘 다 **`streamable-http`와 `sse`**를 네이티브 지원하며(`mcp-compressor`는 OAuth도 직접 처리), 호스팅된 Cloudflare MCP 엔드포인트에 적합합니다. 거대한 HAR/로그 출력 제어에는 `mcp-compressor`의 `--shrinkfit`(>20k자)이나 `Terse`가 도움이 됩니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

로컬 `.mcp.json` 또는 Cursor/Claude 구성을 60초 만에 오프라인으로 점검하세요.

```bash
# 1. 설정된 모든 stdio MCP 서버의 Turn-1 스키마 토큰 측정
uvx hardfence mcp-audit

# 2. 과거 세션에서 Prompt-Cache 붕괴 vs 거대 응답 덤프 비중 확인
uvx hardfence autopsy --days 7

# 3. 로컬 stdio 카탈로그를 고정 387 토큰 마이크로커널 뒤로 폴딩 (복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Cloudflare 팀을 위한 결정 매트릭스
1. **Cloudflare의 새 `cloudflare/mcp` Code Mode 서버에 직접 연결:** 이미 2-도구 파사드를 얻었으므로 쿼리 범위를 좁히고 2계층 출력을 제한하는 데 집중하세요.
2. **원격 Streamable HTTP / OAuth Cloudflare 워커(`cloudflare/mcp-server-cloudflare`) 연결:** **Atlassian `mcp-compressor`**(HTTP + OAuth + `--shrinkfit`) 또는 **`mcpproxy-go`**(HTTP/SSE + TPA 격리 + 40/128 상한 우회)를 사용하세요.
3. **Cursor / Claude / Codex에서 로컬 `stdio` Cloudflare + Docker + AWS 스택 실행:** **`hardfence mcp-diet`**(`55,112 → 387` 토큰/턴, `-99.3%`)와 `token-autopsy`로 캐시 붕괴 및 과대 `get_url_*` / `auditlogs` 페이로드를 잡아내세요.
4. **대규모 표 형식 관측성/감사 JSON(`query_worker_observability`, `auditlogs_by_account_id`) 조회:** `40%–80%+` 무손실 응답 압축을 위해 1계층 폴더 아래에 **Terse**를 적층하세요.
5. **Claude Code 단독 사용:** 추가 프로세스 없이 **Anthropic Tool Search(`defer_loading: true`)**를 활성화하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `get_http_data`는 설명이 29자뿐인데도 1,496 토큰이나 소모하나요?
`cloudflare/mcp-server-cloudflare`의 토큰 비용이 산문이 아니라 **스키마 구조**에서 나오기 때문입니다. `get_http_data`는 9개의 깊게 중첩된 배열/enum 파라미터(`dateRange`, `dateStart`, `dateEnd`, `asn`, `continent`, `location`, `geoId`, `dimension`, `normalization`)를 정의하여 카탈로그의 `584`개 enum 항목(enum 당 최대 `47`개 값)에 기여하고 `1,496` 원본 토큰(`558` 경량화)을 소모합니다.

### 2. 왜 Cloudflare에서 `minify_tool_schema()`는 44.5% (`55,112 → 30,560`)밖에 줄이지 못했나요?
경량화는 장황한 설명(`query_worker_observability`의 `1,597`자 가이드 등)을 벗겨 내고 중복된 `46`개 루트 `inputSchema.description` 필드를 정리하지만, 중첩 파라미터 구조, enum 값, 그리고 **172개 도구 항목** 전부를 유지합니다. 따라서 턴 당 3만 토큰 이상이 남고 여전히 Cursor의 `40`개 도구 및 OpenAI/VS Code의 `128`개 함수 상한을 깨뜨립니다.

### 3. `hardfence`가 Cloudflare의 원격 OAuth MCP 워커도 프록시할 수 있나요?
HTTP/OAuth를 통해 직접 프록시할 수는 없습니다. `hardfence mcp-diet`는 현재 엄격히 **`stdio` 전용**입니다. Cloudflare의 호스팅 워커에 (`mcp-remote` 같은 로컬 `stdio` 브리지로 감싸지 않고) OAuth와 함께 Streamable HTTP/SSE로 연결한다면 **`mcp-compressor`** 또는 **`mcpproxy-go`**를 선택하세요.

### 4. 어떤 Cloudflare MCP 도구가 2계층 컨텍스트를 가장 빠르게 터뜨리나요?
`get_url_scan_har`, `get_url_html_content`, `get_url_markdown`, `get_url_snapshot`, `auditlogs_by_account_id`(최대 `limit: 1000`), `query_worker_observability`, `workers_get_worker_code`, `workers_builds_get_build_logs`입니다. `limit`을 타이트하게 유지하고 가능하면 원본 HTML/HAR 대신 Markdown을 우선하며 `--shrinkfit`, `Terse` 또는 `mcp-diet`의 `16KB` 응답 상한을 적용하세요.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP (`awslabs/mcp`) 토큰 벤치마크](../tools/aws.md)
- [Azure MCP (`Azure/azure-mcp`) 토큰 벤치마크](../tools/azure.md)
- [Docker MCP (`ckreiling/mcp-server-docker`) 토큰 벤치마크](../tools/docker.md)
