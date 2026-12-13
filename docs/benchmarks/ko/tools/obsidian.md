# Obsidian MCP 토큰 벤치마크: 2,714 원본 토큰, JsonLogic 산문 비대화 및 볼트 가드레일

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [简体中文](../../zh-CN/tools/obsidian.md) | [한국어 벤치마크 색인](../index.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

`mcp-obsidian`은 이번 벤치마크에서 가장 슬림한 전용 지식베이스 서버입니다. **15개 도구**가 총 **2,714 토큰/턴**(도구당 평균 **181 토큰**)만 사용합니다. 그러나 내부 구성을 뜯어보면 전형적인 MCP 안티패턴이 드러납니다. 스키마의 거의 **3분의 1(30.7%)**이 안내용 산문으로 채워져 있으며, 특히 JsonLogic + `glob` 튜토리얼 docstring 하나 때문에 `obsidian_complex_search`가 **575 토큰**까지 부풀었다가 최소화 시 **73 토큰**으로 축소됩니다. 한편 실제 볼트(vault) 환경에서는 1턴 스키마보다 볼트 전체 파일 덤프가 일으키는 2계층 리스크가 훨씬 큽니다.

---

## 데이터 출처 및 기준 지표

| 평가 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | `mcp_probe.probe_server`: `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **노출 도구 수** | **15개** | 전체 `obsidian_*` Local REST API 도구 세트 |
| **원본 스키마 부하 (1계층)** | **2,714 토큰 / 턴** | 도구 당 평균 **181 토큰** (테스트된 전용 지식베이스 서버 중 최저) |
| **최소화(Minified) 스키마 부하** | **1,789 토큰 / 턴** | 장황한 docstring 제거 위주로 **-34.1%** 감소 |
| **폴딩 후 부하 (`mcp-diet`)** | **387 토큰 / 턴** | 1계층 **85.7%** 절감 (턴당 `2,327` 토큰 절약) |
| **주요 비대화 태그** | `Verbose prose`(장황한 설명) | `2,714` 토큰 중 `832` 토큰(**30.7%**)이 `description` 텍스트에 위치 |

---

## 1계층 스키마 진단: `obsidian_complex_search`가 최소화 시 87.3% 감소하는 이유

`mcp-obsidian`을 OpenAPI 기반 어댑터인 [Notion MCP](../tools/notion.md)(`23,921` 토큰, 93.8%가 `inputSchema`에 위치)와 비교해 보면 지식 서버 간 스키마 비대화 양상이 왜 극단적으로 다른지 알 수 있습니다.

- **최상위 중량 도구를 지배하는 산문:** 15개 도구 전체에서 `inputSchema`는 `1,552` 토큰(최대 깊이 4, 열거형 블록 5개 / 18개 값)만 차지하며 `outputSchema`나 `_meta` 래퍼 노이즈가 전혀 없습니다. 대신 `832` 토큰(**30.7%**)이 `description` 문자열 안에 들어 있습니다.
- **`obsidian_complex_search` 이상치:** `obsidian_complex_search` 혼자 **575 원본 토큰**(서버 전체의 21.2%)을 차지하는 유일한 이유는 `description` 안에 JsonLogic `var`/`glob` 연산자와 예시를 설명하는 ~301 토큰짜리 매뉴얼이 들어 있기 때문입니다. `hardfence`의 스키마 최소화기가 불필요한 산문을 제거하면 `obsidian_complex_search`는 **575 → 73 토큰(-87.3%)**으로 급감합니다.

### `mcp-obsidian` 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | `description`에 내장된 긴 JsonLogic + `glob` 구문 지침 |
| `obsidian_patch_content` | **352** | 228 | 헤딩/블록/frontmatter 삽입 대상 열거형 및 작업 플래그 |
| `obsidian_search_by_tag` | **215** | 111 | 태그 질의 구문 설명 및 선택적 limit/format 힌트 |
| `obsidian_put_content` | **200** | 118 | docstring 내 파일 덮어쓰기 규칙 및 경로 정규화 안내 |
| `obsidian_get_periodic_note` | **184** | 147 | 주기 열거형(`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) 및 메타데이터 토글 |

*(59 토큰의 `obsidian_list_files_in_vault`나 89 토큰의 `obsidian_get_file_contents` 같은 경량 읽기 도구는 깔끔하고 작게 유지됩니다.)*

