# HubSpot MCP (`@hubspot/mcp-server`) 토큰 벤치마크: 턴당 11,753 토큰 실측 및 페이지네이션 없는 읽기 도구 리스크

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

HubSpot의 공식 `@hubspot/mcp-server`를 사용하면 Claude Code, Cursor, Codex CLI, Antigravity 내부의 AI 에이전트가 로컬 `stdio`를 통해 직접 CRM 객체를 조회하고, 레코드와 연결(association)을 일괄 생성하며, 커스텀 CRM 속성을 수정하고, 인게이지먼트를 기록하며, 워크플로를 검사할 수 있습니다.

실시간 서버를 프로브한 결과 **21개 도구가 턴당 11,753 원본 토큰**(도구당 평균 **560 토큰**)을 소비하는 것으로 나타났습니다. 이 비용은 도구 설명에 들어간 이모지 기반 프롬프트 엔지니어링 블록, **깊이 13단계**의 일괄 연결 스키마, 중복된 속성 타입 열거형에서 비롯되며, 무엇보다 2계층에서 가장 위험한 점은 **12개 읽기 도구 중 8개가 `limit`이나 `page` 페이지네이션 매개변수를 전혀 제공하지 않는다**는 사실입니다.

---

## 데이터 출처 및 핵심 실측 지표

