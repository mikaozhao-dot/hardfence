# MySQL MCP (`benborla/mcp-server-mysql`) 토큰 소비량 벤치마크 및 단독 폴딩 역효과 분석

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mysql.md) | [简体中文](../../zh-CN/tools/mysql.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

대부분의 MCP 토큰 벤치마크는 50개, 100개 이상의 도구를 노출하는 비대한 엔터프라이즈 카탈로그만 다룹니다. [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql)은 정반대의 엔지니어링 교훈을 증명합니다. **업스트림 MCP 서버가 이미 극도로 초경량일 때, 이를 스키마 폴딩 프록시로 단독 래핑하면 오히려 토큰 청구액이 증가합니다.**

소스 코드 정의(`index.ts` 51–180행)에서 직접 추출한 결과 `benborla/mcp-server-mysql`은 턴당 **`77` raw 토큰**만 소모하는 **1개 도구**(`mysql_query`)만 노출합니다. `hardfence mcp-diet`는 고정 `387`토큰 마이크로커널(`mcp_discover` + `mcp_invoke`)을 사용하므로 `mysql`을 단독으로 폴딩하면 **턴당 `+310` 토큰이 추가(`-402.6%` 절감, 즉 순손실)**됩니다. 정직한 엔지니어링이라면 ROI가 마이너스인 구성을 명확히 짚어내야 하며, 스키마 폴딩은 다중 서버 번들이나 `googleapis/mcp-toolbox`(`mysql.yaml`, 11개 도구)처럼 더 큰 타입드 카탈로그를 위해 남겨 두어야 합니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `MySQL MCP (benborla/mcp-server-mysql)` | 단일 도구 읽기 전용 SQL 실행기 (`index.ts:51-180`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`benborla/mcp-server-mysql`](https://github.com/benborla/mcp-server-mysql) (`commit b9c714e182422b9f18437242b80cf003adf1c7ea`)에서 추출 |
| **노출 도구 수** | **1개** | `mysql_query` (`sql` 문자열 파라미터) |
| **원본 `tools/list` 점유량** | **77 tok/턴** | `description` `22` tok + `inputSchema` `38` tok (도구 당 평균 `77` tok) |
| **스키마 경량화(Minified) 후** | **77 tok/턴** | `0%` 변화 (이미 최소 구조) |
| **단독 폴딩 (`hardfence mcp-diet`)** | **387 tok/턴** | **-402.6% (단독 래핑 시 `+310` tok 순오버헤드 발생!)** |
| **비대화 분류 태그** | `Compact` (컴팩트형) | 단독 폴딩 시 음수 손익분기점 경계 사례; 2계층 SQL 결과 주의 필요 |

---

## 1계층 분석: 단독 폴딩이 원문 노출보다 비용이 더 큰 이유

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 드라이버 |
| :--- | :---: | :---: | :--- | :--- |
| `mysql_query` | **77** | 77 | 설명 `22` / `inputSchema` `38` | 필수 `sql` 문자열 속성 1개 (`depth 3`, `1`개 속성, 열거형 `0`) |

모든 스키마 폴딩 프록시는 0보다 큰 고정 마이크로커널 비용(`mcp-diet`는 `387` 토큰이며, `mcp-compressor`나 `mcpproxy-go` 역시 유사한 래퍼 스키마 오버헤드를 가짐)을 수반합니다. 이로 인해 명확한 수학적 손익분기점이 형성됩니다.

- **`benborla/mcp-server-mysql` 단독 실행 시:** 원본 `mysql_query`는 턴당 `77` 토큰을 소모하지만, `mcp-diet`로 단독 래핑하면 턴당 `387` 토큰을 쓰게 되어 **턴당 `310` 토큰 순손실(`-402.6%`)**이 발생하고 첫 쿼리 실행 전에 `mcp_discover` 왕복까지 추가됩니다. **1개 도구 `77`토큰짜리 서버는 절대 단독으로 폴딩하지 마십시오.**
- **다중 서버 `.mcp.json` 스택 내부 번들링 시:** [MongoDB MCP](./mongodb.md)(`34,827` tok), [Supabase MCP](./supabase.md)(`10,500` tok), [Redis MCP](./redis.md)(`8,328` tok) 또는 5개 상주 워크스테이션 스택(`193`개 도구 = `99,331` → `387` tok/턴, `99.6%` 절감) 같은 무거운 서버와 함께 마운트하면 `387`토큰 마이크로커널 비용은 이미 이웃 서버들이 상쇄합니다. 이 공유 BM25 인덱스에 `mysql_query`를 편입하면 **1계층 한계 비용이 `0` 토큰**이 되어 MySQL을 쓰지 않는 턴마다 `77` 토큰을 그대로 절약할 수 있습니다.
- **대안 11도구 타입드 MySQL 서버:** 반면 `googleapis/mcp-toolbox`의 `mysql.yaml`은 `execute_sql`, `list_tables` 등 `11`개의 타입드 도구를 정의하므로 1계층 스키마 비용이 1,000토큰 이상으로 올라가며 혼합 GCP/DB 스택 내에서 폴딩 시 양의 절감 효과를 냅니다.

---

## 2계층 분석: 최소형 MySQL MCP에서도 컨텍스트가 폭발하는 지점

`benborla/mcp-server-mysql`은 별도의 `list_tables`, `describe_table`, `limit` 스키마 파라미터 없이 *모든* 메타데이터 조회와 데이터 읽기를 단일 `mysql_query` 도구로 통과시키기 때문에, **실제 토큰 낭비의 100%가 2계층(`tools/call`)에서 발생합니다.**

1. **상한 없는 `SELECT *` 쿼리:** `inputSchema`에 필수 `limit` 필드가 없으므로 에이전트는 탐색적 디버깅 중 `SELECT * FROM orders`나 `SELECT * FROM users`를 실행해 수백 개의 넓은 JSON 행 객체를 대화 기록에 쏟아냅니다.
2. **잡음이 심한 `INFORMATION_SCHEMA.COLUMNS` 덤프:** ([PostgreSQL MCP](./postgresql.md)의 `get_object_details`나 [SQLite MCP](./sqlite.md)의 `get_table_schema`와 달리) 컴팩트한 `describe_table` 도구가 없기 때문에 모델은 흔히 `SELECT * FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = ...`를 호출하여 데이터베이스 내 모든 컬럼마다 `PRIVILEGES`, `CHARACTER_SET_NAME`, `COLLATION_NAME`, `EXTRA`, `GENERATION_EXPRESSION` 등 수십 개의 메타데이터 컬럼을 반환합니다.
3. **반복적인 JSON 행 키:** MySQL 50행을 객체 배열 JSON으로 반환하면 모든 컬럼 이름이 이후 모든 턴마다 평문으로 50번씩 반복 재전송됩니다.

### 실전 MySQL 비대화 완화 체크리스트
- **`INFORMATION_SCHEMA` 컬럼 명시적 프로젝션:** 프로젝트 규칙(`CLAUDE.md` 등)을 통해 `INFORMATION_SCHEMA.COLUMNS`에서 `SELECT *` 대신 `COLUMN_NAME, DATA_TYPE, IS_NULLABLE, COLUMN_KEY`만 선택하도록 에이전트에 지시하십시오.
- **`LIMIT` 및 컬럼 프로젝션 강제:** 탐색성 `mysql_query` 호출에는 명시적 컬럼 목록과 `LIMIT 20`(또는 `COUNT(*)` 선행 확인)을 요구하십시오.
- **1계층 폴딩 없이도 2계층 가드레일 유지:** `mysql`이 다중 서버 `mcp-diet` 번들 안에 있다면 `hardfence`의 `>16KB` 잘라내기 가드레일이 무분별한 `SELECT *` 덤프의 세션 오염을 막아줍니다. 50KB 미만의 대규모 다중 행 MySQL 출력을 잘라내지 않고 자주 처리한다면 `Terse`(`__terse_table__`)를 결합해 반복 컬럼 키를 무손실 중복 제거하십시오.

---

## MySQL 워크플로우를 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 대형 카탈로그 약 ~85% (77 tok 단독은 지연 불필요) | 내장(`defer_loading: true`), 추가 프로세스 0 | `mysql_query`는 코어 로드 유지, 무거운 동반 서버만 지연 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 대형 카탈로그 70%–97% (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | 다중 서버 또는 HTTP/OAuth 번들에 적합 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | 다중 서버 스택에서 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | MySQL과 커뮤니티 MCP 혼용 시 TPA 격리 제공 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | 무관한 대형 도구 묶음으로부터 MySQL 프로필 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON 59.1%; 행 배열 40%–80%+ | Python (`terse-mcp`) 투명 `stdio` 프록시 | **`mysql_query` 단독 환경에서 가장 높은 ROI**, 넓은 행 배열 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | **단독 -402.6%** (`77 → 387`); 5서버 번들 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | 정직한 `mcp-audit`가 초소형 서버 자동 식별 + `16KB` 덤프 상한 |

### 정직한 아키텍처 트레이드오프
- **단독 환경에서 `Terse`가 우세한 이유:** `benborla/mcp-server-mysql`은 1계층 비대화가 사실상 0(`77` 토큰)이므로, **Terse**(`terse-mcp`)만이 387토큰 1계층 파사드를 추가하지 않고 `mysql_query` 행 배열의 반복 컬럼 키를 `__terse_table__`로 중복 제거하여 순수 MySQL 세션에서 양의 단독 절감 효과를 제공합니다.
- **Anthropic `defer_loading` / Tool Search**는 Claude Code와 Anthropic API 환경에서 `mysql_query`는 비지연(`defer_loading: false`)으로 두고 동반하는 무거운 서버만 지연할 때 가장 효과적이지만, 타 클라이언트로 이전되지 않습니다.
- **Atlassian `mcp-compressor` 및 `mcpproxy-go`** 역시 `mcp-diet`와 동일한 단일 서버 손익분기점 물리를 따르므로 다른 무거운 `stdio` 또는 원격 HTTP/OAuth 서버가 활성화된 경우에만 `mysql`을 함께 번들링하십시오.
- **MetaMCP**는 Docker/Node.js 기반의 최소형 `"SQL-Only"` 워크스페이스를 구축해 코딩 에이전트가 무관한 서버를 짊어지지 않게 해주지만 Docker 및 DB 인프라 오버헤드가 따릅니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 오프라인 `mcp-audit` 검사를 통해 `387` 토큰보다 작은 서버를 즉시 경고합니다. **정직한 한계:** `mcp-diet`는 현재 `stdio` 전용(Web UI 및 원격 HTTP/OAuth 프록시 미지원)이며 Python `3.11+`를 요구하고, `mysql` 단독 래핑 시 `+310` 토큰이 추가되며, Terse 방식의 무손실 테이블 인코딩 대신 `>16KB` 하드 잘라내기 상한을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

사용 중인 MySQL 서버가 단독 구성인지, 아니면 다중 서버 병목 속에 숨어 있는지 먼저 확인하십시오.

```bash
# 1. 설정 내 모든 MCP 서버를 오프라인으로 점검 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. SELECT * 2계층 응답이 MySQL 세션을 부풀리고 있는지 7일 기록 분석
uvx hardfence autopsy --days 7
```

- **`benborla/mcp-server-mysql`이 유일한 MCP인 경우 (`77` 토큰):** 1계층은 래핑하지 않은 채 유지하고, 반복적인 대규모 행 배열을 자주 조회한다면 **Terse**(`terse-mcp`)를 앞단에 배치하는 것을 고려하십시오.
- **`mysql`이 무거운 서버와 동시 마운트된 경우** ([Redis MCP](./redis.md), [MongoDB MCP](./mongodb.md), [BigQuery MCP](./bigquery.md) 등): 단일 `hardfence mcp-diet` 번들에 함께 포함시켜 `Σ(전체 서버) + 77` 대신 총 `387` 토큰만 지불하고 실수로 인한 `SELECT *` 폭주를 막는 `16KB` 잘라내기 가드레일까지 확보하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `hardfence mcp-diet`는 `benborla/mcp-server-mysql`에서 `-402.6%` 토큰 절감률을 기록하나요?
`benborla/mcp-server-mysql`은 `77` raw 토큰만 쓰는 단일 `mysql_query` 도구를 노출하는 반면, `mcp-diet`의 `mcp_discover` + `mcp_invoke` 마이크로커널은 `387` 토큰의 고정 비용을 갖기 때문입니다. 따라서 `77`토큰 서버를 단독 래핑하면 `310` 토큰이 늘어납니다(`-402.6%`). `mysql`이 더 무거운 MCP 서버들과 `387`토큰 마이크로커널을 공유할 때만 순절감이 발생합니다.

### 2. 모든 MySQL MCP 서버가 ~77 토큰 수준인가요?
아닙니다. `benborla/mcp-server-mysql`은 의도적으로 설계된 최소형 단일 도구 래퍼입니다. `googleapis/mcp-toolbox`의 `mysql.yaml` 같은 다른 구현체는 `11`개의 타입드 도구(`execute_sql`, `list_tables` 등)를 정의하므로 [PostgreSQL MCP](./postgresql.md)(`1,286` tok)나 [BigQuery MCP](./bigquery.md)(`1,964` tok)에 훨씬 가까운 스키마 거동을 보입니다.

### 3. 단독 `benborla/mcp-server-mysql` 구성에서 실제로 토큰을 절감해 주는 도구는 무엇인가요?
**Terse**(`inth3shadows/terse`)입니다. 1도구 SQL 서버에서 발생하는 비대화의 `100%`는 1계층(`tools/list`)이 아니라 2계층(`tools/call` 행 배열 및 `INFORMATION_SCHEMA` 출력)에서 발생하기 때문입니다.

### 4. 에이전트가 `mysql_query`로 MySQL 테이블 전체를 덤프하는 것을 어떻게 막나요?
에이전트 지침에 `LIMIT`와 명시적 컬럼 프로젝션을 강제하고 `INFORMATION_SCHEMA.COLUMNS`에 대한 `SELECT *`를 금지하며, 다중 서버 번들 내 `hardfence mcp-diet`의 `>16KB` 잘라내기 가드레일이나 `mcp-compressor --shrinkfit`을 하드 서킷 브레이커로 활용하십시오.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [SQLite MCP 토큰 벤치마크](./sqlite.md)
- [BigQuery MCP 토큰 벤치마크](./bigquery.md)