---

## 2계층 응답 비대화 리스크 (`tools/call`)

Obsidian 사용자에게 진짜 컨텍스트 킬러는 1턴의 `2,714` 토큰 스키마보다 몇 배에서 수십 배 더 큰 **2계층 런타임 응답**입니다.

1. **상한 없는 볼트 목록 나열 (`obsidian_list_files_in_vault`):** 개인 또는 팀 볼트에는 보통 **2,000–10,000개 이상의 Markdown 노트**, Excalidraw 캔버스, 첨부 파일이 들어 있습니다. `obsidian_list_files_in_vault`를 호출하면 2턴에 전체 파일 경로 배열이 대화 이력에 쏟아지고 이후 모든 턴마다 재전송됩니다.
2. **다중 노트 병합 조회 (`obsidian_batch_get_file_contents`):** 노트 10–20개를 일괄 조회하면 전체 Markdown 본문과 YAML frontmatter, 내장 base64/wikilink 블록, dataview 표가 합쳐져 한 번에 `30KB–100KB+` 페이로드가 됩니다.

**실전 2계층 완화 방법:**
- `obsidian_list_files_in_vault` 대신 특정 폴더(`dirpath`)로 범위를 좁힌 `obsidian_list_files_in_dir`를 사용하세요.
- `obsidian_batch_get_file_contents`를 호출하기 전에 `obsidian_get_frontmatter`나 `obsidian_simple_search` 스니펫으로 먼저 확인하세요.
- 실수로 전체 볼트 목록을 호출해도 세션 컨텍스트 창이 터지지 않도록 `mcp-diet`의 결정론적 **`>16KB` 절단 보호 레일**을 유지하세요.

---

## 6개 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | Claude 생태계 내부에서 로컬 미들웨어 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70–97% 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 다단계 압축 + `--shrinkfit`(>20k 자) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | Tool Poisoning Attack(TPA) 격리 및 SARIF 검사 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | PKM/글쓰기 서버와 코딩 스택을 시각적으로 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 40–80%+ | Python `terse-mcp` 투명 `stdio` 프록시 | JSON/검색 배열에 대한 무손실 구조 직렬화 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Obsidian **85.7%** (`2,714 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 무의존성 `<0.2ms` BM25 폴딩 + `16KB` 볼트 덤프 방지 레일 + `token-autopsy` |

### `mcp-obsidian` 환경에서의 트레이드오프

- **Anthropic Tool Search (`defer_loading`):** 볼트에 대해 Claude Code만 실행한다면 매끄럽게 동작하지만, Cursor나 Codex CLI와의 교차 클라이언트 호환성이 없고 대용량 볼트 목록에 대한 `16KB` 상한도 제공하지 않습니다.
- **Atlassian `mcp-compressor`:** 교차 클라이언트 환경에 훌륭하며, `--shrinkfit` 플래그가 >20k 자 노트 덤프를 잡아 주어 `mcp-obsidian`과 궁합이 좋습니다(원격 HTTP 서버를 함께 브리지할 때 특히 유용).
- **`mcpproxy-go`:** 신뢰되지 않은 대규모 `.mcp.json` 카탈로그 안에 `mcp-obsidian`이 섞여 있어 TPA 격리가 필요할 때 유용하지만, 가벼운 로컬 볼트 워크플로에는 Go 데몬이 다소 무거울 수 있습니다.
- **MetaMCP:** 코딩하는 동안 Web GUI에서 `"Obsidian Writing"` 워크스페이스를 끌 수 있어 깔끔하지만, 해당 워크스페이스 안에서는 지연 탐색 없이 `2,714` 토큰 전체가 계속 로드됩니다.
- **Terse:** 원시 Markdown 노트 본문(`obsidian_get_file_contents`)에서는 도움이 제한적이지만 구조화된 `obsidian_simple_search` / `obsidian_list_files_in_vault` JSON 배열에는 효과적입니다. 단, 1계층 폴딩 도구 아래에 적층하지 않으면 `2,714` 1계층 스키마 토큰은 그대로 남습니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** `mcp-obsidian`(`2,714 → 387`, **85.7%**)을 더 무거운 서버들과 함께 공용 마이크로 커널로 폴딩하고, `>16KB` 절단 보호 레일로 폭주하는 볼트 목록 출력을 차단합니다. **솔직한 트레이드오프:** 현재 `stdio` 전용(Web GUI 및 HTTP/OAuth 프록시 미지원)이며, **Python 3.11+**가 필요하고, Terse식 무손실 인코딩 대신 `>16KB` 응답을 페이지네이션 안내와 함께 절단합니다.

