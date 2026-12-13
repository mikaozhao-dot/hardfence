[English](../../en/tools/davinci-resolve.md) | [简体中文](../../zh-CN/tools/davinci-resolve.md) | [한국어 벤치마크 색인](../index.md)

# DaVinci Resolve MCP 토큰 벤치마크: 37개 멀티플렉서, 턴당 39,780 토큰, 그리고 정적 압축이 작동을 망가뜨리는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Blackmagic Design의 DaVinci Resolve에 AI 에이전트를 직접 연결하면 포스트 프로덕션 자동화의 수준이 완전히 달라집니다. 일회성 `DaVinciResolveScript` 보일러플레이트를 작성하지 않고도 32개 트랙의 클립 속성을 조회하고, FCPXML 가져오기를 검증하며, Color 페이지 그레이딩을 복사하거나 Fairlight 오디오 매핑을 검사할 수 있습니다. 하지만 토큰 미터기를 열어보면 곧바로 현실적인 비용 장벽에 부딪힙니다. **실제 macOS 편집 워크스테이션 기준, `davinci-resolve` 서버 하나만 연결해도 단 37개 도구로 첫 턴(Turn 1)에 39,780 입력 토큰을 소모합니다.** 도구 당 평균 **1,075 토큰**으로, 50개 MCP 벤치마크 전체에서 도구 당 스키마 밀도가 가장 높은 축에 속합니다.

더 치명적인 함정은 **`davinci-resolve`의 스키마 비대화가 JSON Schema의 `$defs`나 중첩 구조가 아니라, 설명(`description`) 문자열 안에 통째로 집어넣은 방대한 영문 액션 매뉴얼에서 발생한다**는 점입니다. 단순히 설명 텍스트를 잘라내는 정적 압축을 적용하면 모델이 Resolve를 안전하게 조작하는 데 꼭 필요한 `action` 이름과 파라미터 규칙까지 함께 날아가 버립니다.

> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

---

## 측정 출처 및 핵심 지표

