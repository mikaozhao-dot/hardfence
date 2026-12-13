[English](../../en/roundups/video-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/video-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# 영상·3D·크리에이티브 MCP 토큰 벤치마크 (12개 서버): 686개 도구, 턴당 233,353 토큰 및 6대 절감 도구 비교

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Model Context Protocol(MCP)을 통해 AI 코딩 에이전트를 비선형 편집기(NLE), 모션 그래픽 합성기, 3D 씬 그래프 또는 노드 기반 AI 생성기에 직접 연결하면 크리에이티브 자동화 파이프라인의 작동 방식이 근본적으로 바뀝니다. ExtendScript 스니펫이나 Python 콘솔 명령을 수동으로 복사·붙여넣기하는 대신 Claude Code, Cursor, Codex CLI 또는 Antigravity 내부의 에이전트가 단일 루프 안에서 타임라인을 검사하고 클립을 컨폼하며 DaVinci Resolve 컬러 노드를 조정하고 ComfyUI 워크플로우를 트리거하며 Blender·Unity·Unreal 씬을 조작해 결과물까지 내보낼 수 있습니다.

그러다 API 사용량 대시보드를 열어보는 순간 현실을 마주하게 됩니다. 5개의 상주 MCP 서버를 동시에 실행하는 실제 macOS 영상 제작 워크스테이션에서는 사용자가 `"hi"`라고 입력하기도 전에 **매 새 세션 첫 턴부터 `99,331` 입력 토큰을 소비**합니다. 여기에 로컬 ComfyUI 브리지([`comfy-mcp`](../tools/comfy-mcp.md), `39`개 도구 ≈ `19,341` 토큰/턴)까지 추가하면 콜드 스타트 기준선은 **`118,672` 토큰(>118,000 토큰/턴)**으로 치솟습니다. [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md)에 수록된 **12개 영상·크리에이티브 MCP 서버 전체**로 확장하면 합계 카탈로그는 **686개 업스트림 도구**와 **턴당 233,353 raw 스키마 토큰**(JSON 경량화 후에도 **123,668 토큰**)에 달합니다.

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 객관적인 엔지니어링 비교를 위해 아래에 소개된 모든 대안(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 검증된 강점, 정직한 트레이드오프, 공식 저장소 및 문서 링크와 함께 공정하게 평가되었습니다. `hardfence` 자체의 한계(현재 로컬 `stdio` 전송만 지원, Web GUI 및 원격 HTTP/OAuth 프록시 미지원, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 하드 응답 잘라내기 적용) 역시 동일하게 투명하게 공개하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 환경에서 재현할 수 있습니다.

---

## 방법론 및 데이터 출처

이 종합 비교의 모든 토큰 지표는 `hardfence`의 결정론적 추정기 `estimate_tokens()`(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)를 사용하여 계산되었습니다. 감사 대상인 12개 영상·크리에이티브 MCP 서버의 **데이터 출처** 구성은 다음과 같습니다.

- **9개 서버 (로컬 워크스테이션 실측 / `local_measured`):** 실시간 로컬 `stdio` 프로브(`mcp_probe.probe_server`) 또는 Antigravity 워크스테이션 MCP 스키마 캐시에서 직접 캡처했습니다(보안 및 위생을 위해 로컬 파일시스템 홈 경로 접두사는 생략).
- **3개 서버 (공개 저장소 스키마 추출 / `public_repo_extracted`):** [`unity`](../tools/unity.md), [`unreal-engine`](../tools/unreal-engine.md), [`jianying-capcut`](../tools/jianying-capcut.md) 3종은 고정된 업스트림 GitHub 커밋에서 도구 정의를 직접 추출했습니다.

---

## 실제 크리에이티브 워크스테이션 기준선: 5개 상주 서버 (99,331 → 387 토큰/턴)

실제 프로덕션 환경에서 크리에이티브 워크스테이션이 NLE 브리지 하나만 단독 마운트하는 경우는 드뭅니다. 대개 생성형 스토리보드 캔버스, 타임라인 보조 도구, 퍼블리싱 검수용 브라우저 검사기, 영속적 프로젝트 지식베이스와 함께 동작합니다.

| MCP 서버 | 데이터 출처 | 크리에이티브 파이프라인 역할 | 도구 수 | 원본 토큰 / 턴 | 도구 당 평균 | 경량화(Minified) | 폴딩 후 (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | 로컬 워크스테이션 실측 | NLE 타임라인, 컬러 페이지, 미디어 풀, 딜리버 | 37 | 39,780 | 1,075 | 3,411 | 387 (-99.0%) |
| [`libtv`](../tools/libtv.md) | 로컬 워크스테이션 실측 | 생성형 영상/이미지 캔버스 및 스토리보드 | 70 | 38,413 | 549 | 23,787 | 387 (-99.0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | 로컬 워크스테이션 실측 | 브라우저 검사 및 퍼블리싱 검증 | 33 | 9,165 | 278 | 6,073 | 387 (-95.8%) |
| [`editroom`](../tools/editroom.md) | 로컬 워크스테이션 실측 | 타임라인 컷 조립, 자막 및 오디오 도우미 | 44 | 8,502 | 193 | 6,792 | 387 (-95.4%) |
| [`gbrain`](../tools/gbrain.md) | 로컬 워크스테이션 실측 | 프로젝트 지식베이스 및 스크립트 메모리 | 9 | 3,471 | 386 | 3,095 | 387 (-88.9%) |
| **5개 서버 상주 소계** | **로컬 워크스테이션 실측** | **표준 프로덕션 스택** | **193** | **99,331** | **515** | **43,158** | **387 (-99.6%)** |
| *(선택)* [`comfy-mcp`](../tools/comfy-mcp.md) | 로컬 워크스테이션 실측 | 로컬 ComfyUI 노드 워크플로우 실행 | +39 | ≈ +19,341 | 496 | +3,909 | 387에 포함 |
| **6개 서버 확장 합계** | **로컬 워크스테이션 실측** | **로컬 NLE + 노드 생성 풀 스택** | **232** | **118,672 (>118k)** | **512** | **47,067** | **387 (-99.7%)** |

*(참고: [`comfy-mcp`](../tools/comfy-mcp.md)의 고정 표준 기준선은 `39`개 도구 ≈ `19,341` tok/턴이며, 로컬 `comfy_mcp` v0.10.0 실시간 `stdio` 프로브 실측치는 `39`개 도구 = `17,510` raw 토큰입니다.)*

---

## 12개 영상·크리에이티브 MCP 전체 벤치마크

이 5개 서버 워크스테이션에서 **12개 영상·NLE·3D·게임 엔진·디자인 MCP 서버 전체**로 확장하면 총 **686개 도구**, **턴당 233,353 raw 토큰**에 이릅니다.

| 순위 | 서버 (`slug`) | 데이터 출처 | 도구 수 | 원본 토큰 | 도구 당 평균 | 경량화 | 폴딩 후 | 절감률 | 가장 무거운 도구 (Raw 토큰) 및 모드 유의사항 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`davinci-resolve`](../tools/davinci-resolve.md) | 로컬 실측 | 37 | 39,780 | 1,075 | 3,411 | 387 | 99.0% | `timeline` (6,142); `resolve_control` (3,342); `media_analysis` (3,036) |
| 2 | [`libtv`](../tools/libtv.md) | 로컬 실측 | 70 | 38,413 | 549 | 23,787 | 387 | 99.0% | `ask_followup_questions` (2,049); `export_video` (1,994); `update_node` (1,740) |
| 3 | [`premiere-pro`](../tools/premiere-pro.md) | 로컬 실측 | 283 | 38,042 | 134 | 29,280 | 387 | 99.0% | `build_brand_spot_from_mogrt_and_assets` (1,272); `assemble_product_spot` (1,140). *`PREMIERE_MCP_TOOLSET=full` (283) vs 기본 5개 검색 모드 (839 raw tok).* |
| 4 | [`unity`](../tools/unity.md) | 공개 저장소 추출 | 50 | 32,856 | 657 | 22,309 | 387 | 98.8% | `manage_physics` (2,332); `manage_ui` (2,081); `manage_graphics` (1,928) |
| 5 | [`after-effects`](../tools/after-effects.md) | 로컬 실측 | 57 | 22,250 | 390 | 16,355 | 387 | 98.3% | `animate-to-audio` (1,634); `animate-from-data` (1,592); `populate-template` (1,355). *`a-y-ibrahim/after-effects-mcp@1.13.0` 실측 (57개); `Dakkshin/after-effects-mcp`는 13개 등록.* |
| 6 | [`comfy-mcp`](../tools/comfy-mcp.md) | 로컬 실측 | 39 | 19,341 | 496 | 3,909 | 387 | 98.0% | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *표준 19,341 tok; 로컬 v0.10.0 프로브 17,510 tok.* |
| 7 | [`unreal-engine`](../tools/unreal-engine.md) | 공개 저장소 추출 | 43 | 11,588 | 269 | 6,193 | 387 | 96.7% | `set_blueprint_variable_properties` (1,888); `add_node` (1,277); `set_node_property` (1,209) |
| 8 | [`final-cut-pro`](../tools/final-cut-pro.md) | 로컬 실측 | 15 | 9,171 | 611 | 6,762 | 387 | 95.8% | `edit` (4,798); `inspect` (587); `gen` (386) |
| 9 | [`editroom`](../tools/editroom.md) | 로컬 실측 | 44 | 8,502 | 193 | 6,792 | 387 | 95.4% | `set_transform` (1,109); `set_effects` (727); `export` (520) |
| 10 | [`jianying-capcut`](../tools/jianying-capcut.md) | 공개 저장소 추출 | 20 | 6,718 | 336 | 2,347 | 387 | 94.2% | `add_text_segment` (1,434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 11 | [`blender`](../tools/blender.md) | 로컬 실측 | 26 | 5,551 | 214 | 1,982 | 387 | 93.0% | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 12 | [`figma`](../tools/figma.md) | 로컬 실측 | 2 | 1,141 | 570 | 541 | 387 | 66.1% | `download_figma_images` (803); `get_figma_data` (338) |
| **—** | **합계 (12개 서버)** | **9 실측 / 3 추출** | **686** | **233,353** | **340** | **123,668** | **387 / 프록시** | **—** | **상위 3개(`davinci-resolve`, `libtv`, `premiere-pro`)만으로 116,235 tok (49.8%) 차지** |

### 크리에이티브 데이터에서 드러난 4가지 아키텍처 패턴

1. **적은 도구 수 뒤에 숨어 있는 단일 거대 도구(Monolithic Mega-Tools):** [`final-cut-pro`](../tools/final-cut-pro.md)는 도구가 15개뿐이지만 단일 `edit` 도구 하나가 **4,798 토큰**(서버 전체 예산의 `52.3%`)을 삼킵니다. 마찬가지로 [`davinci-resolve`](../tools/davinci-resolve.md)(`37`개 도구, `39,780` tok/턴)의 `timeline` 도구는 장황한 SMPTE 안전 경고와 중첩된 하위 명령 문서화로 인해 **6,142 토큰**—50개 전체 서버 중 단일 도구 기준 최대 크기—에 달합니다(경량화 시 `96` 토큰으로 축소).
2. **전체 도구 세트 vs. 검색 파사드 간 극단적 격차:** [`premiere-pro`](../tools/premiere-pro.md)(`hetpatel-11/Adobe_Premiere_Pro_MCP`)는 `PREMIERE_MCP_TOOLSET=full` 모드에서 **283개 도구(`38,042` 토큰)**로 폭발해 Cursor의 40개 도구 제한을 7배 초과하는 반면, 기본 검색 파사드는 5개 메타 도구(`839` 토큰)만 노출합니다. [`after-effects`](../tools/after-effects.md) 역시 다기능 npm 패키지 `after-effects-mcp@1.13.0`(`57`개 도구, `22,250` 토큰)과 경량 포크 `Dakkshin/after-effects-mcp`(13개 도구) 사이에서 유사한 분화를 보입니다.
3. **에디터 인스펙터를 JSON으로 복제하는 엔진 브리지:** [`unity`](../tools/unity.md)(`32,856` 토큰)와 [`unreal-engine`](../tools/unreal-engine.md)(`11,588` 토큰)은 물리·UI·그래픽·카메라·블루프린트 속성 스키마를 노출하기 때문에 설명문을 제거하는 경량화 이후에도 무게가 크게 줄지 않습니다(`unity`는 경량화 후에도 `22,309` 토큰 유지).
4. **가벼운 브리지도 멀티플렉스 스택에서는 함께 폴딩해야 합니다:** [`figma`](../tools/figma.md)(`2`개 도구, `1,141` 토큰)와 [`blender`](../tools/blender.md)(`26`개 도구, `5,551` 토큰)는 단독으로는 소박해 보이지만, Resolve + LibTV + EditRoom + Blender + Figma를 동시에 연결하면 단일 탐색 마이크로커널 뒤로 폴딩하지 않는 한 첫 턴 오버헤드가 `93,000+` 토큰을 넘어섭니다.

---

## 영상·크리에이티브 MCP 비용이 폭증하는 이유: 1계층 vs 2계층

### 1계층: 초기 스키마 세금 및 캐시 미스 절벽

표준 MCP 클라이언트는 전체 `tools/list` 배열을 시스템 프리픽스에 주입합니다. 많은 팀이 **프롬프트 캐싱(Prompt Caching)**이 이 세금을 상쇄할 것이라 기대하지만, 영상 및 3D 파이프라인에서는 캐시가 끊임없이 무효화됩니다.

- **렌더링 및 RAM 프리뷰 중 5분 TTL 만료:** DaVinci Resolve ProRes 내보내기나 컬러 스코프를 확인하거나 ComfyUI 샘플러·Blender Cycles 렌더링을 6분만 기다려도 프롬프트 캐시 TTL이 만료되어, 다음 한 줄짜리 프롬프트가 다시 **99,331토큰 전체 캐시 쓰기(Cache Write)**를 유발합니다.
- **병렬 서브에이전트 및 호스트 재시작:** 리뷰 서브에이전트를 생성하거나 NLE 브리지를 재시작할 때마다 모든 업스트림 도구 스키마에 대해 콜드 스타트 입력 단가를 다시 지불합니다.
- **주의력 희석 및 클라이언트 상한:** `premiere-pro`(`283`개 도구)나 `libtv`(`70`개 도구)를 그대로 마운트하면 Cursor의 40개 도구 상한을 초과하고 수십 개의 미사용 애니메이션·물리 파라미터로 인해 도구 선택 정확도가 떨어집니다.

### 2계층: 런타임 응답 눈덩이 (`tools/call`)

편집이 시작되면 **2계층**이 청구액을 가파르게 키웁니다. 영상 타임라인과 3D 씬 그래프는 깊게 중첩된 객체 배열 구조입니다.
- 타임라인 조회 도구를 호출하면 소스 파일 경로, 프레임 오프셋, 트랙 인덱스, 트랜지션 메타데이터가 담긴 수백 개의 클립 구조체가 반환됩니다.
- After Effects 컴포지션을 검사하면 레이어 트리, 변환 행렬, 익스프레션, 키프레임 배열이 한꺼번에 덤프됩니다.
- Unity/Unreal 씬 계층이나 ComfyUI 노드 그래프를 나열하면 반복적인 JSON 키가 수십 KB씩 대화 기록에 추가되어, 컨텍스트 컴팩션이 돌기 전까지 **이후 모든 턴마다 반복 재전송**됩니다.

---

## 6대 MCP 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 정직한 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 약 **85%** ([Anthropic 연구](https://www.anthropic.com/research/advanced-tool-use)) | 내장(`defer_loading: true`), 추가 프로세스 0 (독점 사양) | Claude API 및 Claude Code에 종속; Cursor, Codex CLI, Antigravity로 이전 불가; 2계층 응답 압축 없음. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택형 `--shrinkfit` | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`, OAuth) | 초기 스키마 **70%–97%** 절감 | 컴파일된 Rust 코어 + Python (`mcp-compressor==0.40.3`) / TS 바인딩 (Apache-2.0) | 네이티브 Rust/PyO3/napi-rs 바이너리 의존성 필요; 오프라인 비-MCP 세션 과금 분석 및 캐시 붕괴 진단 부재. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 (`stdio`, HTTP/SSE) | BM25 기반 높은 초기 절감; 40/128 상한 우회 | 컴파일된 Go 데몬 + Web UI + macOS 트레이 (MIT) | 데몬 + TPA 격리 승인 절차가 1인 크리에이티브 워크스테이션에는 다소 무거움; 2계층 무손실 JSON 압축 없음. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 워크스페이스 격리 | 모든 MCP 클라이언트 (`stdio`, HTTP/SSE) | 수동 워크스페이스 분할 단위에 따라 상이 | Docker Compose + Node.js + DB + Web GUI (MIT) | 활성화된 `"Video Production"` 워크스페이스 내부 도구는 지연 검색을 병행하지 않는 한 전체 로드; 업스트림 README에 유지보수 지연 명시. |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub 페이로드 **59.1%**; 장황한 JSON **40%–80%+**; MCP 결과 비용 **22.6%** (전체 세션 청구액 **0.71%**) | 무손실 `__terse_dict__` + `__terse_table__` 기반 Python `terse-mcp==0.52.2` 투명 프록시 (MIT) | `tools/list` 스키마를 폴딩하지 않음(`99,331`토큰 기준선이 단독으로는 그대로 유지); 일회성 포맷 프라이머 추가; 1계층 폴딩 도구와 결합 필수. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | 5서버 스택 **99.6%** (`99,331 → 387`); 93도구 데모 **98.62%** | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/턴) + `token-autopsy`; 순수 Python `>=3.11` 표준 라이브러리, 의존성 0, AST 0회 네트워크 (MIT; PyPI `hardfence v1.1.3`) | 현재 `stdio` 전용(Web GUI 미지원, 원격 HTTP/OAuth 프록시 미지원); Python `>=3.11` 필수; 무손실 JSON 재인코딩 대신 `16KB`(`16,384 B`) 하드 잘라내기 적용. |

참고 문서: [Anthropic Tool Search 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 문서](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 문서](https://docs.mcpproxy.app/) · [MetaMCP 문서](https://docs.metamcp.com) · [Terse 저장소](https://github.com/inth3shadows/terse) · [`hardfence` 저장소](https://github.com/mikaozhao-dot/hardfence).

---

## 60초 CLI 자가 진단 및 파이프라인 선택 매트릭스

설정을 수정하기 전에 외부 네트워크 호출 없이 오프라인으로 크리에이티브 워크스테이션을 측정하십시오(DaVinci·PR·AE·Blender 브리지 MCP를 감사할 때는 호스트 앱을 실행해 두어야 합니다).

```bash
# 1. NLE/3D/AIGC 서버별 실시간 첫 턴 스키마 오버헤드 점검
uvx hardfence mcp-audit

# 2. 최근 7일간의 세션 비용 귀속 분석 (캐시 붕괴 vs 2계층 타임라인 덤프)
uvx hardfence autopsy --days 7
```

- **100% Claude Code / Anthropic Messages API 내부에서만 작업하고** 로컬 프로세스 추가를 원치 않는다면 **Anthropic Tool Search(`defer_loading: true`)**를 사용하십시오.
- **여러 IDE에서 로컬 `stdio` NLE 도구와 원격 Streamable HTTP / OAuth 크리에이티브 게이트웨이를 함께 연결한다면** **Atlassian Labs `mcp-compressor`**를 사용하십시오.
- **검증되지 않은 커뮤니티 크리에이티브 MCP를 설치하고 BM25 검색과 도구 중독 공격(TPA) 격리를 원한다면** **`mcpproxy-go`**를 사용하십시오.
- **시각적 Web UI로 `"Video Editing"`과 `"Backend Coding"` 워크스페이스를 분리하고 싶다면** **MetaMCP**를 사용하십시오.
- **긴 편집 작업에서 잘라낼 수 없는 `16KB–50KB` 미만의 클립·키프레임·씬 객체 JSON 배열이 자주 반환된다면** 1계층 폴딩 도구 아래에 **Terse**를 추가하십시오.
- **로컬 `stdio` 크리에이티브 스택(`davinci-resolve`, `libtv`, `comfy-mcp`, `editroom`, `premiere-pro`, `blender`)을 운영하며 `99,331 → 387` 토큰/턴 압축과 오프라인 캐시 붕괴 진단을 원한다면** **`hardfence`(`mcp-diet` + `token-autopsy`)**를 사용하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 DaVinci Resolve, Premiere Pro, After Effects MCP 서버는 토큰을 그렇게 많이 소모하나요?
영상 및 3D 서버는 SMPTE 타임코드, 트랙 인덱스, LUT/CDL 컬러 파라미터, 키프레임, 렌더 코덱 등을 위해 깊게 중첩된 JSON Schema와 방대한 API 표면(`37–283`개 도구)을 노출합니다. [`davinci-resolve`](../tools/davinci-resolve.md)(`37`개 도구, `39,780` tok/턴)의 `timeline`(`6,142` 토큰)이나 [`final-cut-pro`](../tools/final-cut-pro.md)의 `edit`(`4,798` 토큰) 같은 단일 대형 도구는 첫 턴부터 수천 토큰의 안전 지침과 열거형 값을 실어 보냅니다.

### 2. `premiere-pro`의 README에는 도구가 5개라고 적혀 있는데 왜 283개로 측정되었나요?
`hetpatel-11/Adobe_Premiere_Pro_MCP`는 두 가지 모드를 제공합니다. 기본 검색 파사드는 `5`개 메타 도구(`839` raw 토큰)만 노출하지만, `PREMIERE_MCP_TOOLSET=full`을 설정하면 **283개 구체적 도구 전체(`38,042` 토큰)**를 노출합니다. 낮은 스키마 오버헤드를 가정하기 전에 `.mcp.json`이 어느 모드를 전달하는지 반드시 확인하십시오.

### 3. 프롬프트 캐싱(Prompt Caching)이 99,331토큰 워크스테이션 비용을 없애주나요?
아닙니다. Resolve 내보내기, ComfyUI 샘플러, Cycles 렌더링을 6분만 기다려도 표준 5분 캐시 TTL을 넘기게 되어 다음 프롬프트에서 전체 비캐시 쓰기 비용이 다시 발생합니다. 병렬 서브에이전트 생성과 호스트 재시작 역시 동일한 콜드 스타트 페널티를 유발합니다.

### 4. 영상 MCP에서 `hardfence mcp-diet`와 `Terse`를 함께 쓸 수 있나요?
예, 2계층 최적화가 필요할 때 결합할 수 있습니다. `mcp-diet`가 1계층 스키마 비대화를 제거(`99,331 → 387` 토큰/턴)하고 페이지네이션 힌트와 함께 `16KB`(`16,384 B`) 응답 상한을 거는 동안, `Terse`는 `tools/call` 페이로드 내의 반복적인 JSON 객체 배열(`40%–80%+`)을 무손실 압축합니다.

### 5. 단일 도구 상세 분석과 50개 서버 전체 데이터는 어디서 볼 수 있나요?
위 표의 개별 링크—예컨대 [`davinci-resolve`](../tools/davinci-resolve.md), [`libtv`](../tools/libtv.md), [`premiere-pro`](../tools/premiere-pro.md), [`unity`](../tools/unity.md), [`comfy-mcp`](../tools/comfy-mcp.md)—를 따라가거나 [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md) 및 [한국어 벤치마크 색인](../index.md)으로 이동하십시오.

---

## 관련 탐색 링크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](./50-mcp-token-benchmark.md) · [한국어 벤치마크 색인](../index.md) · [브라우저·개발·클라우드 MCP 종합 비교](./dev-cloud-mcp-token-benchmark.md) · [데이터·오피스 MCP 종합 비교](./data-office-mcp-token-benchmark.md)
