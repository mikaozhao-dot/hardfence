# Notion MCP (`@notionhq/notion-mcp-server`) 토큰 소비량 실측 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [简体中文](../../zh-CN/tools/notion.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

Claude Code, Cursor, Codex CLI 또는 Antigravity에 `@notionhq/notion-mcp-server`를 연결하는 일은 겉보기에 아주 단순해 보입니다. 등록되는 도구가 단 **24개**뿐이기 때문입니다. 하지만 로컬 `stdio` 프로브로 실측한 결과 1턴에만 **23,921 tokens/턴**을 소모하며 도구당 평균 무게가 **997 tokens**에 달했습니다. 더욱 중요한 점은 그 무게의 **93.8%**가 장황한 설명문이 아니라 OpenAPI에서 자동 생성된 `inputSchema` 페이로드 안에 잠겨 있어, 단순 스키마 경량화로는 고작 **-7.9%**만 줄어들고 지연 검색 폴딩(**-98.4%**)이 사실상 필수라는 것입니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Notion MCP (@notionhq/notion-mcp-server)` | OpenAPI 기반 `API-*` 엔드포인트 모음 (`API-post-search`, `API-patch-page`, `API-query-data-source` 등) |
| **데이터 출처** | **로컬 워크스테이션 실측** | `mcp_probe.probe_server`: `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **노출 도구 수** | **24개** | Notion REST OpenAPI 사양에서 직접 생성된 24개 `API-*` 도구 |
| **원본 스키마 점유량 (1계층)** | **23,921 tokens / 턴** | 도구당 평균 **997 tokens** (로컬 지식베이스 프로브 중 도구당 밀도 최고) |
| **스키마 경량화(Minified) 후** | **22,030 tokens / 턴** | 경량화만으로는 **-7.9%**(`1,891` 토큰)만 절감 |
| **폴딩 후 점유량 (`mcp-diet`)** | **387 tokens / 턴** | **98.4%** 1계층 절감 (`23,921 → 387`, 턴당 `23,534` 토큰 절약) |
| **주요 비대화 태그** | `Deep schemas` | `23,921` 토큰 중 `22,445` 토큰이 `inputSchema` 내부에 위치 |

---

## 1계층 스키마 진단: OpenAPI 자동 생성이 경량화를 무력화하는 이유

설명문 비중이 높은 [Obsidian MCP](./obsidian.md)(30.7%가 안내문)와 달리, `@notionhq/notion-mcp-server`는 **최상위 `description`이 24개 도구 전체 합계 `521` 토큰으로 매우 작고** `annotations`도 `375` 토큰에 불과합니다. 대신 전체 무게의 **93.8%인 `22,445` 토큰**이 Notion의 REST OpenAPI 사양에서 직접 생성된 깊은 `inputSchema` 그래프 안에 잠겨 있습니다.

- **깊은 유니온 및 속성 트리:** 스키마는 **중첩 깊이 10**에 도달하며 Notion 블록 타입, 리치 텍스트 스타일 플래그, 색상 팔레트, 데이터베이스 복합 필터 연산자(`and`/`or`), 마크다운 패치 유니온을 포괄하는 **100개 열거형 정의(129개 값)**를 담고 있습니다.
- **경량화가 부딪히는 단단한 벽:** 독스트링과 공백을 제거해도 카탈로그는 `23,921`에서 **`22,030` 토큰(-7.9%)**으로만 내려갑니다. 경량화된 상태에서도 Notion의 24개 도구는 매 신규 턴이나 서브에이전트 생성 시 200k 컨텍스트 창의 11% 이상을 고정 점유합니다. 반면 `mcp_discover` + `mcp_invoke` 뒤로 폴딩하면 1턴 오버헤드가 **387 tokens/턴(-98.4%)**으로 급감합니다.

