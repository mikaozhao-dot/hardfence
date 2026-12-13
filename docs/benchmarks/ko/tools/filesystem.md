**언어:** [English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Filesystem MCP 토큰 비용 벤치마크: 5,769 스키마 토큰(그리고 왜 2계층 파일 재전송이 여전히 세션을 터뜨리는가)

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

언뜻 보기에 공식 참조 서버 [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers)는 날씬한 MCP 설계의 모범 사례처럼 보입니다. 라이브 `stdio` 프로브에서 **`16`개 도구가 소모하는 토큰은 턴 당 `5,769` 토큰(`361` 토큰/도구)**으로, `sentry`(`90,743` 토큰)나 `github`(`48,589` 토큰)에 비해 훨씬 작습니다.

하지만 `@modelcontextprotocol/server-filesystem`은 AI 엔지니어링 팀이 방심하기 쉬운 **두 가지 결정적 교훈**을 드러냅니다. 첫째, **1계층(`tools/list`)**에서 그 `5,769` 토큰의 절반 이상은 입력 파라미터가 전혀 아닙니다. 산문형 `description`(`1,503` 토큰), `outputSchema`(`1,024` 토큰), `annotations`(`437` 토큰), `title`(`71` 토큰)이 `inputSchema`(`2,259` 토큰)를 압도하므로, 결정론적 경량화(`minify_tool_schema()`)만으로 **-67.7%**를 잘라 `1,863` 토큰까지 떨어뜨릴 수 있으며 `hardfence mcp-diet`는 16개 도구 전체를 **`387` 토큰(`-93.3%`)**으로 접습니다. 둘째, `filesystem`은 전형적인 **"낮은 1계층, 폭발적인 2계층"** 서버입니다. 주의 없이 호출한 단 한 번의 `read_text_file`, `read_media_file`, 또는 필터 없는 `directory_tree`가 수십 킬로바이트에서 수 메가바이트에 달하는 페이로드를 밀어 넣고, 이것이 이후 모든 턴마다 재전송됩니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `로컬 워크스테이션 실측` (`local_measured`)
- **검증 근거 (`evidence_ref`):** 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `npx -y @modelcontextprotocol/server-filesystem /tmp`
- **결정론적 토큰 계산식:** 압축 UTF-8 JSON 기준 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (본 매트릭스 50개 도구 전체 동일)
- **카탈로그 잔존 아티팩트 참고:** `@modelcontextprotocol/server-filesystem`은 `16`개 도구만 등록하면서도 더 이상 권장되지 않는 중복 도구를 유지하고 있습니다. `read_file`(`302` 원본 / `150` 경량화 토큰)은 `read_text_file`(`401` 원본 / `157` 경량화 토큰)과 나란히 `"DEPRECATED: Use read_text_file instead."`라는 설명을 달고 함께 노출됩니다.

| 지표 | 수치 | 엔지니어링 영향 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **16** | 단독으로는 Cursor(`40`) 및 OpenAI(`128`) 상한 내부에 여유 있게 들어감 |
| **원본 스키마 무게 (`raw_tokens`)** | **5,769** 토큰/턴 | 파일을 하나 열기도 전에 Turn 1에 `19,634`바이트 압축 JSON 전송 |
| **평균 무게 (`avg_tokens_per_tool`)** | **361** 토큰/도구 | 산문 설명과 `outputSchema`로 인해 `github`(`308`)보다 도구 당 평균이 높음 |
| **경량화 무게 (`minified_tokens`)** | **1,863** 토큰/턴 | `minify_tool_schema()` 적용 시 **-67.7%** — 벤치마크 내 최고 수준 경량화 절감률 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-93.3%** | `5,769 -> 387` 토큰/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | 비입력 메타데이터(`3,035` 토큰)가 `inputSchema`(`2,259` 토큰)를 초과 |

참조용 5개 서버 워크스테이션 기준선(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 → 폴딩 후 `387` 토큰/턴, `-99.6%`**)과 비교하면 `filesystem`은 그 Turn-1 점유량의 `5.8%`(그리고 `comfy-mcp` `39`개 도구 ≈ `19,341` 토큰/턴의 3분의 1 미만)에 불과합니다. 그러나 `github`이나 `sentry` 같은 무거운 코딩 서버와 짝지어 쓸 때는 `filesystem`의 `5,769` 토큰을 없애는 것만으로도 다중 서버 콜드 스타트를 가볍게 유지하는 데 도움이 되며, 무엇보다 2계층 보호가 훨씬 더 중요합니다.

---

## 왜 Filesystem MCP가 세션을 태울까: 메타데이터 무게 vs 2계층 눈덩이

### 1계층: 스키마 경량화만으로 `-67.7%` (`5,769 -> 1,863` 토큰)가 깎이는 이유

`@modelcontextprotocol/server-filesystem`의 원본 `tools/list` 페이로드를 분해해 보면 왜 `361` 토큰/도구 평균이 보기보다 부풀려져 있는지 알 수 있습니다.

- **`inputSchema`: `2,259` 토큰 (`39.2%`)** (`16`개 도구 합산) — 간결한 인자 계약(`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1,503` 토큰 (`26.1%`)** — 여러 문장의 행동 지침과 지원 중단 안내(도구 당 `~94` 토큰).
- **`outputSchema`: `1,024` 토큰 (`17.8%`)** — 파라미터 채우기에 도움이 되지 않으면서 `read_media_file` 같은 도구를 부풀리는 구조화 반환 계약.
- **`annotations`: `437` 토큰 (`7.6%`)** + **`title`: `71` 토큰 (`1.2%`)** + **`name`: `68` 토큰 (`1.2%`)**.

합쳐 보면 **`description` + `outputSchema` + `annotations` + `title`이 총 `3,035` 토큰(`52.6%`)**으로 전체 `inputSchema` 표면(`2,259` 토큰)보다 큽니다. 그래서 BM25 폴딩을 돌리기 전에 `minify_tool_schema()`만 실행해도 **-67.7% 절감**(`5,769 -> 1,863` 토큰)이 달성되며, `mcp-diet`는 `-93.3%`를 줄여 `387` 토큰/턴으로 만듭니다.

#### `@modelcontextprotocol/server-filesystem` 가장 무거운 상위 5개 도구

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 비대화 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | 깊이 3단계 스키마(`path`, `{oldText, newText}` 배열 `edits`, `dryRun`)에 긴 행동 가이드 + `outputSchema` 포함 |
| 2 | `directory_tree` | **517** | **176** | 깊이 2단계 스키마(`path`, `excludePatterns`, `depth`) + 장황한 JSON 출력 계약 |
| 3 | `search_files` | **499** | **170** | 깊이 2단계 glob 검색 파라미터(`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | `inputSchema`는 `88` 토큰뿐인데 **`outputSchema` 단독으로 `229` 토큰(>51%)** 차지; Base64 이미지/오디오 블록 반환 |
| 5 | `read_text_file` | **401** | **157** | `path`, `head`, `tail` 인자 + `outputSchema` 및 산문 지침(구형 `read_file` `302` / `150`과 공존) |

### 2계층: 컨텍스트 재전송 눈덩이 (`read_text_file`, `directory_tree`, `read_media_file`)

`@modelcontextprotocol/server-filesystem`에서 **과금과 컨텍스트 창 고갈의 주범은 2계층(`tools/call` 응답)**입니다.

1. **제한 없는 파일 읽기 (`read_text_file`, `read_file`, `read_multiple_files`):** `package-lock.json`, `.map` 소스맵, 번들된 `.min.js`, 혹은 4,000줄짜리 자동 생성 모듈에 `head`/`tail` 없이 `read_text_file`을 호출하면 대화 기록에 수만 토큰이 한 번에 쏟아집니다.
2. **Base64 미디어 블롭 (`read_media_file`):** 이미지나 오디오 에셋을 읽으면 Base64 인코딩된 바이너리 콘텐츠 블록이 MCP 도구 출력 안에 직접 실려 돌아옵니다.
3. **필터 없는 디렉터리 트리 (`directory_tree`, `search_files`):** 모노레포에서 `excludePatterns`(`node_modules`, `.git`, `dist` 등)나 `depth`를 생략하면 수천 개의 JSON 트리 노드가 컨텍스트를 범람시킵니다.

터미널 스크롤백과 달리 모든 `tools/call` 출력은 세션 히스토리 안에 그대로 남아 **이후 매 턴마다 재전송**되므로, 총 입력 비용을 폭증(눈덩이 재전송)시키고 세션을 조기 컴팩션이나 Prompt Cache 붕괴로 몰아넣습니다.

바로 여기서 **`hardfence`의 2중 방어선 + `Terse`**가 깔끔하게 맞물립니다.
- **`mcp-diet` (`16KB` 응답 가드레일):** `mcp_invoke`를 통해 반환되는 모든 MCP 도구 응답은 **`16KB`(`16,384 B`) 상한**으로 제한되며, 자동으로 절단 메타데이터와 페이지네이션/슬라이싱 힌트(`limit`, `page`, `cursor`, `offset` / `head` & `tail` / `depth`)를 출력합니다.
- **`token-autopsy` (`autopsy --days 7`, `--fix`, `32KB` Read-Guard):** 과거 Claude Code / Cursor / Codex 세션 로그에서 읽기 눈덩이 파일(`lockfile`, `sourcemap`, `minified`, `large_file`)을 감사하고, `.claudeignore`/`.cursorignore`를 패치(`--fix`)하며, 네이티브 클라이언트 읽기 도구(`read`, `read_file`, `view_file`, `fileread`, `cat`)용 결정론적 PreToolUse `read_guard_hook`(`32KB` / `32,768 B` 임계값 초과 시 최대 `1,650`자의 `<500` 토큰 AST 심볼 스켈레톤 반환)을 제공합니다. 정확한 경계에 유의하세요: 네이티브 클라이언트 읽기와 `read_file`은 `32KB` AST Read-Guard 훅에 걸리는 반면, `mcp__filesystem__read_text_file`나 `mcp_invoke`를 통한 MCP 호출은 `mcp-diet`의 `16KB` 상한과 명시적 `head`/`tail`/`depth` 슬라이싱에 의존합니다.
- **`Terse`:** 상한 미만에서 구조화된 JSON 출력(`directory_tree`, `list_directory_with_sizes` 배열 등)을 `40%–80%+` 무손실 압축하지만, 일반 텍스트/코드 파일이나 Base64 미디어 블롭은 줄이지 못합니다.

---

## Filesystem MCP 대상 6대 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic/Claude Code 전용; **2계층 대용량 파일/트리 읽기에 대해 아무 보호도 하지 못함** |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 다단계 압축 + `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 컴파일된 네이티브 바인딩 필요; 오프라인 세션 재전송 과금 감사나 `.claudeignore` 패치 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | `filesystem`(`5,769` 토큰)이 주 서버라면 상시 실행 데몬이 다소 무거움; 2계층 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글(예: deprecated `read_file`이나 `read_media_file` 비활성화)이 가능한 Namespace/Workspace | 수동 토글/분할에 의존 | Docker/Node.js + DB 필요; 턴 단위 BM25 폴딩이나 2계층 파일 읽기 절단 없음 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | 구조화 JSON(`directory_tree`, `list_directory_with_sizes`)에는 효과적이지만 **일반 텍스트 파일, Base64 미디어, 1계층 스키마는 줄이지 못함** |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `16KB` 상한 + `token-autopsy` + `32KB` Read-Guard & `.claudeignore` 패치 | Filesystem **93.3%**(`5,769 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(Web UI, HTTP/OAuth 미지원); **Python >=3.11** 필수; **`16KB`(`16,384 B`) 하드 절단**으로 `head`/`tail` 페이지네이션 없으면 뒷줄이 잘림 |

### `filesystem` 단독 폴딩이 과한 경우 vs 필수인 경우

솔직히 따져 봅시다. 클라이언트(예: 자체 내장 파일 도구가 있는 Claude Code나 Cursor)에 `@modelcontextprotocol/server-filesystem`(`16`개 도구, `5,769` 토큰)이 **유일한** MCP 서버로 연결돼 있다면, `5,769` 토큰을 `387` 토큰으로 접어 `5,382` 토큰/턴(`-93.3%`)을 아끼는 대신 `mcp_discover` 1회 왕복이 추가됩니다. 이런 단일 서버 환경에서는 1계층 폴딩 단독보다 `token-autopsy`(`autopsy --days 7` + `.claudeignore` + `32KB` Read-Guard)와 `--shrinkfit` / `16KB` 응답 상한이 훨씬 큰 비용 절감을 가져다줍니다. 반면 `filesystem`이 무거운 서버(`github`, `sentry`, `docker`, `linear`)와 함께 배치되는 순간, `mcp-diet` 안에 묶어 두면 `5,769` 토큰 스키마 오버헤드와 폭주하는 2계층 읽기를 한 번에 제거할 수 있습니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

설정을 수정하기 전에 파일 관련 토큰 소모가 `tools/list` 스키마에서 나오는지 2계층 파일 읽기 재전송에서 나오는지 먼저 확인하세요.

```bash
# 1. 활성 stdio MCP 스키마 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 로그에서 lockfile/sourcemap/대용량 파일 재전송 눈덩이 스캔
uvx hardfence autopsy --days 7
```

**실전 Filesystem 도입 플레이북:**
1. **자체 내장 Read/Edit 도구가 있는 Claude Code나 Cursor 사용 중:** 애초에 `@modelcontextprotocol/server-filesystem`을 마운트할 필요가 있는지 점검하고, 필요하다면 `uvx hardfence autopsy --days 7`을 실행해 과대 `lockfile`/`sourcemap`/`large_file` 읽기를 잡아내고 `.claudeignore`/`.cursorignore`를 패치하세요.
2. **다중 서버 `stdio` 스택(`github` + `sentry` + `filesystem`) 운영:** 모든 `stdio` 서버를 **`hardfence mcp-diet`** 아래로 폴딩하세요(총 `387` 토큰/턴, `16KB` 응답 안전 가드레일).
3. **절단 없이 거대한 모노레포 `directory_tree` / `list_directory_with_sizes` JSON 수집:** **`Terse`**(무손실 JSON 압축)에 명시적 `depth` 및 `excludePatterns` 인자를 조합하거나, 2만 자 초과 복구 가능 출력을 위해 **`mcp-compressor --shrinkfit`**을 사용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `@modelcontextprotocol/server-filesystem`은 16개 도구 5,769 토큰(`387` 폴딩, `-93.3%`)밖에 안 되는데도 여전히 상위 토큰 소모원인가요?
주된 비용이 1계층(`tools/list`)이 아니라 **2계층(`tools/call` 응답 눈덩이)**에 있기 때문입니다. 락파일이나 번들 산출물에 대해 가드 없는 `read_text_file` 한 번, Base64 블롭을 반환하는 `read_media_file` 한 번, `excludePatterns` 없는 재귀 `directory_tree` 한 번만 실행되어도 수십 KB에서 수 MB가 대화 기록에 들어가 이후 모든 턴에 재전송됩니다.

### 2. 왜 스키마 경량화만으로도 `filesystem`이 `-67.7%` (`5,769 -> 1,863` 토큰)나 줄어드나요?
`@modelcontextprotocol/server-filesystem`에서는 산문형 `description`(`1,503` 토큰), `outputSchema`(`1,024` 토큰), `annotations`(`437` 토큰), `title`(`71` 토큰)의 합계가 `3,035` 토큰으로 `inputSchema`(`2,259` 토큰)보다 큽니다. `minify_tool_schema()`는 인자 계약을 보존한 채 이 비입력 메타데이터를 제거해 `-67.7%`를 줄이고, `mcp-diet`는 deprecated `read_file`(`302` 토큰)을 포함한 16개 도구 전체를 `387` 토큰(`-93.3%`)으로 접습니다.

### 3. `mcp-diet`의 `16KB` 상한, `token-autopsy`의 `32KB` Read-Guard 및 `.claudeignore` 패치, 그리고 `Terse`는 어떻게 함께 작동하나요?
세 기능은 서로 보완적인 경계를 담당합니다. **`mcp-diet`**는 `mcp_invoke` 결과에 페이지네이션 힌트(`head`/`tail`/`depth`)와 함께 `16KB`(`16,384 B`) 하드 상한을 강제합니다. **`token-autopsy`**는 과거 세션 재전송 낭비를 진단하고(`--days 7`), `.claudeignore`/`.cursorignore`를 패치하며, 네이티브 파일 읽기 도구(`read`, `read_file`, `view_file`, `fileread`, `cat`)에 `32KB` AST 스켈레톤 Read-Guard 훅을 적용합니다. **`Terse`**는 일반 텍스트 파일이나 Base64 블롭은 압축하지 못하지만 `directory_tree`나 `list_directory_with_sizes` 같은 구조화 JSON 페이로드를 절단 없이 `40%–80%+` 무손실 압축합니다.

### 4. 언제 `5,769` 토큰 서버를 `387` 토큰(`-93.3%`)으로 폴딩할 가치가 있고 언제 과한가요?
짧은 세션에서 `filesystem`이 **유일한** MCP 서버라면 `5,382` 토큰/턴 절감보다 추가 `mcp_discover` 단계의 비용이 더 클 수 있으므로 `token-autopsy`와 `.claudeignore` 위생을 우선하세요. 반대로 `filesystem`을 무거운 서버(`github`, `sentry`, `docker`, `linear`)와 결합하거나 서브에이전트를 자주 생성한다면, `mcp-diet`(`387` 토큰/턴) 또는 `defer_loading` 뒤에 모두 접어 넣는 즉시 이득이 발생하며 `16KB` 폭주 읽기 안전 레일까지 확보됩니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [GitHub MCP (`48,589` 토큰)](../tools/github.md) · [Docker MCP (`3,232` 토큰)](../tools/docker.md) · [Chrome DevTools MCP (`9,165` 토큰)](../tools/chrome-devtools.md)
