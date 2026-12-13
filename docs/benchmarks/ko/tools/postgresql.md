# PostgreSQL MCP (`crystaldba/postgres-mcp`) 토큰 소비량 실측 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/postgresql.md) | [简体中文](../../zh-CN/tools/postgresql.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

Claude Code, Cursor, Codex CLI 또는 Antigravity를 [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp)를 통해 PostgreSQL에 연결하면 AI 코딩 어시스턴트는 단순히 SQL을 추측해 생성하는 도구가 아니라 실제 데이터베이스 진단 파트너로 동작합니다. 마이그레이션이 순차 스캔(Sequential Scan)을 유발할지 추측하는 대신, IDE 루프 안에서 스키마 정의를 조회하고 HypoPG 가상 인덱스로 인덱스 커버리지를 평가하며 `pg_stat_statements` 핫스팟을 추출하고 `EXPLAIN (ANALYZE, BUFFERS)`를 직접 실행할 수 있습니다.

수만 토큰을 소모하는 대형 SaaS나 클라우드 제어 MCP 서버와 달리 `crystaldba/postgres-mcp`는 초기 스키마 표면을 `8`개 도구 기준 **`1,286` raw 토큰**으로 절제 있게 유지합니다. PostgreSQL 워크플로우의 진짜 함정은 **비용이 실제로 발생하는 위치**에 있습니다. 다중 서버 스택에 함께 마운트할 때 `hardfence mcp-diet`로 `1,286` 토큰을 턴당 `387` 토큰으로 폴딩하면 1계층(Layer 1)에서 `69.9%`를 절감할 수 있지만, **2계층(`tools/call`)의 실행 계획 트리, `pg_stat_statements`의 장문 SQL 텍스트, 대형 카탈로그 덤프**는 단 두 턴 만에 전체 1계층 스키마 비용을 조용히 추월해 버립니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `PostgreSQL MCP (crystaldba/postgres-mcp)` | DBA 진단 및 인덱스 튜닝 MCP (`src/postgres_mcp/server.py`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`crystaldba/postgres-mcp`](https://github.com/crystaldba/postgres-mcp) (`commit 03c9b31684c178dff0a4139811626411083cebf6`)에서 직접 추출 |
| **노출 도구 수** | **8개** | `list_schemas`, `list_objects`, `get_object_details`, `explain_query`, `analyze_workload_indexes`, `analyze_query_indexes`, `analyze_db_health`, `get_top_queries` |
| **원본 `tools/list` 점유량** | **1,286 tok/턴** | `description` `311` tok + `inputSchema` `825` tok (도구 당 평균 `161` tok) |
| **스키마 경량화(Minified) 후** | **899 tok/턴** | `minify_tool_schema()` 적용 시 `-30.1%` (주로 `analyze_db_health`·`explain_query` 설명문 정리) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **69.9% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Compact` (컴팩트형) | 1계층 부담은 낮으며 핵심 리스크는 2계층 진단 JSON 비대화에 집중 |

아키텍처 비교 대상으로, Anthropic이 과거 아카이브한 단일 도구 서버 `@modelcontextprotocol/server-postgres`(`query` 전용)는 원본 `42` 토큰만 소모합니다. 초기 오버헤드는 극소화되지만 인덱스 분석, HypoPG 사전 시뮬레이션, `pg_stat_statements` 점검 기능은 전혀 제공하지 못합니다.

---

## 1계층 분석: `postgres-mcp`가 컴팩트하면서도 무시할 수 없는 이유

`8`개 도구 합계 `1,286` 토큰(도구 당 평균 `161` 토큰)인 `crystaldba/postgres-mcp`는 [MongoDB MCP](./mongodb.md)(`34,827` 토큰)나 [Supabase MCP](./supabase.md)(`10,500` 토큰)처럼 수십 개 도구나 수백 개 OpenAPI 속성이 폭증하는 문제를 피합니다. 그럼에도 개별 도구 분포를 보면 두 개의 DBA 전용 도구에 스키마 무게가 집중되어 있습니다.

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 비대화 원인 |
| :--- | :---: | :---: | :--- | :--- |
| `explain_query` | **351** | 168 | 설명 `34` / `inputSchema` `300` | `sql`, `analyze` 불리언, HypoPG용 중첩 `hypothetical_indexes` 배열(depth 4) |
| `analyze_db_health` | **238** | 60 | 설명 `177` / `inputSchema` `40` | 점검 유형(`index`, `connection`, `vacuum`, `sequence`, `replication`, `buffer`, `constraint`, `all`)을 나열한 `177`토큰 독스트링 |
| `get_top_queries` | **159** | 133 | 설명 `29` / `inputSchema` `112` | `pg_stat_statements` 조회용 `sort_by` 및 `limit` 파라미터 |
| `analyze_query_indexes` | **152** | 152 | 설명 `19` / `inputSchema` `113` | `queries` 배열(depth 4), `max_index_size_mb`, 2개 값의 `method` 열거형(`dta`, `llm`) |
| `get_object_details` | **132** | 132 | 설명 `14` / `inputSchema` `99` | `schema_name`, `object_name`, `object_type` 조회 파라미터 |
| `analyze_workload_indexes` | **116** | 116 | 설명 `22` / `inputSchema` `74` | 워크로드 전체 인덱스 권고(`max_index_size_mb`, `method` 열거형) |
| `list_objects` | **100** | 100 | 설명 `7` / `inputSchema` `76` | `schema_name` 및 `object_type` 필터 |
| `list_schemas` | **38** | 38 | 설명 `9` / `inputSchema` `11` | 인자 없는 스키마 열거 도구 |

여기서 두 가지 명확한 엔지니어링 패턴을 확인할 수 있습니다.

1. **`explain_query`와 `analyze_db_health` 두 도구가 서버 전체의 45.8%(`1,286` 중 `589` 토큰)를 차지합니다.** `analyze_db_health`는 전체 무게의 `74%`가 구조적 JSON Schema가 아니라 긴 점검 항목 설명문이기 때문에 경량화 시 `238 → 60` 토큰으로 깔끔하게 줄어듭니다. 반면 `explain_query`는 모델이 실제로 `CREATE INDEX`를 실행하지 않고도 HypoPG를 통해 후보 B-tree/GIN 인덱스를 테스트할 수 있도록 중첩 `hypothetical_indexes` 스키마(`depth 4`)에 `300` 토큰을 사용합니다.
2. **단독 마운트 vs. 다중 서버 번들 경제성:** `crystaldba/postgres-mcp`를 단독으로만 실행할 때는 `1,286` 토큰 수준이므로 단독 폴딩으로 절약되는 양이 턴당 `899` 토큰(`1,286 → 387`)에 그칩니다. 그러나 실제 데이터베이스 워크플로우에서는 Postgres만 단독 마운트하는 경우가 드뭅니다. [Redis MCP](./redis.md)(`8,328` 토큰), [Supabase MCP](./supabase.md)(`10,500` 토큰), 혹은 5개 상주 워크스테이션 스택(`193`개 도구 = `99,331` → `387` tok/턴, `99.6%` 절감)과 함께 묶어 폴딩하면 매 콜드 스타트와 캐시 미스마다 `1,286` 토큰이 한꺼번에 제거됩니다.

---

## 2계층 분석: PostgreSQL MCP 세션의 실제 토큰 소모처

에이전트가 느린 쿼리를 디버깅하기 시작하면 **2계층(`tools/call` 응답 페이로드)**이 지배적인 비용 요인이 됩니다.

1. **중첩된 `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 실행 트리:** 다중 조인 분석 SQL에 `analyze: true`로 `explain_query`를 호출하면 깊게 중첩된 JSON 플랜 노드(`Plan`, `Plans[]`, `Actual Startup Time`, `Shared Hit Blocks`, `Shared Read Blocks`, `Sort Method`, `Filter` 문자열)가 반환됩니다. 15개 노드의 조인 실행 계획만 해도 보통 `6KB–25KB`의 JSON을 생성하며, 이후 모든 후속 턴마다 대화 기록에 실려 재전송됩니다.
2. **절단되지 않은 `pg_stat_statements` 페이로드 (`get_top_queries`):** 프로덕션 ORM(Prisma, Drizzle, SQLAlchemy, Hibernate)은 80개 이상의 컬럼 프로젝션과 거대한 `IN ($1, $2, ...)` 절이 포함된 수 KB짜리 `SELECT` 문을 생성합니다. `limit`를 좁히지 않은 채 `get_top_queries`로 상위 10–20개 쿼리를 반환하면 원본 SQL 문자열과 I/O 카운터가 대화 기록을 가득 채웁니다.
3. **대형 엔터프라이즈 카탈로그 (`list_objects` / `get_object_details`):** 300개 이상의 테이블과 뷰가 있는 레거시 `public` 스키마에서 `list_objects`를 실행하거나, 18개의 부분 인덱스와 외래 키 제약 조건이 걸린 90개 컬럼의 비정규화 이벤트 테이블을 `get_object_details`로 조회하면 반복적인 JSON 딕셔너리가 컨텍스트에 대량 주입됩니다.

### 실전 PostgreSQL 비대화 완화 체크리스트
- **`get_top_queries`의 `limit` 제한:** `20+` 대신 `3`~`5` 수준으로 제한하고 `total_time` 또는 `mean_time` 기준으로 의도적으로 정렬하십시오.
- **`analyze: true` 실행 전 HypoPG 인덱스 사전 테스트:** 비용이 큰 쿼리에서는 먼저 `analyze: false`로 `explain_query`를 실행해 실행 시간과 장황한 `Buffers` 텔레메트리 비용 없이 플래너 추정치를 안전하게 검증하십시오.
- **`list_objects`에 `schema_name`과 `object_type` 범위 지정:** 단일 파티션이나 구체화된 뷰(Materialized View)를 디버깅할 때 필터 없이 `public` 전체를 덤프하지 마십시오.
- **전송 계층에서 초대형 출력 차단:** `hardfence mcp-diet`의 `>16KB` 응답 잘라내기 가드레일(페이지네이션 힌트 포함)을 유지하거나, 반복적인 JSON 실행 계획 트리를 다룰 때는 `Terse`를 하단에 직렬 결합하십시오.

---

## PostgreSQL 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

PostgreSQL을 더 무거운 개발·클라우드·SaaS MCP 서버와 함께 운영할 때, 여섯 가지 실제 솔루션이 각기 다른 트레이드오프로 1계층과 2계층 비용을 해결합니다.

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 런타임 내부에서 로컬 프록시 설정 불필요 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | 조절 가능한 압축 단계 + `--shrinkfit` (>20k자 축소) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | 도구 중독 공격(TPA) 격리 및 SARIF 보안 스캔 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | DB 워크스페이스를 무관한 도구 묶음으로부터 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON **59.1%**; 표 형식 목록 **40%–80%+** | Python (`terse-mcp`) 투명 `stdio` 프록시 | 넓은 SQL·카탈로그 행 배열에 무손실 `__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | `postgres-mcp` **69.9%** (`1,286 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | `<0.2ms` BM25 폴딩 + `token-autopsy` 캐시 원인 분석 |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 추가 서브프로세스 없이 Claude Code와 Messages API 내부에서 프롬프트 캐시 경계를 네이티브로 보존하므로 Claude 전용 조직에 가장 간편합니다. 다만 Cursor, Codex CLI, Antigravity로 이전되지 않으며 `EXPLAIN`이나 `pg_stat_statements`의 2계층 페이로드는 축소하지 못합니다.
- **Atlassian `mcp-compressor`**는 `stdio`와 원격 Streamable HTTP/OAuth MCP 게이트웨이(`crates/mcp-compressor-core`)를 모두 지원하며, 20,000자 초과 응답에 선택형 `--shrinkfit` 축소를 제공합니다. 대신 컴파일된 Rust/PyO3/napi-rs 바인딩에 의존하며 오프라인 세션 로그 과금 분석 기능은 없습니다.
- **`mcpproxy-go`**는 BM25 도구 검색과 도구 중독 공격(TPA) 격리 및 선택적 SARIF 스캔을 결합해, `postgres-mcp`를 검증되지 않은 커뮤니티 MCP와 함께 쓸 때 유용합니다. 그러나 개인용 로컬 Postgres 환경에서는 상주 Go 데몬이 다소 무거울 수 있습니다.
- **MetaMCP**는 Web GUI를 통해 프로덕션 DB 서버를 프론트엔드·디자인 도구와 시각적으로 격리하는 데 강점이 있지만, Docker + Node.js + 백엔드 데이터베이스 구성을 요구하며 활성 워크스페이스 내부의 스키마를 턴마다 자동 폴딩하지는 않습니다.
- **Terse**(`terse-mcp`)는 무손실 `__terse_dict__` / `__terse_table__` 직렬화로 2계층에만 집중합니다. `get_top_queries`나 `list_objects`가 반복적인 행 객체를 반환할 때 매우 효과적이지만, 1계층 폴딩 도구 아래에 결합하지 않으면 `tools/list` 스키마 자체는 줄이지 못합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 외부 의존성과 네트워크 호출(AST 검증) 없이 `postgres-mcp` 및 동시 마운트된 모든 `stdio` 서버를 고정 `387` 토큰 마이크로커널(`mcp_discover` + `mcp_invoke`)로 폴딩합니다. **정직한 한계:** 현재 `hardfence`는 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 Python `3.11+`가 필수이고, Terse 방식의 무손실 구조 직렬화 대신 페이지네이션 힌트가 포함된 `>16KB` 하드 잘라내기 가드레일을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

프록시를 튜닝하기 전에 PostgreSQL 세션 비용 중 사전 `tools/list` 스키마와 `tools/call` 실행 계획이 각각 얼마나 차지하는지 먼저 확인하십시오.

```bash
# 1. 활성 stdio MCP 스키마 점유량을 오프라인으로 측정 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간의 세션 비용 귀속 분석 (스키마 프리픽스 vs. 2계층 응답 페이로드)
uvx hardfence autopsy --days 7
```

- **`postgres-mcp`만 단독 마운트한 경우 (`1,286` 토큰):** 단독 폴딩 시 절약 폭은 턴당 `899` 토큰이므로 수백 번의 짧은 서브에이전트 호출을 돌리지 않는 한 선택 사항입니다. 대신 `get_top_queries`의 `limit` 제어와 2계층용 `>16KB` / Terse 보호에 집중하십시오.
- **무거운 서버와 함께 마운트한 경우** ([MongoDB MCP](./mongodb.md), [Redis MCP](./redis.md), [Supabase MCP](./supabase.md) 또는 브라우저/개발 스택 등): 전체 `.mcp.json` 스택을 `hardfence mcp-diet`(또는 `mcp-compressor` / `defer_loading`)로 감싸 PostgreSQL의 `8`개 진단 도구가 단일 `387`토큰 마이크로커널 내부로 비용 없이 흡수되도록 구성하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. `crystaldba/postgres-mcp`는 1,286 토큰뿐인데 `mcp-diet`로 폴딩할 가치가 있나요?
단독으로 `1,286 → 387` 토큰으로 폴딩하면 `69.9%`(턴당 `899` 토큰)가 절감되어 수만 토큰급 서버보다는 체감 폭이 작습니다. 하지만 실무에서는 PostgreSQL만 단독 실행하는 경우가 드물며, Redis·MongoDB·Supabase·개발 도구와 함께 `.mcp.json` 번들로 `hardfence mcp-diet`에 묶으면 추가 1계층 한계 비용 없이 단일 `387`토큰 마이크로커널을 공유할 수 있습니다.

### 2. 왜 `explain_query`(351 토큰)가 다른 PostgreSQL 도구보다 무겁나요?
`explain_query`는 `351` 토큰 중 `300` 토큰을 `inputSchema`에 할애합니다. 이는 PostgreSQL의 HypoPG 확장이 요구하는 `hypothetical_indexes` 배열(`table`, `columns`, `using` 인덱스 타입)을 정의해 에이전트가 실제 인덱스를 생성하기 전에 인덱스 영향을 시뮬레이션할 수 있도록 설계되었기 때문입니다.

### 3. `crystaldba/postgres-mcp`는 Anthropic의 구형 `@modelcontextprotocol/server-postgres`와 어떻게 다른가요?
아카이브된 `@modelcontextprotocol/server-postgres`는 단일 `query` 도구(`42` raw 토큰)만 노출해 모델이 `pg_catalog`와 `EXPLAIN` 쿼리를 매번 직접 작성해야 했습니다. `crystaldba/postgres-mcp`는 `1,286` 토큰을 쓰는 대신 `8`개의 구조화된 DBA 도구(`explain_query`, `analyze_db_health`, `analyze_workload_indexes`, `analyze_query_indexes`, `get_top_queries`)를 제공해 진단 신뢰도를 높이면서도 깔끔하게 폴딩할 수 있을 만큼 컴팩트함을 유지합니다.

### 4. PostgreSQL MCP 세션에서 실제로 토큰 폭증을 일으키는 주범은 무엇인가요?
2계층 `tools/call` 결과입니다. 잘라내지 않은 `EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON)` 실행 트리, `get_top_queries`가 반환하는 장문의 `pg_stat_statements` ORM SQL 문자열, 수백 개 테이블·컬럼이 있는 스키마에 대한 `list_objects` / `get_object_details` 덤프가 주원인입니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [MySQL MCP 토큰 벤치마크](./mysql.md)
- [SQLite MCP 토큰 벤치마크](./sqlite.md)
- [Supabase MCP 토큰 벤치마크](./supabase.md)
