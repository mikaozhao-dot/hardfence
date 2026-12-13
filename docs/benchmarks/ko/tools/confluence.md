# Confluence MCP 토큰 벤치마크: 13,784 토큰, FastMCP 메타데이터 노이즈 및 `mcp-compressor` 대 `mcp-diet`

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [简体中文](../../zh-CN/tools/confluence.md) | [한국어 벤치마크 색인](../index.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

Confluence 자격 증명으로 `sooperset/mcp-atlassian`을 마운트하면 **35개 `confluence_*` 도구**가 등록되어 1턴에 **13,784 토큰/턴**을 소비하며, 같은 서버에서 Jira까지 함께 활성화하면 전체 무게가 **98개 도구(36,274 토큰/턴)**로 뛰어오릅니다. 실시간 `tools/list` 출력을 해부해 보면 놀라운 FastMCP 원인이 드러납니다. Confluence 전체 페이로드의 거의 **20%(`2,737` 토큰)**가 매개변수가 시작되기도 전에 붙는 순수 래퍼 및 프로토콜 메타데이터(`outputSchema`, `_meta`, `annotations`, `title`)입니다.

---

## 데이터 출처 및 기준 지표

| 평가 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | `mcp_probe.probe_server`: `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **노출 도구 수** | **35개** | Confluence 전용 자격 증명 모드 (`confluence_*`); Jira + Confluence 병행 시 98개 도구 (`36,274` tok) |
| **원본 스키마 부하 (1계층)** | **13,784 토큰 / 턴** | 도구 당 평균 **394 토큰** |
| **최소화(Minified) 스키마 부하** | **6,345 토큰 / 턴** | 메타데이터 노이즈 및 장황한 설명 제거로 **-54.0%** 절감 |
| **폴딩 후 부하 (`mcp-diet`)** | **387 토큰 / 턴** | 1계층 **97.2%** 절감 (턴당 `13,397` 토큰 절약) |
| **주요 비대화 태그** | `Verbose prose`(장황한 설명), `Tool sprawl`(도구 난립) | 여기에 FastMCP `outputSchema`/`_meta`/`annotations`/`title` `2,737` 토큰(**19.9%**) 추가 |

---

## 1계층 스키마 진단: 19.9% FastMCP 메타데이터 오버헤드 + 35개 도구 난립

OpenAPI 기반 [Notion MCP](../tools/notion.md)(`93.8%`가 `inputSchema` 내부)와 달리 Confluence의 `sooperset/mcp-atlassian` 서버는 스키마 최소화만으로도 **전체 무게의 54.0%(`13,784 → 6,345` 토큰)**가 줄어듭니다. 1턴 무게의 거의 절반이 비구조적 메타데이터와 다문단 docstring이기 때문입니다.

1. **`2,737` 토큰(19.9%)의 FastMCP 래퍼 노이즈:** 35개 도구 전체에 걸쳐 FastMCP가 모든 도구 정의에 4가지 비입력 필드를 주입합니다.
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`): 모든 도구가 래핑된 문자열을 반환한다는 사실을 밝히는 데만 **`1,152` 토큰**이 듭니다!
   - `_meta.fastmcp.tags`: 내부 태그 배열 **`855` 토큰**
   - `annotations`: 힌트 불리언 **`556` 토큰**
   - `title`: 중복 표시 제목 **`174` 토큰**
2. **`2,109` 토큰 산문 + 35개 도구 난립:** 최상위 설명이 `2,109` 토큰을 차지하고 `inputSchema`가 `7,679` 토큰(최대 깊이 4, 열거형 1개 / 5개 값)을 차지합니다. 설계 문서 하나만 읽고 싶어도 첨부파일, 페이지 권한, 댓글, 인라인 댓글, 템플릿, 이력, 라벨 도구가 모두 초기에 로드됩니다.
3. **Jira + Confluence 승수 효과:** `mcp-atlassian`에서 Jira와 Confluence를 모두 켜면 `63 + 35 = 98`개 도구(`36,274` 토큰/턴)가 마운트되어 Cursor의 40개 도구 상한을 거의 2.5배 초과합니다.

