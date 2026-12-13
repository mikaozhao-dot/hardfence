[English](../../en/roundups/50-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# 50개 MCP 서버 토큰 소비량 실측 총표: 2,453개 도구, 턴당 1,070,315 Raw 토큰 및 6대 절감 아키텍처 비교

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Model Context Protocol(MCP) 서버를 Claude Code, Cursor, Codex CLI 또는 Antigravity에 연결하면 LLM은 영상 타임라인, 클라우드 제어 평면, 관측성 대시보드, 데이터베이스, 엔터프라이즈 SaaS API 전반을 넘나드는 강력한 오퍼레이터로 바뀝니다. 동시에 매 턴마다 조용히 반복 과금되는 입력 토큰 세금도 시스템에 주입됩니다. 모든 MCP 클라이언트는 시작 시점에 `tools/list`를 조회해 전체 JSON Schema 배열을 모델의 시스템 프리픽스에 올려놓습니다—사용자가 프롬프트를 한 글자도 작성하거나 파일을 열기도 전에 말입니다.

추측이 아니라 실증적 수치로 이 세금을 정량화하기 위해, 우리는 네 개 운영 도메인—**영상·크리에이티브 (12)**, **브라우저·개발·클라우드 인프라 (15)**, **데이터베이스·데이터 웨어하우스 (7)**, **오피스·지식베이스·SaaS·자동화 (16)**—전반에 걸친 **실제 MCP 서버 50종**을 감사했습니다. 이 50개 서버는 총 **2,453개의 업스트림 도구**를 노출하며 **턴당 1,070,315 raw 스키마 토큰**(구조적 JSON 경량화 후에도 **522,162 토큰**)을 소모합니다. 결정론적 2도구 지연 탐색 마이크로커널(`hardfence mcp-diet`) 뒤로 라우팅하면 서버당 초기 오버헤드는 고정 **387 토큰/턴**으로 수렴합니다.

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 객관적인 엔지니어링 비교를 위해 아래에 소개된 모든 대안(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 검증된 강점, 정직한 트레이드오프, 공식 저장소 및 문서 링크와 함께 공정하게 평가되었습니다. `hardfence` 자체의 한계(현재 로컬 `stdio` 전송만 지원, Web GUI 및 원격 HTTP/OAuth 프록시 미지원, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 하드 응답 잘라내기 적용) 역시 동일하게 투명하게 공개하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 환경에서 재현할 수 있습니다.

---

## 방법론 및 데이터 출처 경계

이 벤치마크의 모든 수치는 `hardfence`의 무의존 추정기(`schema_minifier.py`, `estimate_tokens()`)를 사용해 캡처된 `tools/list` JSON 정의로부터 결정론적으로 계산되었습니다.

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

여기서 `utf8_bytes`는 도구 이름, 설명, JSON Schema 파라미터를 직렬화한 UTF-8 바이트 길이이고, `punct_count`는 JSON 구조 구두점 문자(`{}[]:,"`)의 개수입니다. 구조적 경량화는 `minify_tool_schema()`로 측정하며, 이는 필수 필드 이름·타입·얕은 파라미터 형태는 보존한 채 장황한 설명 문구, 메타데이터 키, 중복 래퍼 힌트를 제거합니다.

엄격한 실증적 **데이터 출처**를 유지하기 위해 50개 항목 전체를 명확히 구분된 두 가지 근거 계층으로 분리했습니다.

1. **로컬 워크스테이션 실측 (`local_measured` — 30개 서버):** macOS 프로덕션 워크스테이션에서 실시간 `stdio` MCP 서버 프로세스(`mcp_probe.probe_server`)를 직접 실행해 수집하거나 영속화된 Antigravity 워크스테이션 MCP 스키마 캐시에서 캡처했습니다. 워크스테이션 위생을 위해 로컬 홈 디렉터리 접두사는 생략하고 범용 프로브 또는 캐시 식별자로 표기했습니다.
2. **공개 저장소 스키마 추출 (`public_repo_extracted` — 20개 서버):** 로컬 데몬, 클라우드 SaaS 자격 증명 또는 데스크톱 런타임을 사용할 수 없는 경우 고정된 업스트림 GitHub 커밋, 공식 도구 스냅샷 파일 또는 배포된 npm 패키지 빌드에서 직접 추출했습니다. 정확한 커밋 SHA와 소스 파일 경로는 각 개별 도구 리뷰에 기록되어 있습니다.

### 카테고리별 개요 및 도메인 간 분포

| 카테고리 종합 비교 | 서버 수 (`실측` / `추출`) | 업스트림 도구 | 원본 토큰 / 턴 | 경량화 토큰 | 폴딩 프록시 (`mcp-diet`) | 카테고리 내 최중량 서버 |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [영상·크리에이티브](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233,353 | 123,668 | 387 / 프록시 | [`davinci-resolve`](../tools/davinci-resolve.md) (37개 도구, 39,780) |
| [브라우저·개발·클라우드 인프라](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1,064 | 507,596 | 228,875 | 387 / 프록시 | [`sentry`](../tools/sentry.md) (90,743) |
| [데이터베이스·데이터 웨어하우스](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57,944 | 28,957 | 387 / 프록시 | [`mongodb`](../tools/mongodb.md) (34,827) |
| [오피스·지식베이스·SaaS·자동화](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271,422 | 140,662 | 387 / 프록시 | [`home-assistant`](../tools/home-assistant.md) (88,301) |
| **50개 벤치마크 서버 전체** | **50 (30 / 20)** | **2,453** | **1,070,315** | **522,162** | **387 / 스택** | **`sentry` (90,743)** |

집계 수치에서 세 가지 구조적 사실이 즉시 드러납니다.

- **개발·클라우드와 SaaS가 스키마 볼륨을 지배합니다:** 카테고리 2(`507,596` 토큰, 전체의 `47.4%`)와 카테고리 4(`271,422` 토큰, `25.4%`)가 카테고리 1(`233,353` 토큰, `21.8%`)과 합쳐져 전체 초기 스키마 무게의 **94.6%**를 차지합니다.
- **단순 경량화만으로는 ~51%만 줄어듭니다:** 설명과 메타데이터를 제거해도 50개 서버 카탈로그는 `1,070,315`에서 `522,162` 토큰(`-51.2%`)으로 줄어드는 데 그칩니다. 여전히 50만 토큰 이상의 정적 JSON Schema—200k 컨텍스트 창의 2.5배 이상—가 남습니다.
- **컨텍스트 한계보다 클라이언트 도구 수 상한이 훨씬 먼저 터집니다:** 이 연구의 다섯 서버([`premiere-pro`](../tools/premiere-pro.md) 283개, [`linear`](../tools/linear.md) 198개, [`cloudflare`](../tools/cloudflare.md) 172개, [`github`](../tools/github.md) 158개, [`azure`](../tools/azure.md) 133개)는 단독으로도 **Cursor의 40개 도구 제한**을 크게 초과하며, 같은 다섯 서버는 **OpenAI의 128개 함수 제한**도 단독으로 돌파합니다.

---

## 실제 워크스테이션 5개 상주 서버 기준선 (99,331 → 387 토큰/턴)

50개 서버를 개별적으로 평가하기 전에, 5개의 상주 MCP 서버를 동시에 실행하는 실제 크리에이티브·엔지니어링 워크스테이션에서 어떤 일이 일어나는지 살펴보겠습니다.

| MCP 서버 | 데이터 출처 | 파이프라인 역할 | 도구 수 | 원본 토큰 / 턴 | 도구 당 평균 | 경량화 토큰 | 폴딩 후 (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 로컬 워크스테이션 실측 | NLE 타임라인, 컬러 페이지, 미디어 풀, 딜리버 | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | 로컬 워크스테이션 실측 | 생성형 영상/이미지 캔버스 및 스토리보드 | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 로컬 워크스테이션 실측 | 실시간 브라우저 검사 및 퍼블리싱 점검 | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | 로컬 워크스테이션 실측 | 컷 조립, 자막 및 오디오 도우미 | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | 로컬 워크스테이션 실측 | 프로젝트 지식베이스 및 영속 메모리 | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5개 서버 상주 소계** | **로컬 워크스테이션 실측** | **상시 구동 워크스테이션 스택** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(선택)* [`comfy-mcp`](../tools/comfy-mcp.md) | 로컬 워크스테이션 실측 | 로컬 ComfyUI 노드 워크플로우 브리지 | +39 | ≈ +19,341 | 496 | +3,909 | 387에 포함 |
| **6개 서버 확장 스택** | **로컬 워크스테이션 실측** | **풀 NLE + ComfyUI 노드 워크스테이션** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*(텔레메트리 참고: [`comfy-mcp`](../tools/comfy-mcp.md)의 고정 표준 기준선은 `39`개 도구 ≈ `19,341` tok/턴이며, 로컬 `comfy_mcp` v0.10.0 대상 실시간 `stdio` 프로브는 `39`개 도구 = `17,510` raw 토큰으로 측정되어 39개 도구 표면을 유지한 채 마이너 업스트림 독스트링 축약을 반영합니다.)*

지연 폴딩이 없으면 이 다섯 상주 서버를 마운트하는 것만으로 모델이 사용자 코드나 프로젝트 데이터를 한 줄도 읽기 전에 **1턴에 `99,331` 입력 토큰**—200k 토큰 컨텍스트 창의 절반에 육박하는 양—을 소모합니다. `hardfence mcp-diet`를 통해 멀티플렉싱하면 193개 업스트림 도구 전체가 두 개의 간결한 마이크로커널 도구(`mcp_discover` + `mcp_invoke`) 뒤로 자리해 초기 스키마 오버헤드가 **99,331 → 387 토큰/턴(-99.6%)**으로 줄어듭니다.

---

## 전체 50개 MCP 도구 토큰 벤치마크 총표

아래 마스터 표는 **벤치마크 대상 50개 MCP 서버 전체**를 턴당 초기 `raw_tokens` 기준 내림차순으로 정렬했습니다. 모든 행은 전용 단일 도구 심층 벤치마크 페이지로 연결되며, 정확한 `folded_tokens`(`387`), `reduction_pct`(단일 서버 폴딩 비교), 비대화 진단 태그, 가장 무거운 상위 도구 정의, 그리고 핵심 설정 유의사항을 기록합니다.

| 순위 | 서버 (`slug`) | 분야 | 데이터 출처 | 도구 수 | 원본 토큰 | 도구 당 평균 | 경량화 | 폴딩 후 | 절감률 | 비대화 태그 | 가장 무거운 도구 (Raw 토큰) 및 모드 유의사항 |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | 개발·클라우드 | 로컬 실측 | 79 | 90,743 | 1,149 | 29,804 | 387 | 99.6% | 장문 설명, 깊은 스키마, 중복 열거형 | `get_issue_details` (5,295); `get_alert_rule` (2,966); `get_issue_activity` (2,304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | 오피스·SaaS | 공개 저장소 추출 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | 장문 설명, 깊은 스키마, 중복 열거형 | `ha_manage_backup` (4,208); `ha_manage_app` (3,585); `ha_get_logs` (3,146). *기본값 `ENABLE_TOOL_SEARCH=false`; 내장 `=true` 모드로 완화 가능.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | 개발·클라우드 | 로컬 실측 | 198 | 77,477 | 391 | 29,473 | 387 | 99.5% | 깊은 스키마, 중복 열거형, 도구 과다 | `linear_searchIssues` (2,098); `linear_updateDocument` (1,134); `linear_createManagedOAuthApplication` (1,016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server`는 5개 도구.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | 개발·클라우드 | 로컬 실측 | 63 | 63,122 | 1,002 | 19,211 | 387 | 99.4% | 장문 설명, 깊은 스키마, 중복 열거형 | `get_window_state` (3,995); `start_session` (2,428); `drag` (2,263). *실시간 프로브 `63,122` tok vs Antigravity 캐시 스냅샷 `41,836` tok.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | 개발·클라우드 | 공개 저장소 추출 | 172 | 55,112 | 320 | 30,560 | 387 | 99.3% | 깊은 스키마, 중복 열거형, 도구 과다 | `query_worker_observability` (1,997); `get_bots_data` (1,506); `get_http_data` (1,496). *도메인 워커 통합; 신형 `cloudflare/mcp`는 2도구 Code Mode 파사드 사용.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | 개발·클라우드 | 로컬 실측 | 39 | 52,954 | 1,358 | 16,174 | 387 | 99.3% | 장문 설명, 깊은 스키마, 중복 열거형 | `jobs_search` (3,562); `firecrawl_search` (3,114); `firecrawl_research_lookup_protein` (2,987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | 개발·클라우드 | 공개 저장소 추출 | 133 | 48,933 | 368 | 26,976 | 387 | 99.2% | 장문 설명, 깊은 스키마, 중복 열거형 | `azmcp_cloudarchitect_design` (1,397); `azmcp_deploy_architecture_diagram_generate` (1,188). *`--mode all` (133개 명령) 추출; 기본 `namespace` 모드는 ~32개 라우터 사용.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | 개발·클라우드 | 공개 저장소 추출 | 158 | 48,589 | 308 | 35,342 | 387 | 99.2% | 깊은 스키마, 중복 열거형, 메타데이터 노이즈 | `projects_write` (2,125); `custom_properties_write` (1,176); `issue_write` (1,138). *159개 스냅샷에서 추출한 158개 고유 도구 (`*_output.snap` 7개 제외).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | 오피스·SaaS | 공개 저장소 추출 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | 깊은 스키마, 중복 열거형, 도구 과다 | `applyParagraphStyle` (1,863); `formatGoogleDocParagraph` (1,793); `styleDocTable` (1,433). *Drive, Docs, Sheets, Slides, Calendar 및 관리 도구 번들.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | 영상·크리에이티브 | 로컬 실측 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | 장문 설명, 메타데이터 노이즈, 도구 과다 | `timeline` (6,142); `resolve_control` (3,342); `media_analysis` (3,036). *5개 서버 상주 기준선.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | 영상·크리에이티브 | 로컬 실측 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | 장문 설명, 깊은 스키마, 중복 열거형 | `ask_followup_questions` (2,049); `export_video` (1,994); `update_node` (1,740). *5개 서버 상주 기준선.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | 영상·크리에이티브 | 로컬 실측 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | 깊은 스키마, 중복 열거형, 메타데이터 노이즈 | `build_brand_spot_from_mogrt_and_assets` (1,272); `assemble_product_spot` (1,140). *`PREMIERE_MCP_TOOLSET=full` (283개) vs 기본 5도구 검색 모드 (839 tok).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | 데이터베이스 | 공개 저장소 추출 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | 장문 설명, 깊은 스키마, 중복 열거형 | `atlas-streams-build` (5,495); `export` (3,590); `explain` (3,578). *전체 49도구 카탈로그 vs Atlas 자격 증명 없는 27개 코어 도구.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | 영상·크리에이티브 | 공개 저장소 추출 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | 장문 설명, 깊은 스키마, 중복 열거형 | `manage_physics` (2,332); `manage_ui` (2,081); `manage_graphics` (1,928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | 오피스·SaaS | 로컬 실측 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | 깊은 스키마 | `API-update-page-markdown` (1,794); `API-post-search` (1,459); `API-patch-page` (1,215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | 개발·클라우드 | 로컬 실측 | 63 | 22,490 | 357 | 11,249 | 387 | 98.3% | 장문 설명, 도구 과다 | `jira_update_issue` (1,210); `jira_get_issue` (1,030); `jira_update_proforma_form_answers` (829). *Jira 전용 자격 증명 기준 `mcp-atlassian`.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | 영상·크리에이티브 | 로컬 실측 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | 장문 설명, 깊은 스키마, 중복 열거형 | `animate-to-audio` (1,634); `animate-from-data` (1,592); `populate-template` (1,355). *`a-y-ibrahim/after-effects-mcp@1.13.0`; `Dakkshin` 포크는 13개 도구 노출.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | 영상·크리에이티브 | 로컬 실측 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | 장문 설명, 깊은 스키마, 메타데이터 노이즈 | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *표준 기준선 19,341 tok; 로컬 v0.10.0 프로브 17,510 tok.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | 개발·클라우드 | 로컬 실측 | 40 | 14,601 | 365 | 11,068 | 387 | 97.3% | 깊은 스키마, 중복 열거형, 도구 과다 | `create_merge_request_thread` (1,713); `list_issues` (903); `list_merge_requests` (844). *기본 40개 코어 도구; 선택 도구 세트 활성화 시 288개까지 확장.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | 오피스·SaaS | 공개 저장소 추출 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | 장문 설명, 깊은 스키마 | `draft_gmail_message` (3,899); `send_gmail_message` (3,601); `get_gmail_message_content` (1,395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | 오피스·SaaS | 로컬 실측 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | 깊은 스키마, 중복 열거형, 메타데이터 노이즈 | `im_v1_chat_create` (2,299); `bitable_v1_appTable_create` (2,142); `im_v1_message_create` (1,262). *기본 프리셋 19개; `-t preset.all`은 100+개 노출.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | 오피스·SaaS | 로컬 실측 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | 장문 설명, 도구 과다 | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *Confluence 전용 자격 증명 기준 `mcp-atlassian`.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | 오피스·SaaS | 공개 저장소 추출 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | 장문 설명, 깊은 스키마, 중복 열거형 | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | 오피스·SaaS | 로컬 실측 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | 장문 설명, 깊은 스키마, 중복 열거형 | `hubspot-search-objects` (1,252); `hubspot-create-property` (1,180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | 영상·크리에이티브 | 공개 저장소 추출 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | 장문 설명, 도구 과다 | `set_blueprint_variable_properties` (1,888); `add_node` (1,277); `set_node_property` (1,209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | 데이터베이스 | 로컬 실측 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | 장문 설명, 깊은 스키마, 중복 열거형 | `create_notebook` (1,414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | 오피스·SaaS | 공개 저장소 추출 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | 중복 열거형, 도구 과다 | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` vs 공식 3메타도구 `WordPress/mcp-adapter`.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | 영상·크리에이티브 | 로컬 실측 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | 장문 설명, 중복 열거형 | `edit` (4,798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | 개발·클라우드 | 로컬 실측 | 33 | 9,165 | 278 | 6,073 | 387 | 95.8% | 장문 설명, 깊은 스키마, 중복 열거형 | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *5개 서버 상주 기준선.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | 영상·크리에이티브 | 로컬 실측 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | 장문 설명, 깊은 스키마, 도구 과다 | `set_transform` (1,109); `set_effects` (727); `export` (520). *5개 서버 상주 기준선.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | 데이터베이스 | 공개 저장소 추출 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | 장문 설명, 깊은 스키마, 도구 과다 | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | 오피스·SaaS | 로컬 실측 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | 장문 설명, 깊은 스키마, 중복 열거형 | `learn_shopify_api` (4,209); `validate` (1,167); `feedback` (1,006). *50개 서버 중 도구 당 평균(1,492 tok) 최고.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | 오피스·SaaS | 로컬 실측 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | 장문 설명, 깊은 스키마, 중복 열거형 | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | 개발·클라우드 | 공개 저장소 추출 | 23 | 7,094 | 308 | 3,818 | 387 | 94.5% | 장문 설명 | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *기본 `core`+`config` (23개); 선택 도구 세트 시 43+개 추가.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | 영상·크리에이티브 | 공개 저장소 추출 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | 장문 설명, 깊은 스키마 | `add_text_segment` (1,434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | 오피스·SaaS | 로컬 실측 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | 장문 설명, 깊은 스키마, 중복 열거형 | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x`는 호스팅 엔드포인트로 이전.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | 개발·클라우드 | 로컬 실측 | 25 | 6,049 | 242 | 3,782 | 387 | 93.6% | 깊은 스키마, 메타데이터 노이즈, 도구 과다 | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | 개발·클라우드 | 로컬 실측 | 16 | 5,769 | 361 | 1,863 | 387 | 93.3% | 장문 설명, 깊은 스키마, 메타데이터 노이즈 | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | 오피스·SaaS | 공개 저장소 추출 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | 장문 설명 | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | 오피스·SaaS | 로컬 실측 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | 깊은 스키마, 메타데이터 노이즈 | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | 영상·크리에이티브 | 로컬 실측 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | 장문 설명, 중복 열거형, 메타데이터 노이즈 | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | 오피스·SaaS | 로컬 실측 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | 깊은 스키마 | `remember` (736); `context_pack` (632); `recall` (613). *5개 서버 상주 기준선.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | 개발·클라우드 | 공개 저장소 추출 | 19 | 3,232 | 170 | 3,151 | 387 | 88.0% | 깊은 스키마 | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | 오피스·SaaS | 로컬 실측 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | 장문 설명 | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | 개발·클라우드 | 공개 저장소 추출 | 3 | 2,266 | 755 | 331 | 387 | 82.9% | 장문 설명, 깊은 스키마 | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`; `aws-iac`는 8도구(4,770 tok), `ccapi`는 14도구 추가.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | 데이터베이스 | 공개 저장소 추출 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | 컴팩트형 (`Compact`) | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | 데이터베이스 | 공개 저장소 추출 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | 컴팩트형 (`Compact`) | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp` vs 아카이브된 1도구 Anthropic 서버 (42 tok).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | 영상·크리에이티브 | 로컬 실측 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | 깊은 스키마 | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | 데이터베이스 | 로컬 실측 | 8 | 962 | 120 | 742 | 387 | 59.8% | 메타데이터 노이즈 | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite` 실측; 공식 Python 패키지는 Python 3.14 / `mcp` 2.x에서 실패.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | 데이터베이스 | 공개 저장소 추출 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | 컴팩트형 (`Compact`) | `mysql_query` (77). *단독 폴딩 시 오버헤드 증가 (77 < 387); 다중 서버 스택 내부 번들 시에만 폴딩. `googleapis/mcp-toolbox` MySQL (11도구)과 대비.* |

---

## 토큰 비용이 폭증하는 구조적 원인: 1계층 (`tools/list`) vs. 2계층 (`tools/call`)

50개 서버의 분포를 자세히 들여다보면 핵심적인 엔지니어링 구분이 드러납니다. **초기 스키마를 해결한다고 해서 런타임 페이로드가 자동으로 해결되는 것은 아니며, 그 반대도 마찬가지입니다.**

### 1계층: 초기 스키마 세금과 프롬프트 캐싱이 구해주지 못하는 이유

모든 MCP 클라이언트는 `tools/list` 정의를 불변 시스템 프리픽스에 등록합니다. 두 극단적 사례만 봐도 이 세금이 얼마나 빠르게 불어나는지 알 수 있습니다.

- **[`sentry`](../tools/sentry.md) (79개 도구, 90,743 토큰):** 단 하나의 도구 정의(`get_issue_details`)가 상세한 마크다운 지침, 중첩 필터 열거형, 조직/프로젝트 해석 규칙을 내장해 혼자서 **5,295 토큰**을 소비합니다.
- **[`home-assistant`](../tools/home-assistant.md) (87개 도구, 88,301 토큰):** 기본 설정인 `ENABLE_TOOL_SEARCH=false` 상태에서는 관리자 도구 다섯 개(`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`)만으로도 스마트홈 명령을 하나도 실행하기 전에 **16,699 토큰**을 태웁니다.

많은 팀이 Anthropic이나 OpenAI의 **프롬프트 캐싱(Prompt Caching)**이 이 비용을 무시할 수준으로 낮춰줄 것이라 가정합니다. 그러나 실제 워크플로우에서 프롬프트 캐싱은 다음 네 가지 지점에서 빈번히 깨집니다.

1. **5분 TTL 만료:** 코드 리뷰를 읽거나 DaVinci ProRes 렌더링을 기다리거나 CI 빌드를 점검하다 보면 5분 캐시 TTL을 넘겨, 다음 한 줄짜리 프롬프트가 50k–100k 스키마 토큰 전체에 대한 비캐시 쓰기로 바뀝니다.
2. **서브에이전트 및 병렬 워커 팬아웃:** 새로 스폰된 서브에이전트나 헤드리스 `cli` 실행마다 콜드 스타트 프리픽스 비용을 각자 지불합니다.
3. **서버 재시작 및 도구 순서 변경:** 크래시 난 MCP 서버를 재연결하거나 환경 변수 플래그를 전환하면 시스템 프리픽스 해시가 달라져 전체 캐시 재구축을 강제합니다.
4. **주의력 희석 및 하드 제한:** 캐시가 적중하더라도 활성 창 내부에 150–280개 스키마가 올라와 있으면 도구 선택 정확도가 떨어지고 Cursor의 40개 도구 또는 OpenAI의 128개 함수 벽에 부딪힙니다.

스펙트럼의 정반대 끝에는 **[`mysql`](../tools/mysql.md)**(`benborla/mcp-server-mysql`)이 있습니다. 단 **77 토큰**만 차지하는 단일 `mysql_query` 도구입니다. 77토큰 서버를 독립형 `387`토큰 프록시로 감싸면 **-402.6% 순손실**이 발생하므로 중요한 손익분기점 경계가 형성됩니다. 단독 지연 폴딩은 서버가 약 `400+` 스키마 토큰을 초과할 때(또는 여러 소형 서버를 하나의 공유 `387`토큰 프록시 뒤에 모을 때)만 수지가 맞습니다.

### 2계층: 런타임 응답 눈덩이 (`tools/call`)

도구가 실행되면 **2계층**이 시작됩니다. `github`로 PR 목록을 가져오거나 `sentry`로 에러 이벤트를 덤프하거나 `google-drive`로 스프레드시트 셀을 읽거나 `davinci-resolve`로 타임라인 클립을 나열하면 수 KB의 반복적인 JSON 배열이 대화 기록에 주입됩니다. 터미널 창 밖으로 스크롤되어 사라지는 셸 로그와 달리, 모든 `tools/call` 출력은 메시지 기록에 남아 컨텍스트 컴팩션이 작동하기 전까지 **이후 모든 턴마다 재전송**됩니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

전송 프로토콜, 클라이언트, 보안, 2계층 페이로드 압축이라는 모든 제약을 단 하나의 아키텍처가 완벽히 해결하지는 못합니다. 아래는 여섯 가지 주요 접근 방식에 대한 검증된 엔지니어링 비교입니다.

| 솔루션 | 주요 타깃 | 전송 및 클라이언트 | 메커니즘 및 인터페이스 | 검증된 절감 폭 | 런타임 / 라이선스 | 정직한 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | 관리형 API 및 Claude Code 전용 | 도구/`mcp_toolset`에 `defer_loading: true` 표기; 정규식(`tool_search_tool_regex_20251119`) 또는 BM25(`tool_search_tool_bm25_20251119`) | 초기 약 **85%** 절감 ([Anthropic 연구](https://www.anthropic.com/research/advanced-tool-use)) | 내장 서버 측 API (독점 사양) | Claude API 및 Claude Code에 종속; Cursor/Codex/Antigravity로 이전 불가; 2계층 응답 압축 없음. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택형 2계층 상한 | `stdio`, `streamable-http`, `sse`, OAuth; 모든 MCP 클라이언트 | `get_tool_schema` + `invoke_tool` 파사드, `low`/`medium`/`high`/`max` 압축 + `--shrinkfit` (>20k자) | 초기 스키마 **70%–97%** 절감 | 컴파일된 Rust 코어 + Python (`mcp-compressor==0.40.3`)/TS 바인딩 (Apache-2.0) | 컴파일된 네이티브 바이너리 의존성; 오프라인 세션 재전송 과금 분석 또는 프롬프트 캐시 붕괴 포렌식 없음. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) 탑재 로컬 Go 데몬 + TPA 격리 및 SARIF | BM25로 높은 초기 절감; 40/128 상한 우회 | 컴파일된 Go 바이너리 + Web UI / macOS 트레이 (MIT) | 데몬 수명 주기 + 격리 승인 워크플로우가 1인 로컬 환경에는 무게 추가; 2계층 무손실 JSON 압축 없음. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([문서](https://docs.metamcp.com)) | 1계층: 서버 격리 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | 서버를 Namespaces 및 Workspaces(`ServerName__toolName`)로 묶는 Web GUI 게이트웨이 + 도구별 토글 | 워크스페이스 분할 단위에 따라 상이 | Docker Compose + Node.js + 백엔드 DB (MIT) | 활성 워크스페이스 내부에서 턴별 자동 BM25 폴딩 미지원; 무거운 인프라 점유; 업스트림 README에 유지보수 지연 명시. |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 응답 | `stdio` 투명 프록시; 모든 `stdio` 클라이언트 | 무손실 구조 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 (`terse-mcp==0.52.2`) | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+**; MCP 결과 비용 **22.6%** (전체 세션 청구액 **0.71%**) | Python `terse-mcp` 패키지 (MIT) | `tools/list` 스키마를 폴딩하지 않음(1계층 100% 유지); 일회성 포맷 프라이머 추가; 1계층 폴딩 도구와 결합 필수. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `16KB` 상한 + 포렌식 | `stdio` 전용; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/턴, `<0.2ms` Okapi BM25 `k1=1.5, b=0.75`, 깊이 계층형 경량화, `16KB` 상한) + `token-autopsy` + 3종 훅 | 5서버 스택 **99.6%** (`99,331 → 387`); 93도구 데모 **98.62%** (`28,050 → 387`) | 순수 Python `>=3.11` 표준 라이브러리, 의존성 0, AST 0회 네트워크 (MIT; PyPI `hardfence v1.1.3`) | 현재 `stdio` 전용(Web GUI 미지원, 원격 HTTP/OAuth 프록시 미지원); Python `>=3.11` 필수; 무손실 JSON 재인코딩 대신 `16KB`(`16,384 B`) 하드 잘라내기 적용. |

### 짚고 넘어가야 할 아키텍처 트레이드오프

- **Claude에서 로컬 미들웨어 없이 쓰고 싶다면:** Anthropic의 `defer_loading`이 가장 깔끔한 퍼스트파티 옵션이며 프롬프트 캐시 경계를 네이티브로 유지합니다. 다만 거대 다중 서버 스택에서의 **~85%** 절감 폭은 `mcp-diet`의 **99%+** 폴딩에 비해 뒤처지며 Cursor나 Codex로 옮기는 순간 동작하지 않습니다.
- **원격 Streamable HTTP 또는 OAuth가 필요하다면:** Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/)(`--shrinkfit` 포함)와 [`mcpproxy-go`](https://docs.mcpproxy.app/)가 `hardfence`와 `terse`가 `stdio` 전용 표면에서 의도적으로 제외한 원격 전송을 커버합니다.
- **신뢰할 수 없는 커뮤니티 서버용 보안 격리를 원한다면:** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)는 BM25 탐색과 도구 중독 공격(TPA) 격리 및 선택형 Snyk/Semgrep/Trivy SARIF 스캔을 결합하며, 반면 `hardfence`는 로컬 `egress-shield`, `atomic-edit-guard`, `slop-gate` 훅에 집중합니다.
- **2계층 페이로드가 청구액을 지배한다면:** 1계층 폴딩 도구(`mcp-diet`, `mcp-compressor` 또는 `defer_loading`) 아래에 [`terse`](https://github.com/inth3shadows/terse)를 직렬로 쌓으십시오. Terse 자체 텔레메트리가 밝히듯 2계층 압축은 MCP 결과 토큰을 `22.6%`(GitHub 목록 기준 `59.1%`) 줄이지만, 프롬프트 캐시가 적중된 턴이 이미 지배적인 환경에서는 전체 Claude Code 세션 청구액의 `0.71%`에 해당합니다. 즉 맹목적으로 최적화하기 전에 세션이 *어디서* 토큰을 태우는지 먼저 감사해야 합니다.

---

## 60초 CLI 자가 진단 플레이북 및 시나리오별 선택 매트릭스

프록시를 설치하기 전에 외부 네트워크 호출 0회로 로컬 설정을 오프라인 측정하십시오.

```bash
# 1. 서버별·도구별 활성 MCP 스키마 무게를 읽기 전용 오프라인으로 측정 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간의 세션 지출 귀속 분석 (스키마 재전송 vs 캐시 붕괴 vs 도구 응답)
uvx hardfence autopsy --days 7
```

`mcp-audit` 출력을 해석할 때는 두 가지 실증적 임계값을 기준으로 삼으십시오.
- **단일 서버 임계값 (`>5,000 tok/턴`):** 순위 `#1`([`sentry`](../tools/sentry.md), 90,743)부터 `#41`([`blender`](../tools/blender.md), 5,551)까지 모든 서버가 1턴부터 `5,000` 토큰을 넘기므로 즉시 지연 폴딩의 이점을 얻습니다.
- **스택 임계값 (`>15,000 tok/턴` 또는 `>40개 도구`):** [`postgresql`](../tools/postgresql.md)(`1,286`), [`sqlite`](../tools/sqlite.md)(`962`), [`mysql`](../tools/mysql.md)(`77`) 같은 컴팩트한 서버조차 무거운 SaaS나 클라우드 브리지와 함께 쌓이면 공유 `387`토큰 멀티플렉스 프록시 뒤로 들어가는 것이 유리합니다. 반면 [`mysql`](../tools/mysql.md)을 *단독으로* 폴딩하면 토큰 손실(`-402.6%`)이 발생합니다.

### 시나리오 선택 매트릭스

| 운영 제약 조건 | 추천 아키텍처 | 적합한 이유 |
| :--- | :--- | :--- |
| Claude Code / Anthropic Messages API 전용 스택 | **Anthropic Tool Search (`defer_loading: true`)** | 추가 프록시 프로세스 없이 네이티브 ~85% 절감 |
| 여러 IDE 전반의 원격 Streamable HTTP / SSE / OAuth 서버 | **Atlassian Labs `mcp-compressor`** | Rust 코어, `stdio` + HTTP + OAuth + `--shrinkfit` |
| TPA 격리 및 SARIF가 필요한 미검증 서드파티 MCP | **`mcpproxy-go`** | Go 데몬 + BM25 + 도구 중독 공격(TPA) 격리 |
| 브라우저 대시보드를 활용한 다중 팀 워크스페이스 전환 | **MetaMCP** | 격리된 Namespaces 및 Workspaces용 시각적 Web GUI |
| 1계층 폴딩 후 대형 반복 JSON 배열(`github`, `sentry`, 타임라인) 처리 | **Terse** (1계층 폴딩 도구 하단에 직렬 결합) | 무손실 `__terse_dict__`/`__terse_table__` (GitHub 59.1%) |
| 에어갭 / 무의존 로컬 `stdio` 스택 + 세션 포렌식 | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 외부 의존성 0, `387` tok/턴 상한, `16KB` 가드레일, `autopsy` |

---

## 자주 묻는 질문 (FAQ)

### 1. 인기 MCP 서버 50개를 동시에 마운트하면 몇 토큰이나 소모되나요?
이 데이터셋에서 감사한 50개 MCP 서버(`30`개 로컬 워크스테이션 실측 + `20`개 고정 공개 저장소 스키마 추출)를 합치면 총 **2,453개 업스트림 도구**가 노출되며 **턴당 1,070,315 raw 스키마 토큰**(구조적 JSON 경량화 후에도 **522,162 토큰**)을 소비합니다. 지연 BM25 프록시(`hardfence mcp-diet`) 뒤로 폴딩하면 초기 도구 표면이 **387 토큰/턴**으로 압축됩니다.

### 2. 왜 `mysql`은 단독 폴딩 시 `-402.6%` 절감률(순손실)을 기록했나요?
`benborla/mcp-server-mysql`이 단 **77 토큰**만 차지하는 단일 `mysql_query` 도구만 노출하기 때문입니다. 모든 2도구 탐색 프록시(`mcp_discover` + `mcp_invoke`)는 고정 마이크로커널 점유량(`hardfence mcp-diet` 기준 `387` 토큰)을 가집니다. 따라서 `77`토큰 서버를 단독 폴딩하면 `310` 토큰의 오버헤드가 추가됩니다(`-402.6%`). 지연 프록시는 합산 업스트림 스키마가 `387` 토큰을 넘을 때—이상적으로는 `>1,000–5,000+` 토큰 이상이거나 다중 서버 스택일 때만 순절감을 만듭니다.

### 3. 지연 탐색 없이 JSON 경량화(Minification)만으로 MCP 스키마 비대화를 해결할 수 있나요?
아니요. 50개 서버 전체에서 공격적인 구조 경량화(`minify_tool_schema()`)를 적용해도 원본 스키마가 `1,070,315`에서 `522,162` 토큰(`-51.2%`)으로 줄어들 뿐이며, [`notion`](../tools/notion.md)(`23,921 → 22,030`)이나 [`docker`](../tools/docker.md)(`3,232 → 3,151`)처럼 고밀도 API는 제거할 설명문이 거의 없습니다. 요청 시점에 스키마를 지연 검색하지 않는 한 여전히 Cursor의 40개 도구 제한과 OpenAI의 128개 함수 제한에 걸립니다.

### 4. 턴당 토큰을 가장 많이 태우는 MCP 카테고리는 무엇인가요?
**브라우저·개발·클라우드 인프라**가 50개 서버 감사에서 단일 최대 카테고리로, 15개 서버(`1,064`개 도구)에서 총 **턴당 507,596 raw 토큰**—전체 데이터셋의 거의 절반(`47.4%`)—을 차지하며 [`sentry`](../tools/sentry.md)(`90,743`), [`linear`](../tools/linear.md)(`77,477`), [`cua-driver`](../tools/cua-driver.md)(`63,122`)가 선두에 있습니다. 전체 분석은 [브라우저·개발·클라우드 MCP 종합 비교](./dev-cloud-mcp-token-benchmark.md)에서 확인할 수 있습니다.

### 5. 내 `.mcp.json` 환경에서 이 수치를 안전하게 재현하려면 어떻게 해야 하나요?
터미널에서 `uvx hardfence mcp-audit`를 실행하십시오. 외부 네트워크 호출 0회(`arena/verify_all.py`가 AST 검증으로 네트워크 임포트 0건을 강제)로 Python `>=3.11` 표준 라이브러리 모듈만 사용해 구성된 로컬 `stdio` 서버를 읽기 전용으로 검사합니다. 이어 `uvx hardfence autopsy --days 7`을 실행하면 스키마 재전송, 캐시 붕괴, `tools/call` 응답 중 무엇이 실제 지출을 주도하는지 확인할 수 있습니다.

---

## 탐색 및 분야별 심층 분석

- **분야별 종합 비교:** [영상·크리에이티브 MCP 벤치마크 (12개 도구)](./video-mcp-token-benchmark.md) · [브라우저·개발·클라우드 MCP 벤치마크 (15개 도구)](./dev-cloud-mcp-token-benchmark.md) · [데이터베이스·오피스/SaaS MCP 벤치마크 (23개 도구)](./data-office-mcp-token-benchmark.md)
- **벤치마크 색인 및 타 언어판:** [한국어 벤치마크 색인](../index.md) · [English Master Benchmark](../../en/roundups/50-mcp-token-benchmark.md) · [简体中文实测总表](../../zh-CN/roundups/50-mcp-token-benchmark.md)
