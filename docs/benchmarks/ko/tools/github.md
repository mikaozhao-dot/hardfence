**언어:** [English](../../en/tools/github.md) | [简体中文](../../zh-CN/tools/github.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# GitHub MCP 벤치마크: 도구 스키마 추정 크기, 최적화 및 검증 자료

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

GitHub은 엔지니어링 팀이 Claude Code, Cursor, Codex CLI 또는 Antigravity에 가장 먼저 연결하는 MCP(Model Context Protocol) 서버입니다. 코딩 에이전트에게 Pull Request, 코드 리뷰, Actions 워크플로 로그, Issue, 저장소 Ruleset, Dependabot 경보에 직접 접근할 권한을 부여하면 여러 창을 오가는 컨텍스트 전환이 단일 대화 루프로 통합됩니다.

공식 GitHub MCP 스냅샷에는 158개의 고유 도구가 있다. 문서의 공식으로 추정한 tools/list 스키마는 48,589 토큰이며 경량화 후 35,342(27.3% 감소)이다. 약 80.2%는 inputSchema에서 온다. 실제 턴별 사용량이나 청구액이 아니다. [Upstream snapshots](https://github.com/github/github-mcp-server/tree/4a307cb0dcac677c66d1df04b346a3745bcceefb/pkg/github/__toolsnaps__)

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `공개 저장소 스키마 추출` (`public_repo_extracted`)
- **검증 근거 (`evidence_ref`):** `https://github.com/github/github-mcp-server` (커밋 `4a307cb0dcac677c66d1df04b346a3745bcceefb`, `pkg/github/__toolsnaps__/*.snap`, `*_output.snap` 7건 제외)
- **결정론적 토큰 계산식:** 압축 UTF-8 JSON 기준 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (본 매트릭스 50개 도구 전체 동일)
- **스냅샷 및 기능 플래그 참고:** `158`개 고유 도구는 `pkg/github/__toolsnaps__/*.snap`의 `159`개 도구 스냅샷 파일에서 추출했습니다(출력 스키마 테스트 스냅샷 `*_output.snap` 7건 제외). `get_job_logs` 1개 도구는 상호 배타적인 기능 플래그 변형 2종(`get_job_logs.snap` vs `get_job_logs_actions.snap`)을 포함합니다. 실제 런타임 도구 수는 `--toolsets`로 제한할 경우 달라집니다.

| 지표 | 수치 | 엔지니어링 영향 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **158** | Cursor의 `40`개 도구 상한(`3.95배`) 및 OpenAI/VS Code의 `128`개 함수 상한(`1.23배`) 초과 |
| **원본 스키마 무게 (`raw_tokens`)** | **48,589** 토큰/턴 | Turn-1 시스템 컨텍스트에 `162,821`바이트 압축 JSON 주입 |
| **평균 무게 (`avg_tokens_per_tool`)** | **308** 토큰/도구 | 개별 도구 평균은 중간 수준이나 극단적인 카탈로그 규모로 총량 급증 |
| **경량화 무게 (`minified_tokens`)** | **35,342** 토큰/턴 | `minify_tool_schema()` 적용 시 **-27.3%**에 그침; `inputSchema`가 여전히 거대함 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-99.2%** | `48,589 -> 387` 토큰/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `80.2%`(`38,972` 토큰)가 `inputSchema` 파라미터에 집중 |

워크스테이션 기준 맥락에서 보면, 참조용 5개 서버 기준선(`davinci-resolve` `37`개 도구 / `39,780` 토큰, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471`)은 **총 193개 도구 = 99,331 토큰/턴**(폴딩 후 `387` 토큰/턴, `-99.6%`)입니다. GitHub MCP 하나만으로도 5개 서버 전체 예산의 거의 절반(`48.9%`)을 삼키며, 단독 측정한 `comfy-mcp`(`39`개 도구 ≈ `19,341` 토큰/턴)의 **`2.5배`**에 달합니다.

---

## 왜 GitHub MCP는 턴 당 48,589 토큰을 태울까: 구조 해부 및 2계층 비용

### 1계층: `tools/list` 파라미터 밀도(`80.2%` `inputSchema`)와 클라이언트 상한

`sentry`(`outputSchema`가 페이로드의 51.1% 차지)나 `filesystem`(산문 설명과 메타데이터가 주원인)과 달리, `github/github-mcp-server`는 도구 스냅샷에 **`outputSchema` 토큰이 0, `annotations` 토큰도 0**입니다. `48,589` 원본 토큰을 최상위 JSON 키별로 분해해 보면 왜 스키마 축소가 기대만큼 먹히지 않는지 명확해집니다.

- **`inputSchema`: `38,972` 토큰 (`80.2%`)** (`158`개 도구 합산) — 깊게 중첩된 필터, 다형성 `method` 디스패처, 방대한 GitHub REST/GraphQL enum.
- **`description`: `6,542` 토큰 (`13.5%`)** — 도구 당 평균 `~41` 토큰의 간결한 요약.
- **`name`: `951` 토큰 (`2.0%`)** — 나머지 `2,124` 토큰은 `158`개 항목의 JSON 구조 래퍼 오버헤드입니다.

바이트의 `80.2%`가 `inputSchema` 속성 트리에 들어 있으므로 설명과 메타데이터를 깎아내도 `48,589` 토큰이 `35,342` 토큰(`-27.3%`)으로 줄 뿐입니다. 매 턴 여전히 **158개 도구**와 **35k+ 토큰**이 남기 때문에 **Cursor의 40개 도구 천장**과 **OpenAI / VS Code의 128개 함수 상한**을 즉시 깨뜨리며, 클라이언트가 서버를 거부하거나 카탈로그 끝부분 도구를 조용히 탈락시키게 만듭니다.

전체 카탈로그는 최소 12개 이상의 기능 영역(GitHub Actions `actions_*` 및 `get_job_logs`, Issues/Sub-issues/Dependencies, Pull Requests & Review Threads, Projects v2, Repository Rulesets, Custom Properties, Code/Secret/Dependabot 보안 스캔 및 Global Advisories, Copilot 할당/리뷰 `assign_copilot_to_issue` 및 `request_copilot_review`, Automations, Discussions, Gists, Notifications)을 포괄하지만, 일반적인 코딩 세션에서는 보통 4–6개의 PR, Issue 또는 Actions 도구만 호출합니다.

#### `github/github-mcp-server` 가장 무거운 상위 5+1개 도구 (`top_heavy_tools`)

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 비대화 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `projects_write` | **2,125** | **1,259** | 깊이 4단계 `inputSchema`, 10개 값의 다형성 `method` enum(`add_project_item`, `update_project_item`, `update_project_items`, `delete_project_item`, `create_project_status_update`, `create_project_view`, `update_project_view`, `delete_project_view`, `create_project`, `create_iteration_field`), `filter`, `field_name` 포함 |
| 2 | `custom_properties_write` | **1,176** | **524** | `enterprise`, `level`, `org`, `owner`, `properties`, `repo`에 걸친 깊이 6단계 중첩 `properties` 스키마 |
| 3 | `issue_write` | **1,138** | **627** | `assignees`, `body`, `duplicate_of`, `issue_fields`, `issue_number`, `labels`, `method`, `milestone`을 다중화한 깊이 3단계 스키마 |
| 4 | `repository_ruleset_read` | **1,005** | **626** | 다중 범위 조회 스키마(`actor_name`, `branch`, `enterprise`, `evaluate_status`, `includes_parents`, `level`, `method`, `org`) |
| 5 | `create_repository_ruleset` | **965** | **548** | 깊이 3단계 규칙 거버넌스 스키마(`bypass_actors`, `conditions`, `enforcement`, `enterprise`, `level`, `name`, `org`, `owner`) |
| 6 *(주목할 사례)* | `actions_list` | **782** | **593** | `workflow_runs_filter` 내부에 **32개 값의 `event` enum**(`branch_protection_rule`, `check_run`, `pull_request_target`, `workflow_dispatch` 등) + 4개 값의 `method` enum 내장 |

Prompt Caching으로도 이 1계층 세금을 없앨 수 없습니다. 실제 개발 세션에서 git 브랜치를 전환하거나, CI 파이프라인이나 테스트 스위트를 5분 넘게 기다리거나(표준 5분 캐시 TTL 만료), 병렬 서브에이전트를 띄우거나(각각 새로운 `48,589` 토큰 프리픽스 로드), 컨텍스트 컴팩션이 발생하면 캐시되지 않은 전체 읽기나 캐시 쓰기 할증이 반복 청구되며, 158개 정의가 도구 선택 중 주의력을 계속 분산시킵니다.

### 2계층: GitHub 페이로드의 `tools/call` 응답 눈덩이 효과

에이전트가 도구를 호출하면 **2계층(응답 비대화)**이 소모량을 배가시킵니다. 다중 파일 PR diff에서 `pull_request_read`를 부르거나, 촘촘한 페이지네이션 없이 `list_issues` / `search_code`를 쿼리하거나, `get_job_logs`로 CI 실패 로그 원본을 끌어오면 반복적인 GitHub REST/GraphQL JSON(`user`, `avatar_url`, `html_url`, `node_id`, `reactions`, `labels`) 수십 킬로바이트가 대화 기록에 주입됩니다. 그 후 컴팩션이 일어날 때까지 매 턴마다 해당 페이로드가 재전송됩니다. 특히 **Terse**가 GitHub API JSON 페이로드를 독립 벤치마크한 결과, 반복 객체 키와 형태를 중복 제거하는 것만으로 **`59.1%`의 토큰 절감**이 측정되어 GitHub API 응답에 구조적 노이즈가 얼마나 많은지 입증했습니다.

---

## GitHub MCP 대상 6대 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속(Cursor 40개 제한이나 Codex CLI 지원 불가); 2계층 페이로드 압축 없음 |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 다단계 압축 + `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 컴파일된 Rust/PyO3/napi-rs 네이티브 바이너리 필요; 오프라인 세션 과금 감사나 비-MCP 읽기 포렌식 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | 상시 실행 데몬 + 격리 승인으로 설정 부담 증가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글과 통합 엔드포인트를 갖춘 Namespace/Workspace | 수동 토글/분할에 의존 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부에서 턴 당 자동 BM25 폴딩 불가; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마를 폴딩하지 않음**—1계층 폴더와 적층하지 않으면 158개 도구(`48,589` 토큰) 전체가 처음부터 로드됨 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | GitHub **99.2%**(`48,589 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(원격 HTTP/OAuth GitHub Copilot MCP 엔드포인트 프록시 불가); **Python >=3.11** 필수; 무손실 Terse 인코딩 대신 **`16KB`(`16,384 B`) 하드 절단** |

### 업스트림 `--toolsets` vs 폴딩 프록시 vs `Terse` 적층

`github/github-mcp-server`는 시작 시 `projects`, `custom_properties`, `security_advisories` 같은 미사용 도메인을 잘라내는 `--toolsets` CLI 플래그(예: `--toolsets repos,issues,pull_requests`)를 지원합니다. 워크플로가 정적이라면 도움이 되지만, 3개 툴셋 슬라이스만 켜도 여전히 45–60개 도구가 노출되어 Cursor의 40개 제한을 넘기고 무거운 `issue_write`(`1,138` 토큰) 스키마는 그대로 남습니다.

로컬 `stdio` 환경(`docker run -i ghcr.io/github/github-mcp-server` 또는 바이너리 `github-mcp-server stdio`)에서는 **`hardfence mcp-diet`**로 서버를 감싸면 158개 도구 전체가 `387` 토큰/턴(`-99.2%`)으로 폴딩되고 폭주하는 `get_job_logs` 덤프에 `16KB` 상한이 적용됩니다. 또한 `list_issues`나 `pull_request_read`로 `16KB`–`50KB`의 대량 다중 항목 JSON 목록을 자주 끌어와 끝부분 절단이 아쉽다면 **`mcp-diet`(또는 `mcp-compressor`) 하단에 Terse를 적층**하여 `-99.2%` 1계층 폴딩과 GitHub API 페이로드에 대한 Terse의 `59.1%` 2계층 압축을 동시에 확보하세요. 반대로 로컬 `stdio` 대신 GitHub의 **원격 HTTP/OAuth MCP 엔드포인트**에 연결하는 경우, `hardfence`는 현재 HTTP/OAuth 전송을 지원하지 않으므로 **Atlassian Labs `mcp-compressor`**나 **`mcpproxy-go`**를 사용해야 합니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

설정을 고치기 전에 오프라인으로 현재 활성화된 GitHub MCP 점유량을 측정하세요.

```bash
# 1. 설정된 로컬 stdio MCP 서버의 읽기 전용 감사 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 소모량 귀속 분석 (1계층 스키마 vs 2계층 페이로드 vs 캐시 절벽)
uvx hardfence autopsy --days 7
```

**GitHub MCP 도입 플레이북:**
1. **Claude Code / Anthropic API 단독:** 미들웨어 없이 `defer_loading: true`로 약 ~85%의 1계층 절감 효과를 얻고, Projects나 Rulesets를 전혀 쓰지 않는다면 `--toolsets` 범위를 좁히세요.
2. **로컬 `stdio` 기반 Cursor(`40`개 상한) 또는 OpenAI/VS Code(`128`개 상한):** **`hardfence mcp-diet`**(`387` 토큰/턴, 외부 의존성 0개), **`mcpproxy-go`**(서드파티 서버 간 TPA 격리까지 원할 경우), 또는 **`mcp-compressor`**로 `github-mcp-server`를 감싸세요.
3. **원격 HTTP / OAuth GitHub MCP 엔드포인트:** **`mcp-compressor`** 또는 **`mcpproxy-go`**를 선택하세요(`hardfence`는 `stdio` 전용).
4. **고빈도 PR 리뷰 및 이슈 분류 루프:** 1계층 프록시 뒤에 **`Terse`**를 적층해 반복적인 GitHub REST/GraphQL 응답 JSON을 절단 없이 `59.1%` 축소하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `github/github-mcp-server`는 158개 도구에서 48,589 토큰을 쓰는데 스키마 경량화(`35,342` 토큰)는 27.3%밖에 줄이지 못하나요?
GitHub MCP 스키마 페이로드의 `80.2%`(`38,972` 토큰)가 산문 설명(`13.5%`)이나 `outputSchema`(`0` 토큰)가 아니라 `inputSchema` 파라미터 내부에 들어 있기 때문입니다. `projects_write`(원본 `2,125` / 경량화 후 `1,259`), `custom_properties_write`(`1,176` / `524`, 깊이 6), `actions_list`(32개 값의 `event` enum) 같은 도구는 공백과 docstring을 벗겨도 대부분의 바이트 무게가 남습니다. 남은 `35,342` 토큰을 제거하려면 BM25 지연 로딩(`mcp-diet` → `387` 토큰, `-99.2%`)이나 `defer_loading`으로 `tools/list` 표면을 접어야 합니다.

### 2. 프록시 없이 `--toolsets` 플래그만으로 GitHub MCP를 줄일 수 있나요? 언제 여전히 `mcp-diet`나 `mcp-compressor`가 필요한가요?
`--toolsets repos,issues,pull_requests`를 넘기면 GitHub Projects v2, Rulesets, Dependabot 같은 미사용 도메인을 제거할 수 있습니다. 하지만 `--toolsets`를 써도 매 턴 수십 개 스키마가 처음부터 노출되어 다른 MCP 서버 2–3개와 합치면 Cursor의 `40`개 도구 제한을 넘기기 쉽고, 갑자기 Actions 로그나 보안 권고가 필요할 때마다 수동 설정 수정과 재시작이 강제됩니다. BM25 프록시(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`)는 Turn-1 비용을 낮게 고정한 채 `158`개 도구를 전부 온디맨드로 검색 가능하게 유지합니다.

### 3. `hardfence`(387 토큰, `stdio` 전용)와 `Terse`(GitHub API 페이로드 59.1% 절감)는 어떻게 상호 보완하나요?
두 도구는 서로 직교하는 계층을 겨냥합니다. `hardfence mcp-diet`는 `48,589` 토큰짜리 `tools/list` 스키마 헤더를 `387` 토큰/턴(`-99.2%`)으로 폴딩하고 `get_job_logs` 같은 거대 덤프에 `16KB`(`16,384 B`) 안전 절단 가드레일을 적용합니다. `Terse`는 스키마를 접는 대신 `tools/call` 응답에서 작동하여 GitHub API 페이로드의 반복 JSON 키(`user`, `labels`, `html_url`)를 무손실 중복 제거해 `59.1%` 줄입니다. 둘을 적층하면 초기 스키마 세금과 세션 중반 대화 기록 증가를 동시에 억제할 수 있습니다.

### 4. 왜 158개 GitHub 도구가 Cursor의 40개 제한과 OpenAI의 128개 함수 제한을 깨며, 어떤 프록시가 이를 해결하나요?
클라이언트는 추론 요청 당 전송되는 도구 선언 개수에 하드 상한(Cursor `40`개, OpenAI/VS Code `128`개)을 적용하므로 `github/github-mcp-server` 단독 로드(`158`개 도구)만으로도 두 제한을 모두 즉시 초과합니다. 업스트림 카탈로그를 2–5개의 검색/호출 메타 도구로 치환하는 프록시—`hardfence mcp-diet`(`mcp_discover` + `mcp_invoke`), Atlassian Labs `mcp-compressor`(`get_tool_schema` + `invoke_tool`), `mcpproxy-go`(`retrieve_tools`, `describe_tool`, `call_tool_*`)—를 사용하면 클라이언트 도구 수를 한 자릿수로 유지하면서 `158`개 GitHub 기능 전체에 접근할 수 있습니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [GitLab MCP (`14,601` 토큰)](../tools/gitlab.md) · [Sentry MCP (`90,743` 토큰)](../tools/sentry.md) · [Linear MCP (`77,477` 토큰)](../tools/linear.md)
