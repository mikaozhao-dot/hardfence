# SQLite MCP (`jparkerweb/mcp-sqlite`) 토큰 소비량 실측 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [简体中文](../../zh-CN/tools/sqlite.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

SQLite는 프로토타입, CLI 도구, 데스크톱 앱, 테스트 픽스처의 기본 로컬 영속화 계층이므로 개발자가 Claude Code, Cursor, Codex CLI, Antigravity에 가장 먼저 연결하는 데이터베이스 브리지 중 하나입니다. 벤치마크를 위해 로컬 `stdio` 서버를 직접 프로브하는 과정에서 중요한 생태계 런타임 이슈도 확인했습니다. Anthropic의 레거시 Python 패키지(`mcp-server-sqlite==2025.4.25`)는 최신 Python 3.14 / `mcp` 2.x 환경에서 즉시 크래시(`AttributeError: 'Server' object has no attribute 'list_resources'`)가 발생하기 때문에, 현재 활성 유지보수 중인 Node/TypeScript 구현체 [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite)(`npx -y mcp-sqlite :memory:`)가 정상 동작하는 로컬 `stdio` 기준선이 됩니다.

실시간 `stdio` 프로브로 직접 측정한 결과 `jparkerweb/mcp-sqlite`는 **`8`개 도구**를 노출하며 턴당 총 **`962` raw 토큰**을 소모합니다. `hardfence mcp-diet`가 이 `8`개 도구를 턴당 `387` 토큰(`59.8%` 절감)으로 폴딩하는 한편, 스키마 내부에는 MCP 2025 프로토콜 부산물(`execution: {"taskSupport": "forbidden"}`)과 분리된 CRUD+SQL 구조가 존재하며, 실제 비용 폭증 위험은 **2계층(`tools/call`)의 상한 없는 테이블 조회**에서 발생합니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `SQLite MCP (mcp-sqlite)` | 활성 JS/TS `jparkerweb/mcp-sqlite` stdio 서버 |
| **데이터 출처** | **로컬 워크스테이션 실측** | 실시간 `stdio` 프로브: `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **노출 도구 수** | **8개** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **원본 `tools/list` 점유량** | **962 tok/턴** | `description` `150` tok + `inputSchema` `577` tok + `execution` 메타데이터 `72` tok (도구 당 평균 `120` tok) |
| **스키마 경량화(Minified) 후** | **742 tok/턴** | `minify_tool_schema()` 적용 시 `-22.9%` (`execution` 메타데이터 제거 및 설명 축약) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **59.8% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Metadata noise` (메타데이터 노이즈) | 전체 8개 도구의 MCP 2025 `execution` 메타데이터 블록에 `7.5%`(`72` tok) 소모 |

---

## 1계층 분석: CRUD 분리 및 MCP 2025 `execution` 메타데이터 노이즈

[MySQL MCP](./mysql.md)(`mysql_query` 단일 도구 `77` tok) 같은 단일 도구 SQL 래퍼와 달리 `jparkerweb/mcp-sqlite`는 구조화된 테이블 CRUD(`create_record`, `read_records`, `update_records`, `delete_records`)와 원시 SQL(`query`), 카탈로그 조회(`db_info`, `list_tables`, `get_table_schema`)를 분리합니다.

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 드라이버 |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | 설명 `15` / `inputSchema` `133` | `table`, `data` 객체, `conditions` 필터 객체 (`depth 5`, `3`개 속성) |
| `read_records` | **152** | 124 | 설명 `19` / `inputSchema` `103` | `table`, `conditions`, `limit`, `offset` (`depth 5`, `4`개 속성) |
| `delete_records` | **135** | 108 | 설명 `16` / `inputSchema` `89` | `table`, `conditions` 객체 (`depth 5`, `2`개 속성) |
| `create_record` | **130** | 103 | 설명 `15` / `inputSchema` `86` | `table`, `data` 객체 (`depth 5`, `2`개 속성) |
| `query` | **116** | 89 | 설명 `21` / `inputSchema` `68` | 파라미터화된 `sql` 문자열과 `values` 배열 (`depth 5`, `2`개 속성) |
| `get_table_schema` | **95** | 67 | 설명 `20` / `inputSchema` `44` | 단일 `tableName` 파라미터 |
| `db_info` | **80** | 53 | 설명 `25` / `inputSchema` `27` | 인자 없는 DB 경로·크기·테이블 수 조회 |
| `list_tables` | **75** | 47 | 설명 `19` / `inputSchema` `27` | 인자 없는 사용자 테이블 열거기 |

원본 `tools/list` JSON 검사에서 도출된 핵심 1계층 발견은 다음과 같습니다.