### `@notionhq/notion-mcp-server` 상위 5개 고부하 도구

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 경량화 후에도 무거운 구조적 이유 |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1,794** | 1,330 | 마크다운 검색/치환 및 페이지 업데이트를 위한 깊이 5 유니온 스키마 + 20개 속성 |
| `API-post-search` | **1,459** | 1,047 | 워크스페이스 검색 필터, 정렬 객체 유니온, 페이지네이션 커서 |
| `API-patch-page` | **1,215** | 1,075 | 중첩된 페이지 속성 맵, 아이콘/커버 유니온, 아카이브 플래그 |
| `API-post-page` | **1,114** | 994 | 상위 객체 유니온(`page_id` / `database_id` / `data_source_id`), 속성, 하위 블록 배열 |
| `API-query-data-source` | **1,051** | 1,029 | 복합 데이터베이스 필터 AST(`and`/`or`/타입 조건) 및 다중 키 정렬 |

`API-query-data-source`를 주목하십시오. 거의 모든 바이트가 구조적 JSON Schema이기 때문에 경량화 시 단 **22 토큰**(`1,051 → 1,029`)만 줄어듭니다.

---

## 2계층 응답 비대화 리스크 (`tools/call`)

Notion의 REST 응답은 다중 턴 세션에서 매우 장황하기로 악명이 높으며 1계층 비용을 배로 키웁니다.

1. **블록 트리 JSON 폭증 (`API-get-block-children`, `API-retrieve-a-block`):** 단락, 제목, 글머리 기호, 콜아웃 하나를 조회할 때마다 중첩된 `rich_text[]` 배열, `annotations` 객체, `parent` 포인터, `created_by` / `last_edited_by` UUID 블록이 반환됩니다. 평범한 1,500단어 사양 문서 하나가 `20KB–45KB`의 원본 Notion 블록 JSON으로 부풀어 오릅니다.
2. **넓은 데이터베이스 행 덤프 (`API-query-data-source`):** 속성 필터링 없이 100개 데이터베이스 행을 반환하면 매 행마다 전체 다중 컬럼 속성 딕셔너리(선택 옵션, 관계 ID 배열, 날짜 객체, 사용자 객체)가 중복 출력됩니다.

**실무 2계층 완화 전략:**
- 블록 UUID가 꼭 필요한 경우가 아니라면 읽기 작업에는 `API-get-block-children` 대신 `API-retrieve-page-markdown`을 우선 사용하십시오.
- `API-query-data-source` / `API-retrieve-a-page` 호출 시 항상 좁은 `page_size`와 `filter_properties`를 전달하십시오.
- `mcp-diet`의 `>16KB` 잘라내기 가드레일을 켜 두십시오(무손실로 유지해야 하는 구조화 데이터베이스 쿼리를 반복 실행한다면 상단에 **Terse**를 결합하십시오).

---

## 6종 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | 로컬 프록시 불필요; 네이티브 프롬프트 캐시 연동 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 조절 가능한 압축 + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | 도구 중독 공격(TPA) 격리 및 승인 게이트 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | 프로젝트별 시각적 워크스페이스 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 **40%–80%+** | Python `terse-mcp` 투명 `stdio` 프록시 | Notion 행/블록 배열에 대한 무손실 `__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Notion **98.4%** (`23,921 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | 무의존성 `<0.2ms` BM25 폴딩 + `token-autopsy` 원인 분석 |

### Notion MCP 배포 시 아키텍처별 트레이드오프

