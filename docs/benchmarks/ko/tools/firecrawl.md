**언어:** [English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Firecrawl MCP(`firecrawl-mcp`) 토큰 소비 벤치마크: 39개 도구 52,954 토큰/턴, `outputSchema`가 첫 턴의 43.2%를 삼키는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence))의 개발자(저자)입니다. 아래에 등장하는 모든 대안 솔루션(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 실제 아키텍처, 강점, 한계를 기준으로 공정하게 평가했으며, `hardfence` 자체의 제약 사항(현재 `stdio` 전용, Python `>=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 압축 대신 `16KB` / `16,384`바이트 하드 절단 적용)도 투명하게 공개합니다. 모든 로컬 스키마 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

> **데이터 출처 경계 — 로컬 워크스테이션 실측(`local_measured`):** 아래 모든 지표는 `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`를 `stdio`로 직접 실행해 인증된 라이브 `39`개 도구를 `tools/list`로 수집한 **로컬 워크스테이션 실측** 결과이며(API 키가 없는 비인증 세션은 더 작은 `web` 전용 하위 집합만 노출), `hardfence`의 결정론적 토큰 추정식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`으로 산출했습니다.

---

## 핵심 요약 및 벤치마크 스냅샷

가벼운 웹 스크래핑 도구 몇 개만 연결될 것이라 기대하고 `firecrawl-mcp`를 마운트하면 첫 턴 청구서에서 큰 충격을 받게 됩니다. **노출된 `39`개 도구** 전반에 걸쳐 Firecrawl의 라이브 `stdio` `tools/list` 페이로드는 **턴 당 `52,954` 원본 토큰**을 소모합니다. 이는 **도구 당 평균 `1,358` 토큰**으로, 본 벤치마크의 브라우저 및 웹 추출 서버 중 **가장 높은 도구 당 토큰 밀도**를 기록하며 `CUA Driver MCP`(`1,002` 토큰, 도구 당), [Chrome DevTools MCP](../tools/chrome-devtools.md)(`278` 토큰, 도구 당), [Playwright MCP](../tools/playwright.md)(`242` 토큰, 도구 당), 심지어 `158`개 도구를 가진 [GitHub MCP](../tools/github.md)(`48,589` 토큰, `308` 토큰, 도구 당)까지 앞지릅니다.

가장 큰 원흉은 입력 복잡도가 아니라 **`outputSchema`**입니다. Firecrawl의 **`39/39`개 도구 전부에 방대한 JSON Schema `outputSchema`가 부착되어 총 `22,865` 토큰(전체 서버의 `43.2%`)**을 차지하며, 여기에 `8,569` 토큰의 설명용 `description` 산문이 더해집니다. Firecrawl이 Anthropic의 관리형 지연 로딩을 기대하며 핵심 4개 도구에 `_meta: {"anthropic/alwaysLoad": true}` 태그를 달아 두었지만, 표준 `stdio` MCP 클라이언트(Cursor, Codex CLI, Antigravity)는 이 힌트를 무시하고 Turn 1에 `52,954` 토큰 전부를 주입합니다. `hardfence mcp-diet` 뒤에 `firecrawl-mcp`를 폴딩하면 `39`개 도구 카탈로그 전체가 **`387` 토큰/턴(`-99.3%`)**으로 줄어듭니다.

| 측정 지표 | 실측 수치 | 엔지니어링 맥락 |
|---|---:|---|
| **데이터 출처** | `로컬 워크스테이션 실측` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp`(`stdio`, 인증된 39개 도구) |
| **노출 도구 수(`tools/list`)** | `39` | 5개 번들 클러스터: 스크래핑/크롤링, Alexandria, 모니터/잡, 생물의학 연구, 버티컬 검색 |
| **원본 초기 스키마 세금** | `52,954` 토큰/턴 | `22,865` 토큰 `outputSchema`(`43.2%`) + `8,569` 토큰 설명 + `1,300` 토큰 `annotations` |
| **도구 당 평균 토큰(`avg_tokens_per_tool`)** | `1,358` 토큰 | 카테고리 2A 브라우저/웹 도구 중 도구 당 평균 최고치 |
| **경량화 스키마 토큰(`minified_tokens`)** | `16,174` 토큰 | `minify_tool_schema()`로 `outputSchema`, `annotations`, `_meta` 및 장문 제거 시 **`-69.5%`** |
| **폴딩 프록시 토큰(`hardfence mcp-diet`)** | `387` 토큰/턴 | **`-99.3%`**(`mcp_discover` + `mcp_invoke` 마이크로커널) |
| **감지된 비대화 태그(`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `39/39` 전체 `outputSchema` 블록 + 단일 서버에 5개 제품군 번들링 |

---

## 스키마 해부, 5개 클러스터 확산 및 `top_heavy_tools` 상세 분석

API 키를 넣어 `firecrawl-mcp`를 프로빙하면 왜 "웹 스크래퍼"가 `52,954` 토큰까지 커졌는지 드러납니다. 패키지가 **다섯 개의 독립된 제품 버티컬**을 하나의 `stdio` 카탈로그 안에 묶어 놓았기 때문입니다.

1. **핵심 스크래핑, 크롤링, 에이전트 및 인터랙션(`11`개 도구):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Alexandria 시맨틱 도구 라이브러리 및 피드백(`5`개 도구):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **모니터링 및 예약 작업(`12`개 도구):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **생물의학 및 학술 연구(`5`개 도구):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **도메인 검색 및 보강 버티컬(`6`개 도구):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

`39/39`개 도구 모두에 `annotations`(`1,300` 토큰)와 거대한 `outputSchema` 정의(`22,865` 토큰)가 붙어 있기 때문에, 입력 인자가 극히 적은 도구들이 상위 5개 무거운 정의를 차지합니다.

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 절감률 | 주요 스키마 비대화 원인 |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3,562` | `535` | `-85.0%` | `14`개 입력 속성; **`outputSchema` = `2,525` 토큰(해당 도구의 `70.9%`!)** |
| 2 | `firecrawl_search` | `3,114` | `1,367` | `-56.1%` | 중첩 `scrapeOptions`, `jsonOptions`, `screenshotOptions`, `sources` 유니온, `categories` enum 포함 `15`개 입력 속성; `description` = `545` 토큰; `outputSchema` = `420` 토큰 |
| 3 | `firecrawl_research_lookup_protein` | `2,987` | `164` | **`-94.5%`** | 입력 인자는 단 **2개**(`protein`, `organism`)뿐! **`outputSchema` = `2,246` 토큰** + `description` = `450` 토큰 |
| 4 | `shopping_search` | `2,918` | `513` | `-82.4%` | `13`개 입력 속성; **`outputSchema` = `1,980` 토큰(해당 도구의 `67.9%`!)** |
| 5 | `firecrawl_scrape` | `2,701` | `843` | `-68.8%` | `23`개 입력 속성(`formats` 11값 enum, `actions[]` 9유형 enum, `screenshotOptions`, `pdfOptions`, `location`, `profile`, `proxy` enum); `outputSchema` = `1,350` 토큰 |

3위인 `firecrawl_research_lookup_protein`을 자세히 보세요. 기술 문서 한 페이지만 스크래핑하려는 에이전트라도 Turn 1에서 단백질 조회 응답 계약(`2,246` 토큰짜리 `outputSchema`)을 짊어지기 위해 **`2,987` 토큰**을 내야 하며, `minify_tool_schema()`가 `outputSchema`와 여분 설명을 걷어내는 순간 `164` 토큰으로 `94.5%` 폭락합니다.

---

## 2계층 비용 메커니즘: 왜 `anthropic/alwaysLoad`가 Stdio 클라이언트를 구하지 못하나

### 1계층: `_meta["anthropic/alwaysLoad"]` 사각지대와 다중 서버 중첩
`firecrawl-mcp` 내부에서는 정확히 4개 도구(`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`)에만 `_meta: {"anthropic/alwaysLoad": true}`가 설정되어 있어, Anthropic의 관리형 도구 검색 계층이 나머지 35개 버티컬/모니터/생물의학 도구를 지연 로딩하도록 신호를 보냅니다.

그러나 **표준 `stdio` 클라이언트는 `_meta["anthropic/alwaysLoad"]`를 무시합니다.** Cursor, Codex CLI, Antigravity 또는 일반 MCP SDK 호스트에서는 `39`개 도구(`52,954` 토큰) 전부가 Turn 1에 즉시 로드되어 다른 서버를 하나도 추가하기 전에 Cursor의 40개 도구 상한선에 바짝 다가섭니다. 여기에 `firecrawl`(`52,954` 토큰)을 [GitHub MCP](../tools/github.md)(`158`개 도구 / `48,589` 토큰) 또는 5개 서버 상주 워크스테이션 기준선(`davinci-resolve` `37`/`39,780` + `libtv` `70`/`38,413` + `chrome-devtools` `33`/`9,165` + `editroom` `44`/`8,502` + `gbrain` `9`/`3,471` = **`193`개 도구 = `99,331` 토큰/턴 → 폴딩 후 `387` 토큰/턴, `-99.6%`**)과 결합하면 폴딩 없는 Turn-1 컨텍스트가 순식간에 `100k–150k` 토큰을 돌파합니다.

### 2계층: `tools/call` 크롤링 Markdown 및 `scrapeOptions` 증폭
Firecrawl의 **2계층(`tools/call`)** 비용 폭발은 추출 범위를 제한하지 않을 때마다 발생합니다.
- **`firecrawl_scrape`의 `formats` 비대화:** `markdown` 및 `links`와 함께 `rawHtml`이나 `html`을 요청하면 내비게이션 바, 인라인 SVG, `<script>` 태그로 인해 응답 크기가 `3배–10배` 불어나며 이후 모든 턴마다 재전송됩니다.
- **`firecrawl_search` 내부의 `scrapeOptions`:** Firecrawl 자체 스키마도 경고하듯 검색에서 `scrapeOptions`를 활성화하면 **모든** SERP 결과의 전체 페이지 본문을 가져와 과금하므로, 검색 쿼리 1회가 5–10개 웹페이지 전체를 채팅 기록에 밀어 넣는 결과를 낳습니다.
- **상한 없는 `firecrawl_crawl`:** 엄격한 `limit`과 `maxDiscoveryDepth` 없이 문서 트리를 크롤링하면 수십 개의 Markdown 페이지가 컨텍스트 창으로 빨려 들어옵니다.

**서버 측 보존 기능 vs 클라이언트 가드레일:** `firecrawl_scrape`의 `outputSchema`에는 페이로드가 인라인 예산을 초과할 때 작동하는 서버 측 `inlineTokenBudget` 처리(`delivery: "retained"` 및 `workspaceId` 반환)가 문서화되어 있습니다. 그럼에도 실제 호출에서는 `10KB–50KB`의 인라인 응답이 일상적으로 통과하여 턴마다 눈덩이처럼 불어납니다. `onlyMainContent: true`와 `formats: ["markdown"]`을 강제하고, 초기 `firecrawl_search` 분류 단계에서는 `scrapeOptions`를 생략하며, 구조화된 검색 버티컬을 가져올 때는 `hardfence`의 `16KB` 가드레일이나 `Terse`를 결합하세요.

---

## 웹 추출 및 리서치 스택을 위한 6대 솔루션 공정 비교 매트릭스

| 솔루션 | 주요 타깃 | 라이선스 / 런타임 | 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | `firecrawl-mcp` 적용 시 솔직한 한계 (트레이드오프) |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | 상용 독점; Anthropic API / Claude Code(프록시 프로세스 `0`개) | `managed-api`, `mcp_toolset` | `defer_loading: true` + 서버 측 정규식 / BM25(`tool_search_tool_bm25_20251119`) | 초기 약 **~85%** 절감 | Claude 생태계 내에서는 `anthropic/alwaysLoad`를 존중하나 Cursor/Codex CLI/Antigravity에서는 무력하며 2계층 크롤링 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 단계별 압축 + 옵션 `--shrinkfit`(>20k 문자) | 초기 **70%–97%** 절감 | 컴파일된 네이티브 바인딩 필요; `--shrinkfit`이 2만 자 초과 페이지를 제한하지만 오프라인 `token-autopsy` 세션 과금 포렌식 부재 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | MIT; 컴파일된 Go 단일 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | 웹 스크래퍼를 신뢰할 수 없는 MCP와 섞어 쓸 때 TPA 보호가 유용하나 데몬 구성이 무거움; 2계층 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 격리 | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 도구별 토글 및 메타데이터 오버라이드가 가능한 격리된 Namespace/Workspace | 워크스페이스 분할 세분화 수준에 의존 | GUI에서 5개 생물의학/구인/모니터 도구를 수동으로 끌 수 있으나 Docker/DB가 필요하며 턴 단위 스키마 폴딩 미지원; 유지보수 지연 보고 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 응답 본문 | MIT; Python(`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 절감 0%**(`52,954` 토큰 첫 턴 세금 유지); JSON 검색 목록(`jobs_search`, `people_company_search`)에는 탁월하나 산문형 Markdown에서는 효과 미미 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`) | `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 상한 + `token-autopsy` | Firecrawl **`99.3%`**(`52,954 → 387`); 5개 서버 기준선 **`99.6%`**(`99,331 → 387`) | **`stdio` 전용**(Web UI, HTTP, OAuth 미지원); Python `>=3.11` 필수; `16KB` 하드 절단이 페이지네이션/재시도 없는 장문 스크래핑 페이지의 끝부분을 자름 |

---

## 60초 CLI 자체 진단 및 시나리오별 도입 가이드

`firecrawl-mcp`의 `52,954` 토큰 스키마가 API 지출의 주범인지, 대형 `firecrawl_scrape` / `firecrawl_search` 출력이 주범인지 60초 만에 감사하세요.

```bash
# 1. Firecrawl의 첫 턴(Turn-1) 스키마 세금을 오프라인 측정 (hardfence 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 과거 세션 지출 귀속 분석 (스키마 세금 vs 크롤링 페이로드 재전송)
uvx hardfence autopsy --days 7

# 3. Firecrawl 39개 도구를 387 토큰 마이크로커널 뒤로 폴딩 (즉시 복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 시나리오별 결정 가이드
1. **Cursor, Codex CLI, Antigravity 또는 다중 서버 스택에서 Firecrawl 사용:** **`hardfence mcp-diet`**(`52,954 → 387` 토큰/턴, **`-99.3%`**) 또는 **`mcp-compressor`**로 `firecrawl-mcp`를 감싸세요. 즉시 Turn 1에서 `outputSchema` `22,865` 토큰을 제거하고 도구 상한에 걸리지 않으면서 `playwright`(`25`개 도구, `6,049` 토큰), `chrome-devtools`(`33`개 도구, `9,165` 토큰), `github`(`158`개 도구, `48,589` 토큰)를 함께 유지할 수 있습니다.
2. **대량 JSON 버티컬 쿼리(`jobs_search`, `shopping_search`, `people_company_search`) 실행:** 1계층 폴더 아래에 **Terse**를 적층하면 반복되는 JSON 결과 레코드가 `16KB` 절단으로 손실되지 않고 `40%–80%+` 압축됩니다.
3. **DOM 클릭, 인증 상태 또는 라이브 디버깅이 필요한 JS 중심 동적 SPA:** Firecrawl의 클라우드 스크래핑 대신 [Playwright MCP](../tools/playwright.md)(`25`개 도구 / `6,049` 토큰) 또는 [Chrome DevTools MCP](../tools/chrome-devtools.md)(`33`개 도구 / `9,165` 토큰)를 사용하세요.
4. **Claude Code 전용 팀:** Firecrawl의 `anthropic/alwaysLoad` 어노테이션과 기본 연동되는 **Anthropic Tool Search(`defer_loading: true`)**를 활성화하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `firecrawl-mcp`는 39개 도구에 불과한데도 도구 당 평균이 1,358 토큰(총 52,954 토큰)으로 `cua-driver`보다 높나요?
Firecrawl은 다섯 개의 별개 버티컬(핵심 스크래핑/크롤링, Alexandria 라이브러리, 모니터/잡, 생물의학/학술 연구, 인물/구인/쇼핑 검색)을 하나로 묶으면서 **39/39개 도구 전부**에 방대한 `outputSchema` 정의(`22,865` 토큰 = 전체 무게의 `43.2%`)와 `8,569` 토큰의 `description` 산문을 붙였기 때문입니다. 반면 `CUA Driver MCP`는 `34/63`개 도구에만 `outputSchema`를 포함하며(도구 당 평균 `1,002` 토큰), [GitHub MCP](../tools/github.md)는 `158`개 도구를 갖고도 도구 당 평균 `308` 토큰에 그칩니다.

### 2. 왜 `firecrawl_research_lookup_protein`은 인자가 단 두 개(`protein`, `organism`)뿐인데 2,987 토큰이나 차지하나요?
입력 스키마는 아주 작지만 **`outputSchema`만 `2,246` 토큰**을 소비하고 `description`이 **`450` 토큰**을 차지합니다. `minify_tool_schema()`가 `outputSchema`를 제거하고 docstring을 다듬으면 해당 도구 하나가 **`94.5%`**(`2,987 → 164` 토큰) 축소되며, `mcp-diet` 뒤에 폴딩하면 Turn 1에서 아예 사라집니다(39개 도구 전체가 `387` 토큰/턴).

### 3. Firecrawl의 `anthropic/alwaysLoad` 메타데이터가 Cursor, Codex CLI, Antigravity 사용자를 52,954 토큰 세금에서 보호해 주나요?
아니요. `_meta: {"anthropic/alwaysLoad": true}`(`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`에 존재)는 Anthropic 전용 클라이언트 힌트입니다. Anthropic의 네이티브 Tool Search 런타임 외부의 표준 `stdio` MCP 클라이언트는 `_meta`를 무시하고 `39`개 도구(`52,954` 토큰) 전부를 Turn 1에 주입합니다.

### 4. `onlyMainContent`, `firecrawl_search` 내 `scrapeOptions` 비활성화, `hardfence mcp-diet`의 16KB 가드레일은 어떻게 2계층 웹 크롤링 비대화를 막나요?
`formats: ["markdown"]`과 함께 `onlyMainContent: true`를 지정하면 HTML 크롬, 내비게이션 바, 스크립트가 대화 기록에 유입되기 전에 걸러지며, 초기 `firecrawl_search` 호출 시 `scrapeOptions`를 생략하면 검색 쿼리마다 5–10개 전체 웹페이지를 긁어오는 사태를 막을 수 있습니다. 또한 `hardfence mcp-diet`의 결정론적 `16KB` 응답 가드레일은 폭주하는 `firecrawl_crawl`이나 필터 없는 페이지 덤프가 턴을 거듭하며 눈덩이처럼 불어나기 전에 차단합니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- [브라우저, 개발 및 클라우드 인프라 MCP 토큰 비교](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Playwright MCP 토큰 벤치마크](../tools/playwright.md)(`25`개 도구 = `6,049` 토큰/턴)
- [Chrome DevTools MCP 토큰 벤치마크](../tools/chrome-devtools.md)(`33`개 도구 = `9,165` 토큰/턴)
- [GitHub MCP 토큰 벤치마크](../tools/github.md)(`158`개 도구 = `48,589` 토큰/턴)