---

## 60초 CLI 자가 진단 및 플레이북

실제 Obsidian + 멀티 서버 환경의 1턴 스키마 무게를 오프라인으로 측정하세요.

```bash
# 로컬 MCP 구성의 실제 1턴 스키마 무게 오프라인 측정
uvx hardfence mcp-audit
```

과거 세션에서 초기 스키마와 `obsidian_batch_get_file_contents` 전체 노트 재전송 중 무엇이 더 많은 토큰을 태웠는지 확인하세요.

```bash
# 최근 7일간 세션 로그의 비용 원인 추적
uvx hardfence autopsy --days 7
```

- **`mcp-obsidian`을 단독으로 실행 중이라면?** `2,714` 토큰은 비교적 가볍기 때문에 2계층 규율(`dirpath` 범위 지정, `obsidian_get_frontmatter` 미리보기, `>16KB` 상한)을 최우선으로 챙기세요.
- **코딩, 브라우저, 영상 편집(NLE) 서버와 함께 실행 중이라면?** `.mcp.json` 전체 스택을 `mcp-diet`(`387` tok/턴)나 `defer_loading`으로 폴딩해 유휴 Obsidian 도구의 한계 1턴 비용을 0으로 만드세요.

---

## 자주 묻는 질문 (FAQ)

### 1. 2,714 토큰밖에 안 되는데 굳이 `mcp-obsidian`을 폴딩할 필요가 있나요?
완전히 단독으로 쓴다면 [Notion MCP](../tools/notion.md)(`23,921` 토큰)나 [Google Drive MCP](../tools/google-drive.md)(`42,764` 토큰)에 비해 감당 가능한 수준입니다. 하지만 대부분의 PKM 사용자는 코딩, 브라우저, 메모리 서버와 함께 Obsidian을 마운트합니다. 공용 **387-토큰** `mcp-diet` 프록시로 폴딩하면 한계 1턴 비용을 100% 없애고 거대 볼트 덤프를 막는 핵심 `16KB` 가드레일까지 확보할 수 있습니다.

### 2. 왜 `obsidian_complex_search`는 최소화 시 575에서 73 토큰으로 줄어드나요?
전체 크기의 거의 대부분이 `description` 안에 들어 있는 ~301 토큰 분량의 JsonLogic 및 `glob` 연산자 산문 설명이기 때문입니다. `hardfence`가 장황한 예시를 걷어내고 `description`을 축약하면 73 토큰짜리 간결한 구조 시그니처만 남습니다.

### 3. 세션 도중 가장 심한 컨텍스트 급증을 일으키는 Obsidian MCP 도구는 무엇인가요?
대형 볼트(수천 개 경로)에서의 `obsidian_list_files_in_vault`와 수십 개의 긴 Markdown 노트를 한 번에 가져오는 `obsidian_batch_get_file_contents`입니다. 항상 하위 디렉터리(`obsidian_list_files_in_dir`)로 범위를 제한하고 frontmatter를 먼저 확인하세요.

### 4. `mcp-obsidian`과 `gbrain`의 토큰 효율성은 어떻게 다른가요?
`mcp-obsidian`은 1턴 토큰을 더 적게 씁니다(15개 도구 `2,714` 토큰 대 [GBrain MCP](../tools/gbrain.md)의 9개 도구 `3,471` 토큰). Obsidian이 깊게 중첩된 엔티티/클레임 `parameters` 트리(GBrain 차지 비중 `85.4%`) 대신 단순한 Markdown 경로와 텍스트를 전달하기 때문입니다.

---

## 관련 벤치마크 및 탐색

- **대표 실측 총표:** [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 비교:** [데이터베이스·지식베이스·오피스 SaaS MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- **지식베이스 비교 도구:** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **전체 디렉터리:** [한국어 벤치마크 색인](../index.md)