1. **`execution: {"taskSupport": "forbidden"}` 블록이 순수 메타데이터 노이즈 `72` 토큰(`7.5%`)을 추가합니다.** `8`개 도구 전체가 동일한 `execution` 객체(도구 당 약 9토큰)를 출력합니다. 단독으로는 `72` 토큰이 작아 보이지만, 파라미터 이름을 하나도 바꾸지 않고도 경량화만으로 `962 → 742` 토큰(`execution` + 장황한 문구 합산 `-220` 토큰)이 즉시 감소하는 이유를 설명합니다.
2. **단독 ROI는 중간 수준이나 번들 ROI는 매우 높습니다.** `sqlite` 단독 폴딩(`962 → 387`, 턴당 `575` 토큰 절감)의 `59.8%` 절감률은 30턴 이상의 긴 세션에서는 유용하지만 [MongoDB MCP](./mongodb.md)(`34,827` tok)나 [Redis MCP](./redis.md)(`8,328` tok)에 비하면 작습니다. 반면 `sqlite`가 다중 서버 워크스테이션 스택(예: `193`개 도구 = `99,331` → `387` tok/턴, `99.6%` 절감의 5서버 기준선)에 포함되면 추가 마이크로커널 비용 `0`으로 `962` 토큰 전체가 제거됩니다.

---

## 2계층 분석: 무제한 `read_records`와 로컬 SQLite 상태 팽창

일상적인 에이전트 디버깅에서 SQLite 토큰 급증은 `tools/list`보다 **2계층(`tools/call`)**에서 비롯됩니다.

1. **`limit` / `offset` 누락된 `read_records`:** `read_records`가 선택 속성으로 `limit`와 `offset`을 노출하지만 `inputSchema`상 필수 항목이 아닙니다. 에이전트가 `limit` 없이 로컬 `cache.db`, `analytics.sqlite`, 스크래핑 데이터셋을 조회하면 단 하나의 JSON 페이로드로 수천 행을 끌어옵니다.
2. **`query`를 통한 대형 BLOB/JSON 텍스트 컬럼 조회:** 로컬 SQLite DB는 종종 직렬화된 JSON 페이로드, HTML 스냅샷, base64 블롭을 `TEXT` 컬럼에 저장합니다. `SELECT * FROM events LIMIT 25` 한 번만 실행해도 이스케이프된 JSON 문자열 `30KB–100KB`가 대화 기록에 주입될 수 있습니다.
3. **반복적인 스키마 탐색 (`get_table_schema`):** 20–40개 테이블이 있는 로컬 앱 DB에서 에이전트는 흔히 `list_tables` 호출 후 `get_table_schema`를 연달아 호출해 중복 컬럼 메타데이터 턴을 누적합니다.

### 실전 SQLite 비대화 완화 체크리스트
- **`read_records` 호출 시 항상 `limit`와 `offset` 지정** (예: `limit: 20`)하거나, `SELECT *` 대신 명시적 컬럼 프로젝션(`SELECT id, status, created_at`)으로 `query`를 사용하십시오.
- **`TEXT` 페이로드 블롭 무작정 덤프 금지:** 원시 컬럼을 읽기 전에 `SELECT id, length(payload) FROM events LIMIT 10`으로 길이를 먼저 확인하십시오.
- **초대형 응답 자동 상한 적용:** `hardfence mcp-diet`의 `>16KB` 잘라내기 가드레일(페이지네이션 힌트 포함)을 활성 상태로 유지하거나, 동질적인 넓은 행 배열을 반복 처리할 때는 `Terse`를 앞단에 배치하십시오.

---

