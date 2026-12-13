[English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | [한국어 벤치마크 색인](../index.md) | [개발·클라우드 인프라 MCP 총집](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Chrome DevTools MCP 토큰 소비 벤치마크: 33개 도구, 턴 당 9,165 토큰과 멀티 서버 스택에서의 복리 증폭

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). 아래 모든 대안—Anthropic Tool Search(`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, **Terse**—은 실제 아키텍처, 강점, 트레이드오프를 기준으로 공정하게 평가했으며, `hardfence` 자체의 제약(현재 `stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 투명하게 밝힙니다. 모든 스키마 수치는 `uvx hardfence mcp-audit`로 오프라인 재현할 수 있습니다.

> **데이터 출처 경계 — 로컬 워크스테이션 실측 (`local_measured`):** 본 벤치마크의 모든 수치는 Antigravity 워크스테이션 MCP 캐시(활성 Chrome DevTools MCP 서버에서 캡처한 정규화된 33개 툴 스키마)에 대한 **로컬 워크스테이션 실측**에서 수집되었으며, `hardfence`의 결정론적 토큰 추정 공식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 측정했습니다.

---

## 핵심 요약 및 실측 스냅샷

단독으로만 보면 Chrome DevTools MCP는 의외로 온건해 보입니다. **33개 툴**이 **턴 당 `9,165` 원본 토큰**(도구 당 평균 **`278` 토큰**)을 소비해 [CUA Driver MCP](../tools/cua-driver.md)(`63`개 툴 = `63,122` 토큰)나 [Sentry MCP](../tools/sentry.md)(`79`개 툴 = `90,743` 토큰) 같은 초대형 서버보다는 훨씬 작으며, 경량 E2E 중심의 [Playwright MCP](../tools/playwright.md)(`25`개 툴 = `6,049` 토큰)보다는 약 `51.5%` 무겁습니다.

하지만 실제 개발 및 크리에이터 워크플로에서 `chrome-devtools`는 절대 혼자 돌지 않습니다. 우리의 5개 상주 서버 워크스테이션 기준선에서 `chrome-devtools`(`33`개 툴 / `9,165` 토큰)는 4개의 크리에이티브·지식 서버(`davinci-resolve`: `37`개 툴 / `39,780` 토큰, `libtv`: `70`개 툴 / `38,413` 토큰, `editroom`: `44`개 툴 / `8,502` 토큰, `gbrain`: `9`개 툴 / `3,471` 토큰)와 나란히 상주하며, **5개 합계 `193`개 툴 = `99,331` 원본 tok/턴**을 형성합니다. `hardfence mcp-diet`로 카탈로그를 폴딩하면 5개 서버 전체는 물론 `chrome-devtools` 단독(`9,165`)도 모두 **`387` tok/턴**(5개 기준선 **`-99.6%`**, `chrome-devtools` 단독 **`-95.8%`**)으로 수렴합니다.

| 측정 항목 | 실측 수치 | 기술적 맥락 |
|---|---:|---|
| **데이터 출처** | `로컬 워크스테이션 실측` | Antigravity 워크스테이션 MCP 캐시 (`33`개 정규화 툴 스키마) |
| **노출 도구 수 (`tools/list`)** | `33` | 상호작용, DOM/CSS, 콘솔, 네트워크, Lighthouse, 힙 스냅샷, 성능 트레이스 |
| **원본 초기 스키마 세금** | `9,165` tok/턴 | `parameters`가 `inputSchema`로 정규화; 매 콜드 스타트마다 주입 |
| **도구 당 평균 토큰** | `278` tok | CSS/에뮬레이션/로그포인트 스키마 때문에 `playwright`(`242` tok)보다 높음 |
| **압축 후 스키마 (`minified`)** | `6,073` tok | `minify_tool_schema()` 적용 시 `9,165` → **`-33.7%`** (설명문 및 `$schema` 제거) |
| **폴딩 후 프록시 토큰 (`hardfence mcp-diet`)** | `387` tok/턴 | **`-95.8%`** (`mcp_discover` + `mcp_invoke` 마이크로커널, `절감 8,778` tok) |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1,555` 토큰 설명문(`9,165` 중 비중 상당) + 반복 `$schema` 및 `pageId` 상용구 |

---

## 스키마 해부 및 상위 고비용 도구 (`top_heavy_tools`) 명세

캡처된 33개 툴 정의를 전수 검사하면 세 가지 구조적 특징이 드러납니다.

1. **`outputSchema`와 `annotations`는 0이지만 상용구 반복이 심함:** `Firecrawl MCP`(`outputSchema`만 `22,865` 토큰)나 [Playwright MCP](../tools/playwright.md)(`annotations` `716` 토큰)와 달리, `chrome-devtools`는 `outputSchema` `0`개, `annotations` `0`개입니다. 모든 `9,165` 토큰이 툴 이름, `1,555` 토큰 분량의 `description` 설명문(`9,165` 원본 내부), JSON Schema 파라미터 정의에 들어 있습니다.
2. **반복되는 JSON Schema 2020-12 및 `pageId` 상용구:** `33`개 툴 전부가 `"$schema": "https://json-schema.org/draft/2020-12/schema"`와 `"additionalProperties": false`를 반복하며, `33`개 중 `31`개 툴이 동일한 `` `"pageId": {"description": "Targets a specific page by ID.", "type": "number"}` `` 속성 객체를 그대로 복제합니다.
3. **고밀도 다중 enum 매트릭스와 디버깅 매뉴얼:** 상위 5개 도구만으로도 **`2,905` 원본 토큰(전체 서버의 `31.7%`)**을 차지합니다.

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 압축 절감률 | 주요 스키마 무게 요인 |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39.0%` | 11개 속성(`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders` 등) + 5개 enum 세트 |
| 2 | `get_css_styles` | `602` | `266` | `-55.8%` | 캐스케이드 순서, `[overloaded]`, `var()` 해석, 페이지네이션을 설명하는 **`307` 토큰** `description` |
| 3 | `set_logpoints` | `587` | `147` | `-75.0%` | **`248` 토큰** `description` + `logpoints` 및 `pageId` 인라인 로그포인트 문법 예제 |
| 4 | `evaluate_script` | `581` | `316` | `-45.6%` | 8개 속성(`function`, `args`, `format` enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16.1%` | 20개 항목 `types` enum(`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` 등 6개 속성 |

전체 33개 툴 표면(`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`)에 대해 `minify_tool_schema()`를 실행해도 `9,165` 토큰이 압축 후 **`6,073` 토큰(`-33.7%`)**까지만 줄어듭니다. `get_css_styles`와 `set_logpoints` 설명문을 깎아내도 `emulate`·`list_console_messages` 등의 필수 enum이 6천 토큰 이상을 유지하기 때문입니다.

---

## 2계층 비용 구조: Layer 1 상주 세금 vs. Layer 2 런타임 스노볼

### Layer 1: 상주 마운트로 인한 캐시 TTL 만료 및 도구 수 상한
단독 `9,165` 토큰은 감당할 만해 보이지만 진짜 문제는 **영구 상주(Permanent Residency)**입니다. 브라우저 디버거는 백엔드 개발이나 DevOps, 혹은 [비디오 MCP 벤치마크](../roundups/video-mcp-token-benchmark.md)에서 다룬 후반 작업 파이프라인(`193`개 툴 = `99,331` tok/턴; `comfy-mcp` `39`개 툴 ≈ `19,341` tok/턴 추가 시 `232`개 툴 `118,000+` 토큰) 동안에도 전역 설정에 켜져 있는 경우가 많습니다.

빌드, Lighthouse 감사, 로컬 렌더링을 기다리며 5분만 멈춰도 프로바이더의 Prompt Cache TTL이 만료되어, 다음 턴에 이 `9,165` 토큰 블록(및 공존 서버 전체)을 비캐시 접두사로 다시 과금하게 됩니다. 게다가 Cursor의 40개 도구 제한 환경에서는 `33`개 툴을 쓰는 이 브라우저 서버 하나만으로도 `github`(`158`개 툴) 같은 대형 서버와 함께 붙이자마자 즉시 상한을 넘깁니다.

### Layer 2: `tools/call` 페이로드 스노볼 (스냅샷, 트레이스, 콘솔 덤프)
Layer 1을 `387` 토큰으로 접은 뒤에도 Chrome DevTools MCP는 **Layer 2 (`tools/call`)** 응답을 통해 세션 중간에 컨텍스트를 폭발시킬 수 있으며, 이 응답은 이후 매 턴 대화 기록에서 재전송됩니다.
- **전체 접근성 트리 비대화:** 복잡한 SPA에서 `take_snapshot`(특히 `verbose: true`)을 부르면 수천 개의 UID 노드가 반환됩니다. 더 위험한 것은 **`7`개 상호작용 도구**(`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`)가 모두 `includeSnapshot` 불리언을 노출한다는 점입니다. `includeSnapshot: true`를 켜면 클릭이나 타이핑을 할 때마다 전체 접근성 스냅샷이 채팅 기록에 다시 주입됩니다.
- **페이지네이션 없는 네트워크·콘솔 홍수:** `list_console_messages`(`includeStackTraces: true`)나 `list_network_requests`를 `pageIdx` / `pageSize` 없이 호출하면 수십 개의 서드파티 트래커 요청과 난독화된 스택 트레이스가 메가바이트 단위로 쏟아집니다.
- **대형 진단 및 미디어:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`은 디스크로 돌리지 않으면 거대한 페이로드를 생성합니다.

**반드시 강제할 내장 스키마 완화 파라미터:** UI 변경이 내비게이션 상태를 바꾸는 경우가 아니면 `includeSnapshot: false`(기본값)를 유지하고, `get_css_styles`·`list_console_messages`·`list_network_requests`에는 항상 `pageIdx`와 `pageSize`를 전달하며, 디스크 오프로드를 지원하는 **`9`개 도구**(`evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`)에서는 `filePath` 또는 `outputDirPath`를 지정해 대형 산출물이 LLM 트랜스크립트 밖의 로컬 디스크에 남게 하세요.

---

## 브라우저·개발 MCP 스택을 위한 6대 솔루션 비교 매트릭스

| 솔루션 | 주력 대상 | 라이선스 / 런타임 | 전송 방식 | 메커니즘 및 인터페이스 | 검증된 절감 폭 | `chrome-devtools` 기준 정직한 트레이드오프 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: 스키마 | 사유; Anthropic API / Claude Code (`0` 프록시) | `managed-api`, `mcp_toolset` | `defer_loading: true` + 서버 측 정규식/BM25 (`tool_search_tool_bm25_20251119`) | 초기 약 **~85%** 절감 | Claude API / Claude Code 종속; Cursor, Codex CLI, Antigravity 미지원; Layer 2 압축 0 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 단계별 압축 + 선택형 `--shrinkfit`(>2만 자) | 초기 **70%–97%** 절감 | 네이티브 바이너리 컴파일 의존; 오프라인 세션 과금 및 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: 스키마 + 보안 | MIT; 단일 Go 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감 (40/128 제한 돌파) | 로컬 브라우저 디버깅에 데몬·Web UI가 무거움; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: 격리 | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 격리된 Namespace/Workspace + 도구별 토글 및 메타데이터 오버라이드 | 워크스페이스 분할 단위에 따라 다름 | 무거운 Docker/DB 스택; 활성 워크스페이스 내 턴별 BM25 폴딩 없음; 업스트림 유지보수 지연 |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: 응답 | MIT; Python (`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **Layer 1 절감 0%** (`9,165` tok/턴 그대로 유지); 초기 프라이머 비용 존재; Layer 1 폴더와 병행 권장 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리 (`0` 외부 의존성, `0` 네트워크 임포트) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 상한 + `token-autopsy` | 단독 **`95.8%`** (`9,165 → 387`); 5개 기준선 **`99.6%`** (`99,331 → 387`) | **`stdio` 전용** (Web UI, HTTP, OAuth 없음); Python `>=3.11` 필수; 무손실 직렬화 대신 `16KB` 하드 절단으로 초과 DOM/네트워크 행 잘라냄 |

### 브라우저 워크로드 실전 선택 비교
- **`hardfence`가 유리한 경우:** `chrome-devtools`(`33`개 툴, `9,165` 토큰)가 5개 서버 기준선(`193`개 툴 = `99,331` 토큰)에 상주할 때, `mcp-diet`는 외부 의존성 없이 턴-1 표면 전체를 `387` 토큰(`-99.6%`)으로 줄이고 `16KB` 절단 가드로 페이지네이션을 빠뜨린 `take_snapshot`/`list_network_requests` 사고를 막습니다.
- **`Terse` 또는 `filePath`가 유리한 경우:** `16KB` 절단 없이 수백 개 네트워크 요청 JSON(`list_network_requests` 메타데이터)을 100% 보존해 분석하려면 **Terse**(`40%–80%+` 무손실 압축)를 쓰거나, 트레이스·스냅샷에 `filePath`를 넘겨 디스크에서 선택적 `grep`으로 읽는 편이 낫습니다.
- **`mcp-compressor` / `mcpproxy-go`가 유리한 경우:** CI 컨테이너의 원격 Streamable HTTP 엔드포인트나 TPA 격리가 필요한 미검증 커뮤니티 MCP를 함께 쓴다면, 현재 `stdio` 전용인 `hardfence`가 지원하지 않는 원격 전송과 보안 게이트를 해당 도구들이 해결합니다.

---

## 60초 CLI 자가 점검 및 시나리오별 선택 가이드

```bash
# 1. 구성된 모든 stdio MCP 서버의 턴-1 스키마 무게 오프라인 측정 (네트워크 호출 0)
uvx hardfence mcp-audit

# 2. 최근 7일 세션 로그에서 캐시 붕괴 vs. Layer 2 스냅샷/네트워크 스노볼 점검
uvx hardfence autopsy --days 7

# 3. 멀티 서버 스택을 387 tok/턴으로 폴딩 (완전 복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

1. **Claude Code 단독 사용:** 프록시 없이 **Anthropic Tool Search (`defer_loading: true`)**로 초기 약 `85%`를 줄이고, 트레이스/스크린샷에 `filePath`를 지정하세요.
2. **혼합 `stdio` 워크스테이션(Claude Code, Cursor, Codex CLI, Antigravity)에 `chrome-devtools` 마운트:** `.mcp.json`을 **`hardfence mcp-diet`**(5개 기준선 `99,331 → 387` tok/턴) 또는 **`mcp-compressor`**(`70%–97%`)로 감싸세요.
3. **헤드리스 UI 단언과 폼 입력만 필요한 경우(CSS 캐스케이드, 로그포인트, 힙 스냅샷 불필요):** [Playwright MCP](../tools/playwright.md)(`25`개 툴 = `6,049` 토큰)로 전환해 초기에 `절감 3,116` 원본 토큰을 챙기거나, **MetaMCP** 워크스페이스로 백엔드 세션 중 DevTools를 분리하세요.
4. **대형 JSON 네트워크 로그를 반복 분석하는 경우:** Layer 1 폴딩 프록시 아래에 **Terse**를 직렬 연결하고 `pageIdx`/`pageSize` 페이지네이션을 강제하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Chrome DevTools MCP는 33개 도구뿐인데 9,165 토큰이나 쓰고, 5개 서버 스택에서 특히 두드러지나요?
`outputSchema`와 `annotations`가 0개여도 `chrome-devtools`(`9,165` 토큰)는 `1,555` 토큰 분량의 상세 지침(`get_css_styles`만 `307` 토큰, `set_logpoints` `248` 토큰), 고밀도 다중 enum(`emulate` `712` 토큰, `list_console_messages`의 20개 `types` enum), 그리고 31–33회 반복되는 `$schema`·`pageId` 블록을 포함합니다. `193`개 툴 / `99,331` 토큰짜리 5개 서버 워크스테이션(`davinci-resolve` 37/39,780 + `libtv` 70/38,413 + `chrome-devtools` 33/9,165 + `editroom` 44/8,502 + `gbrain` 9/3,471)에서 상주 상태를 유지하면 Cursor의 40개 제한(`33/40`)을 잠식하고 캐시 만료 재작성 비용을 키웁니다.

### 2. Chrome DevTools MCP(`9,165` 토큰) vs. Playwright MCP(`6,049` 토큰): 어느 쪽이 토큰을 덜 쓰나요?
Layer 1 초기 스키마만 보면 [Playwright MCP](../tools/playwright.md)가 **34.0% 더 가볍습니다**(`6,049` vs. `9,165` 토큰, `25`개 툴 vs. `33`개). 그러나 Playwright에는 CDP 수준의 `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot`, `lighthouse_audit`가 없습니다. 가벼운 E2E에는 Playwright를, 실시간 CDP 검사에는 Chrome DevTools를 선택하거나 둘 다 `mcp-diet`(`387` tok/턴) 뒤로 폴딩하세요.

### 3. `includeSnapshot: false`, `pageSize`/`pageIdx`, `filePath`는 어떻게 Layer 2 스노볼을 막나요?
`includeSnapshot: false`를 유지하면 `click`, `fill`, `drag`, `hover`마다 전체 접근성 트리를 다시 덤프하지 않습니다. `pageIdx`와 `pageSize`는 `get_css_styles`, `list_console_messages`, `list_network_requests`의 응답 슬라이스를 제한하며, 9개 디스크 오프로드 도구에 `filePath` 또는 `outputDirPath`를 전달하면 스크린샷·힙 스냅샷·Lighthouse 리포트·성능 트레이스가 로컬 파일로만 기록되어 이후 LLM 턴에 재전송되지 않습니다.

### 4. `defer_loading`, `mcp-compressor`, `hardfence mcp-diet`로 폴딩해도 `pageId`나 `uid` 추적이 깨지지 않나요?
네. 스키마 폴딩 프록시는 탐색 단계(`mcp_discover` / `get_tool_schema`)에서만 도구 정의를 요약·지연 조회할 뿐, 에이전트가 `mcp_invoke`로 `select_page`, `take_snapshot`, `click`을 호출하면 정확한 JSON 인자(`pageId`, `uid`)와 상태 유지형 Chromium 브라우저 세션이 하위 Chrome DevTools MCP 프로세스로 그대로 전달됩니다.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [브라우저·개발·클라우드 인프라 MCP 총집](../roundups/dev-cloud-mcp-token-benchmark.md)
- [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [Playwright MCP 토큰 벤치마크](../tools/playwright.md) (`25`개 툴 = `6,049` tok/턴)
- [CUA Driver MCP 토큰 벤치마크](../tools/cua-driver.md) (`63`개 툴 = `63,122` tok/턴)
- [Sentry MCP 토큰 벤치마크](../tools/sentry.md) (`79`개 툴 = `90,743` tok/턴)
- [한국어 벤치마크 색인](../index.md)
