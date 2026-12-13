**언어:** [English](../../en/tools/jira.md) | [简体中文](../../zh-CN/tools/jira.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Jira MCP 토큰 비용 벤치마크: 63개 도구, 턴 당 22,490 토큰, 그리고 FastMCP 메타데이터 비대화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

Jira는 엔터프라이즈 스프린트 계획, 장애 추적, 릴리스 컴플라이언스의 중심에 있으며, 이 때문에 `sooperset/mcp-atlassian`은 엔지니어링 워크플로에서 가장 널리 설치되는 MCP 서버 중 하나입니다. 그러나 Jira 전용 자격 증명만 넣고 `mcp-atlassian`을 프로빙해 보면 조용한 Turn-1 세금이 드러납니다. JQL 쿼리를 단 하나도 실행하지 않았는데 **`63`개 도구가 매 턴 `22,490` 입력 토큰을 소비**하는 것입니다. 이는 즉시 Cursor의 `40`개 도구 상한선을 돌파하며, 같은 서버에 Confluence 자격 증명까지 넣으면 `35`개의 `confluence_*` 도구(`13,784` 토큰 추가)가 더 붙어 단일 바이너리만으로 `36,200` 토큰/턴을 넘어섭니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `로컬 워크스테이션 실측` (`local_measured`)
- **검증 근거 (`evidence_ref`):** 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `JIRA_API_TOKEN=... JIRA_URL=... JIRA_USERNAME=... uvx mcp-atlassian`
- **결정론적 토큰 계산식:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **서버 변형 참고:** **Jira 전용** 자격 증명을 적용한 `sooperset/mcp-atlassian`(`63`개 `jira_*` 도구)을 측정했습니다. 동일한 `mcp-atlassian` 프로세스에 Confluence 자격 증명을 활성화하면 `35`개 `confluence_*` 도구(`13,784` 원본 토큰)가 추가됩니다. 한편 Atlassian의 공식 원격 Rovo MCP Server는 로컬 `stdio`가 아닌 원격 Streamable HTTP + OAuth로 동작합니다.

| 지표 | 수치 | 비고 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **63** | Cursor `40`개 도구 상한(`1.58배`) 초과, OpenAI/VS Code `128`개 상한 미만 |
| **원본 스키마 무게 (`raw_tokens`)** | **22,490** 토큰/턴 | Turn 1에 `112,762`바이트 원본 UTF-8 JSON 전송 |
| **평균 무게 (`avg_tokens_per_tool`)** | **357** 토큰/도구 | FastMCP 래퍼 메타데이터와 다중 문단 docstring으로 부풀어 오름 |
| **경량화 무게 (`minified_tokens`)** | **11,249** 토큰/턴 | `minify_tool_schema()` 적용 시 `-50.0%`, 여전히 63개 도구가 노출됨 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-98.3%** | `22,490 -> 387` 토큰/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` | FastMCP 메타데이터 `>4,500` 토큰 + 설명문 `3,004` 토큰 |

참조용 5개 서버 워크스테이션 기준선(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 -> 폴딩 후 387 토큰/턴, -99.6%**)과 대비하면, Jira 전용 `mcp-atlassian`은 Confluence 도구를 켜기 전부터 이미 전체 로컬 `comfy-mcp` 노드 서버(`39`개 도구 ≈ `19,341` 토큰/턴)를 넘어섭니다.

---

## 왜 Jira MCP는 턴 당 22,490 토큰을 태울까: 2계층 비용 분해

### 1계층: FastMCP 보일러플레이트, RST Docstring 및 16개 툴셋 그룹

비대화가 압도적으로 `outputSchema`에서 비롯되는 `linear`와 달리, `sooperset/mcp-atlassian`은 `22,490` 토큰 스키마 무게가 세 가지 뚜렷한 메커니즘으로 나뉘어 발생합니다.

1. **FastMCP 프레임워크 메타데이터 (63개 도구 합계 `>4,500` 토큰):** `mcp-atlassian`이 FastMCP로 구축되었기 때문에 거의 모든 도구가 반복적인 프레임워크 블록을 내보냅니다.
   - **`61/63`개 도구**에 포함된 `x-fastmcp-wrap-result: true` 적용 `outputSchema` (**`2,196` 토큰**)
   - **`63/63`개 도구**에 포함된 `_meta.fastmcp.tags` (**`1,295` 토큰**)
   - **`63/63`개 도구**에 포함된 `annotations`(`readOnlyHint`, `destructiveHint` 등) (**`1,006` 토큰**)
   - **`63/63`개 도구**의 `title` 문자열
2. **장황한 Docstring과 인라인 문법 매뉴얼 (`3,004` 설명 토큰):** 도구 docstring이 소형 Jira 사용자 가이드를 겸합니다. `jira_update_proforma_form_answers`는 예제 Python 페이로드와 `⚠️ KNOWN LIMITATION - DATETIME fields` 블록을 담은 `1,854`자짜리 reStructuredText/Markdown docstring을 내장하여 원본 `829` 토큰을 소모합니다(경량화 후 `167` 토큰으로, 산문만 깎아도 `80%` 절감). `jira_update_issue`(`4,286`바이트) 역시 12개 파라미터에 걸쳐 인라인 위키 마크업 예시(`{expand:Title}...{expand}`), `customfield_10014`, `attachments_base64` 지침을 담고 있습니다.
3. **16개 `toolset:jira_*` 관리 표면:** 카탈로그는 `jira_issues`(`10`개 도구), `jira_projects`(`10`), `jira_agile`(`8`), `jira_service_desk`(`6`), `jira_links`(`5`), `jira_forms`(`3`), `jira_watchers`(`3`), `jira_versions`, `jira_changelogs`, `jira_dev_info`에 걸쳐 있습니다. 에이전트가 스프린트 티켓 조회와 상태 전환만 수행하더라도 매 턴 ProForma 폼 작성기와 Jira Service Desk 큐 스키마를 함께 로드합니다.

#### `sooperset/mcp-atlassian` (Jira 전용) 가장 무거운 상위 5개 도구

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 주요 비용 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `jira_update_issue` | **1,210** | **497** | 12개 파라미터(`fields`, `additional_fields`, `attachments`, 위키 `{expand}` 산문)를 담은 `4,286`바이트 스키마 + FastMCP 래퍼 |
| 2 | `jira_get_issue` | **1,030** | **482** | `501`자 docstring + 10개 파라미터(`fields`, `expand`, `include`, `epic_summary_children`, `max_epic_children`, `use_display_names`) |
| 3 | `jira_update_proforma_form_answers` | **829** | **167** | 인라인 Python 스니펫과 날짜 제한 경고가 들어간 `1,854`자 RST/Markdown docstring (경량화 시 `-79.9%`) |
| 4 | `jira_search` | **674** | **354** | JQL 문법 예시, `fields`/`expand`/`projects_filter` 옵션, FastMCP `outputSchema`/`_meta` |
| 5 | `jira_create_issue` | **646** | **312** | 다중 필드 이슈 생성 스키마, 커스텀 필드 안내, FastMCP 메타데이터 |

빌드 실행, CI 상태 확인, PR 리뷰 대기로 5분을 넘기는 대기 중심 워크플로에서는 Anthropic/OpenAI Prompt Cache TTL이 만료되어 `22,490` 토큰이 반복적인 캐시 쓰기 과금으로 바뀌며, Cursor 사용자는 즉시 `40`개 도구 벽에 부딪힙니다.

### 2계층: `tools/call` JQL, ADF 및 `*all` 페이로드 비대화

에이전트가 `jira_search`나 `jira_get_issue`를 호출하는 순간 2계층이 작동합니다. `fields="*all"`을 넘기거나(`fields` 필터를 생략하면) Atlassian Document Format(ADF) 트리, 렌더링된 HTML, 전체 사용자 아바타/타임존 객체, 워크플로 전환 배열, SLA 타이머, 수십 개의 `customfield_*` 키로 가득 찬 거대한 Jira JSON 문서가 반환됩니다. `jira_batch_get_changelogs`를 호출하거나 필터 없는 JQL 검색 페이지를 끌어오면 `10,000–50,000+` 토큰의 반복 JSON이 주입되어 이후 모든 턴마다 재전송됩니다.

---

## 6대 MCP 토큰 절감 도구 공정 비교

여기서 흥미로운 생태계의 아이러니를 짚어 볼 필요가 있습니다. 바로 **Atlassian Labs** 자체가 Jira와 Confluence 같은 거대한 Atlassian 툴셋을 해결하기 위해 `mcp-compressor`를 직접 개발했다는 점입니다. 실제 6개 도구는 다음과 같이 비교됩니다.

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | 서버 측 Anthropic API / Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속(Cursor, Codex CLI, Antigravity 미지원); 2계층 응답 압축 없음 |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 단계별 압축 + 옵션 `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 네이티브 Rust/PyO3/napi-rs 의존성 필요; 오프라인 비-MCP 세션 과금 감사나 Prompt Cache 붕괴 포렌식 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA(Tool Poisoning Attack) 격리 및 SARIF | 높은 초기 BM25 절감(Cursor 40 상한 우회) | 데몬 생명주기 + 격리 승인으로 설정 무게 증가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글과 메타데이터 오버라이드가 가능한 Namespace/Workspace로 서버 격리 | 수동 분할/토글에 의존 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부 턴 당 BM25 폴딩 없음; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 호출 간 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마를 폴딩하지 않음**(1계층 폴더와 적층하지 않으면 63개 Jira 도구 / `22,490` 토큰이 처음부터 남음) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` Okapi BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | Jira **98.3%**(`22,490 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(Atlassian 원격 Rovo HTTP/OAuth 엔드포인트 프록시 불가); **Python >=3.11** 필수; 무손실 Terse 직렬화 대신 **`16KB` 하드 절단** |

### 솔직한 전송 참고: 로컬 `mcp-atlassian` vs 원격 Atlassian Rovo MCP

- **`stdio`로 로컬 `sooperset/mcp-atlassian` 실행**(`uvx mcp-atlassian`): **`hardfence mcp-diet`**는 외부 의존성 `0`개로 63개 도구(또는 Confluence 포함 98개 도구)를 `387` 토큰/턴(Jira 단독 시 `-98.3%`)으로 폴딩하며 폭주하는 JQL 덤프를 `16KB`에서 차단합니다.
- **Atlassian 공식 원격 Rovo MCP (`Streamable HTTP` + `OAuth`) 표준화 조직**: `mcp-diet`는 엄격히 `stdio` 전용이므로 **현재 `hardfence`가 앞단에 설 수 없습니다**. 이 구성에서는 **Atlassian Labs `mcp-compressor`**(네이티브 HTTP/OAuth + `--shrinkfit`) 또는 **`mcpproxy-go`**가 올바른 선택입니다.

---

## 60초 CLI 자체 진단 및 도입 가이드

특히 Confluence나 Bitbucket 자격 증명도 함께 로드돼 있다면 네트워크 호출 없는 로컬 감사를 실행해 정확한 `mcp-atlassian` 점유량을 측정하세요.

```bash
# 1. 활성 로컬 stdio MCP 스키마 오프라인 측정
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 로그에서 스키마 캐시 미스 vs 거대 JQL 응답 점검
uvx hardfence autopsy --days 7
```

**실전 Jira 완화 체크리스트:**
1. **1계층 범위 제한:** Service Desk나 ProForma 폼을 전혀 건드리지 않는다면 `mcp-atlassian`에 `--enabled-tools` / `ENABLED_TOOLS`를 설정하거나, 전체 서버를 **`hardfence mcp-diet`**, **`mcp-compressor`** 또는 **`mcpproxy-go`**로 감싸 Cursor에 `63`개 대신 `2–5`개 도구만 보이게 하세요.
2. **프롬프트와 도구 호출에서 2계층 범위 제한:** 에이전트가 `jira_search`와 `jira_get_issue`에서 `*all` 대신 명시적 `fields`(예: `summary,status,assignee,priority`)를 넘기도록 지시하고, 대형 스프린트 보드를 무손실로 끌어온다면 **Terse**를 적층하세요.
3. **원격 Rovo HTTP/OAuth:** **`Atlassian Labs mcp-compressor`**(`--shrinkfit` 활성화) 또는 **`defer_loading: true`**(Claude 전용)를 사용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. Jira는 몇 가지 이슈 작업만 필요한데 왜 `sooperset/mcp-atlassian`이 22,490 토큰이나 소모하나요?
로컬 프로브에서 16개 `toolset:jira_*` 그룹(Agile 스프린트, Service Desk 큐, ProForma 폼, 워처, 버전, 변경 이력)에 걸친 `63`개 `jira_*` 도구가 측정되었습니다. 거의 모든 도구에 붙은 FastMCP 래퍼 메타데이터(`x-fastmcp-wrap-result`가 달린 `outputSchema`, `_meta.fastmcp.tags`, `annotations`, `title`)에서만 `4,500` 토큰 이상이 발생하며, 여기에 `jira_update_proforma_form_answers`의 `1,854`자 RST 가이드 같은 다중 문단 docstring `3,004` 토큰이 더해집니다.

### 2. Confluence도 함께 활성화하면 `mcp-atlassian`이 얼마나 더 커지나요?
`22,490` 토큰(`63`개 도구) 수치는 Jira 전용 자격 증명 기준입니다. 같은 `mcp-atlassian` 프로세스에 Confluence 자격 증명을 추가하면 `35`개의 `confluence_*` 도구(`13,784` 원본 토큰)가 추가로 노출되어, 폴딩 전 통합 서버가 `98`개 도구 및 `36,200+` 토큰/턴을 돌파합니다.

### 3. `hardfence`가 Atlassian의 공식 원격 Rovo MCP 서버에서도 작동하나요?
아니요. `hardfence`의 `mcp-diet` 프록시는 `stdio` 전용이고 Python `>=3.11`이 필요하므로 로컬 `uvx mcp-atlassian`(`stdio`)에서는 작동하지만 원격 Streamable HTTP + OAuth 엔드포인트에서는 작동하지 않습니다. 원격 Rovo MCP에는 Streamable HTTP와 OAuth를 기본 지원하는 Atlassian Labs `mcp-compressor` 또는 `mcpproxy-go`를 사용하세요.

### 4. 왜 `jira_update_issue` 하나만 1,210 토큰을 쓰나요?
`jira_update_issue`(원본 `4,286`바이트)는 12개 파라미터(`issue_key`, `fields`, `additional_fields`, `attachments` 등), 내장 Jira 마크업 및 JSON 문자열 문법 지침(`{expand:Title}...{expand}`, `customfield_10014`, `attachments_base64`), 그리고 FastMCP `outputSchema`/`_meta`/`annotations` 메타데이터를 모두 결합하고 있습니다. 경량화는 이를 `58.9%` (`1,210 -> 497`) 줄여주며, 지연 프록시 폴딩은 실제 업데이트가 필요해질 때까지 Turn-1 컨텍스트에서 아예 제거합니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [Linear MCP (`77,477` 토큰)](../tools/linear.md) · [GitHub MCP](../tools/github.md) · [GitLab MCP](../tools/gitlab.md)