## SQLite 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 대형 카탈로그 초기 약 ~85% | 내장(`defer_loading: true`), 추가 프로세스 0 | 순수 Claude 워크플로우에서 미들웨어 불필요 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 70%–97% (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | 다중 클라이언트 압축 + HTTP/OAuth 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | TPA 격리 + SARIF 보안 스캔 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | 무거운 SaaS/영상 워크스페이스로부터 로컬 DB 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON 59.1%; 행 배열 40%–80%+ | Python (`terse-mcp`) 투명 `stdio` 프록시 | `read_records` / `query` 결과에 무손실 `__terse_table__` 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | `mcp-sqlite` **59.8%** (`962 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | 무의존 BM25 폴딩 + `16KB` 잘라내기 가드레일 + `token-autopsy` |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 Claude Code 및 Anthropic API 내부에서 로컬 래퍼 프로세스를 피할 수 있지만, Cursor·Codex CLI·Antigravity에서는 재사용할 수 없으며 2계층 SQLite 덤프도 압축하지 않습니다.
- **Atlassian `mcp-compressor`**는 `stdio`와 Streamable HTTP/OAuth 전반에서 스키마 노이즈를 제거하고 선택형 `--shrinkfit`(20,000자 초과)을 제공하지만, 컴파일된 Rust/PyO3/napi-rs 의존성이 필요하며 세션 과금 분석 기능은 없습니다.
- **`mcpproxy-go`**는 도구 중독 공격(TPA) 격리와 내장 Web UI를 제공해 서드파티 커뮤니티 서버를 혼용할 때 유용하지만, `mcp-sqlite`가 주력 로컬 서버인 환경에서는 필요 이상으로 무거울 수 있습니다.
- **MetaMCP**는 로컬 DB 서버를 전용 Web GUI 워크스페이스로 분리해 주지만, 중앙에서 이미 MetaMCP를 운영 중이 아니라면 경량 로컬 SQLite 파일 하나를 위해 Docker + Node.js + 백엔드 DB를 띄우는 것은 과도합니다.
- **Terse**(`terse-mcp`)는 2계층 전용으로, `read_records`나 `query`가 균일한 객체의 대형 배열을 반환할 때 이상적이지만 단독으로는 `962`토큰의 1계층 스키마를 줄이지 못합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 외부 의존성과 네트워크 호출 없이 `mcp-sqlite`를 다른 `stdio` 도구들과 함께 턴당 `387` 토큰으로 폴딩합니다. **정직한 한계:** `hardfence`는 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 및 OAuth 프록시 미지원)이며 Python `3.11+`를 요구하고, Terse 방식의 무손실 구조 직렬화 대신 페이지네이션 힌트가 포함된 `>16KB` 하드 잘라내기 상한을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

```bash
# 1. 로컬 SQLite + 동반 MCP 스키마를 오프라인으로 측정 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. query/read_records 페이로드와 스키마 프리픽스 중 무엇이 7일 비용을 주도하는지 확인
uvx hardfence autopsy --days 7
```

- **단독 SQLite (`962` tok):** 폴딩으로 턴당 `575` 토큰(`59.8%`)을 절약하면서 `read_records`에 `limit` + `offset`을 전달하고 `SELECT *`에서 `TEXT` 블롭 컬럼을 제외하는 데 주력하십시오.
- **다중 서버 워크스페이스:** `mcp-sqlite`를 `hardfence mcp-diet`(또는 `mcp-compressor` / `defer_loading`) 내부에 번들링해 `8`개 SQLite 도구 전체가 공유 `387`토큰 마이크로커널로 폴딩되고 `>16KB` 잘라내기 안전 레일을 상속받도록 하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 공식 Python `mcp-server-sqlite` 대신 왜 `jparkerweb/mcp-sqlite`를 프로브했나요?
로컬 `stdio` 프로브 중 PyPI 패키지 `mcp-server-sqlite==2025.4.25`가 Python 3.14 / `mcp` 2.x 환경에서 즉시 크래시(`AttributeError: 'Server' object has no attribute 'list_resources'`)를 일으켰습니다. 활성 JS/TS 구현체인 `jparkerweb/mcp-sqlite`(`npx -y mcp-sqlite :memory:`)는 `stdio`로 깔끔하게 초기화되며 실제 사용 환경을 반영합니다.

### 2. SQLite MCP 벤치마크의 `Metadata noise` 태그는 무엇을 의미하나요?
`jparkerweb/mcp-sqlite`의 `8`개 도구 전체가 MCP 2025 스펙의 `execution: {"taskSupport": "forbidden"}` 블록을 포함하고 있어, 모델이 SQLite를 호출하는 데 필요한 스키마 정보를 전혀 추가하지 않으면서 `72` 토큰(전체 `962`토큰 서버의 `7.5%`)을 소비한다는 뜻입니다.

### 3. `mcp-diet`가 `mcp-sqlite`에서도 사용할 가치가 있을 만큼 충분히 절감되나요?
단독으로도 `962 → 387` 토큰(`59.8%` 절감)으로 턴당 `575` 토큰을 절약하며 무제한 `read_records` 호출을 막는 `>16KB` 잘라내기 안전 레일이 추가됩니다. 또한 `sqlite`가 더 무거운 데이터베이스·브라우저·SaaS 서버와 `387`토큰 마이크로커널을 공유할 때 ROI가 극적으로 상승합니다.

### 4. 2계층 토큰을 최소화하려면 `read_records`와 `query` 중 무엇을 써야 하나요?
단순 필터 조회에는 명시적인 `limit`와 `offset`을 지정한 `read_records`를 사용하고, 넓은 `TEXT`나 JSON 컬럼을 제외하기 위한 컬럼 프로젝션이나 `COUNT(*)` / `length()` 사전 확인이 필요할 때는 `query`로 전환하십시오.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [MySQL MCP 토큰 벤치마크](./mysql.md)
- [MongoDB MCP 토큰 벤치마크](./mongodb.md)