| 평가 항목 | 실측 수치 / 결론 | 산정 근거 및 기준 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` `tools/list` 실시간 프로브 (`mcp_probe.probe_server`) |
| **실측 대상 및 명령** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **노출 도구 수** | **21개** | 객체, 검색, 일괄 작업, 연결, 속성, 인게이지먼트, 워크플로 |
| **원본 스키마 비용 (1턴 기준)** | **11,753 tok/턴** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 결정론적 계산식 |
| **도구 당 평균 토큰** | **560 tok/도구** | `inputSchema`(`58.0%`)와 구조화된 설명 블록이 비용을 주도 |
| **최소화(Minified) 스키마 비용** | **5,037 tok/턴** | 구조화된 프롬프트 블록 및 `annotations` 제거 후 **-57.1%** 절감 |
| **폴딩 후 비용 (`hardfence mcp-diet`)** | **387 tok/턴** | **96.7% 절감** (`mcp_discover` + `mcp_invoke` 마이크로 커널) |
| **비대화 진단 태그** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | `inputSchema` `6,816` tok; 최대 깊이 `13`; `144`개 속성; `10`개 enum(`57`개 값) |

---

## 1계층 구조 해부: 이모지 가드레일과 13단계 깊이 CRM 트리

실시간 `@hubspot/mcp-server`의 `tools/list` 응답을 분석하면 21개 도구(전체 21개 도구 모두 MCP `annotations`와 총 18개의 `default` 값을 포함)에서 세 가지 구체적인 1계층 비대화 패턴이 드러납니다.

1. **설명문 내부의 이모지 프롬프트 엔지니어링 블록 (`3,576` tok):** 거의 모든 도구가 최상위 `description`에 `🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`(`Data Modification Warning...`) 같은 다단 구성 안내를 넣습니다. 그 결과 `hubspot-search-objects` 설명문은 **1,439자**, `hubspot-create-property`는 **1,073자**, `hubspot-create-engagement`는 **1,043자**에 달합니다.
2. **13단계 일괄 처리 트리와 10단계 검색 AST (`inputSchema` `6,816` tok = 58.0%):** `hubspot-batch-create-objects`는 `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]` 경로를 따라 **JSON 중첩 깊이 13단계**까지 내려갑니다. 한편 `hubspot-search-objects`(**원본 1,252 토큰**)는 `filterGroups -> filters -> operator` AST에서 **깊이 10단계**에 도달하며 `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN` 등 **13개 값의 연산자 열거형**을 탑재합니다.
3. **중복 정의된 속성 스키마 열거형:** `hubspot-create-property`(**원본 1,180 토큰**)와 `hubspot-update-property`(**원본 918 토큰**)는 동일한 6개 값 `type` 열거형과 10개 값 `fieldType` 열거형을 양쪽 도구 정의에 중복 선언합니다.

### `@hubspot/mcp-server` 최중량 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1,252** | 503 | 1,439자 Purpose/Guardrails 문구 + 10단계 `filterGroups`(13개 연산자 enum) |
| 2 | `hubspot-create-property` | **1,180** | 624 | 1,073자 설명문 + 6개 값 `type` 및 10개 값 `fieldType` 열거형 |
| 3 | `hubspot-update-property` | **918** | 544 | 동일한 `type` 및 `fieldType` 속성 DDL 열거형 중복 |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | 중첩된 일괄 연결 페이로드 스키마 + 가드레일 설명문 |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | **13단계 중첩** `inputs -> associations -> types -> associationCategory` 트리 |

최소화를 통해 `11,753 → 5,037` 토큰(`-57.1%`)으로 줄여도, 개발/워크스페이스 서버와 함께 쓰기에는 5,037 토큰이 여전히 무겁습니다. `hardfence mcp-diet`로 폴딩하면 21개 도구 전체가 턴당 **387 토큰(`-96.7%`)**으로 압축됩니다.

---

## 2계층 리스크: 읽기 도구 12개 중 8개 페이지네이션 부재 (`>50KB` 속성 덤프)

HubSpot MCP의 **2계층(`tools/call`)** 리스크가 구조적으로 심각한 이유는 **12개 읽기 도구 중 8개의 `inputSchema`에 `limit` 또는 `page` 매개변수가 전혀 없기 때문**입니다.

1. **상한 없는 스키마 및 속성 덤프 (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** 수백 개의 커스텀 Contact/Deal/Company 속성을 보유한 성숙한 HubSpot 포털에서 `hubspot-list-properties`를 호출하면 포털 전체 속성 정의와 드롭다운 옵션 배열이 한 번에 반환되어 **손쉽게 50KB를 초과**하며, `hubspot-get-workflow`는 다중 분기 워크플로 액션 트리 전체를 쏟아냅니다.
2. **프로젝션 없는 CRM 객체 배열 (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** 최소화된 `properties` 목록을 명시하지 않고 객체를 조회하면 타임스탬프, `archived` 플래그, 중첩 `associations`가 가득한 비대한 CRM 객체가 반환되어 이후 매 턴마다 재전송됩니다.

### 실무용 HubSpot 위생 관리 수칙

- **단일 속성 조회 우선:** 특정 필드를 확인할 때는 `hubspot-list-properties`로 포털 전체 카탈로그를 덤프하는 대신 `hubspot-get-property`를 호출하세요.
- **항상 `properties` + `limit` + `after` 함께 전달:** `hubspot-search-objects`와 `hubspot-list-objects`에서는 꼭 필요한 3–5개 `properties` 이름, 작은 `limit`(예: `10`–`25`), 그리고 `after` 커서 페이지네이션을 사용하세요.
- **`16KB` 응답 상한 적용:** `mcp-diet`의 `16KB` 절단 보호 레일로 예기치 않은 `hubspot-list-properties` 또는 `hubspot-get-workflow` 응답 폭주로부터 세션을 보호하세요.

---

## 6개 MCP 토큰 절감 솔루션 비교

고부하 워크스테이션(상시 연결 5개 서버 기준 **193개 도구 = 99,331 tok/턴**을 **387 tok/턴**, `-99.6%`로 폴딩)이나 CRM + 마케팅 운영 스택에서 6개 실제 솔루션은 서로 보완적인 각도로 HubSpot의 비대화를 해결합니다.

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프록시 0개 | Claude Code 내부에서 로컬 프록시 오버헤드 0 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택적 응답 상한 | Claude Code, Cursor, Codex, Antigravity | 초기 스키마 70%–97% 절감 | Rust 코어 + Python / TS / Rust CLI | `stdio`, Streamable HTTP, OAuth 및 `--shrinkfit`(>20k 자) 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | BM25 지연 검색 + Tool Poisoning Attack(TPA) 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker + DB + Web GUI | 성장/CRM용과 엔지니어링용 워크스페이스의 시각적 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 40%–80%+ (GitHub API JSON 59.1%) | Python `terse-mcp` 투명 프록시 | CRM 레코드 및 속성 배열용 무손실 `__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | HubSpot **96.7%** 절감 (11,753 → **387** tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | `<0.2ms` BM25 폴딩, `>50KB` 속성 덤프 대비 `16KB` 상한, 오프라인 사후 분석 |

### 솔루션별 상세 분석 및 솔직한 트레이드오프

1. **Anthropic Tool Search (`defer_loading`):** Claude Code 내부에서 속성 DDL 및 워크플로 도구를 지연 로딩해 초기 비용을 약 ~85% 절감합니다. *트레이드오프:* Anthropic API / Claude Code에 종속되어 Cursor나 Codex CLI로 이전할 수 없으며, 50KB짜리 `hubspot-list-properties` 응답을 제한하지 못합니다.
2. **Atlassian Labs `mcp-compressor`:** HubSpot의 이모지 가드레일과 열거형을 `get_tool_schema` + `invoke_tool` 뒤로 숨기고, 선택적 `--shrinkfit`(>20,000자)으로 폭주하는 `hubspot-list-properties` 덤프를 잡아냅니다. *트레이드오프:* 네이티브 컴파일 패키지가 필요하며 오프라인 세션 과금 사후 분석 기능이 없습니다.
3. **`mcpproxy-go`:** **TPA 격리**와 로컬 Go 데몬이 필요한 팀 환경(HubSpot과 커뮤니티 MCP 병행)에 적합합니다. *트레이드오프:* 개인 개발자에게는 추가 데몬 관리가 부담되며 무손실 2계층 JSON 압축은 제공하지 않습니다.
4. **MetaMCP:** Web GUI 네임스페이스로 `"HubSpot RevOps"`와 `"Code"`를 분리합니다. *트레이드오프:* Docker/Node.js + 데이터베이스가 필요하며 활성 CRM 워크스페이스 안에서는 여전히 11,753 HubSpot 토큰을 모두 초기 로딩합니다.
5. **Terse:** HubSpot의 반복적인 CRM 속성 배열과 `hubspot-search-objects` 결과 집합을 `__terse_table__`로 무손실 압축합니다. *트레이드오프:* 1계층 폴딩 도구 뒤에 적층하지 않으면 1턴의 11,753 토큰 스키마 세금을 줄이지 못합니다.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** 21개 HubSpot 도구를 **11,753 → 387 토큰/턴(-96.7%)**으로 폴딩하고, 페이지네이션 없는 `>50KB` `hubspot-list-properties` 및 `hubspot-get-workflow` 덤프를 `16KB`(`16,384` 바이트)에서 막아 주며, `token-autopsy`로 과거 재전송 비대화를 추적합니다. *솔직한 트레이드오프:* 현재 로컬 `stdio` 전용(Web UI 및 원격 Streamable HTTP / OAuth 프록시 미지원)이며, **Python 3.11+**가 필요하고, Terse식 무손실 인코딩 대신 `>16KB` 구간을 하드 절단합니다.

---

## 60초 자가 진단 및 HubSpot 절감 플레이북

```bash
# 1. HubSpot 및 함께 마운트된 MCP 스키마 비용을 오프라인으로 측정
uvx hardfence mcp-audit

# 2. 최근 7일간 속성 목록 덤프 및 프롬프트 캐시 붕괴 이력 확인
uvx hardfence autopsy --days 7
```

- **11,753 토큰짜리 1턴 세금 제거:** `@hubspot/mcp-server`를 **`hardfence mcp-diet`**(또는 **`mcp-compressor`** / **`defer_loading`**) 뒤로 배치해 속성 DDL과 일괄 연결 스키마가 필요할 때만 로드되게 하세요.
- **페이지네이션 없는 2계층 폭주 차단:** `hubspot-list-properties` 대신 `hubspot-get-property`를 쓰고, 검색/목록 호출 시 `properties` 프로젝션 + `limit`을 강제하며, 대량 CRM 내보내기가 잦다면 `mcp-diet` 아래에 **Terse**를 겹쳐 쓰세요.

---

## 자주 묻는 질문 (FAQ)

### 1. `@hubspot/mcp-server`는 도구가 21개뿐인데 왜 11,753 토큰에 달하나요?
두 가지 요인이 겹친 결과입니다. 이모지 기반 구조화 프롬프트(`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`)가 설명문에서 `3,576` 토큰을 차지하고, `inputSchema`(`6,816` tok = 58.0%)에 13단계 일괄 연결 객체, 10단계 검색 `filterGroups`, 그리고 `hubspot-create-property`와 `hubspot-update-property` 간 중복된 `type`/`fieldType` 열거형이 포함되어 있습니다.

### 2. 왜 HubSpot의 읽기 도구들이 2계층 컨텍스트 폭주에 취약한가요?
**12개 읽기 도구 중 8개**(`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow` 등)의 스키마에 `limit`이나 `page` 매개변수가 없기 때문입니다. 필드가 많은 성숙한 포털에서는 `hubspot-list-properties` 한 번으로 50KB 이상의 커스텀 속성 JSON이 단일 턴에 쏟아집니다.

### 3. HubSpot의 `hubspot-search-objects`는 필터링과 페이지네이션을 지원하나요?
네. `hubspot-search-objects`는 `filterGroups`, `properties`, `limit`, `after`를 지원합니다. 반환되는 CRM 객체가 비대해지지 않도록 항상 좁은 `properties` 배열과 작은 `limit`을 전달하세요.

### 4. HubSpot에는 `Terse`와 `hardfence mcp-diet` 중 무엇을 써야 하나요?
먼저 `hardfence mcp-diet`(또는 `mcp-compressor` / `defer_loading`)로 1턴 스키마를 **96.7%**(`11,753 → 387` tok) 줄이고 페이지네이션 없는 읽기 폭주를 `16KB`에서 막으세요. 그 다음 `16KB`–`50KB` 이하의 반복 키가 많은 다중 레코드 CRM 검색 목록을 자주 조회한다면 아래 계층에 `Terse`를 추가하세요.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- CRM 및 운영 분야 비교 도구: [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
