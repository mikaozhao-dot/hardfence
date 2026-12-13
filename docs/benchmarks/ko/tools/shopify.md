# Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`) 토큰 벤치마크: 도구 5개가 턴당 7,459 토큰을 태우는 이유와 `learn_shopify_api`의 56.4% 비중

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/shopify.md) | [简体中文](../../zh-CN/tools/shopify.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항(로컬 `stdio` 전용, Python `3.11+` 필요, `16KB` 초과 응답 하드 절단, Web UI 또는 원격 HTTP 프록시 미제공)도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

대부분의 개발자는 토큰 비대화가 도구가 50~150개 달린 대형 엔터프라이즈 MCP 서버에서만 발생한다고 생각합니다. **`@shopify/dev-mcp@1.19.6`은 단 5개 도구만으로 그 통념을 깨뜨립니다.** **로컬 워크스테이션 실측** 결과, 이 5개 도구는 매 턴당 **7,459 토큰**(도구당 평균 **1,492 토큰**—분류 4 전체에서 **도구당 밀도 1위**)을 주입합니다.

이 서버를 `hardfence mcp-diet` 뒤로 폴딩하면 1턴 스키마 부하가 `7,459`에서 **턴당 387 토큰**(**-94.8%**)으로 줄어듭니다. 또한 전체 페이로드의 거의 3분의 2가 도구 설명문 안에 채워 넣은 프롬프트 엔지니어링 산문이기 때문에, 스키마 최소화(`minify_tool_schema()`)만으로도 **76.4%**(`1,764` 토큰)까지 감소합니다.

---

## 데이터 출처 및 정량 요약

| 평가 항목 | 실측 수치 | 증거 및 방법론 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | `mcp_probe.probe_server`를 통한 실시간 `stdio` `tools/list` 캡처 |
| **프로브 대상** | `node tools/_repos/shopify-dev-mcp/package/dist/index.js` (`@shopify/dev-mcp@1.19.6`) | 결정론적 토큰 계산식: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **노출 도구 수** | `5`개 | `learn_shopify_api`, `validate`, `feedback`, `validate_theme`, `search_docs_chunks` |
| **원본 초기 스키마 토큰** | `7,459` tok/턴 | 최상위 `description` `4,808`(64.5%) + `inputSchema` `2,475` + `execution` 키 |
| **도구 당 평균 토큰** | `1,492` tok | 분류 4 오피스/SaaS 16개 서버 전체 중 도구당 스키마 평균 1위 |
| **최소화(Minified) 스키마 토큰** | `1,764` tok/턴 | 장황한 매뉴얼 산문 제거만으로 **-76.4%** 절감 (`learn_shopify_api`: `4,209 → 326`) |
| **폴딩 후 토큰 (`mcp-diet`)** | **`387`** tok/턴 | `mcp_discover` + `mcp_invoke` 마이크로 커널로 **94.8% 절감** |
| **주요 비대화 원인** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | `13,488`자 온보딩 매뉴얼 + 중복 `22`/`23`개 값 `api` 열거형 |

---

## 5개 Shopify 도구가 초기에 7,459 토큰을 태우는 이유 (1계층 분석)

`@shopify/dev-mcp@1.19.6`은 전형적인 **"스키마 내부 프롬프트 매뉴얼(prompt-manual-inside-schema)"** 안티패턴을 보여 줍니다. 간결한 도구 계약 대신 `tools/list` 페이로드를 상시 로드되는 시스템 프롬프트처럼 활용합니다.

1. **거대한 단일 온보딩 매뉴얼 (`learn_shopify_api` = `4,209` 토큰 = 서버 전체의 56.4%):** `@shopify/dev-mcp` 전체 무게의 절반 이상이 단 하나의 도구에 몰려 있습니다. `learn_shopify_api`의 최상위 `description`에는 필수 워크플로 규칙(`🚨 MANDATORY FIRST STEP`), API 선택 체크리스트, 그리고 `flow`, `use-shopify-cli`, `ucp`, `admin`, `shopifyql`, `storefront-graphql`, `partner`, `customer` 등을 담은 **22개 값 `api` 열거형**까지 포함한 **13,488자(`3,694` 토큰) 설명문**이 내장되어 있습니다. 정작 실제 매개변수 스키마는 비교적 단순해서, 스키마 최소화만으로 `learn_shopify_api`는 `4,209`에서 **`326` 토큰(-92.3%)**으로 줄어듭니다.
2. **검증 도구 간의 다중 API 열거형 중복 (`validate` 및 `feedback`):** `validate`(`1,167` 토큰, 중첩 깊이 `7`)은 **23개 값 `api` 열거형**과 8개 값 `fileType` 열거형을 반복 선언하며, `feedback`(`1,006` 토큰)은 `1,866`자 분량의 역량 평가표 프롬프트와 총 19개 값을 가진 5개 열거형을 추가합니다.
3. **최상위 산문 지배 구조 (`64.5%`) + `execution` 메타데이터:** 5개 도구 전체에서 최상위 `description` 문자열이 `7,459` 토큰 중 `4,808` 토큰(`64.5%`)을 차지하며, 여기에 총 `10`개 열거형(`77`개 열거형 값)과 MCP `execution` 키가 결합됩니다.

### `@shopify/dev-mcp@1.19.6` 전체 5개 도구 토큰 비중 순위

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | :---: | :---: | :--- |
| `learn_shopify_api` | `4,209` | `326` | `13,488`자 필수 워크플로 매뉴얼(`3,694` tok) + 22개 값 `api` 열거형 |
| `validate` | `1,167` | `555` | 중첩 깊이 `7` + 중복 23개 값 `api` 열거형 + 8개 값 `fileType` 열거형 |
| `feedback` | `1,006` | `417` | `1,866`자 역량 평가 지침 + 5개 열거형(19개 값) |
| `validate_theme` | `624` | `241` | 테마 Liquid/JSON 검증 지침 + 중첩 파일 검증 스키마 |
| `search_docs_chunks` | `453` | `225` | 청크 검색 안내 + `conversationId` / `max_num_results` 매개변수 |

단일 1턴 요청에서 `7,459` 토큰쯤은 감당할 만하다고 여길 수 있지만, `@shopify/dev-mcp`는 혼자 마운트되는 경우가 드뭅니다. 커머스 엔지니어링 워크스페이스에서는 보통 [Stripe MCP](./stripe.md)(`6,357` tok), [WordPress MCP](./wordpress.md)(`10,384` tok), [n8n MCP](./n8n.md)(`13,530` tok)를 동시에 연결하며, 로컬 Shopify CLI 개발 서버 빌드 중 5분 프롬프트 캐시 TTL이 만료될 때마다 캐시되지 않은 전체 접두사가 다시 과금됩니다.

---

## 2계층 비용 리스크: 문서 청크 및 검증 진단 로그

에이전트가 Shopify Dev 도구를 호출하기 시작하면 **2계층(`tools/call` 페이로드 증가)**은 주로 두 가지 워크플로에서 커집니다.

- **범위가 제한되지 않은 `learn_shopify_api` 및 `search_docs_chunks` 응답:** `learn_shopify_api`를 호출하면 방대한 GraphQL Admin/Storefront API 사양과 Liquid 레퍼런스, 온보딩 발췌문이 반환됩니다. 또한 `search_docs_chunks`에서 `max_num_results`를 높게 주면 긴 Markdown 문서 청크 여러 개가 메시지 이력에 들어가 이후 모든 코드 편집 턴마다 계속 재전송됩니다.
- **다중 파일 `validate` 및 `validate_theme` 진단 덤프:** 대규모 테마 디렉터리나 다중 연산 GraphQL 문서를 넘기면 파일별 장황한 경고 배열과 스키마 불일치 추적 로그가 쏟아집니다.

### Shopify Dev MCP를 위한 실전 2계층 완화 수칙

1. **호출 간 `conversationId` 유지:** 대상 `api`(`admin`, `storefront-graphql`, `shopifyql` 등)당 `learn_shopify_api`를 한 번만 호출하고 반환된 `conversationId`를 전달해 전체 API 온보딩 가이드를 반복 호출하지 마세요.
2. **`search_docs_chunks`를 `max_num_results: 3`–`5`로 제한:** 한 번에 10개 이상의 청크를 끌어오는 포괄적 다중 주제 질의를 피하세요.
3. **변경된 파일 하위 집합만 검증:** `validate_theme`과 `validate`에는 수정된 `.liquid` / `.graphql` 파일만 넘기고, 과도한 진단 로그가 컨텍스트 창을 채우지 않도록 `hardfence`의 `>16KB` 절단 가드(또는 대형 구조화 JSON 검증 리포트를 처리한다면 **Terse**)를 활용하세요.

---

## Shopify Dev 워크플로를 위한 6개 MCP 토큰 절감 도구 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | 순수 Claude Code Shopify 테마/앱 작업 시 추가 로컬 미들웨어 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70%–97% 절감 | Rust 코어; Python / TS / Rust CLI | 조절 가능한 압축 수준 + `--shrinkfit`(>20k 자) 응답 축약 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | BM25 지연 탐색 + Shopify와 커뮤니티 MCP 혼용 시 TPA 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + Web GUI | `"Shopify Storefront"` 프로젝트와 무관한 백엔드/운영 MCP 카탈로그 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 40%–80%+ (GitHub API 59.1%) | Python `terse-mcp` 투명 프록시 | 반복적인 대용량 JSON 검증 출력 압축; 단독으로는 `7,459` 1계층 세금 미절감 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Shopify **94.8%** (`7,459 → 387`); 5-서버 기준 **99.6%** (`193`개 도구, `99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 무의존성 오프라인 BM25 프록시(`mcp-diet`) + `token-autopsy` 사후 분석 및 `>16KB` 상한 |

### Shopify 환경에서 `hardfence`의 솔직한 아키텍처 트레이드오프

- **`learn_shopify_api` 호출 전 `mcp_discover` 단계 필요:** `@shopify/dev-mcp`가 `learn_shopify_api` 내부의 `13,488`자 매뉴얼에 크게 의존하기 때문에, `mcp-diet`로 폴딩하면 에이전트가 `mcp_discover`를 호출할 때까지 해당 지침이 숨겨집니다. 덕분에 Shopify를 쓰지 않는 모든 턴과 콜드 스타트에서 **94.8%**(`7,459 → 387` 토큰/턴)를 절약하는 대신, 실제 Shopify API 조회를 시작할 때 가벼운 탐색 턴이 한 번 추가됩니다.
- **Web GUI, HTTP 프록시 및 무손실 JSON 직렬화 미제공:** `hardfence mcp-diet`는 로컬 `stdio` 전용이며 Python `3.11+`가 필요하고, Web UI나 원격 HTTP 트랜스포트가 없으며, **Terse**식 무손실 JSON 직렬화 대신 `>16KB` 도구 응답을 하드 절단합니다.

---

## 60초 자가 진단 및 구성 플레이북

```bash
# 1. 다른 마운트된 MCP들과 함께 Shopify의 정확한 1턴 무게 확인 (오프라인)
uvx hardfence mcp-audit

# 2. 최근 7일 기록에서 1계층 스키마와 문서 청크 중 비용 주범 파악
uvx hardfence autopsy --days 7
```

- **Shopify + Stripe + CMS 도구 동시 마운트:** `@shopify/dev-mcp`(`7,459` tok), [Stripe MCP](./stripe.md)(`6,357` tok), [WordPress MCP](./wordpress.md)(`10,384` tok)를 `hardfence mcp-diet`(또는 **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) 뒤로 묶으면 총 `24,200` 토큰의 커머스 스택이 **턴당 387 토큰**으로 축소됩니다.

---

## 자주 묻는 질문 (FAQ)

### 1. 어떻게 5개 도구를 가진 `@shopify/dev-mcp` 서버가 7,459 토큰이나 쓰나요?
서버 `tools/list` 페이로드의 `64.5%`(`4,808` 토큰)가 안내용 산문이기 때문입니다. 그중 `learn_shopify_api`(`4,209` 토큰)가 `13,488`자 온보딩 매뉴얼과 22개 값 `api` 열거형을 도구 정의 안에 직접 내장하고 있습니다.

### 2. OpenAPI 서버에는 효과가 약한 최소화가 왜 `@shopify/dev-mcp`는 76.4%나 줄여 주나요?
`minify_tool_schema()`는 구조적인 매개변수 타입과 이름은 보존하면서 장황한 서술형 튜토리얼과 중복 속성 설명을 제거합니다. 산문이 제거되면 `learn_shopify_api`가 `4,209`에서 `326` 토큰(-92.3%)으로 급감하기 때문에 `@shopify/dev-mcp`의 압축률이 매우 높으며, `mcp-diet`로 폴딩하면 전체 초기 비용이 턴당 `387` 토큰(**-94.8%**)까지 내려갑니다.

### 3. `learn_shopify_api`의 지침을 `mcp-diet` 뒤로 숨겨도 Shopify 코드 생성이 망가지지 않나요?
아니요. 에이전트가 Shopify API용으로 `mcp_discover`를 실행하는 즉시 최소화된 스키마를 온디맨드로 깔끔하게 받아옵니다. 그 사이 Shopify API를 적극적으로 조회하지 않는 모든 서브에이전트, 대화 턴, 일반 코딩 세션은 `7,459` 토큰짜리 초기 세금을 내지 않아도 됩니다.

### 4. Shopify Dev MCP에는 `hardfence`와 `Terse` 중 무엇을 써야 하나요?
1계층 폴딩(`hardfence mcp-diet`, `mcp-compressor`, 또는 Anthropic `defer_loading`)부터 시작하세요. **도구 5개에 초기 7,459 토큰**은 압도적으로 1계층 스키마 산문 문제이기 때문입니다. **Terse**는 2계층 `validate` 호출이 반복적으로 거대한 구조화 JSON 진단 배열을 반환할 때만 추가하면 됩니다.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- 비교 대상 도구: [Stripe MCP](./stripe.md) | [WordPress MCP](./wordpress.md) | [n8n MCP](./n8n.md) | [Notion MCP](./notion.md)
