# WordPress MCP (`docdyhr/mcp-wordpress`) 토큰 벤치마크: 73개 평면 REST 도구 대 3-메타도구 어댑터, 10,384 토큰 96.3% 절감법

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [简体中文](../../zh-CN/tools/wordpress.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항(로컬 `stdio` 전용, Python `3.11+` 필요, `16KB` 초과 응답 하드 절단, Web UI 또는 원격 HTTP 프록시 미제공)도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

WordPress 브리지는 다른 어떤 CMS 생태계보다도 MCP 아키텍처의 근본적 분기점을 선명하게 보여 줍니다. `docdyhr/mcp-wordpress`(`mcp-wordpress@4.2.20`)를 **공개 저장소 스키마 추출**로 분석해 보면, 모든 WordPress REST 엔드포인트를 개별 평면 도구로 노출할 경우 도구당 평균 크기는 비교적 가벼워도(`142` 토큰/도구) 총 **73개 도구**가 쌓여 **턴당 10,384 토큰**에 도달합니다.

중요한 점은 이 `73`개 도구에 장황한 다문단 docstring이 없기 때문에 단순한 스키마 최소화만으로는 효과가 미미하다는 것입니다(`10,384` → `8,623` 토큰, **-17.0%**). 대신 1턴 비용을 줄이려면 구조적 폴딩이 필요합니다. **3개 메타 도구**만 노출하는 WordPress 공식 GPL-2.0 `WordPress/mcp-adapter` 아키텍처로 전환하거나, `docdyhr/mcp-wordpress`를 `hardfence mcp-diet` 뒤로 감싸 1턴 스키마 부하를 **턴당 387 토큰**(**-96.3%**)으로 낮춰야 합니다.

---

## 데이터 출처 및 정량 요약

| 평가 항목 | 추출 수치 | 증거 및 방법론 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** | 공개 저장소 및 npm 빌드 아티팩트 정적 추출 |
| **대상 저장소** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **노출 도구 수** | `73`개 | 평면 REST 엔드포인트별 도구 카탈로그 (Cursor의 40개 도구 상한 초과) |
| **원본 초기 스키마 토큰** | `10,384` tok/턴 | 최상위 `description` `2,584` + `inputSchema` `6,405` + `title` 메타데이터 필드 `9`개 |
| **도구 당 평균 토큰** | `142` tok | 개별 도구는 작지만 73개 엔드포인트에 걸친 누적 **도구 난립(`Tool sprawl`)**이 심각함 |
| **최소화(Minified) 스키마 토큰** | `8,623` tok/턴 | `minify_tool_schema()`로 `-17.0%`만 감소 — 최소화만으로는 도구 난립 해결 불가 |
| **폴딩 후 토큰 (`mcp-diet`)** | **`387`** tok/턴 | `mcp_discover` + `mcp_invoke` 마이크로 커널로 **96.3% 절감** |
| **주요 비대화 원인** | `Redundant enums`(중복 열거형), `Tool sprawl`(도구 난립) | 73개 평면 REST 엔드포인트 + 반복되는 글/페이지/댓글 상태 열거형 |

---

## 73개 평면 WordPress 도구가 최소화에 잘 줄지 않는 이유 (1계층 분석)

문서 설명이 거대해 최소화만으로 산문 비대화의 `76.4%`가 사라지는 [Shopify Dev MCP](./shopify.md)와 달리, `docdyhr/mcp-wordpress`는 **수평적 도구 난립(horizontal tool sprawl)**을 겪고 있습니다.

1. **REST 엔드포인트당 1개 도구 분할 (`73`개 도구):** `dist/tools/index.js` 카탈로그는 WordPress 관리를 `wp_seo_*` `11`개, `wp_performance_*` `6`개, `wp_list_*` `7`개, 글(post) 6개, 댓글 7개, 페이지 6개, 사용자 6개, 미디어 5개, 카테고리 5개, 태그 5개, 캐시 4개, 인증 3개, 애플리케이션 비밀번호 3개 도구로 잘게 쪼갭니다. 총 `178`개 속성(최대 깊이 `5`)에서 `inputSchema`가 `6,405` 토큰(`61.7%`)을 차지하는 반면 설명문은 `2,584` 토큰(`24.9%`)뿐입니다.
2. **반복되는 상태 및 역할 열거형 (`15`개 열거형, `70`개 값):** `wp_create_post`, `wp_update_post`, `wp_list_posts`와 페이지/댓글 엔드포인트들이 동일한 WordPress 상태 열거형(`publish`, `draft`, `pending`, `private`, `future`)을 반복 선언합니다.
3. **최소화가 실패하는 이유 (`-17.0%`에 그침)와 IDE 상한 돌파:** 이미 간결한 73개 도구에서 산문을 걷어내도 `8,623`개의 구조 토큰이 남으며, 여전히 **Cursor의 40개 도구 하드 상한을 초과**합니다(`73 > 40`). 토큰 무게와 도구 수 제한을 동시에 해결하려면 메타 도구 폴딩(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, 또는 `defer_loading`)만이 답입니다.
4. **`WordPress/mcp-adapter`와의 아키텍처 대비:** 주목할 점은 공식 `WordPress/mcp-adapter`(GPL-2.0)가 **단 3개의 탐색/실행 메타 도구**(`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`)만 노출함으로써 평면 REST 난립을 원천 회피한다는 것입니다. 이는 `mcp-diet`가 모든 `stdio` MCP 서버 외부에서 제공하는 정확한 메타 도구 패턴과 맞닿아 있습니다.

### `docdyhr/mcp-wordpress` 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | 글 필드 + 반복되는 `status`/`comment_status`/`ping_status` 열거형 |
| `wp_update_post` | `581` | `367` | `wp_create_post` 스키마 미러링 + 대상 글 `id` 및 분류 체계(taxonomy) 배열 |
| `wp_list_posts` | `456` | `282` | 페이지네이션, 날짜 범위, 작성자/카테고리/태그 필터 및 정렬 열거형 |
| `wp_list_users` | `271` | `120` | `per_page`/`page` 페이지네이션 필드 없는 역할/컨텍스트 필터링 매개변수 |
| `wp_switch_auth_method` | `265` | `229` | 다중 인증 방식 전환 스키마 (`app-password`, `jwt`, `cookie` 등) |

---

## 2계층 비용 리스크: 페이지네이션 누락 및 렌더링된 Gutenberg HTML 덤프

`10,384` 토큰짜리 스키마를 `387` 토큰으로 폴딩한 뒤에도 **2계층(`tools/call` 페이로드 비대화)**이 WordPress 편집 세션을 빠르게 압도할 수 있습니다.

- **19개 읽기/목록 도구의 `per_page`/`page` 제한 누락:** `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions`, `wp_seo_site_audit` 같은 도구들은 `inputSchema`에 `per_page`나 `page` 상한을 노출하지 않습니다. 플러그인이 수십 개, 사용자 계정이 수백 개, 혹은 리비전 이력이 깊은 성숙한 사이트에서는 한 번의 호출로 제한 없는 JSON 배열이 쏟아집니다.
- **렌더링된 HTML + Gutenberg 블록 (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`):** WordPress REST 객체는 원문과 렌더링된 HTML 필드(`content.rendered`, `excerpt.rendered`), 장황한 `<!-- wp:paragraph -->` 구텐베르크 블록 주석, Yoast/SEO 메타 블록, 그리고 모든 글 레코드마다 붙는 `_links` HAL 하이퍼미디어 배열을 함께 반환합니다.
- **발행 미리보기 중 프롬프트 캐시 만료:** WordPress 관리자 확인, CSS 수정, 플러그인 디버깅을 오가다 보면 흔히 5분 프롬프트 캐시 TTL 창을 넘기게 되어, 메시지 기록에 남은 정리되지 않은 모든 REST 페이로드가 다시 전액 과금됩니다.

### WordPress MCP를 위한 실전 2계층 완화 수칙

1. **항상 `per_page`(예: `5`–`10`) 제한 및 `status` 필터 적용:** `wp_list_posts` 등 페이지네이션 지원 엔드포인트에서는 기본 10–100건 배치 대신 작은 `per_page`를 유지하세요.
2. **편집 도중 전체 사이트 감사 및 리비전 덤프 자제:** `wp_get_post_revisions`, `wp_search_site`, `wp_seo_site_audit`는 일상적인 사전 점검이 아니라 표적 진단용으로만 사용하세요.
3. **`WordPress/mcp-adapter` 대 `mcp-diet` + `Terse` 비교 선택:** 스택이 `WordPress/mcp-adapter`(GPL-2.0) 기반 WordPress 6.8+ Abilities API를 지원한다면 네이티브 3-메타도구 탐색을 쓸 수 있습니다. `stdio` 상에서 `docdyhr/mcp-wordpress`를 사용한다면 `hardfence mcp-diet`(`10,384 → 387` tok + `>16KB` 절단 보호 레일)로 감싸고, 구조화된 글 배열을 대량으로 읽을 때는 선택적으로 **Terse**를 적층하세요.

---

## WordPress 워크플로를 위한 6개 MCP 토큰 절감 도구 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | Claude 전용 WordPress 콘텐츠 워크플로를 위한 로컬 미들웨어 0구성 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70%–97% 절감 | Rust 코어; Python / TS / Rust CLI | 로컬 도구와 원격 HTTP/OAuth 엔드포인트를 함께 연결할 때 강점 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | Cursor의 40개 도구 상한을 깔끔하게 우회 + TPA 보안 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + Web GUI | GUI 워크스페이스를 통해 `"WordPress CMS"` 서버를 코딩 도구와 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 40%–80%+ (GitHub API 59.1%) | Python `terse-mcp` 투명 프록시 | 반복적인 WordPress REST JSON 키 중복 제거; 73개 도구 수 자체는 못 줄임 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | WordPress **96.3%** (`10,384 → 387`); 5-서버 기준 **99.6%** (`193`개 도구, `99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 73개 도구를 Cursor 40개 상한 아래로 폴딩(`387` tok) + `>16KB` 절단 가드 |

### WordPress 환경에서 `hardfence`의 솔직한 아키텍처 트레이드오프

- **`stdio` 트랜스포트 및 Python `3.11+` 필요:** `hardfence mcp-diet`는 `npx -y mcp-wordpress` 같은 로컬 `stdio` 서버는 깔끔하게 래핑하지만, 팀 전체에서 WordPress MCP를 원격 호스팅할 때 필요한 Web UI나 원격 Streamable HTTP / OAuth 프록시는 제공하지 않습니다. 원격 HTTP 엔드포인트에는 **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, 또는 **MetaMCP**를 사용하세요.
- **하드 `>16KB` 절단 대 무손실 직렬화:** `wp_list_posts`나 `wp_get_post_revisions`가 `>16KB`의 Gutenberg HTML을 반환할 때 `hardfence`는 **Terse**식 무손실 JSON 키 폴딩을 수행하는 대신 페이지네이션 안내와 함께 절단합니다.

---

## 60초 자가 진단 및 구성 플레이북

```bash
# 1. WordPress 73개 도구가 1턴 예산이나 40개 도구 상한을 깨는지 측정 (오프라인)
uvx hardfence mcp-audit

# 2. 최근 7일 기록에서 캐시 붕괴 또는 페이지네이션 없는 wp_list_* 덤프 확인
uvx hardfence autopsy --days 7
```

- **퍼블리싱 및 이커머스 스택:** `docdyhr/mcp-wordpress`(`10,384` tok)를 [Shopify Dev MCP](./shopify.md)(`7,459` tok) 및 [Stripe MCP](./stripe.md)(`6,357` tok)와 함께 `mcp-diet` 안에 넣으면 **100개 업스트림 도구(`24,200` 토큰)**가 **2개 마이크로 커널 도구(턴당 `387` 토큰)**로 줄어듭니다.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 스키마 최소화는 `docdyhr/mcp-wordpress`를 17.0%밖에 줄이지 못하나요?
`73`개 REST 도구 각각의 평균 크기가 이미 `142` 토큰(73개 도구 전체 설명 합계 `2,584` 토큰)에 불과하기 때문입니다. 산문을 제거해도 `8,623` 토큰의 구조적 REST 매개변수가 남으므로 **도구 폴딩**(`10,384 → 387`, **-96.3%**)이나 3-메타도구 서버 설계(`WordPress/mcp-adapter`)가 필수입니다.

### 2. `docdyhr/mcp-wordpress`는 Cursor의 40개 도구 제한에 걸리나요?
네. `73`개 활성 도구를 그대로 노출하면 도구 그룹을 수동으로 끄지 않는 한 Cursor의 40개 도구 상한을 초과합니다. 반면 BM25 폴딩 프록시(`hardfence mcp-diet`, `mcpproxy-go`, 또는 Atlassian `mcp-compressor`) 뒤로 감싸면 클라이언트에 2–5개의 메타 도구만 노출됩니다.

### 3. `docdyhr/mcp-wordpress`와 공식 `WordPress/mcp-adapter`는 어떻게 다른가요?
`docdyhr/mcp-wordpress`는 WordPress REST 엔드포인트를 `73`개 평면 도구(`10,384` 토큰)로 직접 매핑하므로 npm(`mcp-wordpress@4.2.20`)으로 손쉽게 구성할 수 있지만 1계층 컨텍스트 부담이 큽니다. 공식 `WordPress/mcp-adapter`(GPL-2.0)는 **3개 메타 도구**(`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`)를 사용해 WordPress 내부에서 네이티브로 점진적 탐색을 구현합니다.

### 4. 어떤 WordPress MCP 도구가 가장 심한 2계층 컨텍스트 폭발을 일으키나요?
`per_page`/`page` 제한이 없는 `19`개 읽기 도구(`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`)와 렌더링된 HTML 및 Gutenberg 블록 주석을 반환하는 무제한 `wp_list_posts` 호출을 주의하세요.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- 비교 대상 도구: [Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