### `sooperset/mcp-atlassian` (Confluence 모드) 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | 콘텐츠 포맷 안내, 상위 페이지/스페이스 규칙 + FastMCP `outputSchema`/`_meta` 래퍼 |
| `confluence_update_page` | **818** | 474 | 버전 증가 경고, 사소한 편집 플래그, 스토리지 포맷 비고 |
| `confluence_upload_attachment` | **785** | 277 | 멀티파트/파일 경로 지침 및 메타데이터 오버헤드 (최소화 시 **-64.7%**) |
| `confluence_get_attachments` | **699** | 244 | 페이지네이션/필터 설명 + `outputSchema` 및 `_meta` 래퍼 비대화 |
| `confluence_search` | **644** | 165 | 산문 내 CQL 구문 예시 (docstring 및 메타데이터 제거 시 **-74.4%**) |

---

## 2계층 응답 비대화 리스크 (`tools/call`)

Confluence 엔터프라이즈 위키는 도구가 호출된 뒤에도 심각한 2계층 응답 리스크를 안고 있습니다.

1. **XHTML Storage Format 및 매크로 팽창 (`confluence_get_page`):** Confluence 페이지는 리치 레이아웃, Jira 이슈 목록 매크로, 상태 배지, 넓은 HTML 테이블, 인라인 댓글 마커를 장황한 XHTML Storage Format으로 저장합니다. 아키텍처 RFC 페이지 한 장만 열어도 흔히 `25KB–60KB`를 넘깁니다.
2. **재귀 트리 및 diff 덤프 (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`):** 스페이스 전체 페이지 트리나 다중 리비전 diff를 가져오면 수백 개의 페이지 ID, 상위 경로 체인, 원시 HTML diff 청크가 대화 기록에 쏟아집니다.

**실전 2계층 완화 방법:**
- 대상 페이지 ID를 찾는 동안 트리나 검색 호출에 `include_content=false`를 전달하세요.
- `confluence_get_attachments`와 `confluence_get_comments`는 엄격히 페이지네이션하고, 전체 스페이스 트리를 덤프하는 대신 `confluence_get_page_children`으로 점진적으로 탐색하세요.
- 매크로가 많은 XHTML 페이지가 대화 이력을 조용히 터뜨리지 않도록 `mcp-diet`의 `>16KB` 절단 보호 레일(또는 Atlassian `mcp-compressor --shrinkfit`의 >20k 자 제한)을 활성화해 두세요.

---

## 6개 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | 로컬 미들웨어 없음; Claude 프롬프트 캐시 보존 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70–97% 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 네이티브 Streamable HTTP/OAuth 지원 + `--shrinkfit`(>20k 자) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | Atlassian 위키 서버를 코딩 워크스페이스와 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 40–80%+ | Python `terse-mcp` 투명 `stdio` 프록시 | 검색/첨부파일 JSON 목록의 무손실 구조 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Confluence **97.2%** (`13,784 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 무의존성 `<0.2ms` BM25 폴딩 + `16KB` 상한 + `token-autopsy` |

### Confluence 환경에서의 `mcp-compressor` 대 `hardfence mcp-diet`

Atlassian Labs가 `mcp-compressor`를 만든 이유 자체가 Confluence와 Jira처럼 비대한 엔터프라이즈 카탈로그를 겨냥한 것이어서 두 도구의 비교 기준이 특히 뚜렷합니다.

- **Atlassian `mcp-compressor`를 선택할 때:** 원격 **Streamable HTTP, SSE 또는 OAuth**로 **Atlassian Cloud / Rovo**에 연결하거나, 로컬 및 원격 엔드포인트 전반에서 Rust 기반 다단계 설명 압축과 `--shrinkfit` 복구 가능 절단(>20,000자)이 필요한 경우 적합합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)를 선택할 때:** `sooperset/mcp-atlassian`을 로컬 `stdio`로 실행하면서 외부 바이너리/의존성 0개(순수 Python 3.11+ 표준 라이브러리), 다른 로컬 MCP와 함께 **97.2%** 폴딩(`13,784 → 387` tok/턴), 그리고 프롬프트 캐시 붕괴를 찾아내는 오프라인 `token-autopsy` 사후 분석이 필요한 경우 적합합니다. **솔직한 트레이드오프:** `mcp-diet`는 현재 `stdio` 전용(Web GUI, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며, **Python 3.11+**가 필요하고, Terse식 무손실 인코딩 대신 `>16KB` 하드 절단 보호 레일을 적용합니다.
- **나머지 4개 선택지:** **Anthropic Tool Search(`defer_loading`)**는 Claude 전용 사용자에게 알맞고, **`mcpproxy-go`**는 서드파티 카탈로그가 섞인 환경에 TPA 격리를 추가하며, **MetaMCP**는 Web GUI 워크스페이스로 순수 코딩 프로필에서 Confluence를 떼어 놓습니다. **Terse**는 대형 구조화 CQL 결과 배열을 질의할 때 하위 계층에서 함께 결합하기 좋습니다(단, 원시 XHTML 본문 블록보다 JSON 구조에 더 효과적이며 단독으로는 `13,784` 1계층 토큰을 그대로 남겨 둡니다).

---

## 60초 CLI 자가 진단 및 플레이북

로컬 `mcp-atlassian` 스키마 무게(Confluence 단독 또는 Jira + Confluence 병합)를 오프라인으로 측정하세요.

```bash
# 로컬 mcp-atlassian의 실제 도구 수 및 스키마 토큰 무게 오프라인 측정
uvx hardfence mcp-audit
```

과거 세션 기록에서 1턴 스키마 비대화와 `confluence_get_page` XHTML 재전송 급증 중 어느 쪽이 비용을 키웠는지 확인하세요.

```bash
# 최근 7일간 세션에서 1턴 스키마 대 XHTML 응답 재전송 비중 점검
uvx hardfence autopsy --days 7
```

1. **1계층 조치:** `mcp-diet`(`387` tok/턴), `mcp-compressor`(Streamable HTTP/OAuth용), 또는 Claude `defer_loading`으로 `mcp-atlassian`을 폴딩하세요.
2. **2계층 조치:** 검색/트리 조회에 `include_content=false`를 사용하고, 매크로가 많은 페이지를 열 때는 응답 상한(`16KB` 또는 `--shrinkfit`)을 유지하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Confluence MCP는 폴딩을 돌리기도 전에 최소화만으로 54.0%(13,784 → 6,345)나 줄어드나요?
`sooperset/mcp-atlassian`은 FastMCP로 빌드되어 35개 도구 전부에 `outputSchema`(`1,152` 토큰), `_meta.fastmcp.tags`(`855` 토큰), `annotations`(`556` 토큰), `title`(`174` 토큰) 등 순수 래퍼 노이즈 **2,737 토큰(19.9%)**과 안내용 산문 `2,109` 토큰을 붙이기 때문입니다. `mcp-diet`로 폴딩하면 한 단계 더 나아가 **97.2%**를 줄인 **턴당 387 토큰**까지 내려갑니다.

### 2. `mcp-atlassian`에서 Confluence와 Jira를 동시에 켜면 어떻게 되나요?
도구 수가 35개(`13,784` 토큰)에서 **98개 도구(`36,274` 토큰/턴)**로 급증하므로, `mcp-diet`, `mcp-compressor`, `mcpproxy-go` 같은 BM25 폴딩 프록시를 거치지 않으면 Cursor의 40개 도구 상한을 초과합니다.

### 3. Confluence에는 Atlassian `mcp-compressor`와 `hardfence mcp-diet` 중 무엇을 써야 하나요?
원격 Atlassian Streamable HTTP/OAuth 서버에 연결하거나 복구 가능한 `--shrinkfit`(>20k 자)이 필요하다면 **`mcp-compressor`**를 사용하세요. `uvx mcp-atlassian`을 로컬 `stdio`로 실행하고, Python 3.11+ 기반 무의존성 환경과 통합 `token-autopsy` 세션 진단을 원한다면 **`hardfence mcp-diet`**를 사용하세요.

### 4. 스키마를 폴딩한 뒤에도 단일 `confluence_get_page` 호출이 왜 그렇게 많은 토큰을 쓰나요?
Confluence가 레이아웃 태그, 내장 Jira/상태 매크로, 대형 HTML 테이블이 포함된 원시 XHTML Storage Format을 그대로 반환하기 때문입니다. 항상 CQL 검색으로 먼저 범위를 좁히고(`include_content=false`), 거대 매크로 덤프를 막기 위해 `16KB` 절단을 활성화해 두세요.

---

## 관련 벤치마크 및 탐색

- **대표 실측 총표:** [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 비교:** [데이터베이스·지식베이스·오피스 SaaS MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- **지식베이스·워크스페이스 비교 도구:** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **전체 디렉터리:** [한국어 벤치마크 색인](../index.md)