- **데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`)
- **증거 참조:** Antigravity 워크스테이션 로컬 MCP 캐시(`~/.gemini/antigravity/mcp/davinci-resolve/*.json`, 캐시된 37개 도구 정의)를 `hardfence`의 결정론적 토큰 추정식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 산출.
- **비대화 진단 태그:** `Verbose prose`(장황한 설명), `Metadata noise`(메타데이터 노이즈), `Tool sprawl`(도구 난립)

| 핵심 지표 | 실측 수치 | 비고 |
| :--- | :---: | :--- |
| **노출 도구 수 (`tool_count`)** | **37개** | 기능 도메인별 액션 멀티플렉서 엔드포인트 37개 |
| **원본 초기 스키마 비용 (`raw_tokens`)** | **39,780 tok/턴** | 캐시 미적중 또는 새 세션 시작 시 매번 시스템 컨텍스트에 주입 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **1,075 tok** | 5개 상주 워크스테이션 서버 중 도구 당 평균 최대 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **3,411 tok/턴** | 원본 대비 `-91.4%` 감소하나, *설명에 내장된 `action` 문서가 유실됨* |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (**`-99.0%`**) |

실제 편집 환경에서 DaVinci Resolve가 단독으로 실행되는 경우는 드뭅니다. 오프라인으로 실측한 **5개 상주 워크스테이션 기준선**(`193`개 도구 합계 = **`99,331` tok/턴** → **`387` tok/턴**, `-99.6%` 폴딩)에서 `davinci-resolve`(`37` / `39,780`)와 `libtv`(`70` / `38,413`) 두 서버가 `chrome-devtools`(`33` / `9,165`), `editroom`(`44` / `8,502`), `gbrain`(`9` / `3,471`)과 함께 전체 콜드 스타트 스키마 부하의 약 79%를 차지합니다. 여기에 로컬 `comfy-mcp`(`39`개 도구 ≈ `19,341` tok/턴)까지 추가하면 클립을 하나도 확인하기 전에 첫 턴 입력이 `118,000` 토큰을 넘어섭니다.

---

## 아키텍처 심층 분석: 설명문에 매뉴얼을 채워 넣은 액션 멀티플렉서

연산마다 개별 엔드포인트를 등록하는 세분화된 CRUD MCP 서버와 달리, `davinci-resolve`는 수백 개의 Resolve Scripting API 호출을 **37개 도메인 멀티플렉서**(`timeline`, `resolve_control`, `media_analysis`, `media_pool`, `timeline_item_color`, `fusion_comp`, `render`, `gallery_stills` 외 29개)로 묶어 노출합니다. 거의 모든 도구가 아래와 같은 동일한 2필드 파라미터 구조를 공유합니다.

```json
{
  "action": "<operation_name>",
  "params": { ... }
}
```

`params`가 타입 제약이 없는 `object | null` 래퍼이기 때문에 JSON Schema 속성 자체에는 구조적 상세 정보가 거의 없습니다. 대신 서버 작성자는 전체 `action` 카탈로그, 반환 객체 형태, Resolve 19.x와 21.x 간 동작 차이 경고, 안전 가드레일까지 모두 각 도구의 `description` 문자열 내부에 직접 기록해 두었습니다.

### `davinci-resolve`에서 가장 무거운 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 정적 압축 후 | 역할 및 스키마 비대화 원인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `timeline` | **6,142** | **96** | **21,677 문자 길이의 초대형 docstring**에 약 55개 이상의 타임라인 동작(트랙 추가/삭제/잠금, `clip_where` 조회, 비파괴 변형 `create_variant_from_ranges` / `ripple_insert`, 스크립트 기반 컷 편집 `get_transcript` / `propose_cuts` / `apply_cuts`, XML/AAF/FCPXML/DRP 가져오기 `import_timeline_checked`, Fairlight 오디오 프로브 `safe_set_audio_properties`, SMPTE 프레임레이트 경고)을 모두 수록 |
| 2 | `resolve_control` | **3,342** | **88** | 앱 라이프사이클 제어(`launch(headless?)`, `runtime_mode`, `get_version`), 백그라운드 `job_status` 폴링, `api_truth` 버전별 동작 조회 및 UI 페이지 전환 |
| 3 | `media_analysis` | **3,036** | **94** | 프로젝트 범위 미디어 분석, 비전/전사 한도 제어(`get_caps`, `set_caps_preset`, `get_ai_governance`), 배치 슬라이스 작업(`start_batch_job`, `run_batch_job_slice`), `commit_vision`, 지각 계층(`strata_run`, `take_diff`, `cut_candidates`) 및 스토리 비트(`plan_story_beats`) |
| 4 | `media_pool` | **2,605** | **94** | 미디어 풀 폴더 계층 관리, Resolve 21.1 네이티브 멀티캠 생성(`create_multicam_clip`), 최대 32트랙 타임라인 생성(`create_timeline_from_clips`), 폴더 삭제 및 보호 래퍼(`safe_*` / `*_checked`) |
| 5 | `timeline_item_color` | **2,242** | **98** | Color 페이지 그레이딩(`grade_evidence_base`, `safe_set_cdl`, `safe_copy_grade`, `safe_apply_drx`, `apply_trace_plan`, `safe_export_lut`), Magic Mask v2 HITL(`create_magic_mask`), 컬러 그룹 및 1-based `NodeIndex` / 0-based `item_index` 인덱스 경고 |

*(차상위 그룹 역시 무겁습니다: `fusion_comp` 원본 `1,899` / 압축 후 `88`, `render` `1,838` / `93`, `timeline_frame` `1,649` / `99`, `timeline_item` `1,623` / `98`, `media_pool_item` `1,510` / `86`.)*

### 정적 압축의 역설: `39,780 → 3,411` 축소가 왜 실사용을 망가뜨리는가

정적 스키마 압축기는 `davinci-resolve`를 **91.4%**(`39,780 → 3,411` 토큰, `timeline`은 `6,142`에서 `96` 토큰)까지 줄여줍니다. **하지만 이 수치만 믿고 그대로 적용해서는 안 됩니다.** 정적 압축기가 `description` 문자열을 약 120 문자 수준으로 잘라내면 `timeline`은 유효한 `action` 이름 목록이 전혀 없는 `{action: string, params: object}` 껍데기만 남게 됩니다. 결국 에이전트는 액션 이름을 추측하거나 에러를 확인하기 위해 추가 턴을 소모해야 합니다.

반면 지연 BM25 폴딩(`hardfence mcp-diet`)은 37개 도구 전체를 **387 토큰**짜리 2-도구 마이크로커널(`mcp_discover` + `mcp_invoke`) 뒤에 감춰둡니다. 에이전트가 실제로 타임라인을 편집해야 할 때만 `mcp_discover`가 **잘리지 않은 원본 `timeline` 스키마**를 온디맨드로 불러오며, 서버 자체가 제공하는 `timeline(action="action_help", params={"name": "<action>"})`을 통해 상세 파라미터 도움말과 실행 예시까지 참조할 수 있어 초기 비용을 99.0% 줄이면서도 모델의 작업 정확도를 훼손하지 않습니다.

---

## 2계층 비용 구조 분석 및 실제 Resolve 워크플로우 장애 유형

### Layer 1: 초기 스키마 비용과 5분 프롬프트 캐시 붕괴

Anthropic이나 OpenAI의 Prompt Caching을 활성화하더라도 대화형 DaVinci Resolve 세션에서는 캐시 지역성이 빈번하게 깨집니다.

1. **Deliver 렌더링 및 AI 작업 중 TTL 만료:** 표준 프롬프트 캐시는 비활성 상태가 **5분**을 넘기면 만료됩니다. ProRes Deliver 내보내기를 기다리거나 `transcribe_audio`, `detect_scene_cuts` 실행이 완료되기를 기다리다 보면 5분을 넘기기 일쑤이며, 그다음 한 줄짜리 수정 요청에서 `39,780` 토큰(또는 5개 상주 서버 합계 `99,331` 토큰) 전체에 대한 캐시 쓰기 비용이 다시 청구됩니다.
2. **호스트 재시작 및 헤드리스 모드 전환:** Resolve가 멈춘 뒤 재시작하거나 `resolve_control` 모드를 전환하면 브리지가 재초기화되며, 도구 등록 순서가 조금만 바뀌어도 프리픽스 해시가 즉시 무효화됩니다.
3. **서브에이전트 생성 비용 증폭:** 자막이나 렌더 프리셋 검사를 위해 워커 서브에이전트를 생성할 때마다 서브에이전트마다 `39,780` 토큰의 콜드 스타트 비용이 반복 발생합니다.

### Layer 2: 런타임 `tools/call` 페이로드 눈덩이 효과와 API 특이 동작

에이전트가 도구를 호출하기 시작하면 Resolve의 상태 덤프와 API 제약이 대화 이력을 급격히 부풀립니다.

- **Base64 및 DRX 응답 인라인 포함:** `gallery_stills.grab_and_export`는 스키마 문서에 명시된 대로 파일 데이터(`DRX` 텍스트 및 `base64` 이미지)를 응답 본문에 직접 인라인할 수 있으며, 재생 중에는 `PLAYBACK_ACTIVE` 오류를 반환하며 실행을 거부합니다.
- **거대한 타임라인 및 전사 배열 재전송:** `timeline.get_items`, `timeline.probe_timeline_structure`, `timeline.get_transcript`, `folder.get_clips`는 클립 범위, 마커 메타데이터, 단어 단위 타임스탬프 배열을 대량으로 반환하며 이후 모든 턴에서 반복 재생됩니다.
- **재시도 루프를 유발하는 Resolve API의 조용한 제약:** `timeline.safe_set_audio_properties`는 Resolve 스크립팅 API가 Volume, Pan, EQ 쓰기를 조용히 무시(`known_limitation` 반환)한다고 경고하며, `timeline.probe_timeline_structure`는 WAV 오디오를 먼저 가져오면 프로젝트 가져오기 프레임레이트가 타임라인 fps와 어긋난 상태로 고정될 수 있음을 경고합니다. 또한 `timeline_item_color.create_magic_mask`는 수동 UI 클릭이 필요한 `needs_hitl`을 반환합니다. 이러한 제약을 모델이 오해할 때마다 무거운 스키마와 히스토리를 안고 여러 턴의 디버깅 루프를 돌게 됩니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

로컬 NLE 브리지와 원격 SaaS 워크플로우의 모든 제약을 단 하나의 도구가 해결할 수는 없습니다. 다음은 실제로 검증되고 문서화된 6가지 솔루션의 공정한 비교입니다.

| 솔루션 | 주요 타깃 계층 | 전송 방식 및 런타임 | 실측 / 공개 보고 효과 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | 관리형 API / `mcp_toolset` (로컬 프록시 없음) | 초기 스키마 **~85%** 절감 ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | 로컬 프록시 프로세스 불필요; 서버 측 프롬프트 캐시 프리픽스 경계 보존 | Anthropic API 및 Claude Code 전용 (Cursor, Codex CLI, Antigravity 미지원); Layer 2 응답 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + 선택적 Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | 초기 스키마 **70%–97%** 절감; `--shrinkfit`로 `20,000` 문자 초과 응답 복구 축약 | 원격 HTTP/SSE/OAuth 지원; `low`/`medium`/`high`/`max` 압축 단계 조절 및 복구 가능한 `--shrinkfit` | 컴파일된 Rust/PyO3/napi-rs 네이티브 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 기능 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 | `stdio`, `streamable-http`, `sse` (Go 데몬 + Web UI) | BM25 기반 높은 초기 절감; 클라이언트 40/128개 도구 한도 우회 | Tool Poisoning Attack(TPA) 격리 및 Snyk/Semgrep/Trivy SARIF 보안 스캔; stdio + HTTP/SSE 통합 | 상주 데몬, Web UI, 격리 승인 절차가 1인 편집 환경에는 무거울 수 있음; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (워크스페이스 격리) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | 수동 워크스페이스 분할 단위에 따라 달라짐 | 깔끔한 Web GUI로 작업 영역 분리(예: Resolve 편집 vs 코딩) 및 도구별 토글 제공 | 무거운 Docker/Node.js + DB 스택 필요; 활성 워크스페이스 내부에서는 턴별 자동 BM25 폴딩 미지원; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` 전용 (Python `terse-mcp`) | GitHub API 페이로드 **59.1%**, 장황한 JSON **40%–80%+**, MCP 결과 비용 **22.6%** 절감 | `__terse_dict__` + `__terse_table__` 무손실 왕복 직렬화로 클립/마커 필드를 100% 보존 | **초기 `tools/list` 스키마를 폴딩하지 않음** (Layer 1 폴딩기와 병행하지 않으면 `39,780` tok/턴이 그대로 남음) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | `stdio` 전용 (순수 Python `>=3.11` 표준 라이브러리, 의존성 0) | Resolve **99.0%** 절감 (`39,780 → 387`); 5개 상주 서버 **99.6%** 절감 (`99,331 → 387`) | 외부 의존성 0개 및 AST 검증 네트워크 호출 0건; `<0.2ms` BM25 폴딩 + `token-autopsy` 캐시 포렌식 | **`stdio` 전용** (Web UI, Streamable HTTP, OAuth 미지원); Python `>=3.11` 필수; Terse식 무손실 재인코딩 대신 `16KB` 하드 트렁케이션 적용 |

*엔지니어링 팁:* `davinci-resolve`의 `timeline.get_items`와 `media_analysis`는 조밀하고 반복적인 배열을 반환하므로, **Layer 1 폴딩기(`mcp-diet` 또는 `mcp-compressor`) 아래에 `Terse`를 겹쳐 구성**하면 초기 비용을 `387` 토큰으로 묶어두면서도 거대한 타임라인 JSON 응답을 무손실로 압축할 수 있습니다.

---

## 60초 로컬 자가 진단 및 시나리오별 선택 가이드

### 60초 만에 오프라인으로 Resolve 구성 측정하기

로컬에서 DaVinci Resolve를 실행해 MCP 브리지가 `tools/list`에 응답할 수 있는 상태에서 아래의 읽기 전용 명령(외부 네트워크 호출 `0`건)을 실행해 보세요.

```bash
# 1. 서버별·도구별 콜드 스타트 tools/list 토큰 오버헤드 측정
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 소모 원인 분류 (캐시 붕괴 vs Layer 2 대용량 응답)
uvx hardfence autopsy --days 7

# 3. 선택 사항: .mcp.json 내 로컬 stdio 서버를 387 tok/턴으로 폴딩
uvx hardfence mcp-diet enable --config .mcp.json
```

### 시나리오별 선택 가이드

- **Claude Code / Anthropic API 전용 환경에서 별도 미들웨어를 원치 않는 경우:** `davinci-resolve` 및 보조 크리에이티브 서버에 `defer_loading: true`를 활성화하세요.
- **로컬 Resolve와 원격 HTTP/OAuth 팀 서버를 함께 쓰는 경우:** **Atlassian Labs `mcp-compressor`**(`--shrinkfit` 활성화)를 사용하세요.
- **신뢰할 수 없는 커뮤니티 MCP 플러그인을 Resolve와 함께 연결하는 경우:** BM25 폴딩과 TPA 격리를 제공하는 **`mcpproxy-go`**가 적합합니다.
- **30턴 이상 `timeline.get_items` 및 전사 데이터를 반복 조회하는 경우:** Layer 1 폴딩기 아래에 **`Terse`**를 결합하거나, 전체 타임라인 덤프 대신 `clip_where` 필터 조회를 활용하세요.
- **Cursor, Claude Code, Codex를 함께 쓰는 로컬 워크스테이션에서 의존성 없는 `stdio` 폴딩과 캐시 붕괴 진단이 필요한 경우:** **`hardfence`(`mcp-diet` + `token-autopsy`)**를 선택하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. `davinci-resolve`는 도구가 37개뿐인데 왜 39,780 토큰(도구 당 평균 1,075)이나 소비하나요?
37개 도구 전체가 `{action, params}` 형태의 액션 멀티플렉서로 구성되어, 약 55개 이상의 하위 명령, 파라미터 계약, 버전별 주의사항, 안전 가드레일을 긴 영문 `description` 텍스트에 담아두었기 때문입니다. `timeline` 하나만 해도 `21,677` 문자(`6,142` 토큰)에 달하며, 가장 무거운 상위 5개 도구가 전체 `39,780` 원본 토큰 중 `17,367` 토큰을 차지합니다.

### 2. 정적 스키마 압축만으로 `davinci-resolve`가 39,780에서 3,411 토큰(-91.4%)으로 줄어드는데 그냥 쓰면 안 되나요?
정적 압축은 `davinci-resolve`가 유효한 `action` 이름과 `params` 키를 기록해 둔 `description` 블록을 잘라내 버립니다. 반면 지연 BM25 탐색(`mcp_discover` 또는 `get_tool_schema`)은 평소에는 `387` 토큰만 유지하다가, 실제로 편집이나 컬러 그레이딩을 수행할 때만 `timeline` 또는 `timeline_item_color`의 잘리지 않은 전체 docstring을 불러옵니다.

### 3. Prompt Caching을 켰는데도 DaVinci Resolve 세션에서 토큰 한도가 금방 소진되는 이유는 무엇인가요?
장시간 Deliver 렌더링, `transcribe_audio` 배치 처리, 수동 Color 페이지 색보정 작업은 5분 Prompt Cache TTL을 자주 초과합니다. 캐시가 만료되거나 Resolve가 재시작되어 도구 상태가 바뀌면, 다음 프롬프트에서 `39,780` 토큰(5개 상주 워크스테이션 서버 전체로는 `99,331` 토큰)에 대한 캐시 쓰기 비용이 다시 청구됩니다.

### 4. `hardfence mcp-diet`가 Base64 스틸 내보내기나 초대형 `get_transcript` 덤프의 컨텍스트 폭주를 막아주나요?
네. `mcp-diet`는 과도하게 큰 `tools/call` 결과에 대해 페이지네이션 힌트를 포함한 결정론적 `16KB`(`16,384 B`) 트렁케이션 상한선을 적용합니다. 다만 `16KB–50KB` 구간의 중간 크기 타임라인 배열을 100% 무손실 JSON으로 유지해야 한다면 **Terse**를 함께 조합하거나, 스틸 이미지를 Base64 인라인 대신 `folder_path` 파일 경로로 내보내도록 호출하세요.

---

## 관련 벤치마크 및 탐색

- **전체 마스터 총표:** [50개 MCP 도구 토큰 벤치마크](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 벤치마크:** [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 NLE · 크리에이티브 벤치마크:** [EditRoom MCP](../tools/editroom.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md)
- **전체 색인:** [한국어 벤치마크 색인](../index.md)
