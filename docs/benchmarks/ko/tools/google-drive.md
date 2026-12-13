# Google Drive MCP (`piotr-agier/google-drive-mcp`) 토큰 소비량 벤치마크: 42,764 토큰, 131개 도구 번들 및 중복 별칭 스키마

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [简体中文](../../zh-CN/tools/google-drive.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

가벼운 파일 브라우저를 기대하고 `piotr-agier/google-drive-mcp`(`@piotr-agier/google-drive-mcp@2.14.1`)를 설치하면 곧바로 충격을 받게 됩니다. 이 서버는 **131개 도구**를 등록해 1턴에만 **42,764 tokens/턴**을 소비합니다. 전체 `createMcpServer()` 스키마를 추출해 분석하면 **세 가지 복합적인 안티패턴**이 드러납니다. Drive로 위장한 5개 제품군 Google Workspace 번들, 말 그대로 동일한 중복 별칭(alias) 스키마, 그리고 Cursor의 40개 도구 상한과 OpenAI의 128개 함수 상한을 동시에 조용히 깨뜨리는 도구 수입니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 추출 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Google Drive MCP (piotr-agier/google-drive-mcp)` | `npm @piotr-agier/google-drive-mcp@2.14.1` (`InMemoryTransport` 기반 `createMcpServer()`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`piotr-agier/google-drive-mcp`](https://github.com/piotr-agier/google-drive-mcp) (커밋 `d26126ccd2d3e1145e82a6d96343b9063a84a7bb`) |
| **노출 도구 수** | **131개** | Cursor 40개 도구 상한(3.3배)과 OpenAI 128개 함수 하드 상한 모두 초과 |
| **원본 스키마 점유량 (1계층)** | **42,764 tokens / 턴** | 도구당 평균 **326 tokens** (`inputSchema` `34,754`, `description` `5,597`) |
| **스키마 경량화(Minified) 후** | **29,624 tokens / 턴** | 경량화로 `-30.7%` 절감되나 여전히 ~30k 토큰 잔존 및 도구 수 미감소 |
| **폴딩 후 점유량 (`mcp-diet`)** | **387 tokens / 턴** | **99.1%** 1계층 절감 (`42,764 → 387`, 턴당 `42,377` 토큰 절약) |
| **주요 비대화 태그** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 최대 중첩 깊이 `9`; `75`개 열거형(`294`개 열거형 값) |

---

## 1계층 스키마 진단: 3가지 복합 안티패턴

`piotr-agier/google-drive-mcp`에서 추출한 131개 도구 정의 전체를 점검하면 `google-drive`가 오피스/SaaS 카테고리 전체에서 가장 무거운 단일 서버 중 하나인 이유가 명확해집니다.

1. **하나의 서버에 묶인 5개 Workspace 제품 (131개 도구):** `google-drive`라는 서버 이름 아래에 **Google Drive(30개 도구)**, **Google Docs(36개 도구)**, **Google Sheets(34개 도구)**, **Google Slides(25개 도구)**, **Google Calendar(6개 도구)**가 한꺼번에 마운트됩니다. 에이전트에게 Drive에서 PDF 하나를 찾아 달라고 요청하는 순간, 34개의 스프레드시트 서식 스키마와 25개의 슬라이드 레이아웃 스키마가 1턴에 동시 주입됩니다.
2. **말 그대로 중복된 별칭 스키마 (단일 작업에 `~3,656` 토큰):** 여러 편의 별칭이 기존 이름을 숨기거나 스키마를 공유하는 대신 거대한 스키마를 그대로 중복 등록합니다.
   - `formatGoogleDocParagraph`(**1,793** 토큰)는 설명문에 `"Alias for applyParagraphStyle"`(**1,863** 토큰)라고 명시되어 있으면서도, 동일한 28개 속성·8개 열거형(`34`개 값) 문단 스타일 `inputSchema`를 똑같이 복제합니다!
   - `formatGoogleDocText`(**648** 토큰)는 `applyTextStyle`을 복제하며, `addSheet`(**160** 토큰)는 `addSpreadsheetSheet`의 명시적 별칭입니다.
3. **클라이언트 도구 상한 초과 (40개 및 128개 함수 제한):** **131개 도구**만으로도 두 번째 서버를 추가하기 전에 이미 OpenAI의 128개 함수 API 상한을 넘기고, Cursor의 40개 도구 권장치를 3배 이상 초과합니다.

### `piotr-agier/google-drive-mcp` 상위 5개 고부하 도구

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 주요 스키마 유발 요인 |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1,863** | 1,412 | 28개 속성의 Docs 문단 정렬·테두리·음영 및 8개 열거형(34개 값) |
| `formatGoogleDocParagraph` | **1,793** | 1,412 | `applyParagraphStyle`의 완전 중복 별칭(동일한 `inputSchema` 보유) |
| `styleDocTable` | **1,433** | 1,061 | 중첩된 Google Docs 셀 여백, 테두리 RGB 색상, 테이블 범위 구조체 |
| `updateGoogleSheetIfUnchanged` | **1,083** | 414 | 조건부 범위 검사 안내문 + A1 셀 그리드 업데이트 행렬 |
| `getGoogleSheetCells` | **756** | 407 | 다중 범위 A1 표기 사양, 값 렌더링 모드, 그리드 메타데이터 토글 |

---

## 2계층 응답 비대화 리스크 (`tools/call`)

에이전트가 Workspace 문서나 스프레드시트를 읽기 시작하면 2계층 페이로드도 빠르게 불어납니다.

- **셀 단위 스프레드시트 폭증 (`getGoogleSheetCells`):** 서식이 포함된 셀 그리드를 반환하면 넓은 범위의 모든 셀마다 A1 좌표, 수식, `formattedValue`, 셀 스타일 구조체가 포함되어 운영 시트에서는 쉽게 `20KB–80KB`를 넘깁니다.
- **전체 문서 및 프레젠테이션 JSON 트리 (`getGoogleDocContent`, `getGoogleSlidesContent`):** 페이지네이션 없이 Docs나 Slides 페이로드를 가져오면 구조 요소 트리, 인라인 스타일 런, 발표자 노트까지 대화 기록에 모두 덤프됩니다.
- **제한 없는 Drive 탐색 (`listFolder`, `search`):** 엄격한 `pageSize` / `query` 필터 없는 광범위한 질의는 소유자/권한 배열을 포함한 수백 개 파일 메타데이터 레코드를 반환합니다.

**실무 2계층 완화 전략:**
- Docs는 페이지네이션 기반 읽기 도구(`readGoogleDocPaginated` / `getGoogleDocContentPaginated`)를 사용하고, Sheets에서는 좁은 A1 범위(`Sheet1!A1:F50`)만 조회하십시오.
- `listFolder`와 `search`에는 좁은 `q` 쿼리와 작은 `pageSize` 상한을 전달하십시오.
- `mcp-diet`의 `>16KB` 잘라내기 가드레일을 켜 두십시오(반복적인 Sheets 행 배열을 처리한다면 **Terse**를 결합하십시오).

---

## 6종 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | 대형 카탈로그에서 네이티브 Anthropic 지연 로딩 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 멀티 클라이언트 압축 + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | 40/128 도구 상한 우회 + TPA 보안 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 도구별 토글/분할에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | 미사용 Docs/Slides 도구를 수동 토글로 비활성화 가능 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 **40%–80%+** | Python `terse-mcp` 투명 `stdio` 프록시 | `getGoogleSheetCells`에 대한 무손실 `__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Google Drive **99.1%** (`42,764 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | 131개 도구를 2개 메타 도구(`387` tok)로 축소 + `16KB` 상한 + 감사 |

### Google Drive MCP 배포 시 아키텍처별 트레이드오프

- **Anthropic Tool Search (`defer_loading`):** Claude Code 내부의 초기 혼잡을 줄여 주지만 Cursor나 OpenAI 호환 128-도구 클라이언트는 보호하지 못합니다.
- **Atlassian `mcp-compressor`:** 훌륭한 크로스 클라이언트 드롭인 프록시로, 131개 도구 표면을 `get_tool_schema` + `invoke_tool` 뒤로 숨기고 대용량 Sheets 읽기를 위한 `--shrinkfit`(>20k자)을 제공합니다.
- **`mcpproxy-go`:** BM25 검색으로 Cursor 40개 도구 제한과 OpenAI 128개 함수 하드 제한을 명시적으로 모두 해결하며 신뢰할 수 없는 서드파티 도구 설명을 격리합니다.
- **MetaMCP:** 게이트웨이에서 25개 Slides 도구와 6개 Calendar 도구를 영구적으로 끄고 싶을 때 도구별 토글 UI가 특히 편리합니다. 다만 남은 100개의 Drive/Docs/Sheets 도구에 대해서는 여전히 지연 BM25 폴딩이 필요합니다.
- **Terse:** `getGoogleSheetCells`나 `listFolder`가 반복적인 테이블형 JSON 배열을 반환할 때 하단에서 매우 유용하지만, 1턴의 `42,764`토큰 상한 초과 문제는 혼자서 해결하지 못합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** 외부 의존성 0개의 단일 `stdio` 래퍼로 131개 도구를 모두 `mcp_discover` + `mcp_invoke`(**387 tokens/턴, -99.1%**)로 접어 토큰 비대화와 40/128 도구 상한을 동시에 해결합니다. **정직한 한계:** 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 인코딩 대신 페이지네이션 힌트가 포함된 `>16KB` 응답 상한을 강제합니다.

---

## 60초 CLI 자가 진단 및 플레이북

Google Drive 서버가 이미 40k 토큰을 넘기고 있거나 클라이언트 도구 상한을 깨고 있는지 측정하십시오:

```bash
uvx hardfence mcp-audit
```

과거 세션을 점검해 1턴 `42,764`토큰 캐시 미스와 초대형 `getGoogleSheetCells` / `getGoogleDocContent` 페이로드의 비중을 분리해 확인하십시오:

```bash
uvx hardfence autopsy --days 7
```

1. **필수 1계층 조치:** `piotr-agier/google-drive-mcp`를 `mcp-diet`(`387` tok/턴), `mcp-compressor`, `mcpproxy-go`, 또는 Claude `defer_loading` 뒤로 폴딩하십시오.
2. **2계층 위생 관리:** Docs 읽기는 항상 페이지네이션을 사용하고 Sheets A1 범위를 제한하며, 넓은 무손실 스프레드시트 그리드를 읽는다면 **Terse**를 결합하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Google Drive MCP는 131개 도구와 42,764 토큰이나 등록하나요?
`piotr-agier/google-drive-mcp`는 실제로는 5개 제품이 합쳐진 Workspace 스위트입니다. 단일 서버 안에 Drive(30), Docs(36), Sheets(34), Slides(25), Calendar(6)를 모두 묶고 있으며, 심지어 `formatGoogleDocParagraph`(`1,793` tok) vs `applyParagraphStyle`(`1,863` tok)처럼 별칭 이름 아래 거대한 스키마를 중복 등록하기까지 합니다.

### 2. 왜 `piotr-agier/google-drive-mcp`는 OpenAI나 Cursor에서 실패하거나 도구가 누락되나요?
**131개 도구**라는 숫자가 OpenAI의 128개 함수 API 하드 제한을 조용히 초과하고 Cursor의 40개 도구 상한을 압도하기 때문입니다. `hardfence mcp-diet`(`387` tok/턴)나 `mcpproxy-go` 같은 2도구 프록시 뒤로 폴딩하면 모델에는 2~5개 도구만 노출하면서도 BM25로 131개 기능을 모두 검색·호출할 수 있습니다.

### 3. 스키마 경량화만으로 Google Drive MCP를 고칠 수 있나요?
경량화는 **-30.7%**(`42,764 → 29,624` 토큰)를 줄여 주지만 **131개 도구는 여전히 모두 등록된 상태**로 남아 ~30k 토큰을 선점하고 128개 함수 상한도 계속 초과합니다. **-99.1%** 절감해 `387` 토큰으로 낮추는 지연 1계층 폴딩이 필수입니다.

### 4. Google Drive MCP는 Gmail MCP와 어떻게 다른가요?
`piotr-agier/google-drive-mcp`는 131개 도구에 걸친 다중 서비스 확산(`42,764` 토큰, 평균 `326`/도구)으로 비대해지는 반면, [Gmail MCP](./gmail.md)(`14`개 도구 = `14,167` 토큰, 평균 `1,012`/도구)는 7,500자 독스트링과 Pydantic `anyOf` 유니온으로 비대해집니다. 두 서버 모두 `mcp-diet` 뒤로 폴딩하면 >97%~99%의 절감을 달성합니다.

---

## 관련 벤치마크
- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [Notion MCP 토큰 벤치마크](./notion.md)
- [Confluence MCP 토큰 벤치마크](./confluence.md)
- [Gmail MCP 토큰 벤치마크](./gmail.md)