- **Anthropic Tool Search (`defer_loading`):** Claude 전용 파이프라인에서 로컬 래퍼 없이 Notion의 `23,921`토큰 콜드 스타트 세금을 대부분 없애 줍니다. 다만 Cursor나 Codex CLI에서는 사용할 수 없으며 `API-get-block-children` 페이로드도 줄여 주지 못합니다.
- **Atlassian `mcp-compressor`:** 탄탄한 크로스 클라이언트 프록시입니다. Notion의 설명문은 이미 `521` 토큰에 불과하므로 단순 설명문 경량화 대신 최대 폴딩 모드를 사용하십시오. 원격 HTTP/OAuth 서버를 함께 연결할 때도 유용합니다.
- **`mcpproxy-go`:** Notion을 커뮤니티 MCP들과 함께 운영하면서 단일 Go 데몬 안에서 BM25 지연 로딩과 TPA 보안 격리를 모두 얻고 싶을 때 적합합니다.
- **MetaMCP:** Notion을 `"Docs & PM"` 워크스페이스로 격리해 코딩 세션을 가볍게 유지할 수 있지만, 해당 워크스페이스 내부에서는 지연 검색을 결합하지 않는 한 `23,921` 토큰이 모두 로드됩니다.
- **Terse:** Notion 블록과 데이터베이스 응답은 호출마다 동일한 키(`rich_text`, `annotations`, `plain_text`, `type`)를 수십 번 반복하므로 **Terse**가 2계층 동반자로 빛납니다. 단, 1계층의 `23,921` 스키마 토큰은 건드리지 못하므로 단독 사용은 피해야 합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** 외부 의존성 0개로 24개 `API-*` 도구를 모두 **387 tokens/턴(-98.4%)**으로 폴딩합니다. **정직한 한계:** 현재 `stdio` 전용(Web UI 미지원, 원격 HTTP/OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 구조 직렬화 대신 페이지네이션 힌트가 포함된 `>16KB` 응답 상한을 강제합니다.

---

## 60초 CLI 자가 진단 및 플레이북

사용자 클라이언트 설정 내부에서 Notion의 실제 토큰 비용을 확인하십시오(읽기 전용, 네트워크 호출 0회):

```bash
uvx hardfence mcp-audit
```

과거 세션 기록을 점검해 1턴 스키마 기록과 `API-get-block-children` / `API-query-data-source` 응답 중 어느 쪽이 비용을 주도하는지 확인하십시오:

```bash
uvx hardfence autopsy --days 7
```

1. **즉각적인 1계층 조치:** `@notionhq/notion-mcp-server`를 `mcp-diet`(`387` tok/턴), `mcp-compressor`, `mcpproxy-go`, 또는 Claude `defer_loading`으로 감싸십시오.
2. **2계층 위생 관리:** 페이지 읽기는 `API-retrieve-page-markdown`을 기본으로 쓰고, 데이터베이스 쿼리에 `page_size` + `filter_properties`를 전달하며, 큰 무손실 행 집합을 조회할 때는 **Terse**를 결합하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Notion MCP는 도구가 24개뿐인데 23,921 토큰이나 소모하나요?
`@notionhq/notion-mcp-server`가 Notion의 OpenAPI 사양에서 `API-*` 스키마를 직접 자동 생성하면서 10단계 중첩 속성 필터, 리치 텍스트 객체, **100개 열거형 블록**을 모두 `inputSchema` 내부에 내장해 도구당 평균 무게를 **997 tokens/도구**까지 끌어올렸기 때문입니다.

### 2. 왜 스키마 압축/경량화가 Notion MCP에서는 거의 효과가 없었나요?
Notion 점유량의 **93.8%(`22,445` 토큰)**가 장황한 독스트링(`521` 토큰 합계)이 아니라 구조적인 `inputSchema` 필드와 중첩 유니온이기 때문입니다. 공백과 설명문을 경량화해도 **-7.9%**(`23,921 → 22,030`)만 줄어드는 반면, 지연 도구 폴딩은 **98.4%**를 절감해 **387 tokens/턴**까지 낮춥니다.

### 3. `API-get-block-children` 대신 `API-retrieve-page-markdown`을 써야 하나요?
페이지 본문을 읽는 목적이라면 그렇습니다. `API-get-block-children`은 개별 블록을 수정하기 위해 블록 ID가 꼭 필요한 경우가 아니라면 2계층 대화 재전송을 부풀리는 장황한 블록별 JSON(UUID, `rich_text[]`, `annotations`, 사용자 참조)을 반환하는 반면, 마크다운 조회는 훨씬 컴팩트하게 유지됩니다.

### 4. Notion MCP에서 `hardfence mcp-diet`와 `Terse`를 함께 조합할 수 있나요?
네. 1계층 폴딩(`mcp-diet` / `mcp-compressor` / `defer_loading`)이 `23,921`토큰의 초기 스키마 세금을 제거하고, `Terse`는 `16KB` 잘라내기 상한에 닿기 전에 반복적인 2계층 `API-query-data-source` 및 블록 목록 JSON 페이로드를 무손실로 압축합니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [Confluence MCP 토큰 벤치마크](./confluence.md)
- [Airtable MCP 토큰 벤치마크](./airtable.md)
- [Obsidian MCP 토큰 벤치마크](./obsidian.md)
