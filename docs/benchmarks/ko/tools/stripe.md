# Stripe MCP (`@stripe/mcp@0.2.5`) 토큰 벤치마크: 22개 결제 도구가 턴당 6,357 토큰을 쓰는 이유와 93.9% 절감법

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [简体中文](../../zh-CN/tools/stripe.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항(로컬 `stdio` 전용, Python `3.11+` 필요, `16KB` 초과 응답 하드 절단, Web UI 또는 원격 HTTP 프록시 미제공)도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

AI 코딩 에이전트나 결제 운영(billing-ops) 에이전트를 Model Context Protocol(MCP)로 Stripe에 직접 연결하면 고객 조회, 인보이스 확인, 구독 변경, 분쟁(dispute) 처리를 즉시 수행할 수 있습니다—1턴 프롬프트 무게를 확인하기 전까지는 말이죠. `@stripe/mcp@0.2.5 --tools=all`을 **로컬 워크스테이션 실측**으로 프로브한 결과, 사용자가 프롬프트를 한 글자도 보내기 전에 **22개 도구**가 **턴당 6,357 토큰**(도구당 평균 **289 토큰**)을 주입합니다. 이를 `hardfence mcp-diet` 뒤로 폴딩하면 초기 상주 비용이 **턴당 387 토큰**(**-93.9%**)으로 떨어집니다.

중요한 버전 경계로, `@stripe/mcp@0.2.5`는 `@stripe/mcp` 계열의 **마지막 로컬 `stdio` 릴리스**입니다. `@stripe/mcp@0.3.x`부터 Stripe는 도구 정의를 서버 측 호스티드 원격 엔드포인트(`https://mcp.stripe.com`)로 이전했으며, 이 변화는 트랜스포트 선택과 래핑 가능한 최적화 프록시 종류를 바꿉니다.

---

## 데이터 출처 및 정량 요약

| 평가 항목 | 실측 수치 | 증거 및 방법론 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | `mcp_probe.probe_server`를 통한 실시간 `stdio` `tools/list` 캡처 |
| **프로브 명령** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | 결정론적 토큰 계산식: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **노출 도구 수** | `22`개 | 마지막 로컬 `stdio` 빌드(`0.2.5`)의 전체 `--tools=all` 카탈로그 |
| **원본 초기 스키마 토큰** | `6,357` tok/턴 | 최상위 `description` `1,796` + `inputSchema` `2,970` + `annotations`/`execution` `1,591` |
| **도구 당 평균 토큰** | `289` tok | 중복된 인자 설명문과 메타데이터 때문에 일반 경량 API보다 높음 |
| **최소화(Minified) 스키마 토큰** | `3,031` tok/턴 | 스키마/메타데이터 정리(`minify_tool_schema()`)만으로 **-52.3%** 절감 |
| **폴딩 후 토큰 (`mcp-diet`)** | **`387`** tok/턴 | `mcp_discover` + `mcp_invoke` 마이크로 커널로 **93.9% 절감** |
| **주요 비대화 원인** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | 인자별 docstring 이중 기재 + 전 도구 `annotations` 및 `execution` 키 부착 |

---

## Stripe MCP가 초기에 6,357 토큰을 소비하는 이유 (1계층 분석)

100개 이상의 원시 엔드포인트를 쏟아내는 REST 자동 변환 OpenAPI 래퍼와 달리 `@stripe/mcp@0.2.5`는 엄선된 `22`개 결제·문서 도구만 등록합니다. 그럼에도 원본 스키마가 `6,357` 토큰(도구 당 `289` tok)에 달하는 이유는 세 가지 구체적인 1계층 메커니즘 때문입니다.

1. **인자별 Docstring 이중 기재 (최상위 설명 `1,796` 토큰):** Stripe의 TypeScript 도구 정의는 도구 최상위 `description` 안에 매개변수를 불릿 목록(`It takes several arguments:` 뒤 `- name (str): ...`)으로 나열한 뒤, `inputSchema.properties[*].description` 안에 정확히 같은 설명을 한 번 더 반복합니다. `create_coupon`에서는 최상위 설명이 665자, 속성 설명이 643자를 차지하며, `update_subscription`은 최상위 설명만 885자를 내장합니다.
2. **`description`과 `inputSchema` 바깥의 메타데이터 오버헤드 (`1,591` 토큰 = 25.0%):** `22`개 도구 모두가 MCP `annotations`(`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`)와 `execution` 블록을 함께 탑재합니다. 이 두 비매개변수 메타데이터 키만 합쳐 `1,591` 토큰으로, 서버 전체 1턴 세금의 4분의 1을 차지합니다.
3. **중첩 구독 스키마와 상태 열거형 (`Deep schemas`, `Redundant enums`):** `update_subscription`은 `items.items.properties.id.type` 경로에서 JSON 중첩 깊이 `6`에 도달하며 4개 값의 `proration_behavior` 열거형을 가집니다. 또한 `list_subscriptions`는 8개 값의 `status` 열거형을, `search_stripe_documentation`은 8개 값의 카테고리 열거형을 내장합니다.

### `@stripe/mcp@0.2.5` 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | 인자 설명문 이중 기재(`665` + `643`자) + 할인/통화 매개변수 검증 |
| `update_subscription` | `599` | `239` | `885`자 최상위 docstring + 깊이 6 `items` 배열 + `proration_behavior` 열거형 |
| `update_dispute` | `570` | `268` | `683`자 최상위 docstring + 증빙 제출 매개변수 정의 + `annotations` |
| `list_subscriptions` | `366` | `201` | 8개 값 구독 `status` 열거형 + `customer`/`price` 필터 설명 |
| `list_disputes` | `323` | `159` | 페이지네이션 커서/`limit` 설명 + `charge`/`payment_intent` 필터 메타데이터 |

`2,970` 토큰이 `inputSchema`에, `3,387` 토큰이 중복 docstring과 `annotations`/`execution` 메타데이터에 있으므로, `hardfence`의 무손실 스키마 최소화만으로도 지연 탐색 전에 `@stripe/mcp`를 **52.3%**(`6,357` → `3,031` 토큰) 절감할 수 있습니다. 여기에 `mcp-diet` 폴딩을 적용하면 상시 1턴 비용이 **387 토큰/턴**(**-93.9%**)으로 줄어들며, [HubSpot MCP](./hubspot.md)나 [n8n MCP](./n8n.md) 같은 무거운 CRM·자동화 서버와 함께 마운트해도 동일한 `387` 토큰 상한을 유지합니다.

---

## 2계층 비용 리스크: `tools/call`에서의 Stripe 객체 스노우볼링

[Home Assistant MCP](./home-assistant.md)(`88,301` 토큰) 같은 초대형 서버에 비하면 `6,357` 토큰의 1계층 스키마는 완만해 보이지만, **2계층(`tools/call` 응답 비대화)**은 결제 디버깅 세션 비용을 빠르게 증폭시킵니다.

- **깊게 중첩된 Stripe JSON 객체 (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`):** Stripe의 API 페이로드는 넓고 깊은 중첩 구조로 유명합니다. 인보이스 객체 하나마다 `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address`, `metadata` 블록이 포함됩니다. `list_invoices`나 `list_payment_intents`에 `limit: 10`만 요청해도 **16KB–40KB+**의 반복적인 JSON이 반환되어 대화 이력 속 이후 모든 턴마다 재전송됩니다.
- **상한 없는 문서 검색 (`search_stripe_documentation`):** 문서 조회 도구의 `inputSchema`에는 **`limit` 매개변수가 없습니다**. 따라서 `"Stripe webhook signature verification"`이나 `"Subscription proration"`처럼 포괄적인 질의를 던지면 수 KB짜리 문서 청크 여러 개가 메시지 기록에 그대로 주입됩니다.
- **프롬프트 캐시 TTL 만료:** 결제/고객지원 디버깅 중 엔지니어는 종종 5분 이상 작업을 멈추고 Stripe Dashboard 로그를 확인하거나 로컬에서 웹훅 페이로드를 테스트합니다. 이때 제공자 프롬프트 캐시가 만료되면 전체 `tools/list` 접두사와 재전송된 `tools/call` JSON이 다시 캐시 미스 또는 캐시 쓰기 요율로 과금됩니다.

### Stripe MCP를 위한 실전 2계층 완화 수칙

1. **`limit` 축소 및 ID 사전 필터링:** `list_invoices`, `list_payment_intents`, `list_subscriptions` 호출 시 항상 `limit: 5`~`10`을 지정하고, 목록 조회 전에 `customer`, `payment_intent`, `status`로 범위를 좁히세요.
2. **문서 질의 범위 제한:** `search_stripe_documentation`의 `question` 문자열은 단일 API 객체나 단일 오류 코드에 맞춰 좁고 구체적으로 작성하세요.
3. **대량 청구 목록 상한 적용 또는 구조적 압축:** 1계층 폴딩에 `hardfence`의 결정론적 `>16KB` 절단 보호 레일을 결합해 50건 인보이스 덤프 사고를 막거나, 모든 라인 아이템 필드를 무손실로 유지하며 표 형태 Stripe 객체 목록을 감사해야 한다면 **Terse**를 적층하세요.
4. **v0.2.5 대 v0.3.x 트랜스포트 구분:** 로컬 `stdio`에서 `@stripe/mcp@0.2.5 --tools=all`(또는 `--tools=invoices.read,customers.read`)을 고정해 쓴다면 모든 `stdio` 프록시(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, `Terse`)가 바로 동작합니다. Stripe의 호스티드 `https://mcp.stripe.com`(`@stripe/mcp@0.3.x`+)으로 이전한다면 HTTP/OAuth 지원 프록시(`mcp-compressor`, `mcpproxy-go`, `MetaMCP`) 또는 Anthropic 네이티브 `defer_loading`이 필요합니다.

---

## Stripe 워크플로를 위한 6개 MCP 토큰 절감 도구 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | 로컬 미들웨어 없음; Claude 내부에서 호스티드 `https://mcp.stripe.com`과 깔끔하게 연동 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70%–97% 절감 | Rust 코어; Python / TS / Rust CLI + OAuth/HTTP | `@stripe/mcp@0.2.5`(`stdio`)와 호스티드 `https://mcp.stripe.com`(`HTTP` + OAuth) 모두 연결 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | 결제 MCP와 서드파티 MCP 혼용 시 Tool Poisoning Attack(TPA) 격리 및 SARIF 검사 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + Web GUI | JSON 수정 없이 `"Billing Ops"` 워크스페이스와 일상 코딩 워크스페이스 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 40%–80%+ (GitHub API 59.1%) | Python `terse-mcp` 투명 프록시 | 깊은 `list_invoices` 배열에 대한 무손실 `__terse_table__` / `__terse_dict__` 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Stripe **93.9%** (`6,357 → 387`); 5-서버 기준 **99.6%** (`193`개 도구, `99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 무의존성 오프라인 BM25 프록시(`mcp-diet`) + `token-autopsy` 사후 분석 및 `>16KB` 상한 |

### Stripe 환경에서 `hardfence`의 솔직한 아키텍처 트레이드오프

- **로컬 `stdio` 전용 (`@stripe/mcp@0.2.5` 또는 로컬 `stdio` 브리지):** `hardfence mcp-diet`는 Web UI나 Stripe 호스티드 `https://mcp.stripe.com`(`0.3.x`)용 원격 Streamable HTTP / OAuth 프록시를 제공하지 않습니다. Streamable HTTP 기반 원격 OAuth가 필수라면 **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, 또는 **Anthropic `defer_loading`**을 선택하세요.
- **Python `3.11+` 런타임 및 `16KB` 하드 절단:** 로컬에 Python `3.11+`가 필요하며, **Terse**식 무손실 JSON 구조 인코딩 대신 `>16KB` 응답을 페이지네이션 안내와 함께 하드 절단합니다. 다중 페이지 `list_invoices` 배열을 온전히 끌어와야 하는 워크플로에서는 **Terse**를 적층하거나 `limit`을 조이세요.

---

## 60초 자가 진단 및 구성 플레이북

미들웨어를 선택하기 전에 먼저 Stripe의 `6,357` 토큰 스키마와 비대한 2계층 인보이스 페이로드 중 무엇이 세션 비용을 소모하는지 확인하세요.

```bash
# 1. 로컬 MCP 구성의 정확한 1턴 스키마 무게 측정 (오프라인, 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션에서 프롬프트 캐시 붕괴 및 대용량 도구 응답 점검
uvx hardfence autopsy --days 7
```

- **`@stripe/mcp@0.2.5` 단독 실행 시:** `--tools=all`(`22`개 도구, `6,357` tok)을 읽기 전용 스코프로 좁히거나 `mcp-diet`로 폴딩하면 1턴 오버헤드가 **387 토큰**으로 떨어집니다.
- **커머스 및 CRM 서버와 동시 마운트 시:** `@stripe/mcp@0.2.5`, [Shopify Dev MCP](./shopify.md)(`7,459` tok), [HubSpot MCP](./hubspot.md)(`11,753` tok)를 단일 `mcp-diet` 래퍼 뒤로 묶으면 합계 `25,569` 토큰의 스키마 풀이 **턴당 387 토큰**으로 붕괴합니다.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `@stripe/mcp@0.2.5`는 도구가 22개뿐인데 6,357 토큰이나 사용하나요?
피할 수 있는 두 가지 패턴이 `tools/list` 페이로드를 키웁니다. 모든 도구가 최상위 `description`과 `inputSchema.properties[*].description` 양쪽에 매개변수 설명을 반복 기재하고(`1,796` + `2,970` 토큰), `22`개 도구 모두에 `annotations` 및 `execution` 블록(`1,591` 토큰의 순수 메타데이터 오버헤드)이 붙어 있기 때문입니다.

### 2. `@stripe/mcp@0.2.5`와 `@stripe/mcp@0.3.x` 사이에 무엇이 달라졌나요?
`@stripe/mcp@0.2.5`는 도구 스키마를 내장한 마지막 로컬 `stdio` 빌드(`--tools=all` 기준 `22`개 도구)입니다. `@stripe/mcp@0.3.x`에서는 Stripe가 도구 정의를 호스티드 원격 엔드포인트 `https://mcp.stripe.com`으로 옮겼기 때문에, `hardfence mcp-diet` 같은 로컬 `stdio` 전용 프록시는 고정된 `@stripe/mcp@0.2.5` 구성에 적용되며, 원격 OAuth 연결에는 Atlassian `mcp-compressor`, `mcpproxy-go`, 또는 Anthropic `defer_loading`이 적합합니다.

### 3. Stripe만 단독으로 쓰더라도 `mcp-diet` 뒤로 폴딩하면 비용이 절감되나요?
네. `@stripe/mcp@0.2.5 --tools=all` 기준 폴딩은 1턴 스키마 오버헤드를 `6,357` 토큰에서 `387` 토큰(**-93.9%**)으로 줄여 줍니다. 또한 Stripe가 [Shopify Dev MCP](./shopify.md)나 [WordPress MCP](./wordpress.md) 같은 서버와 `.mcp.json` 프로필을 공유할 때는 `387` 토큰짜리 마이크로 커널 비용이 마운트된 모든 서버에 분산되므로 절감 폭이 더욱 커집니다.

### 4. 스키마를 폴딩했는데도 왜 `list_invoices`와 `list_payment_intents`가 여전히 컨텍스트를 급증시키나요?
1계층 폴딩은 초기 `tools/list` 스키마만 제거하기 때문입니다. `list_invoices`를 한 번 호출해 전체 Stripe 인보이스 객체 10–20건을 받으면 깊게 중첩된 `lines.data`, `tax`, `payment_method_details` JSON이 대화 기록에 들어가 이후 매 턴마다 재전송됩니다. `limit: 5`를 전달하고 `customer`로 필터링하며 `hardfence`의 `16KB` 절단 보호 레일이나 **Terse** 무손실 압축을 함께 사용하세요.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- 비교 대상 도구: [Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
