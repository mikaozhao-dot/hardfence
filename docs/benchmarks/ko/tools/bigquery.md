# BigQuery MCP (`googleapis/mcp-toolbox`) 토큰 소비량 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/bigquery.md) | [简体中文](../../zh-CN/tools/bigquery.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

Google Cloud의 공식 도구 모음 [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)(사전 구성된 `bigquery.yaml` 기준)는 1계층 스키마 설계에서 매우 절제된 접근을 취합니다. **`9`개의 분석 및 카탈로그 도구**를 합쳐도 원본 `tools/list` 점유량이 **턴당 `1,964` 토큰**에 불과하며, 서버 전체의 최상위 `description` 문자열 합계는 단 **`144` 토큰**뿐입니다. `hardfence mcp-diet`로 BigQuery를 폴딩하면 1턴 오버헤드가 **`80.3%`** 감소합니다(`1,964 → 387` tok/턴).

하지만 실제 프로덕션 Google BigQuery 데이터 웨어하우스에 AI 에이전트를 연결해 본 엔지니어라면 `1,964` 토큰짜리 1계층 스키마가 과금 폭탄의 주범이 아니라는 사실을 금방 알게 됩니다. **BigQuery MCP 토큰 소모를 지배하는 것은 2계층(`tools/call` 응답)**입니다. 중첩된 `RECORD`/`STRUCT` 필드가 수백 개 달린 와이드 이벤트 테이블에서 `get_table_info`를 한 번 호출하거나 제한 없는 `list_table_ids` / `execute_sql` 결과를 덤프하면, 1계층 전체 카탈로그보다 **10배~50배** 많은 토큰이 순식간에 컨텍스트로 주입됩니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `BigQuery MCP (googleapis/mcp-toolbox)` | 사전 구성 BigQuery 도구 세트 (`internal/prebuiltconfigs/tools/bigquery.yaml` + `internal/tools/bigquery/*/*.go`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`googleapis/mcp-toolbox`](https://github.com/googleapis/mcp-toolbox)(커밋 `a06773c5df4df550eec0bc52e43f3d336a70c5b5`)에서 추출 |
| **노출 도구 수** | **9개** | `analyze_contribution`, `search_catalog`, `ask_data_insights`, `forecast`, `list_table_ids`, `list_dataset_ids`, `get_table_info`, `execute_sql`, `get_dataset_info` |
| **원본 `tools/list` 점유량** | **1,964 tok/턴** | `description` `144` tok + `inputSchema` `1,660` tok (도구 당 평균 `218` tok) |
| **스키마 경량화(Minified) 후** | **1,529 tok/턴** | `minify_tool_schema()` 적용 시 `-22.1%` (설명이 이미 최소화되어 있음) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **80.3% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Compact` (컴팩트형) | 가벼운 1계층 스키마; **2계층(`RECORD`/`STRUCT` 메타데이터 및 SQL 행)이 지배적** |

---

## 1계층 분석: 컴팩트한 BI 및 ML 스키마 (`1,964` 토큰)

장황한 설명문 비중이 큰 [Redis MCP](./redis.md)(`57.2%` 설명문)나 거대 AST를 가진 [MongoDB MCP](./mongodb.md)(`34,827` tok)와 달리, `googleapis/mcp-toolbox`는 설명을 극도로 간결하게 유지(`9`개 도구 합계 `144` tok)하고 전체의 `84.5%`(`1,660` tok)를 타입이 지정된 분석용 `inputSchema` 파라미터에 배치합니다.

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 비대화 원인 |
| :--- | :---: | :---: | :--- | :--- |
| `analyze_contribution` | **544** | 295 | 설명 `27` / 스키마 `498` | BigQuery ML 다차원 기여도 분석 속성 6개(`input_data`, `contribution_metric`, `is_test_col`, `dimension_id_cols`, `top_k_insights_by_apriori_support`, `pruning_method`) |
| `search_catalog` | **305** | 275 | 설명 `20` / 스키마 `267` | Dataplex/카탈로그 범위 필터 속성 8개(`prompt`, `datasetIds`, `projectIds`, `types`, `pageSize` 등) |
| `ask_data_insights` | **217** | 151 | 설명 `36` / 스키마 `163` | 대화형 분석 프롬프트 + `table_references` 배열 |
| `forecast` | **202** | 202 | 설명 `12` / 스키마 `174` | BigQuery ML 시계열 예측 속성(`history_data`, `timestamp_col`, `data_col`, `id_cols`, `horizon`) |
| `list_table_ids` | **184** | 154 | 설명 `8` / 스키마 `158` | `project`, `dataset`, `limit`, `prefix` 필터 |

나머지 네 개 도구인 `list_dataset_ids`(`155` tok), `get_table_info`(`127` tok), `execute_sql`(`118` tok), `get_dataset_info`(`112` tok) 역시 매우 가볍습니다. 실무적인 포인트는 `hardfence mcp-diet`로 `bigquery`를 폴딩하면 **`80.3%`(`1,964 → 387` tok/턴)**가 절감되며, BigQuery를 클라우드·브라우저·다른 DB 서버와 함께 `.mcp.json`에 묶을수록 즉각적인 이득이 발생한다는 점입니다(비교 기준 5개 서버 워크스테이션 스택은 `193`개 도구가 `99,331 → 387` tok/턴으로 `-99.6%` 감소).

---

## 2계층 분석: 런타임에서 BigQuery MCP 토큰 비용이 폭발하는 이유

BigQuery 데이터 웨어하우스에서는 **2계층(`tools/call` 응답)**이 실제 예산을 파괴하는 주범입니다.

1. **중첩 `RECORD` / `STRUCT` 테이블 스키마(`get_table_info`):** GA4 이벤트 내보내기, 결제 내보내기, 텔레메트리 로그 같은 엔터프라이즈 BigQuery 테이블은 흔히 **중첩 `RECORD`(`REPEATED` / `STRUCT`) 하위 필드가 포함된 100~400개 이상의 컬럼**을 가집니다. `get_table_info`를 호출하면 컬럼명, 중첩 필드, 설명, 모드, 파티셔닝 메타데이터까지 전체 JSON 스키마 트리가 반환되어 테이블 하나당 `15KB–80KB`를 쉽게 소모합니다.
2. **수천 개 테이블이 담긴 데이터셋(`list_table_ids` / `search_catalog`):** 특히 날짜별 샤딩 테이블(`events_YYYYMMDD`)이 쌓인 데이터셋에서 엄격한 `limit`과 `prefix` 없이 `list_table_ids`를 호출하거나 작은 `pageSize` 없이 `search_catalog`를 호출하면 수천 개의 테이블 식별자가 컨텍스트를 가득 채웁니다.
3. **넓은 분석 결과 집합(`execute_sql`):** `dry_run: true` 검증을 거치지 않고 `execute_sql`을 실행하거나 `LIMIT` 없이 다수의 집계 행을 반환하면 토큰 비대화와 BigQuery 스캔 바이트(bytes-scanned) 클라우드 과금 위험이 동시에 발생합니다.

### 실전 BigQuery 비대화 완화 체크리스트
- **`execute_sql(..., dry_run=true)` 우선 실행:** BigQuery MCP의 `execute_sql`은 `dry_run` 불리언 파라미터를 명시적으로 제공합니다. 실제 실행 전 SQL 문법과 예상 스캔 바이트를 먼저 검증하십시오.
- **초대형 테이블에서는 맹목적 `get_table_info` 대신 `INFORMATION_SCHEMA.COLUMNS` 조회:** 일부 중첩 필드만 필요하다면 `SELECT column_name, data_type`에 `WHERE` 조건을 걸어 필요한 컬럼만 조회하십시오.
- **`list_table_ids`에는 `prefix` + `limit`, `search_catalog`에는 `pageSize` 필수 전달:** `events_2026*` 같은 일별 샤딩 테이블이 2턴 컨텍스트를 도배하지 않도록 차단하십시오.
- **2계층 페이로드 보호:** `hardfence mcp-diet`의 `>16KB` 잘라내기 가드레일을 안전 차단기로 유지하고, 50KB 미만의 반복적인 다중 행 분석 테이블을 자주 조회한다면 무손실 키 중복 제거가 가능한 `Terse`(`__terse_table__`)를 결합하십시오.

---

## BigQuery 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 대형 카탈로그 초기 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 단독 분석 환경에서 추가 프로세스 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 **70%–97%** 절감 (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Streamable HTTP로 `mcp-toolbox` 운영 시 최적합 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | 원격 HTTP/SSE + TPA 보안 격리 지원 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | `"BI / Warehouse"` 도구를 전용 워크스페이스로 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON **59.1%**; **표 형식 행 40%–80%+** | Python (`terse-mcp`) 투명 `stdio` 프록시 | **`execute_sql`·`get_table_info` JSON에서 최고 2계층 ROI** |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | BigQuery **80.3%** (`1,964 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | 무의존성 BM25 폴딩 + `16KB` 덤프 상한 + `token-autopsy` |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 프록시 없이 Claude Code 내에서 BigQuery ML/BI 도구를 지연 로딩할 수 있지만, Anthropic 전용이며 넓은 `execute_sql`이나 `get_table_info` 응답은 압축하지 못합니다.
- **Atlassian `mcp-compressor`**는 `googleapis/mcp-toolbox`를 원격 Streamable HTTP / OAuth 서비스로 배포할 때 특히 매력적이며 `--shrinkfit`으로 20,000자 초과 응답도 줄여 줍니다. 다만 컴파일된 Rust/PyO3 의존성이 필요하고 오프라인 세션 과금 분석 기능은 없습니다.
- **`mcpproxy-go`**는 `stdio`와 원격 HTTP/SSE `mcp-toolbox` 배포를 모두 지원하며 BM25 검색과 TPA 격리를 제공하지만, 상시 실행되는 Go 데몬을 유지해야 하는 부담이 있습니다.
- **MetaMCP**는 Docker + Web GUI로 소프트웨어 엔지니어링 워크스페이스에서 BigQuery를 깔끔하게 분리해 주지만, 활성 워크스페이스 내부의 스키마 폴딩이나 2계층 SQL 출력 압축은 수행하지 않습니다.
- **Terse**(`terse-mcp`)는 BigQuery의 진짜 병목인 **2계층**을 정조준해 반복적인 `execute_sql` 분석 행과 중첩 `get_table_info` 스키마 배열을 `__terse_table__`로 무손실 중복 제거합니다. 단, 1계층 폴딩 도구 아래에 적층하지 않으면 1계층 스키마는 그대로 남습니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 로컬 `stdio` 서버들과 함께 `bigquery`를 `387` tok/턴(`80.3%` 절감)으로 폴딩하고 `>16KB` 하드 잘라내기 상한을 강제합니다. **정직한 한계:** 현재 `hardfence`는 `stdio` 전용(Web UI 미지원, 호스팅된 `mcp-toolbox`용 원격 Streamable HTTP/OAuth 프록시 미지원)이며 Python `3.11+`가 필수이고, Terse식 무손실 구조 직렬화 대신 페이지네이션 힌트가 포함된 `>16KB` 잘라내기를 수행합니다.

---

## 60초 자가 진단 및 설정 플레이북

```bash
# 1. 1계층 BigQuery + 동시 마운트 MCP 점유량을 오프라인으로 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 세션 비용의 주원인이 2계층 execute_sql / get_table_info 덤프인지 확인
uvx hardfence autopsy --days 7
```

- **로컬 `stdio`로 `mcp-toolbox`를 실행하는 경우:** `hardfence mcp-diet`로 묶어(`1,964 → 387` tok/턴, `80.3%` 절감) 1계층 폴딩과 `>16KB` 응답 안전 가드레일을 확보하고, 필요 시 무손실 테이블형 `execute_sql` 압축을 위해 **Terse**를 함께 결합하십시오.
- **원격 Streamable HTTP `mcp-toolbox` 엔드포인트에 연결하는 경우:** `hardfence`는 현재 `stdio` 전송만 지원하므로 **Atlassian `mcp-compressor`** 또는 **`mcpproxy-go`**를 선택하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 데이터 웨어하우스 비용은 매우 큰 편인데 왜 BigQuery MCP는 `1,964` 토큰에서 `Compact` 태그를 받나요?
`googleapis/mcp-toolbox`의 `bigquery.yaml`이 `9`개 도구 전체의 `description` 문자열을 단 `144` 토큰으로 억제했기 때문입니다(전체 원본 `1,964` 토큰). BigQuery의 실제 토큰 폭발은 `get_table_info`가 중첩 `RECORD`/`STRUCT` 컬럼을 쏟아내거나 `execute_sql`이 넓은 분석 테이블을 반환하는 **2계층(`tools/call`)**에서 발생합니다.

### 2. BigQuery MCP에서 토큰을 절약하는 가장 효과적인 SQL 습관은 무엇인가요?
탐색 쿼리를 실행하기 전 `execute_sql`에 `dry_run: true`를 전달해 문법과 스캔량을 확인하고, 넓은 `RECORD` 테이블에서 `SELECT *`를 피하며, 400개 컬럼짜리 `get_table_info` 트리 대신 `WHERE table_name = ...` 조건을 건 `INFORMATION_SCHEMA.COLUMNS`를 조회하는 것입니다.

### 3. `googleapis/mcp-toolbox`를 원격 Streamable HTTP로 운영해도 `mcp-diet`를 쓸 수 있나요?
아니요. `hardfence mcp-diet`는 현재 `stdio` 전송만 지원합니다. `mcp-toolbox` 인스턴스가 Streamable HTTP나 OAuth로 원격 실행 중이라면 **Atlassian `mcp-compressor`** 또는 **`mcpproxy-go`**를 사용하거나, 로컬에서 `mcp-toolbox --stdio`를 `mcp-diet` 뒤에서 실행하십시오.

### 4. BigQuery 분석 시 1계층 폴딩 도구와 `Terse`를 함께 써야 할까요?
`execute_sql`에서 구조가 동일한 20~100개 이상의 분석 결과 행을 자주 반환한다면 함께 쓰는 것이 좋습니다. 2계층의 **Terse**(`__terse_table__`)와 1계층 폴딩(`mcp-diet` / `mcp-compressor`)을 결합하면 `1,964`토큰 스키마와 반복적인 분석 행 키를 동시에 해결할 수 있습니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [MySQL MCP 토큰 벤치마크](./mysql.md)
- [MongoDB MCP 토큰 벤치마크](./mongodb.md)
