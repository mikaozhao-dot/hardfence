**언어:** [English](../../en/tools/gitlab.md) | [简体中文](../../zh-CN/tools/gitlab.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# GitLab MCP 토큰 비용 벤치마크: 기본 40개 도구에서 14,601 토큰(동적 툴셋 활성화 시 288개로 확장)

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

GitLab 워크플로는 병합 요청(Merge Request) 코드 리뷰, 인라인 diff 스레드, CI/CD 파이프라인 디버깅, 이슈 분류, 릴리스 및 내부 위키까지 아우릅니다. 겉보기에 인기 서버인 [`@zereight/mcp-gitlab`](https://github.com/zereight/mcp-gitlab)은 150개 넘는 도구를 뿌리는 통합 서버들보다 훨씬 절제된 것처럼 보입니다. 기본 구성에서 **`40`개 핵심 도구를 노출해 턴 당 총 `14,601` 토큰**—딱 Cursor의 40개 도구 제한 아래—을 소비하기 때문입니다.

하지만 `@zereight/mcp-gitlab`을 로컬에서 직접 실측해 보면 이 기준선 뒤에 숨어 있는 두 가지 핵심 특성이 드러납니다. 첫째, **`14,601` 토큰/턴(`365` 토큰/도구)** 역시 가볍지 않으며, `create_merge_request_thread`(`1,713` 토큰) 같은 깊은 `inputSchema` 객체가 `78.6%`를 차지해 스키마 경량화로도 `24.2%`(`11,068` 토큰)만 줄어듭니다. 둘째, `@zereight/mcp-gitlab`은 환경 변수 플래그(`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`)로 제어되는데, 이를 켜면 노출 표면이 **`40`개 도구에서 최대 `288`개 도구까지 확장**되어 디스커버리 프록시 없이 쓰면 첫 턴 컨텍스트 비대화가 폭발적으로 커집니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `로컬 워크스테이션 실측` (`local_measured`)
- **검증 근거 (`evidence_ref`):** 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `GITLAB_API_URL=... GITLAB_PERSONAL_ACCESS_TOKEN=... npx -y @zereight/mcp-gitlab`
- **결정론적 토큰 계산식:** 압축 UTF-8 JSON 기준 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (본 매트릭스 50개 도구 전체 동일)
- **툴셋 확장 주의사항:** `40`개 도구 / `14,601` 토큰 측정치는 `@zereight/mcp-gitlab`의 기본 코어 프로파일 기준입니다. 옵션 툴셋(`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all` 등)을 활성화하면 카탈로그가 23개 카테고리에 걸쳐 **최대 `288`개 도구**까지 확장됩니다. 특히 서버 자체의 `discover_tools` 설명문에서도 운영자에게 `GITLAB_TOOLSETS=all` 설정을 피하라고 명시적으로 경고(`"(loads ~all schemas)"`)하고 있습니다.

| 지표 | 수치 | 엔지니어링 영향 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **40** (기본) | Cursor의 `40`개 도구 상한선에 아슬아슬하게 걸침; 전체 툴셋 활성화 시 최대 **288**개까지 확장 |
| **원본 스키마 무게 (`raw_tokens`)** | **14,601** 토큰/턴 | Turn 1에 `48,794`바이트 압축 JSON을 선제 전송 |
| **평균 무게 (`avg_tokens_per_tool`)** | **365** 토큰/도구 | `github`(`308` 토큰/도구)보다 도구 당 밀도가 높음 |
| **경량화 무게 (`minified_tokens`)** | **11,068** 토큰/턴 | `78.6%`가 `inputSchema`여서 `minify_tool_schema()` 적용 시 **-24.2%**만 절감 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-97.3%** | `14,601 -> 387` 토큰/턴 (옵션 툴셋 활성화 시 절감 폭 더욱 확대) |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas`, `Redundant enums`, `Tool sprawl` | 깊이 6단계 diff 위치 객체 + 288개 도구 확장 가능성 |

5개 서버 참조 워크스테이션(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 → 폴딩 후 `387` 토큰/턴, `-99.6%`**)과 비교하면, GitLab의 기본 40개 도구 프로파일(`14,601` 토큰)은 `comfy-mcp`(`39`개 도구 ≈ `19,341` 토큰/턴)보다 작고 `github`(`158`개 도구 = `48,589` 토큰/턴)의 약 `30%` 수준이지만, CI/CD 파이프라인이나 위키, 릴리스를 켜는 순간 급격히 무거워집니다.

---

## 왜 GitLab MCP는 턴 당 14,601+ 토큰을 태울까: 아키텍처 및 2계층 비용

### 1계층: `inputSchema` 깊이(`78.6%`)와 내장 `discover_tools`의 한계

`@zereight/mcp-gitlab`에서 프로빙한 `tools/list` 스냅샷의 기본 40개 도구 구성을 보면 원인이 명확합니다.

- **`inputSchema`: `11,480` 토큰 (`78.6%`)** — 깊게 중첩된 diff 위치 지정 객체 및 다중 필터 쿼리 객체.
- **`description`: `1,731` 토큰 (`11.9%`)** — 도구 당 `~43` 토큰 수준의 간결한 안내.
- **`annotations`: `472` 토큰 (`3.2%`)** 및 **`name`: `209` 토큰 (`1.4%`)**, `outputSchema`는 `0` 토큰.

흥미롭게도 `@zereight/mcp-gitlab`은 **23개 내부 카테고리**(`core`, `merge_requests`, `issues`, `repositories`, `branches`, `projects`, `labels`, `ci`, `groups`, `pipelines`, `milestones`, `wiki`, `releases`, `tags`, `snippets`, `users`, `workitems`, `webhooks`, `search`, `variables`, `dependency_proxy`, `vulnerabilities`, `orbit`)를 다루는 두 개의 내장 메타 도구 `discover_tools`와 `help`를 제공합니다. 게다가 **40/40개 도구 전부에 `jmespath` 파라미터가 내장**되어 있어 모델이 응답에 대해 서버 측 JSON 프로젝션을 요청할 수 있습니다.

그런데도 기본 상태에서 여전히 `14,601` 토큰/턴이 드는 이유는 무엇일까요? 40개 핵심 도구가 여전히 `tools/list`에 그대로 등록되어 있고, `discover_tools`는 그 40개 코어 정의를 387 토큰짜리 마이크로커널로 접어주는 프록시가 아니라 세션 수준의 런타임 보조 도구이기 때문입니다. `USE_PIPELINE`이나 `GITLAB_TOOLSETS=all`(`288`개 도구)을 켜는 순간 토큰 소모와 Cursor/OpenAI 도구 상한 실패가 급증하며, 기본 `40`개 도구 상태에서 다른 형제 서버를 단 하나만 추가해도 Cursor는 40개 제한을 넘기게 됩니다.

#### `@zereight/mcp-gitlab` 가장 무거운 상위 5개 도구(기본 40개 도구 프로파일)

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 비대화 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `create_merge_request_thread` | **1,713** | **803** | 깊이 6단계 중첩 `position` 구조체(`base_sha`, `start_sha`, `head_sha`, `position_type`, `new_path`, `old_path`, `new_line`, `old_line` 및 다중 라인 `line_range` 시작/끝 좌표) |
| 2 | `list_issues` | **903** | **743** | 10개 값 `order_by` enum, `issue_type`(`issue`, `incident`, `test_case`, `task`), `scope`, `state`, `sort` 외 15개 이상 필터 파라미터 및 `jmespath` |
| 3 | `list_merge_requests` | **844** | **723** | 방대한 MR 조회 필터(`reviewer_id`, `approved_by_usernames`, `my_reaction_emoji`, `wip` 등) 및 `jmespath` |
| 4 | `list_projects` | **518** | **472** | 공개 범위, 멤버십, 통계 및 검색 조건 옵션 |
| 5 | `update_issue` | **499** | **412** | 다중 필드 이슈 변경 페이로드(`state_event`, `labels`, `assignee_ids`, `milestone_id`, `due_date`) |

다른 개발 루프 서버와 마찬가지로 5분 Prompt Caching은 빠른 연속 편집에서는 도움이 되지만, 개발자가 GitLab CI 파이프라인을 기다리거나 브랜치를 전환하거나 병렬 리뷰 서브에이전트를 생성하거나 컴팩션이 발생하면 깨지면서 `14,601` 토큰(또는 `288`개 도구) 프리픽스 쓰기가 반복됩니다.

### 2계층: `tools/call` 페이로드 비대화, `jmespath`, `16KB` 가드레일 및 `Terse`

**2계층**에서 GitLab의 `list_merge_requests`, `get_merge_request_diffs`, `list_issues`, 파이프라인 작업 로그 엔드포인트는 작성자 메타데이터, 사용자 아바타, diff hunk, CI 로그로 가득 찬 거대한 JSON 배열을 반환할 수 있습니다. `@zereight/mcp-gitlab`이 40/40개 도구 모두에 `jmespath`를 넣은 이유가 바로 이것이며, 모델이 간결한 JMESPath 표현식(예: `[].{iid:iid,title:title,state:state}`)을 넘기면 응답을 줄일 수 있습니다. 하지만 모델이 `jmespath`를 생략하면 필터링되지 않은 페이로드가 이후 매 턴마다 대화 기록을 부풀립니다. 이때 **2계층 도구는 서로 다르게 작용합니다**:
- **`hardfence mcp-diet`**는 모든 `mcp_invoke` 결과에 페이지네이션/필터 힌트와 함께 **`16KB`(`16,384 B`) 하드 절단 상한**을 걸어, 필터 없는 `get_merge_request_diffs` 호출이 150KB를 컨텍스트에 쏟아붓는 사고를 막습니다.
- **`Terse`**는 구조화된 JSON 배열(`list_issues`, `list_merge_requests`)을 꼬리 레코드 손실 없이 `40%–80%+` 무손실 압축하므로, 모델이 `jmespath`를 누락해도 전체 이슈 목록이 필요할 때 특히 유용합니다.

---

## GitLab MCP 대상 6대 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | Anthropic API & Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code 전용(Cursor, Codex CLI, Antigravity 미지원); 2계층 페이로드 압축 없음 |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드; 다단계 압축 + `--shrinkfit`(>20,000자) | 초기 **70%–97%** 절감 | 네이티브 Rust/PyO3/napi-rs 의존성 필요; 오프라인 세션 과금 감사 및 비-MCP 읽기 포렌식 부재 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | 상시 실행 데몬 + 격리 승인이 운영 오버헤드를 추가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글과 통합 HTTP/SSE 엔드포인트를 갖춘 Namespace/Workspace | 수동 워크스페이스 분할에 의존 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부 턴 당 자동 BM25 폴딩 불가; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`, 왕복 검증) + 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마를 폴딩하지 않음**(1계층 폴더와 적층하지 않으면 기본 `14,601` 토큰 또는 288개 도구가 전부 로드됨) |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | GitLab 기본 **97.3%**(`14,601 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(원격/자체 호스팅 HTTP/OAuth GitLab MCP 서버 프록시 불가); **Python >=3.11** 필수; 무손실 JSON 인코딩 대신 **`16KB` 하드 절단** |

### 전송 및 배포 현실 점검 (`stdio` vs 원격 자체 호스팅 GitLab MCP)

많은 기업용 GitLab 인스턴스는 로컬 `npx -y @zereight/mcp-gitlab` 서브프로세스 대신 사설 VPC 뒤에서 원격 Streamable HTTP 또는 OAuth 기반 MCP 엔드포인트로 운영됩니다. `hardfence mcp-diet`는 **현재 `stdio` 전용**이므로 원격 HTTP/OAuth GitLab MCP 게이트웨이를 직접 감쌀 수 없습니다. 이런 아키텍처에서는 **Atlassian Labs `mcp-compressor`**, **`mcpproxy-go`**, 또는 Claude 전용 환경이라면 **Anthropic `defer_loading`**을 배포해야 합니다. 반면 파이프라인, 위키, 취약점 도구까지 턴 당 `14,601+` 토큰을 내지 않고 사용하고 싶은 로컬 `stdio` `@zereight/mcp-gitlab` 환경에서는 `mcp-diet`가 확장된 툴셋까지 외부 의존성 0개로 `387` 토큰/턴으로 접어줍니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

프록시를 바꾸기 전에 특히 `USE_PIPELINE`이나 `USE_GITLAB_WIKI`를 켜 두었는지 포함해 실제 로컬 GitLab MCP 무게를 확인하세요.

```bash
# 1. 설정된 stdio MCP 전반의 라이브 tools/list 무게 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 과거 세션 소모량 감사 (스키마 세금 vs MR diff / 로그 재전송)
uvx hardfence autopsy --days 7
```

**실전 GitLab 도입 매트릭스:**
1. **기본 40개 도구 프로파일 + Claude Code 전용:** Anthropic **`defer_loading: true`**를 켜거나, `@zereight/mcp-gitlab`의 내장 `discover_tools`를 유지한 채 에이전트에게 `list_issues`와 `list_merge_requests` 호출 시 `jmespath` 필터를 넘기도록 지시하세요.
2. **다중 클라이언트 로컬 `stdio` (`Cursor` `40`개 제한 + 타 MCP 병행, 또는 `USE_PIPELINE` / `288`개 도구 모드):** **`hardfence mcp-diet`**(`14,601 -> 387` 토큰/턴, `-97.3%`) 또는 **`mcpproxy-go`**로 `@zereight/mcp-gitlab`을 감싸세요.
3. **자체 호스팅 원격 HTTP / OAuth GitLab MCP:** **Atlassian Labs `mcp-compressor`** 또는 **`mcpproxy-go`**를 사용하세요.
4. **절단을 허용할 수 없는 대량 비필터 MR/이슈 목록 조회:** 1계층 폴더 아래에 **`Terse`**를 적층하고 `jmespath` 프로젝션을 병행하세요.

---

## 자주 묻는 질문(FAQ)

### 1. `@zereight/mcp-gitlab` 기본값(`40`개 도구 = `14,601` 토큰)과 `USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all`(`288`개 도구) 활성화 시 토큰 비용 차이는 얼마나 되나요?
로컬 `stdio` 프로브에서 기본 코어 프로파일은 **`40`개 도구 = `14,601` 원본 토큰/턴**(`365` 토큰/도구, 경량화 후 `11,068` 토큰)을 노출합니다. 그러나 `@zereight/mcp-gitlab`은 23개 카테고리에 걸친 환경 변수 플래그(`USE_PIPELINE`, `USE_GITLAB_WIKI`, `GITLAB_TOOLSETS=all` 등)를 통해 카탈로그를 **최대 `288`개 도구**까지 확장합니다. 심지어 서버 자체의 `discover_tools` 설명도 거의 모든 스키마를 미리 로드해 Turn-1 오버헤드가 클라이언트 도구 상한을 크게 넘긴다며 `GITLAB_TOOLSETS=all`(`"(loads ~all schemas)"`) 사용을 경고하고 있습니다.

### 2. `@zereight/mcp-gitlab`에 이미 `discover_tools`와 `jmespath`가 있는데 왜 앞단에 `mcp-diet`(`387` 토큰), `mcp-compressor` 또는 `defer_loading`을 두나요?
`@zereight/mcp-gitlab`의 내장 `discover_tools`는 40개 코어 정의를 387 토큰짜리 마이크로커널로 접어주는 `tools/list` 프록시가 아니라 세션 수준 동적 활성화 도구이기 때문입니다. `create_merge_request_thread`(`1,713` 원본 토큰)와 `list_issues`(`903` 원본 토큰)를 포함한 `40`개 기본 핵심 도구 전부가 여전히 **매 턴 `14,601` 토큰**을 소모하며, Cursor의 `40`개 제한 하에서는 두 번째 MCP 서버를 하나도 추가할 여유가 없습니다. `mcp-diet`로 감싸면 초기 `tools/list` 점유량이 `387` 토큰/턴(`-97.3%`)으로 줄어들며, `jmespath`도 `mcp_invoke` 내부에서 그대로 사용할 수 있습니다.

### 3. `stdio` vs 원격/OAuth GitLab MCP 배포 방식은 도구 선택(`hardfence` vs `mcp-compressor` / `mcpproxy-go`)에 어떤 영향을 주나요?
`hardfence`(`mcp-diet`)는 `stdio` 전용이며 Python `>=3.11`이 필요하므로 외부 의존성 `0`개와 오프라인 `token-autopsy` 감사가 중요한 로컬 `npx -y @zereight/mcp-gitlab` 파이프라인에 적합합니다. 조직이 호스팅된 GitLab MCP 게이트웨이에 원격 Streamable HTTP, SSE 또는 OAuth로 연결한다면 `hardfence`가 이를 프록시할 수 없으므로 **Atlassian Labs `mcp-compressor`** 또는 **`mcpproxy-go`**를 선택해야 합니다.

### 4. `list_merge_requests`와 `get_merge_request_diffs`에서 `jmespath` 프로젝션은 `Terse` 및 `hardfence`의 `16KB` 절단 가드레일과 어떻게 상호작용하나요?
40/40개 GitLab 도구 전체에 내장된 `jmespath`는 직렬화 전에 모델이 GitLab MCP에 필요한 필드만 반환하도록 요청하게 해 줍니다. 모델이 `jmespath`를 생략하거나 초대형 diff를 요청하면 **`hardfence mcp-diet`**가 페이지네이션/필터 힌트와 함께 **`16KB`(`16,384 B`) 하드 절단 상한**을 적용해 거대 MR diff가 대화 기록을 터뜨리지 못하게 막습니다. 절단 없이 전체 다중 레코드 JSON 배열을 콤팩트하게 유지하고 싶다면 **`Terse`**가 반복 JSON 키를 `40%–80%+` 무손실 압축하며 1계층 폴더 아래에 깔끔하게 적층됩니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [GitHub MCP (`48,589` 토큰)](../tools/github.md) · [Jira MCP (`22,490` 토큰)](../tools/jira.md) · [Kubernetes MCP (`7,094` 토큰)](../tools/kubernetes.md)
