[English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | [한국어 벤치마크 색인](../index.md) | [개발·클라우드 인프라 MCP 총집](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Playwright MCP (`@playwright/mcp`) 토큰 소비 벤치마크: 간결한 설명문, `anyOf` 압축 저항성, 그리고 접근성 트리 비대화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub: [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). 아래 모든 대안—Anthropic Tool Search(`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, **Terse**—은 실제 아키텍처, 강점, 트레이드오프를 기준으로 공정하게 평가했으며, `hardfence` 자체의 제약(현재 `stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 투명하게 밝힙니다. 모든 스키마 수치는 `uvx hardfence mcp-audit`로 오프라인 재현할 수 있습니다.

> **데이터 출처 경계 — 로컬 워크스테이션 실측 (`local_measured`):** 아래 모든 수치는 `npx -y @playwright/mcp --headless --isolated`를 `stdio`로 직접 실행한 **로컬 워크스테이션 실측**(`tools/list`로 25개 실시간 툴 캡처)을 통해 수집되었으며, `hardfence`의 결정론적 토큰 추정 공식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 산출했습니다.

---

## 핵심 요약 및 실측 스냅샷

Microsoft의 `@playwright/mcp`는 MCP 생태계에서 가장 깔끔한 브라우저 자동화 스키마 중 하나입니다. **25개 노출 도구** 기준 원본 `tools/list` 점유량은 **턴 당 `6,049` 토큰**(도구 당 평균 **`242` 토큰**)으로 [Chrome DevTools MCP](../tools/chrome-devtools.md)(`33`개 툴 = `9,165` 토큰)보다 `34.0%`, 네이티브 macOS GUI 자동화 도구인 [CUA Driver MCP](../tools/cua-driver.md)(`63`개 툴 = `63,122` 토큰)보다 `90.4%`, [Firecrawl MCP](../tools/firecrawl.md)(`39`개 툴 = `52,954` 토큰)보다 `88.6%` 작습니다.

하지만 `@playwright/mcp`는 직관에 반하는 최적화 특성을 드러냅니다. **단순 스키마 정적 경량화가 거의 듣지 않는다는 점입니다.** `minify_tool_schema()`를 적용해도 Playwright는 `6,049`에서 압축 후 **`3,782` 토큰(-`37.5%`)**까지만 줄어듭니다(`cua-driver` -69.6%, `firecrawl` -69.5%와 대조적). Playwright의 도구 설명문이 이미 극도로 간결(`25`개 툴 합계 `499` 토큰)해서, 스키마 무게의 대부분이 구조적 JSON Schema(`anyOf` 널 허용 enum, 공통 `element` + `target` 파라미터)와 MCP `annotations`(`716` 토큰)에 들어 있기 때문입니다. `hardfence mcp-diet` 뒤로 폴딩하면 25개 툴 전체가 **턴 당 `387` 토큰(`-93.6%`, `절감 5,662` 토큰)**으로 압축됩니다.

| 측정 항목 | 실측 수치 | 기술적 맥락 |
|---|---:|---|
| **데이터 출처** | `로컬 워크스테이션 실측` | `npx -y @playwright/mcp --headless --isolated` (`stdio` 실시간 `tools/list`) |
| **노출 도구 수 (`tools/list`)** | `25` | 내비게이션, ARIA 스냅샷, 요소 조작, 미디어 에뮬레이션, 네트워크/콘솔, 탭 |
| **원본 초기 스키마 세금** | `6,049` tok/턴 | 간결한 `499` tok 설명문 + `716` tok `annotations` + `anyOf` 유니온 |
| **도구 당 평균 토큰** | `242` tok | 2A 브라우저/웹 그룹 중 초기 출발 무게 최소 |
| **압축 후 스키마 (`minified`)** | `3,782` tok | 얕은 `anyOf` 구조를 안전하게 제거할 수 없어 **`-37.5%`**만 축소 |
| **폴딩 후 프록시 토큰 (`hardfence mcp-diet`)** | `387` tok/턴 | **`-93.6%`** (`mcp_discover` + `mcp_invoke` 마이크로커널, `절감 5,662` tok) |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `25/25` `annotations`, 반복 `$schema` + `element`/`target`, `anyOf` 유니온 |

---

## 스키마 해부 및 상위 고비용 도구 (`top_heavy_tools`) 명세

`@playwright/mcp` 실시간 프로빙 결과는 장황한 산문형 서버들과 정반대의 구성을 보여줍니다.

1. **초경량 설명문 vs. 전수 부착된 `annotations` 메타데이터:** `25`개 툴 전체의 `description` 합계는 고작 **`499` 토큰**(도구 당 ~20 토큰)입니다. 반면 MCP `annotations`(`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`)가 **`25/25` 툴 전체에 붙어 `716` 토큰(전체 원본 스키마의 `11.8%`)**을 소비해, 메타데이터가 기능 설명문 자체보다 더 무겁습니다.
2. **반복되는 JSON Schema 2020-12 및 상호작용 파라미터 골격:** `25`개 툴 전부가 `"$schema": "https://json-schema.org/draft/2020-12/schema"`와 `"additionalProperties": false`를 반복하며, `7`개 상호작용 도구는 동일한 `"element"`(사람이 읽는 권한 설명 라벨) 및 `"target"`(스냅샷 참조 또는 셀렉터) 블록을 반복합니다.
3. **정적 경량화에 저항하는 `anyOf` 널 허용 유니온:** 상위 5개 고비용 도구는 다음과 같습니다.

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 압축 절감률 | 주요 스키마 무게 요인 |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47.5%` | 6개 속성(`element`, `target`, `type` enum `["png","jpeg","webp"]`, `filename`, `fullPage`, `scale` enum `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18.7%`** | 5개 속성(`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`) 전부에 중첩 `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` 사용 |
| 3 | `browser_fill_form` | `350` | `171` | `-51.1%` | 중첩 `fields` 객체 배열(`element`, `target`, `name`, `type` enum `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55.9%` | `text`, `regex`, `filename`; 문서에 `` `"cheaper than capturing the whole snapshot"` ``라고 명시 |
| 5 | `browser_drop` | `325` | `223` | `-31.4%` | `element`, `target`, `paths` 배열, `propertyNames` + `additionalProperties` 제약이 걸린 `data` 객체 |

전체 25개 툴 카탈로그는 `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs`, `browser_wait_for`를 포함합니다. `browser_emulate_media`는 얕은 깊이의 널 허용 `anyOf` 유니온 때문에 압축 후에도 `369 → 300`(-18.7%)만 줄어듭니다. 또한 보안 관점에서 `browser_run_code_unsafe`는 스키마에 `` `"RCE-equivalent"` ``(원격 코드 실행과 동등한 위험)을 명시하므로 공유 환경에서는 제한하거나 승인 게이트를 두어야 합니다.

---

## 2계층 비용 구조: 왜 6,049 토큰짜리 서버도 세션을 터뜨리는가

### Layer 1: 단독 허용치 vs. 멀티 서버 상한
전용 QA 에이전트에 `@playwright/mcp`만 단독으로 붙인다면 `6,049` tok/턴(압축 후 `3,782`)은 감당할 만합니다—물론 `hardfence mcp-diet`(`387` tok/턴)로 폴딩해도 턴 당 **절감 5,662 토큰(`-93.6%`)**을 회수할 수 있습니다.

그러나 **혼합 개발자 스택**에서는 `6,049` 토큰과 **25개 툴**이 즉시 두 가지 병목에 부딪힙니다.
- **Cursor 40개 도구 하드 상한:** `@playwright/mcp`(`25`개 툴)를 `GitHub MCP`(`158`개 툴)와 함께 붙이거나 심지어 `filesystem`(`16`개 툴) + `docker`(`19`개 툴)와 함께 켜기만 해도 Cursor의 40개 도구 제한을 즉시 초과합니다(`60`개, `playwright` + `filesystem`만 합쳐도 `41`개).
- **워크스테이션 프롬프트 캐시 폭발 반경:** 5개 상주 서버 워크스테이션 기준선(`davinci-resolve` 37/39,780 + `libtv` 70/38,413 + `chrome-devtools` 33/9,165 + `editroom` 44/8,502 + `gbrain` 9/3,471 = **`193`개 툴 / `99,331` tok/턴**)에 Playwright를 폴딩 없이 얹으면 턴-1이 `105k` 토큰을 넘깁니다. 반면 `mcp-diet` 뒤로 묶으면 결합 카탈로그 전체가 `387` tok/턴(5개 서버 기준선 `-99.6%`)으로 고정됩니다.

### Layer 2: `tools/call` 접근성 트리 및 스크린샷 비대화
다단계 E2E 실행에서 Playwright의 진짜 비용 승수는 **Layer 2 (`tools/call`)**입니다.
- **`browser_snapshot` 트리 덤프:** Playwright는 취약한 CSS 스크래핑 대신 구조화된 ARIA 접근성 스냅샷을 사용합니다. 현대 대시보드·피드·이커머스 페이지에서 제한 없는 `browser_snapshot`을 한 번 호출하면(특히 `boxes: true` 활성화 시) **10,000–35,000+ 토큰**의 YAML/마크다운 접근성 노드가 트랜스크립트에 주입되어 이후 매 턴 재전송됩니다.
- **인라인 스크린샷 및 네트워크 워터폴:** `filename` 없이 `browser_take_screenshot`을 호출하면 이미지 페이로드가 컨텍스트로 직접 들어오며, `browser_network_requests`(`static: true`)나 `browser_console_messages`(`all: true`)는 정적 리소스 노이즈를 대량 주입합니다.

**Playwright에 내장된 3가지 Layer 2 탈출구:**
1. **`browser_snapshot` 대신 `browser_find` 사용:** 전체 트리를 덤프하지 않고 `text`나 `regex`로 접근성 트리를 질의해 단언을 검증합니다(공식 문서 표현: `` `"cheaper than capturing the whole snapshot"` ``).
2. **`browser_snapshot`에 `depth` 및 `target` 범위 지정:** 전체 `document` 대신 특정 컨테이너 `target`과 제한된 트리 `depth`로 범위를 좁히세요.
3. **8개 도구에서 `filename` 디스크 오프로드 활용:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot` 전부가 출력을 채팅 기록 대신 디스크에 저장하는 `filename` 파라미터를 지원합니다.

---

## Playwright 워크플로를 위한 6대 솔루션 비교 매트릭스

| 솔루션 | 주력 대상 | 라이선스 / 런타임 | 전송 방식 | 메커니즘 및 인터페이스 | 검증된 절감 폭 | `@playwright/mcp` 기준 정직한 트레이드오프 |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1: 스키마 | 사유; Anthropic API / Claude Code (`0` 프록시) | `managed-api`, `mcp_toolset` | `defer_loading: true` + 서버 측 정규식/BM25 (`tool_search_tool_bm25_20251119`) | 초기 약 **~85%** 절감 | Claude 전용(Cursor, Codex CLI, Antigravity 미지원); Layer 2 스냅샷 압축 0 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Layer 1: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 단계별 압축 + 선택형 `--shrinkfit`(>2만 자) | 초기 **70%–97%** 절감 | 네이티브 컴파일 바이너리 필요; Layer 2 스냅샷 재전송에 대한 오프라인 세션 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1: 스키마 + 보안 | MIT; 단일 Go 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감 (40/128 제한 돌파) | 승인 게이트로 `browser_run_code_unsafe` 격리에 유용하나 단독 E2E에는 무거움; Layer 2 무손실 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1: 격리 | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 격리된 Namespace/Workspace + 도구별 토글 및 메타데이터 오버라이드 | 워크스페이스 분할 단위에 따라 다름 | 워크스페이스별로 `browser_run_code_unsafe`를 끄기 좋으나 Docker/DB가 필요하고 활성 툴 턴별 폴딩 없음; 업스트림 유지보수 지연 |
| **[Terse](https://github.com/inth3shadows/terse)** | Layer 2: 응답 | MIT; Python (`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **Layer 1 절감 0%**; `browser_network_requests` 등 구조화 JSON에는 탁월하나 순수 ARIA YAML 텍스트에서는 효과 제한적 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리 (`0` 외부 의존성, `0` 네트워크 임포트) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 상한 + `token-autopsy` | Playwright **`93.6%`** (`6,049 → 387`); 5개 기준선 **`99.6%`** (`99,331 → 387`) | **`stdio` 전용** (Web UI, HTTP, OAuth 없음); Python `>=3.11` 필수; 무손실 압축 대신 `16KB` 하드 절단으로 대형 `browser_snapshot` 꼬리를 잘라냄 |

---

## 60초 CLI 자가 점검 및 시나리오별 선택 가이드

```bash
# 1. 구성된 stdio MCP 서버의 턴-1 스키마 비용 감사 (네트워크 호출 0)
uvx hardfence mcp-audit

# 2. 최근 7일 세션 트랜스크립트에서 스냅샷 스노볼 점검
uvx hardfence autopsy --days 7

# 3. Playwright 및 동반 서버를 387 tok/턴으로 폴딩 (복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

1. **전체 서버 합산 툴 `<30`개 미만의 단독 Playwright E2E 세션:** 추가 탐색 호출을 피하려면 `@playwright/mcp`를 직접 연결하되, 에이전트에게 `browser_find` 우선 사용, `depth`/`target` 범위 제한, 스크린샷·트레이스의 `filename` 저장을 지시하세요.
2. **`chrome-devtools`, `cua-driver`, `github`, `firecrawl`과 함께 마운트된 Playwright:** 전체 `stdio` 스택을 **`hardfence mcp-diet`**(`387` tok/턴, Playwright 단독 `-93.6%`, 5개 서버 기준선 `-99.6%`) 또는 **`mcp-compressor`** 뒤로 폴딩하세요.
3. **`browser_run_code_unsafe`를 비활성화하거나 승인 게이트를 둬야 하는 기업 팀:** **MetaMCP**의 도구별 토글 또는 **`mcpproxy-go`**의 실행 승인을 사용하세요.
4. **Claude Code 전용 파이프라인:** 외부 의존성 없이 **Anthropic Tool Search (`defer_loading: true`)**를 활성화하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. `@playwright/mcp`(`6,049` 토큰 / 25개 툴)는 스키마 폴딩을 건너뛰어도 될 만큼 작은가요?
짧은 세션에서 Playwright가 **유일한** MCP 서버라면 `6,049` tok/턴은 비교적 감당할 수 있으며 `mcp_discover` 단계를 생략해 지연 시간을 최소화할 수 있습니다. 그러나 `github`(`158`개 툴 / `48,589` tok)나 [Firecrawl MCP](../tools/firecrawl.md)(`39`개 툴 / `52,954` tok) 등 다른 개발 도구와 함께 마운트되거나 Cursor의 40개 도구 제한에 걸린다면 `mcp-diet`(`387` tok/턴, `-93.6%`)로 폴딩해 도구 수 상한과 턴-1 접두사 비대화를 동시에 없앨 수 있습니다.

### 2. 왜 `minify_tool_schema`는 Playwright MCP를 `37.5%`(`6,049` → 압축 후 `3,782`)만 줄이는 반면 `mcp-diet`는 `93.6%`(`→ 387`)를 줄이나요?
Playwright의 25개 도구 `description` 합계가 `499` 토큰뿐이어서 설명문 제거 여지가 작기 때문입니다. 나머지 무게는 구조적 계약—`25/25` `annotations`(`716` 토큰), 중첩 `fields` 배열(`browser_fill_form`), 그리고 `anyOf` 널 허용 enum(`browser_emulate_media`는 `369 → 300`으로 `18.7%`만 축소)—에 들어 있습니다. 지연 탐색(`mcp_discover` + `mcp_invoke`)만이 턴-1 컨텍스트를 25개 스키마 전체에서 분리해 `387` 토큰으로 낮춥니다.

### 3. `browser_find` vs. `browser_snapshot` vs. `browser_take_screenshot`: Layer 2에서 무엇이 토큰을 가장 적게 쓰나요?
`browser_find`가 전체 DOM/접근성 트리를 직렬화하지 않고 `text` 또는 `regex`로 라이브 ARIA 트리만 검색하므로 가장 적습니다. 그다음이 `target`과 `depth`를 제한한(`boxes: false`) `browser_snapshot`이며, 범위 제한 없는 `browser_snapshot`이나 `filename` 디스크 오프로드 없는 인라인 `browser_take_screenshot`은 후속 턴에 걸쳐 10배–50배 더 많은 토큰을 소모합니다.

### 4. Playwright E2E 세션에서 `hardfence mcp-diet`와 `Terse` 또는 `filename` 오프로드를 함께 써야 하나요?
`browser_snapshot`, `browser_take_screenshot`, `browser_network_requests`, `browser_console_messages` 등에서 `@playwright/mcp`의 내장 `filename` 파라미터를 사용하는 것이 대화 토큰을 `0`으로 유지하는 가장 깔끔한 1차 방어선입니다. 여기에 `mcp-diet`(돌발 초대형 응답을 `16KB`에서 차단)를 결합하면 Layer 1과 Layer 2 대부분을 덮을 수 있고, 거대한 JSON 네트워크 페이로드를 인라인으로 직접 검사해야 할 때만 **Terse**를 추가하면 됩니다.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [브라우저·개발·클라우드 인프라 MCP 총집](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Chrome DevTools MCP 토큰 벤치마크](../tools/chrome-devtools.md) (`33`개 툴 = `9,165` tok/턴)
- [CUA Driver MCP 토큰 벤치마크](../tools/cua-driver.md) (`63`개 툴 = `63,122` tok/턴)
- [Firecrawl MCP 토큰 벤치마크](../tools/firecrawl.md) (`39`개 툴 = `52,954` tok/턴)
- [한국어 벤치마크 색인](../index.md)
