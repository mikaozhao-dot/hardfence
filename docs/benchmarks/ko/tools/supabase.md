# Supabase MCP (`@supabase/mcp-server-supabase`) 토큰 소비량 실측 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/supabase.md) | [简体中文](../../zh-CN/tools/supabase.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

Supabase의 공식 MCP 서버(`@supabase/mcp-server-supabase@latest`)는 단순한 Postgres SQL 래퍼가 아닙니다. 로컬 `stdio` 서버를 직접 프로빙한 결과, 조직·프로젝트·비용, Postgres SQL·마이그레이션, ClickHouse `query_logs`, GraphQL `search_docs`, Edge Functions, Git 방식 데이터베이스 브랜칭(Branching), 분석용 노트북(Notebooks)까지 **7개의 서로 다른 운영 도메인에 걸쳐 `37`개 도구**를 등록하며 1턴에만 **`10,500` raw 토큰**을 소비합니다.

프로빙된 `tools/list` JSON을 검사하면 **1계층 스키마 비대화를 가중시키는 3가지 복합 원인**이 드러납니다. 다중 셀 노트북 빌더의 거대한 `oneOf` 구조(`create_notebook`, `1,414` 토큰), 초대형 내장 가이드 독스트링(합계 `3,397` 토큰, 특히 `search_docs`의 `562`토큰 GraphQL 튜토리얼), 그리고 `37`개 도구 전체에 퍼져 있는 **`1,319` 토큰(`12.6%`)의 MCP `annotations` 메타데이터**입니다. `hardfence mcp-diet`로 `@supabase/mcp-server-supabase`를 폴딩하면 1턴 오버헤드가 **`10,500 → 387` tok/턴(`96.3%` 절감)**으로 떨어지며, `--features`와 `--read-only` CLI 플래그를 함께 쓰면 사용하지 않는 도메인을 원천 단계에서 정리할 수 있습니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Supabase MCP (@supabase/mcp-server-supabase)` | 7개 도메인 전체가 활성화된 공식 Supabase MCP 서버 |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` 프로브: `npx -y @supabase/mcp-server-supabase@latest --access-token sbp_dummy` |
| **노출 도구 수** | **37개** | 조직/프로젝트/비용, Postgres SQL/마이그레이션, `query_logs`, `search_docs`, Edge Functions, 브랜칭, 노트북 |
| **원본 `tools/list` 점유량** | **10,500 tok/턴** | `description` `3,397` tok + `inputSchema` `4,967` tok + **`annotations` `1,319` tok (12.6%)** (평균 `284` tok/도구) |
| **스키마 경량화(Minified) 후** | **5,215 tok/턴** | `minify_tool_schema()`로 `-50.3%` 절감 (`annotations` 및 GraphQL/노트북 튜토리얼 제거) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **96.3% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,414`토큰 `oneOf` 노트북 AST, `562`토큰 내장 튜토리얼, `12.6%` `annotations` 결합 |

---

## 1계층 분석: 7개 운영 도메인에 걸친 3가지 복합 원인

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 비대화 원인 |
| :--- | :---: | :---: | :--- | :--- |
| `create_notebook` | **1,414** | 1,156 | 설명 `200` / 스키마 `1,156` | **속성 40개**, **열거형 7개(18개 값)**, 다중 셀 SQL/Markdown/차트 블록 `oneOf` (`depth 8` 논리 / `15` 원본 JSON) |
| `query_logs` | **808** | 410 | 설명 `203` / 스키마 `549` | ClickHouse 통합 로그 테이블 스키마 문서 + 타임스탬프/SQL 파라미터 |
| `run_notebook` | **712** | 185 | 설명 `479` / 스키마 `176` | 다중 셀 실행 규칙을 지시하는 **`479`토큰** 분량의 가이드 독스트링 |
| `search_docs` | **685** | 81 | 설명 `562` / 스키마 `66` | 단일 `graphql_query` 문자열 속성을 감싼 **`562`토큰** GraphQL 스키마 튜토리얼 (경량화 시 `88.2%` 급감) |
| `deploy_edge_function` | **560** | 269 | 설명 `141` / 스키마 `353` | 다중 파일 `files[]` 업로드 스키마, `entrypoint_path`, `import_map_path`, `verify_jwt` (`depth 6`) |

로컬 실측에서 세 가지 명확한 기술적 결론을 얻을 수 있습니다.

1. **`search_docs`와 `run_notebook`은 극단적인 설명문 비대화 사례입니다(두 설명문만 합계 `1,041` 토큰).** `search_docs`는 경량화 시 `685 → 81` 토큰으로 급감하는데, 이는 `562` 토큰이 인라인 GraphQL 튜토리얼이기 때문입니다.
2. **`create_notebook`은 순수한 스키마 밀집 구조입니다(`1,414 → 1,156` 토큰).** 경량화 후에도 40개 속성의 `oneOf` 셀 배열은 [MongoDB MCP](./mongodb.md)의 `oneOf` AST처럼 거의 줄어들지 않습니다.
3. **`annotations`만으로도 매 턴 `1,319` 토큰(`12.6%`)의 세금을 부과합니다.** `37`개 도구에 걸친 `readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint` 블록의 합계는 [PostgreSQL MCP](./postgresql.md) 전체 서버(`1,286` tok)보다 큽니다! Supabase를 5개 서버 워크스테이션 기준선(`193`개 도구 = `99,331` → `387` tok/턴, `99.6%` 절감)과 함께 마운트한다면 1계층 폴딩이 필수입니다.

---

## 2계층 분석: ClickHouse 로그, TypeScript `.d.ts` 생성 및 노트북 덤프

`37`개 도구 카탈로그를 `387` 토큰으로 폴딩한 뒤에도, Supabase의 **2계층(`tools/call` 응답)**은 순식간에 컨텍스트를 팽창시킬 수 있습니다.

1. **`query_logs` (ClickHouse Edge / Auth / Postgres 로그):** 촘촘한 `iso_timestamp_start` / `iso_timestamp_end` 범위와 작은 SQL `LIMIT` 없이 `query_logs`를 실행하면 HTTP 헤더, User-Agent, Auth JWT 메타데이터가 담긴 거대한 JSON 배열이 쏟아집니다.
2. **`generate_typescript_types`:** 테이블이 60개 있는 프로덕션 Supabase 프로젝트에서 전체 데이터베이스 `.d.ts` 타입 파일을 반환하면 수만 바이트의 TypeScript 인터페이스 정의가 대화 기록에 그대로 박혀 이후 모든 턴마다 재전송됩니다.
3. **`list_tables` (`verbose` + 넓은 `schemas`) 및 `run_notebook`:** 필터 없는 `list_tables`는 `public`, `auth`, `storage` 전체의 컬럼·제약 조건 정의를 덤프하며, `run_notebook`은 단일 JSON 응답 안에 최대 50개 셀 출력을 담아 반환할 수 있습니다.

### 실전 Supabase 비대화 완화 체크리스트
- **`--features`와 `--read-only`로 도메인 네이티브 축소:** Postgres 쿼리와 문서 검색만 쓴다면 `--features database,docs --read-only`를 전달해 브랜칭, Edge Functions, 노트북 도구가 아예 등록되지 않게 하십시오.
- **`query_logs`에는 항상 시간 범위와 상한 지정:** ClickHouse SQL 안에 좁은 `iso_timestamp_start` / `iso_timestamp_end` 구간과 `LIMIT 20`을 명시하십시오.
- **`list_tables`는 `schemas: ["public"]`으로 필터링:** RLS/인증 트리거를 디버깅하는 상황이 아니라면 `auth`와 `storage` 내부 스키마 덤프를 피하십시오.
- **`16KB` 잘라내기 또는 `Terse`로 2계층 보호:** `hardfence mcp-diet`는 `>16KB` 출력을 페이지네이션 힌트와 함께 잘라내 전체 `.d.ts`나 ClickHouse 로그 홍수로부터 세션을 지킵니다. 반복적인 `query_logs` / `execute_sql` 행 배열을 무손실 압축해야 한다면 `Terse`를 결합하십시오.

---

## Supabase 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 전용 Supabase 워크플로우에서 추가 프로세스 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 **70%–97%** 절감 (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | 로컬 `stdio` 및 Supabase 원격 HTTP MCP 모두 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | 37개 도구 BM25 검색 + TPA 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | 프론트엔드/디자인 워크스페이스에서 `"Supabase Ops"` 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON **59.1%**; 표 형식 JSON **40%–80%+** | Python (`terse-mcp`) 투명 `stdio` 프록시 | `query_logs`·SQL 행 배열의 무손실 `__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Supabase **96.3%** (`10,500 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | `<0.2ms` BM25 폴딩 + `16KB` 덤프 상한 + `token-autopsy` |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 로컬 미들웨어 없이 Claude Code / Messages API에서 비핵심 Supabase 도구를 지연 로딩하지만, Cursor·Codex CLI·Antigravity로 이전되지 않으며 `query_logs`나 `generate_typescript_types`의 2계층 페이로드를 제한하지 못합니다.
- **Atlassian `mcp-compressor`**는 `search_docs`와 `run_notebook`의 장황한 설명문을 깔끔히 압축하고 원격 Streamable HTTP/OAuth를 지원합니다(로컬 `stdio` 대신 Supabase 호스팅 HTTP MCP에 연결할 때 유용). 대신 컴파일된 Rust/PyO3 의존성이 있고 오프라인 세션 과금 분석은 제공하지 않습니다.
- **`mcpproxy-go`**는 로컬 및 HTTP 서버 전반에 걸쳐 BM25 지연 검색과 도구 중독 공격(TPA) 격리를 결합하지만, 개인 풀스택 개발자에게는 상주 Go 데몬 관리가 다소 무거울 수 있습니다.
- **MetaMCP**는 Docker/Node.js 기반 `"Backend-DB"` 워크스페이스에 Supabase를 분리해 UI/카피 작업 시 Supabase 토큰을 `0`으로 유지합니다. 단, 해당 워크스페이스 안에서는 턴당 폴딩을 함께 쓰지 않으면 `37`개 도구가 모두 선로드됩니다.
- **Terse**(`terse-mcp`)는 무손실 `__terse_table__` 인코딩으로 2계층(`query_logs`와 `execute_sql` 행 배열)을 공략하지만, 1계층 폴딩 도구 아래에 적층하지 않으면 `10,500`토큰 `tools/list` 스키마는 그대로 남습니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 외부 의존성과 AST 검증 기반 네트워크 호출 0회로 Supabase의 `37`개 도구를 모두 `387` tok/턴(`96.3%` 절감)으로 폴딩합니다. **정직한 한계:** 현재 `hardfence`는 `stdio` 전용(Web UI 미지원, 호스팅된 Supabase MCP 엔드포인트용 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 Python `3.11+`가 필수이고, Terse식 무손실 구조 직렬화 대신 `>16KB` 하드 잘라내기 가드레일을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

```bash
# 1. 활성 Supabase + 동시 마운트 MCP 스키마를 오프라인으로 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. ClickHouse query_logs 또는 스키마 프리픽스가 세션 비용을 지배하는지 확인
uvx hardfence autopsy --days 7
```

- **프루닝 + 폴딩 동시 적용:** `@supabase/mcp-server-supabase`에 `--features database,docs`(또는 필요한 하위 집합)를 전달한 뒤 `hardfence mcp-diet`(`387` tok/턴) 또는 `mcp-compressor`로 폴딩해 남은 스키마와 `annotations`를 최대 `96.3%`까지 제거하십시오.
- **`query_logs` 및 `generate_typescript_types` 가드:** 로그 조회 시 `iso_timestamp_start`/`end` + `LIMIT`를 반드시 제한하고, 넓은 결과 집합에는 `mcp-diet`의 `16KB` 상한(또는 `Terse`)을 활용하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. `@supabase/mcp-server-supabase`는 왜 `postgres-mcp`보다 8배 큰 10,500 토큰을 차지하나요?
[PostgreSQL MCP](./postgresql.md)(`1,286` tok)는 `8`개의 집중된 DBA 도구만 노출하는 반면, Supabase는 **7개 운영 도메인에 걸쳐 `37`개 도구**를 노출합니다. 여기에는 `1,414`토큰 `create_notebook` AST, `3,397`토큰 분량의 가이드 독스트링(`search_docs`의 `562`토큰 GraphQL 튜토리얼 포함), 그리고 `1,319`토큰(`12.6%`)의 MCP `annotations`가 포함됩니다.

### 2. 별도 프록시를 설치하지 않고 Supabase MCP 토큰을 줄일 수 있나요?
일부는 가능합니다. Supabase의 네이티브 `--features` 플래그(예: `--features database,docs`)와 `--read-only`를 전달하면 노트북, 브랜칭, Edge Functions 등 미사용 도메인이 제거됩니다. 그 후에도 남은 도구를 `hardfence mcp-diet`(`387` tok/턴)나 `defer_loading`과 결합해야 `annotations`와 `search_docs` 오버헤드를 완전히 없앨 수 있습니다.

### 3. Supabase의 호스팅 원격 MCP 엔드포인트에서도 `mcp-diet`가 작동하나요?
`hardfence mcp-diet`는 현재 `stdio` 전송(예: `npx -y @supabase/mcp-server-supabase`)만 지원합니다. 로컬 `stdio` 대신 원격 Streamable HTTP/OAuth 엔드포인트에 연결한다면 **Atlassian `mcp-compressor`** 또는 **`mcpproxy-go`**를 사용하십시오.

### 4. Supabase MCP에서 가장 큰 2계층 토큰 함정은 무엇인가요?
`iso_timestamp_start`/`end`와 `LIMIT` 없이 실행되는 무제한 `query_logs` ClickHouse 쿼리, 그리고 다중 테이블 전체 `.d.ts` 파일을 대화 기록에 그대로 덤프하는 `generate_typescript_types`입니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [Redis MCP 토큰 벤치마크](./redis.md)
- [MongoDB MCP 토큰 벤치마크](./mongodb.md)
