# Salesforce MCP (`@tsmztech/mcp-server-salesforce`) 토큰 벤치마크: 턴당 7,351 토큰 실측 및 엔터프라이즈 SObject 페이로드 폭증 리스크

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/salesforce.md) | [简体中文](../../zh-CN/tools/salesforce.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

`@tsmztech/mcp-server-salesforce`를 통해 AI 에이전트를 Salesforce에 연결하면 RevOps 엔지니어와 Apex 개발자가 Claude Code, Cursor, Codex CLI, Antigravity 환경에서 직접 커스텀 객체를 조회하고, SOQL/SOSL 쿼리를 실행하며, 커스텀 필드와 권한을 관리하고, Apex 트리거를 배포하거나 디버그 로그를 추적할 수 있습니다.

로컬 워크스테이션 실측 기준 **15개 도구가 턴당 7,351 원본 토큰**(도구당 평균 **490 토큰**)을 소비하므로, Salesforce MCP는 1계층(Layer 1) 스키마 무게 기준 중위권에 해당합니다. 그러나 스키마 내부에 인라인 JSON/SOQL 튜토리얼과 고밀도 관리자 DDL 열거형이 결합되어 있으며, 실제 엔터프라이즈 Salesforce Org에 연결할 경우 **2계층(`tools/call`)** 응답—특히 300–800개 이상의 필드를 담은 `describe` 덤프, `limit` 없는 SOSL 전체 검색, 수 메가바이트 규모의 Apex 디버그 로그—가 컨텍스트 창을 순식간에 소진시킬 수 있습니다.

---

## 데이터 출처 및 핵심 실측 지표

| 평가 항목 | 실측 수치 / 결론 | 산정 근거 및 기준 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` `tools/list` 실시간 프로브 (`mcp_probe.probe_server`) |
| **실측 대상 및 명령** | `@tsmztech/mcp-server-salesforce` | `npx -y @tsmztech/mcp-server-salesforce` |
| **노출 도구 수** | **15개** | SObject 메타데이터, SOQL/SOSL, DML, Apex 클래스/트리거, 디버그 로그 |
| **원본 스키마 비용 (1턴 기준)** | **7,351 tok/턴** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 결정론적 계산식 |
| **도구 당 평균 토큰** | **490 tok/도구** | 최상위 설명(`48.9%`)과 `inputSchema`가 거의 절반씩 비중 차지 |
| **최소화(Minified) 스키마 비용** | **3,685 tok/턴** | 인라인 JSON 예시 및 설명문 제거 후 **-49.9%** 절감 |
| **폴딩 후 비용 (`hardfence mcp-diet`)** | **387 tok/턴** | **94.7% 절감** (`mcp_discover` + `mcp_invoke` 마이크로 커널) |
| **비대화 진단 태그** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | 최상위 설명 `3,593` tok; `15`개 enum(`72`개 값); 최대 깊이 `7` |

---

## 1계층 구조 해부: 인라인 SOQL/SOSL 매뉴얼과 17개 DDL 필드 열거형

`@tsmztech/mcp-server-salesforce`의 15개 도구(총 91개 속성, 15개 중 7개 도구에 `annotations` 포함)를 프로브해 보면 1계층 토큰 세금이 두 가지 축에서 발생하는 것을 확인할 수 있습니다.

1. **인라인 JSON 예시와 SOQL/SOSL 튜토리얼 (`3,593` tok = 전체의 48.9%):** 5개 핵심 도구가 최상위 `description` 안에 수 문단 분량의 사용 매뉴얼과 JSON 페이로드 예시를 직접 내장하고 있습니다. `salesforce_aggregate_query`(1,989자), `salesforce_manage_debug_logs`(JSON 예시 포함 1,471자), `salesforce_execute_anonymous`(1,263자), `salesforce_query_records`(1,121자), `salesforce_search_all`(SOSL JSON 예시 포함 1,076자)이 대표적입니다.
2. **관리자 DDL 열거형과 7단계 깊이의 SOSL 트리 (`inputSchema` `3,199` tok):** `salesforce_manage_field`(**원본 799 / 최소화 673 토큰**)는 `Checkbox`, `Currency`, `Date`, `Picklist`, `Lookup`, `MasterDetail` 등 **17개 값의 Salesforce 필드 `type` 열거형**과 `deleteConstraint` 열거형을 포함한 20개 속성을 묶고 있어, 텍스트 최소화만으로는 `-15.8%`밖에 줄어들지 않습니다. 한편 `salesforce_search_all`은 `objects.items.properties.fields.items.type` 경로에서 **JSON 중첩 깊이 7단계**에 도달하며 7개 값의 `withClauses.type` 열거형을 포함합니다.

### `@tsmztech/mcp-server-salesforce` 최중량 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `salesforce_aggregate_query` | **899** | 308 | 1,989자 분량의 SOQL `GROUP BY` / 집계 튜토리얼 및 인라인 예시 |
| 2 | `salesforce_search_all` | **836** | 406 | 1,076자 SOSL JSON 예시 + 7단계 깊이 `objects`/`withClauses` 스키마 |
| 3 | `salesforce_manage_field` | **799** | 673 | 20개 속성 + **17개 값** Salesforce DDL 필드 `type` 열거형 + `deleteConstraint` |
| 4 | `salesforce_manage_debug_logs` | **727** | 309 | 사용자/레벨/로그 조회용 JSON 예시를 포함한 1,471자 설명문 |
| 5 | `salesforce_query_records` | **536** | 214 | 1,121자 SOQL 쿼리 가이드 및 `fields`/`whereClause`/`orderBy` 규칙 |

인라인 튜토리얼을 잘라내는 스키마 최소화만으로도 `7,351 → 3,685` 토큰(`-49.9%`)까지 줄일 수 있으며, `hardfence mcp-diet`로 지연 폴딩(lazy folding)을 적용하면 15개 도구 전체 카탈로그가 턴당 **387 토큰(`-94.7%`)**으로 압축됩니다.

---

## 2계층 리스크: 800개 필드 SObject 폭주, `limit` 없는 SOSL, MB 단위 Apex 로그

프로덕션 CRM 환경에서는 Salesforce MCP의 **2계층(`tools/call`)** 응답이 7,351 토큰짜리 스키마를 손쉽게 압도합니다.

1. **엔터프라이즈 `describe` 폭증 (`salesforce_describe_object`, `salesforce_search_objects`):** 성숙한 Salesforce Org의 `Account`, `Opportunity`, `Contact` 같은 핵심 SObject는 흔히 **300–800개 이상의 커스텀 필드**를 보유합니다. `salesforce_describe_object`를 한 번 호출하면 모든 선택 목록(picklist) 값 배열, 수식 플래그, 관계명까지 포함한 전체 필드 메타데이터 딕셔너리가 한 번에 쏟아져 수십 KB 규모의 JSON 응답을 생성합니다.
2. **`salesforce_search_all`의 `limit` 미지원과 거대 Apex 디버그 로그 (`salesforce_manage_debug_logs`):** 실측 스키마를 검증하면 **`salesforce_search_all`에는 최상위 `limit` 매개변수가 아예 존재하지 않음**을 알 수 있습니다. 또한 `salesforce_manage_debug_logs`를 `includeBody=true`로 호출하면 수 메가바이트에 달하는 원시 Apex 실행 추적 로그가 모델 컨텍스트로 직접 유입됩니다.
3. **프로젝션 없는 SOQL 레코드 배열 (`salesforce_query_records`):** `fields` 배열을 넓게 지정해 수백 건의 CRM 레코드를 조회하면, 중복된 중첩 JSON 속성이 이후 모든 턴마다 계속 재전송됩니다.

### 실무용 Salesforce 위생 관리 수칙

- **목록 조회 전 집계 우선:** 먼저 `salesforce_aggregate_query`(`COUNT()`, `SUM()`, 그룹 요약)로 규모를 파악한 뒤, 꼭 필요한 `fields` 프로젝션과 작은 `limit`을 지정해 `salesforce_query_records`를 호출하세요.
- **디버그 로그는 기본 `includeBody=false` 유지:** `includeBody=false` 옵션으로 `salesforce_manage_debug_logs`를 호출해 로그 ID 목록부터 확인한 후, 정확한 대상 `logId`만 `16KB` 절단 보호 장치 뒤에서 가져오세요.
- **`salesforce_describe_object` 호출 방어:** `Account`/`Opportunity`처럼 필드가 비대한 객체는 출력이 폭증할 수 있으므로 `16KB` 응답 상한을 두거나(반복적인 SOQL 레코드 목록이라면 `Terse` 구조적 직렬화를 병행) 대비해야 합니다.

---

## 6개 MCP 토큰 절감 솔루션 비교

멀티 서버 엔지니어링 스택(예: 상시 연결된 5개 서버 총 **193개 도구 = 99,331 tok/턴**을 **387 tok/턴**, `-99.6%`로 폴딩)이나 CRM + 개발 통합 환경에서 6개 실제 도구는 저마다 뚜렷한 장단점을 가집니다.

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프록시 0개 | Claude Code 내부에서 별도 프록시 없이 네이티브 지연 로딩 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택적 응답 상한 | Claude Code, Cursor, Codex, Antigravity | 초기 스키마 70%–97% 절감 | Rust 코어 + Python / TS / Rust CLI | `stdio`, Streamable HTTP, OAuth 및 `--shrinkfit`(>20k 자) 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | BM25 탐색 + Tool Poisoning Attack(TPA) 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker + DB + Web GUI | CRM 관리자용과 코딩용 워크스페이스의 시각적 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 40%–80%+ (GitHub API JSON 59.1%) | Python `terse-mcp` 투명 프록시 | SOQL 레코드 배열 및 필드 목록의 무손실 `__terse_table__` 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Salesforce **94.7%** 절감 (7,351 → **387** tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | `<0.2ms` BM25 폴딩, `16KB` Apex 로그/`describe` 상한, 오프라인 세션 사후 분석 |

### 솔루션별 상세 분석 및 솔직한 트레이드오프

1. **Anthropic Tool Search (`defer_loading`):** Claude Code 내부에서 무거운 DDL/Apex 도구(`salesforce_manage_field`, `salesforce_write_apex`)를 필요할 때까지 지연 로딩해 초기 비용을 약 ~85% 절감합니다. *트레이드오프:* Claude/Anthropic API 생태계에 종속되며, 800개 필드짜리 `describe` 덤프를 압축하지 못합니다.
2. **Atlassian Labs `mcp-compressor`:** Salesforce의 인라인 SOQL/SOSL 튜토리얼을 깔끔하게 덜어내며, `salesforce_describe_object` 응답이 넘칠 때 `--shrinkfit`(>20,000자)으로 복구 가능한 축약을 제공합니다. *트레이드오프:* 컴파일된 네이티브 바이너리에 의존하며 오프라인 세션 과금 사후 분석 기능이 없습니다.
3. **`mcpproxy-go`:** **TPA 격리**와 SARIF 보안 검사를 제공하므로 Salesforce를 커뮤니티 MCP와 함께 운영하는 엔터프라이즈 RevOps 팀에 적합합니다. *트레이드오프:* 개인 사용자에게는 데몬 수명주기 관리가 다소 무겁고, SOQL 쿼리 행에 대한 무손실 2계층 JSON 압축은 지원하지 않습니다.
4. **MetaMCP:** Web GUI 네임스페이스로 `"Salesforce Ops"`와 `"Frontend/Backend Dev"`를 분리해 무관한 코드를 작성할 때 7,351 CRM 토큰을 싣지 않게 해 줍니다. *트레이드오프:* Docker/Node.js + 데이터베이스가 필요하며 활성 워크스페이스 내부에서는 스키마를 자동 폴딩하지 않습니다.
5. **Terse:** Salesforce의 **2계층** 반복 구조를 직접 공략해 `salesforce_describe_object`의 수백 개 필드 객체나 `salesforce_query_records`의 레코드 배열을 필드명 손실 없이 `__terse_table__`로 압축합니다. *트레이드오프:* 단독으로는 1턴의 7,351 토큰 스키마 세금을 줄이지 못합니다.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Salesforce 15개 도구를 **7,351 → 387 토큰/턴(-94.7%)**으로 압축하고, 수 MB급 `includeBody=true` Apex 디버그 로그나 800개 필드 `describe` 덤프를 `16KB`(`16,384` 바이트)에서 차단하며, `token-autopsy`로 과거 캐시 붕괴 구간을 진단합니다. *솔직한 트레이드오프:* 현재 로컬 `stdio` 전용(Web UI 및 원격 Streamable HTTP / OAuth 프록시 미지원)이며, **Python 3.11+**가 필요하고, Terse식 무손실 인코딩 대신 `>16KB` 구간을 페이지네이션 안내와 함께 하드 절단(hard truncation)합니다.

---

## 60초 자가 진단 및 Salesforce 절감 플레이북

```bash
# 1. Salesforce 및 함께 마운트된 MCP 스키마 비용을 오프라인으로 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 SObject describe 및 Apex 디버그 로그 응답 스노우볼 현상 점검
uvx hardfence autopsy --days 7
```

- **관리자 DDL 스키마를 1턴에서 치우기:** `@tsmztech/mcp-server-salesforce`를 **`hardfence mcp-diet`**(또는 **`mcp-compressor`** / **`defer_loading`**)로 감싸 `salesforce_manage_field`(`799` tok)와 `salesforce_aggregate_query`(`899` tok)가 필요할 때만 로드되게 하세요.
- **엔터프라이즈 Org 길들이기:** `mcp-diet`의 `16KB` 상한과 함께 항상 `salesforce_aggregate_query` 선행 호출, 디버그 로그 `includeBody=false` 고정, 그리고 대량 다중 행 SOQL 내보내기가 잦다면 **Terse** 적층을 결합하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. `@tsmztech/mcp-server-salesforce`는 도구가 15개뿐인데 왜 도구당 평균 490 토큰이나 쓰나요?
전체 `7,351` 토큰 중 거의 절반(`3,593` 토큰 = `48.9%`)이 도구 설명에 삽입된 인라인 SOQL/SOSL 튜토리얼과 JSON 사용 예시(`salesforce_aggregate_query` 하나만 1,989자)이며, 나머지 `inputSchema`(`3,199` tok)에도 7단계 검색 트리와 `salesforce_manage_field`의 17개 값 Salesforce 필드 `type` 열거형이 들어 있기 때문입니다.

### 2. 실제 Salesforce Org에서 `salesforce_describe_object`가 왜 그렇게 위험한가요?
운영 중인 `Account`, `Opportunity`, `Contact` 객체에는 흔히 300–800개 이상의 커스텀 필드와 긴 선택 목록 배열이 쌓여 있습니다. 보호 장치 없이 `salesforce_describe_object`를 한 번 호출하면 수십 KB의 JSON 메타데이터가 반환되어 이후 모든 턴마다 계속 재전송됩니다.

### 3. `salesforce_search_all`은 페이지네이션이나 `limit`을 지원하나요?
아니요. 프로브된 `inputSchema`를 확인하면 `salesforce_search_all`에는 최상위 `limit` 매개변수가 없습니다. 결과 크기를 제한해야 할 때는 `limit`과 명시적 `fields` 프로젝션을 지원하는 `salesforce_query_records`를 사용하고, `16KB` 절단 보호 레일을 항상 켜 두세요.

### 4. Salesforce에서 `Terse`와 `hardfence mcp-diet`를 함께 써야 할까요?
워크플로에서 `16KB`–`50KB` 이하의 대용량 SOQL 쿼리 배열(`salesforce_query_records`)이나 커스텀 필드 메타데이터를 반복 조회한다면 함께 쓰는 것이 좋습니다. `mcp-diet`가 1턴 스키마를 `94.7%`(`7,351 → 387` tok) 줄여 주고, `Terse`가 2계층 출력에서 반복되는 CRM 키를 무손실로 중복 제거합니다.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- CRM 및 운영 분야 비교 도구: [HubSpot MCP](./hubspot.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [PostgreSQL MCP](./postgresql.md)
