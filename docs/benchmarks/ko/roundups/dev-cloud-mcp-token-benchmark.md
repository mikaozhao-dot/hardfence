[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# 브라우저·개발·클라우드 인프라 MCP 토큰 벤치마크 (15개 서버): 1,064개 도구, 턴당 507,596 토큰 및 6대 최적화 도구 비교

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


브라우저 자동화, 개발자 도구 체인, 클라우드 인프라 MCP 서버는 전체 Model Context Protocol 생태계에서 초기 컨텍스트 비대화의 가장 큰 비중을 차지합니다. [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md)에서 감사한 **50개 MCP 서버** 가운데 **카테고리 2의 15개 서버**만으로도 **1,064개 업스트림 도구**가 등록되며 **턴당 507,596 raw 스키마 토큰**(구조적 JSON 경량화 후에도 **228,875 토큰**)을 소비합니다. 이는 네 개 도메인 전체 초기 스키마 무게의 **47.4%**에 해당합니다.

일상적인 엔지니어링 워크플로우에서 더 중요한 점은 카테고리 2에서 클라이언트 하드 제한이 가장 먼저 깨진다는 사실입니다. 네 개의 개발·클라우드 서버([`linear`](../tools/linear.md) 198개, [`cloudflare`](../tools/cloudflare.md) 172개, [`github`](../tools/github.md) 158개, [`azure`](../tools/azure.md) 133개)는 단독으로도 **Cursor의 40개 도구 상한**과 **OpenAI의 128개 함수 제한**을 초과하며, [`gitlab`](../tools/gitlab.md) 역시 선택적 도구 세트를 활성화하면 기본 40개에서 최대 288개까지 확장됩니다.

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 객관적인 엔지니어링 비교를 위해 아래에 소개된 모든 대안(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 검증된 강점, 정직한 트레이드오프, 공식 저장소 및 문서 링크와 함께 공정하게 평가되었습니다. `hardfence` 자체의 한계(현재 로컬 `stdio` 전송만 지원, Web GUI 및 원격 HTTP/OAuth 프록시 미지원, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 하드 응답 잘라내기 적용) 역시 동일하게 투명하게 공개하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 환경에서 재현할 수 있습니다.

---

## 방법론 및 데이터 출처

모든 토큰 무게는 UTF-8 바이트와 JSON 구조 구두점(`{}[]:,"`)을 계산하는 `hardfence`의 `estimate_tokens()` 공식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 결정론적으로 측정되었습니다. 카테고리 2 내부의 **데이터 출처** 구분은 다음과 같습니다.

- **9개 서버 (로컬 워크스테이션 실측 / `local_measured`):** macOS 엔지니어링 워크스테이션에서 실시간 `stdio` 프로브(`mcp_probe.probe_server`) 또는 Antigravity 워크스테이션 MCP 캐시를 통해 직접 측정했습니다(보안 위생을 위해 로컬 원본 경로는 생략).
- **6개 서버 (공개 저장소 스키마 추출 / `public_repo_extracted`):** [`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md), [`aws`](../tools/aws.md) 6종은 고정된 업스트림 GitHub 커밋과 공식 스냅샷 아티팩트에서 직접 추출했습니다.

실제 상시 구동 워크스테이션과의 비교를 위해 [`chrome-devtools`](../tools/chrome-devtools.md)(`33`개 도구 = `9,165` tok/턴)는 고정된 **5개 서버 상주 기준선**(`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471 → **`193`개 도구 = `99,331` tok/턴 → `387` tok/턴 `-99.6%`**)의 일부로 포함되며, 여기에 `comfy-mcp` `39`개 도구 ≈ `19,341` tok/턴(v0.10.0 실시간 실측 `17,510` tok)을 더하면 `232`개 도구 / `118,672` tok/턴에 도달합니다.

---

## 15개 브라우저·개발·클라우드 MCP 전체 벤치마크

| 순위 | 서버 (`slug`) | 데이터 출처 | 도구 수 | 원본 토큰 | 도구 당 평균 | 경량화 | 폴딩 후 | 절감률 | 가장 무거운 도구 (Raw 토큰) 및 모드 유의사항 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | 로컬 실측 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | `get_issue_details` (5,295); `get_alert_rule` (2,966); `get_issue_activity` (2,304) |
| 2 | [`linear`](../tools/linear.md) | 로컬 실측 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | `linear_searchIssues` (2,098); `linear_updateDocument` (1,134); `linear_createManagedOAuthApplication` (1,016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server`는 5개 도구 노출.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | 로컬 실측 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | `get_window_state` (3,995); `start_session` (2,428); `drag` (2,263). *실시간 바이너리 `cua-driver mcp` 63,122 tok vs Antigravity 캐시 스냅샷 41,836 tok.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | 공개 저장소 추출 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | `query_worker_observability` (1,997); `get_bots_data` (1,506); `get_http_data` (1,496). *도메인 워커 통합; 최신 `cloudflare/mcp`는 2도구 Code Mode 파사드 채택.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | 로컬 실측 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | `jobs_search` (3,562); `firecrawl_search` (3,114); `firecrawl_research_lookup_protein` (2,987) |
| 6 | [`azure`](../tools/azure.md) | 공개 저장소 추출 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | `azmcp_cloudarchitect_design` (1,397); `azmcp_deploy_architecture_diagram_generate` (1,188). *`--mode all` 133개 추출; 기본 `namespace` 모드는 VS Code 128개 제한 회피용 ~32개 라우터 사용.* |
| 7 | [`github`](../tools/github.md) | 공개 저장소 추출 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | `projects_write` (2,125); `custom_properties_write` (1,176); `issue_write` (1,138). *159개 스냅샷에서 중복 제거한 158개 도구 (`*_output.snap` 7개 제외; `get_job_logs`는 상호 배타 변형 2종).* |
| 8 | [`jira`](../tools/jira.md) | 로컬 실측 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | `jira_update_issue` (1,210); `jira_get_issue` (1,030); `jira_update_proforma_form_answers` (829). *Jira 자격 증명만 활성화된 `sooperset/mcp-atlassian`.* |
| 9 | [`gitlab`](../tools/gitlab.md) | 로컬 실측 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | `create_merge_request_thread` (1,713); `list_issues` (903); `list_merge_requests` (844). *기본 40개 코어 도구; `USE_PIPELINE`, `USE_GITLAB_WIKI` 등 옵션 활성화 시 288개까지 확장.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | 로컬 실측 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | 공개 저장소 추출 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *기본 `core`+`config` (23개); `helm`, `metrics`, `logs` 등 선택 세트 추가 시 43+개 증가.* |
| 12 | [`playwright`](../tools/playwright.md) | 로컬 실측 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | 로컬 실측 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | 공개 저장소 추출 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | 공개 저장소 추출 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *대표 `aws-api-mcp-server` (3개); `aws-iac-mcp-server`는 8개(4,770 tok), `ccapi-mcp-server`는 14개 추가.* |
| **—** | **합계 (15개 서버)** | **9 실측 / 6 추출** | **1,064** | **507,596** | **477** | **228,875** | **387 / 프록시** | **—** | **전체 50개 서버 원본 토큰 총량의 47.4% 차지** |

---

## 엔지니어링 심층 분석: 개발·클라우드 MCP의 4대 스키마 팽창 메커니즘

### 1. 클라이언트 도구 상한 충돌 (`40`개 및 `128`개 도구 벽)
[`linear`](../tools/linear.md)(`198`), [`cloudflare`](../tools/cloudflare.md)(`172`), [`github`](../tools/github.md)(`158`), [`azure`](../tools/azure.md)(`133`) 또는 [`gitlab`](../tools/gitlab.md)(코어 `40`, 전체 최대 `288`) 중 하나만 마운트해도 IDE와 모델의 하드 제한에 즉시 충돌합니다. 업스트림 개발자들도 서버 내부에서 우회책을 구현하기 시작했습니다. Azure의 기본 `namespace` 모드(`--mode all`의 133개 대신 ~32개 라우터 도구)는 VS Code의 128개 도구 제한을 피하기 위한 것이며, Cloudflare의 신형 `cloudflare/mcp`는 `172`개의 도메인 워커 도구를 2도구 Code Mode 파사드로 통합했습니다. 1계층 BM25 프록시는 각 벤더가 스키마를 재작성할 때까지 기다리지 않고 *모든* 업스트림 서버에 동일한 패턴을 일괄 적용합니다.

### 2. 브라우저 및 GUI 자동화 비용 격차 (`63,122` vs `9,165` vs `6,049`)
카테고리 2의 세 가지 자동화 브리지를 비교해 보면 극명한 차이가 드러납니다.
- **[`playwright`](../tools/playwright.md)** (`25`개 도구, `6,049` raw 토큰, 도구 당 평균 `242`)는 DOM 액션(`browser_take_screenshot`, `browser_fill_form`) 중심으로 파라미터를 간결하게 유지합니다.
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33`개 도구, `9,165` raw 토큰, 도구 당 평균 `278`)는 네트워크, CSS, 로그포인트, 디바이스 에뮬레이션 열거형이 추가됩니다.
- **[`cua-driver`](../tools/cua-driver.md)** (`63`개 도구, 실시간 `stdio` 프로브 `63,122` raw 토큰 / 도구 당 평균 `1,002`, 워크스테이션 캐시 `41,836`)는 임의의 macOS/Windows/Linux 네이티브 접근성 트리, 창 기하 구조, 좌표 액션을 제어해야 하므로 방대한 스키마 열거형을 요구합니다(`get_window_state` 하나만 `3,995` 토큰 소비).

### 3. 단일 도구 산문 극단 사례 (`sentry` 및 `firecrawl`)
[`sentry`](../tools/sentry.md)(`79`개 도구, `90,743` 토큰)는 50개 도구 벤치마크 전체에서 1위 최중량 서버이며, `get_issue_details` 하나가 `5,295` raw 토큰(경량화 후 `308`)을 차지합니다. [`firecrawl`](../tools/firecrawl.md)(`39`개 도구, `52,954` 토큰)은 카테고리 2에서 도구 당 평균이 가장 높은(`1,358` 토큰/도구) 서버로, 다섯 개의 검색·스크래핑 엔드포인트(`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`)가 각각 `2,700–3,560` 토큰 선에 자리합니다.

### 4. 2계층 응답 비대화 및 보안 노출 면적
개발·클라우드 서버는 막대한 **2계층(`tools/call`)** 페이로드를 생성합니다. GitHub PR/이슈 목록, Sentry 스택 트레이스, Kubernetes 파드/이벤트 목록, Firecrawl Markdown 스크래핑 결과는 호출당 수만 토큰씩 대화 기록을 부풀립니다. 동시에 서드파티 개발 MCP를 마운트하면 프롬프트 인젝션과 자격 증명 유출 표면이 넓어지므로, 토큰 절감과 함께 **도구 중독 공격(TPA) 격리**(`mcpproxy-go`)나 `egress-shield`·`slop-gate` 로컬 훅(`hardfence`)이 운영상 중요한 가치를 지닙니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주요 타깃 | 전송 및 클라이언트 | 실측 / 공식 절감 폭 | 런타임 / 라이선스 | 정직한 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | 관리형 API 및 Claude Code 전용 | 초기 약 **85%** ([Anthropic 연구](https://www.anthropic.com/research/advanced-tool-use)) | 서버 측 정규식/BM25 (`defer_loading: true`, 독점 사양) | Claude API 및 Claude Code에 종속; Cursor/Codex/Antigravity의 40/128 도구 상한에서 보호 불가; 2계층 압축 없음. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | 컴파일된 Rust 코어 + Python (`mcp-compressor==0.40.3`) / TS 바인딩 (Apache-2.0) | 네이티브 Rust/PyO3/napi-rs 바이너리 의존성 필요; 오프라인 비-MCP 세션 과금 분석 및 프롬프트 캐시 붕괴 진단 없음. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | 높은 BM25 초기 절감; Cursor 40 및 OpenAI 128 상한 우회 | 컴파일된 Go 데몬 + Web UI + SARIF/TPA 격리 (MIT) | 데몬 + 격리 승인이 1인 개발 워크플로우에는 설정 부담 추가; 2계층 무손실 JSON 응답 압축 없음. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 네임스페이스 격리 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker Compose + Node.js + DB + Web GUI (MIT) | 활성화된 `"Backend"` 또는 `"Cloud Ops"` 워크스페이스 내부 도구는 여전히 전체 로드; 무거운 스택; 업스트림 README에 유지보수 지연 명시. |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | `stdio` 투명 프록시 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+**; MCP 결과 비용 **22.6%** (전체 세션 청구액 **0.71%**) | 무손실 `__terse_dict__` + `__terse_table__` 기반 Python `terse-mcp==0.52.2` (MIT) | 1계층 `tools/list` 스키마(예: `github` `48,589` tok)를 전혀 건드리지 않음; 1계층 폴딩 도구와 결합 필수. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `16KB` 상한 + 원인 분석 | `stdio` 전용; Claude Code, Cursor, Codex CLI, Antigravity | 5서버 기준선 **99.6%** (`99,331 → 387`); 93도구 데모 **98.62%** (`28,050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/턴) + `token-autopsy`; 순수 Python `>=3.11` 표준 라이브러리, 의존성 0, AST 0회 네트워크 (MIT; PyPI `hardfence v1.1.3`) | 현재 `stdio` 전용(Web GUI 미지원, 원격 HTTP/OAuth 프록시 미지원); Python `>=3.11` 필수; 무손실 구조 직렬화 대신 `16KB`(`16,384 B`) 하드 잘라내기 적용. |

공식 문서: [Anthropic Tool Search 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 문서](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 문서](https://docs.mcpproxy.app/) · [MetaMCP 문서](https://docs.metamcp.com) · [Terse 저장소](https://github.com/inth3shadows/terse) · [`hardfence` 저장소](https://github.com/mikaozhao-dot/hardfence).

---

## 60초 CLI 자가 진단 및 엔지니어링 선택 매트릭스

```bash
# 1. 모든 로컬 stdio 개발/클라우드 서버를 읽기 전용 오프라인으로 감사 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간의 세션 로그에서 스키마 재전송 및 캐시 붕괴 낭비 점검
uvx hardfence autopsy --days 7
```

| 개발/클라우드 스택 제약 조건 | 최적 선택 | 선택 근거 |
| :--- | :--- | :--- |
| Claude Code / Anthropic API 단독 사용 | **Anthropic Tool Search (`defer_loading: true`)** | 프록시 설정 없이 네이티브 ~85% 초기 절감 |
| 원격 Streamable HTTP / OAuth SaaS MCP (호스팅 GitHub/Linear/Jira) | **Atlassian Labs `mcp-compressor`** | `streamable-http` + OAuth + `--shrinkfit` 지원 |
| 커뮤니티 DevOps MCP를 도입하는 보안 민감 팀 | **`mcpproxy-go`** | BM25로 40/128 상한 우회 + TPA 격리 및 SARIF 스캔 |
| 다중 팀 환경 격리 (`Prod` vs `Staging` 워크스페이스) | **MetaMCP** | Web GUI 네임스페이스 + 도구별 토글 거버넌스 |
| 1계층 폴딩 후 무거운 GitHub/Sentry/Kubernetes JSON 목록 처리 | **Terse** (1계층 폴딩 도구 하단에 결합) | GitHub API 페이로드 기준 검증된 **59.1%** 절감 |
| 로컬 `stdio` 개발/클라우드 스택 + 무의존 보안/편집 가드레일 | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `387` tok/턴 프록시 + `16KB` 가드레일 + 오프라인 `autopsy` |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 개발 및 클라우드 MCP 서버는 Cursor의 40개 도구 제한에 그렇게 쉽게 걸리나요?
엔터프라이즈 SaaS와 클라우드 플랫폼은 리소스 유형마다 수십 개의 엔드포인트를 노출합니다. [`linear`](../tools/linear.md)는 `198`개, [`cloudflare`](../tools/cloudflare.md)는 `172`개, [`github`](../tools/github.md)은 `158`개, [`azure`](../tools/azure.md)는 `--mode all`에서 `133`개 도구를 등록합니다. BM25 프록시(`mcp-diet`, `mcpproxy-go`, `mcp-compressor`)나 벤더 네임스페이스 모드로 폴딩하지 않으면 단일 서버만으로도 Cursor의 40개 도구 상한이 깨집니다.

### 2. 캐시 스냅샷에는 `cua-driver`가 41,836 토큰으로 나오는데 왜 63,122 토큰으로 표기되나요?
두 수치 모두 서로 다른 버전을 정직하게 반영한 실측 결과입니다. 실시간 로컬 `cua-driver mcp` 바이너리를 직접 프로브하면 `63`개 도구 총 `63,122` raw 토큰이 반환되는 반면, 이전 Antigravity 워크스테이션 MCP 캐시 스냅샷에는 `41,836` 토큰이 기록되어 있었습니다. 로컬 바이너리를 업그레이드한 뒤에는 항상 `uvx hardfence mcp-audit`를 다시 실행하십시오.

### 3. AWS MCP (`aws-api-mcp-server`)는 정말 2,266 토큰만 사용하나요?
예. `awslabs/mcp`의 대표 [`aws-api-mcp-server`](../tools/aws.md)가 3도구 명령 라우터 패턴(`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2,266` raw 토큰, 경량화 후 `331`)을 채택했기 때문입니다. 단, 같은 모노레포의 형제 서버(`aws-iac-mcp-server` `8`개 도구 / `4,770` 토큰, `ccapi-mcp-server` `14`개 도구)를 추가하면 스키마 무게가 빠르게 늘어납니다.

### 4. 1계층 프록시 없이 `github`이나 `sentry`에 Terse만 써도 되나요?
아니요. Terse는 **2계층(`tools/call`)** 응답을 압축(GitHub API 페이로드 `59.1%` 절감)하지만 `github`의 `48,589`토큰이나 `sentry`의 `90,743`토큰짜리 `tools/list` 스키마는 100% 그대로 남깁니다. 반드시 1계층 폴딩 도구(`mcp-diet`, `mcp-compressor`, `mcpproxy-go` 또는 `defer_loading`) 아래에 Terse를 결합하십시오.

### 5. 카테고리 2의 15개 서버 전체에 대한 개별 벤치마크는 어디서 볼 수 있나요?
위 표의 서버 이름—예컨대 [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md), [`kubernetes`](../tools/kubernetes.md)—을 클릭하거나 [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md) 및 [한국어 벤치마크 색인](../index.md)으로 이동하십시오.

---

## 관련 탐색 링크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](./50-mcp-token-benchmark.md) · [한국어 벤치마크 색인](../index.md) · [영상·크리에이티브 MCP 종합 비교](./video-mcp-token-benchmark.md) · [데이터·오피스 MCP 종합 비교](./data-office-mcp-token-benchmark.md)
