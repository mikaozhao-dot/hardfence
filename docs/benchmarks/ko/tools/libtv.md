[English](../../en/tools/libtv.md) | [简体中文](../../zh-CN/tools/libtv.md) | [한국어 벤치마크 색인](../index.md)

# LibTV MCP 토큰 벤치마크: 70개 캔버스 도구, 턴당 38,413 토큰, 그리고 `$defs`/`oneOf` 스키마가 정적 압축에 버티는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


AI 에이전트를 LibTV에 연결하면 대본 작성, 음성 합성, 스토리보드 노드 연결, 영상 생성, 타임라인 내보내기에 이르는 멀티 샷 비디오 제작 파이프라인이 하나의 프로그래밍 가능한 캔버스로 통합됩니다. 하지만 실제 크리에이티브 워크스테이션에서 **`libtv`는 70개의 개별 도구를 노출하며 매 첫 턴(Turn 1)마다 38,413 입력 토큰을 소모합니다** (도구 당 평균 `549` 토큰).

`libtv`가 `davinci-resolve`(`39,780` 원본 토큰)와 아키텍처적으로 극명하게 다른 지점은 **정적 스키마 압축이 얼마나 처참하게 무력화되는가**입니다. `davinci-resolve`는 docstring을 제거하면 `91.4%`가 줄어드는 반면, **`libtv`는 정적 스키마 압축 후에도 23,787 토큰으로 버티며 고작 `-38.1%`만 절감됩니다. 여전히 `hardfence`의 `387` 토큰 폴딩 마이크로커널보다 `61배`나 큽니다.** 비대화의 원인이 설명문이 아니라 구조 자체에 있기 때문입니다. Pydantic이 생성한 엄격한 `$defs` 블록, `oneOf` 연산 판별자, `sha256` 리비전 정규식, 다중 옵션 폼 계약이 JSON Schema 내부에 직접 박혀 있습니다.

> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

---

## 측정 출처 및 핵심 지표

- **데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`)
- **증거 참조:** Antigravity 워크스테이션 로컬 MCP 캐시(`~/.gemini/antigravity-ide/mcp/libtv_libtv/*.json`, 캐시된 70개 도구 정의)를 `hardfence`의 결정론적 토큰 추정식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 산출.
- **비대화 진단 태그:** `Verbose prose`(장황한 설명), `Deep schemas`(깊은 스키마), `Redundant enums`(중복 열거형)

| 핵심 지표 | 실측 수치 | 비고 |
| :--- | :---: | :--- |
| **노출 도구 수 (`tool_count`)** | **70개** | 스토리보드, 노드 그래프, 보이스, 에이전트, 내보내기 전체 노출 |
| **원본 초기 스키마 비용 (`raw_tokens`)** | **38,413 tok/턴** | 5개 상주 워크스테이션 서버 중 2번째로 무거운 서버 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **549 tok** | 중첩된 `$defs`와 그래프 변경 계약에 의해 상승 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **23,787 tok/턴** | 단 **`-38.1%`** 감소—구조적 JSON Schema가 압축에 저항 |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (**`-99.0%`**) |

오프라인으로 측정한 **5개 상주 워크스테이션 기준선**(`193`개 도구 합계 = **`99,331` tok/턴** → **`387` tok/턴**, `-99.6%` 폴딩)에서 `libtv`(`70` / `38,413`)와 `davinci-resolve`(`37` / `39,780`)는 `chrome-devtools`(`33` / `9,165`), `editroom`(`44` / `8,502`), `gbrain`(`9` / `3,471`)과 함께 콜드 스타트 예산의 거의 5분의 4를 차지합니다. 여기에 로컬 `comfy-mcp`(`39`개 도구 ≈ `19,341` tok/턴)까지 더하면 6개 서버 합계 `232`개 도구로 첫 턴부터 `118,000` 토큰을 돌파합니다.

---

## 아키텍처 심층 분석: 캔버스 그래프, `$defs`, 그리고 장기 비동기 오케스트레이션

로직을 텍스트 설명문에 숨기는 멀티플렉서 서버와 달리, `libtv`는 다섯 개 기능 계층에 걸쳐 **70개의 강타입 Pydantic 스타일 JSON Schema 도구**를 노출합니다.

1. **프로젝트 · 스크립트 · 연속성 (`create_project`, `create_script_v2`, `write_screenplay`, `check_continuity`, `read_project_context`)**
2. **캔버스 노드 그래프 및 엣지 연결 (`create_node`, `update_node`, `delete_node`, `read_node`, `manage_group`, `apply_asset_to_canvas`)**
3. **모델 탐색 · 보이스 · 생성 (`search_models`, `get_model`, `generate_video`, `generation_submit`, `design_voice`, `synthesize_speech`)**
4. **헤드리스 에이전트 제어 및 대화형 카드 (`run_agent`, `get_agent_status`, `steer_agent_run`, `ask_followup_questions`, `answer_agent_questions`)**
5. **타임라인 조립 및 영속 전달 (`apply_timeline_edit`, `export_readiness`, `export_video`, `prepare_project_delivery`)**

`libtv`는 그래프 변경과 미디어 작업을 스키마 내부에서 직접 검증하기 때문에—`$defs`, `oneOf` 변형, `minLength`/`maxLength` 제약, 그리고 `expectedRevision`과 `idempotencyKey`를 위한 `sha256-[a-f0-9]{64}` 정규식을 사용—설명을 지워도 핵심 부피가 거의 줄지 않습니다.

### `libtv`에서 가장 무거운 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 정적 압축 후 | 역할 및 구조적 비대화 요인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `ask_followup_questions` | **2,049** | **1,466** | 대화형 구조화 폼 카드 렌더링(최대 3개 질문, 시각 프리뷰, 음성 샘플, 건너뛰기/새로고침 보조 액션, 12개 후보를 포함한 `skill_template_selection`). 엄격한 길이 제한이 걸린 **6개의 중첩 `$defs`**(`FollowupAction`, `FollowupContext`, `FollowupFieldInput`, `FollowupOption`, `SecondaryAction`, `SkillTemplateIdentity`)를 정의하며 압축 후에도 `1,466` 토큰 유지 |
| 2 | `export_video` | **1,994** | **1,306** | **5개의 중첩 `$defs`**(`ExportAudioTrack`, `ExportClip`, `ExportTransition`, `SubtitleCue`, `SubtitleTrack`), 밀리초 정규화, `>=0.2s` 트랜지션 최소 길이 및 `0.01s` ASS 자막 큐 검증을 사용하는 멱등적 합성/내보내기 작업 제출(`clips`, `audio_tracks`, `subtitles`, `reuse_clip_node_key`, `resume_task_id`) |
| 3 | `update_node` | **1,740** | **693** | `expectedRevision`, `idempotencyKey`, `run=true` 영속 실행으로 보호되는 노드 파라미터·표시 이름·콘텐츠 및 **방향성 캔버스 그래프 엣지**(`leftAdd`, `leftEnsure`, `leftRemove`, `rightAdd`, `rightEnsure`, `rightRemove`)의 원자적 변경 |
| 4 | `create_node` | **1,609** | **618** | 캔버스 노드, 좌/우 참조 엣지, 상위 그룹 좌표(`x`/`y`, `nodeType`, `model`, `params`, `idempotencyKey`, `run`) 생성; `inputContract` 충족을 위해 사전 `search_models` + `get_model` 호출 필수 |
| 5 | `generate_video` | **1,385** | **689** | `startFrameNode`, `endFrameNode`, `referenceAudioNodes`, `referenceImageNodes`, `referenceVideoNodes` 및 `{{Node <nodeId>}}` 프롬프트 보간을 지원하는 비디오 생성 검증(`run=false`) 또는 실행(`run=true`) |

*(상위 5개 바로 뒤에도 무거운 스키마가 이어집니다: `prepare_project_delivery` 원본 `1,343` / 압축 후 `950`, `run_agent` `1,318` / `881`, `export_readiness` `1,187` / `866`, `apply_timeline_edit` `1,166` / `1,046`—특히 `apply_timeline_edit`은 10개의 서로 다른 `oneOf` 클립 편집 스키마를 담아 정적 압축으로 고작 120 토큰만 줄어듭니다!)*

---

## 2계층 비용 구조 분석: 생성 전후로 모두 토큰을 소모하는 구조

### Layer 1: 왜 구조적 `$defs`에는 정적 압축이 아니라 폴딩이 필요한가

`minify_tool_schema()`를 실행한 뒤에도 `libtv`의 70개 도구는 매 턴 **23,787 토큰**(200k 컨텍스트 윈도우의 `~12%`)을 점유합니다. `ask_followup_questions`(압축 후 `1,466`), `export_video`(압축 후 `1,306`), `apply_timeline_edit`(압축 후 `1,046`), `prepare_project_delivery`(압축 후 `950`)가 깊은 `$defs`와 `oneOf` 검증 트리를 그대로 유지하기 때문입니다. 의도당 상위 4개 스키마만 호출하는 지연 BM25 폴딩(`hardfence mcp-diet`)만이 첫 턴을 `38,413`에서 **`387` 토큰(`-99.0%`)**으로 접을 수 있으며, `mcp_discover`로 필요할 때 완전한 `$defs` 구조를 반환하므로 `expectedRevision`이나 `ExportClip` 검증이 깨지지 않습니다.

게다가 데스크톱 NLE와 마찬가지로 **AIGC 대기 시간 동안 5분 Prompt Caching TTL이 무너집니다**. 멀티 샷 `generate_video` 배치나 `run_agent` 실행을 5–8분 기다리면 프리픽스 캐시가 만료되어, 다음 상태 확인 요청에서 `38,413` 토큰(5개 상주 서버 환경에서는 `99,331` 토큰)에 대한 캐시 쓰기 비용이 다시 부과됩니다.

### Layer 2: 단일 쓰기 락 폴링과 그래프 투영 덤프의 눈덩이 효과

`libtv`의 런타임 아키텍처는 세 가지 루프를 통해 Layer 2 `tools/call` 이력 증가를 가속합니다.

1. **단일 쓰기 락 및 장기 작업 폴링:** `run_agent`가 헤드리스로 실행되며 캔버스의 단일 쓰기 락(single-writer lock)을 잡기 때문에, 호출자는 `get_agent_status`, `task_status`, `get_web_operation_status`(영속 작업 ID와 `cop_` 캔버스 쓰기 영수증 대조)를 반복 폴링해야 하며 매 폴링 페이로드가 대화 이력에 누적됩니다.
2. **전체 캔버스 투영 덤프:** `read_project`나 `get_project_snapshot`을 호출하면 노드 그래프, 방향성 엣지 목록, 그룹 레이아웃, 리비전 해시, 저장된 미디어 URL이 통째로 반환됩니다. 그래프 수정 후 스냅샷을 재조회할 때마다 수 킬로바이트의 반복적인 노드 JSON이 남은 모든 턴에서 재전송됩니다.
3. **계약 조회 및 전달 번들:** `create_node` 전에 필수인 `search_models` + `get_model`(`inputContract` 탐색), 최대 12개 템플릿 후보를 담는 `ask_followup_questions`, 최대 100개 항목과 `1 MiB` UTF-8 텍스트 한도를 허용하는 `prepare_project_delivery`가 세션 중반에 거대한 구조화 응답을 쌓습니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주요 타깃 계층 | 전송 방식 및 런타임 | 실측 / 공개 보고 효과 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | 관리형 API / `mcp_toolset` (로컬 프록시 없음) | 초기 스키마 **~85%** 절감 ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | 로컬 프록시 설정 불필요; 서버 측 프롬프트 캐시 경계 보존 | Anthropic API 및 Claude Code에 종속 (Cursor, Codex CLI, Antigravity 미지원); Layer 2 캔버스/폴링 덤프 미축소 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + 선택적 Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | 초기 스키마 **70%–97%** 절감; `--shrinkfit`로 `20,000` 문자 초과 응답 복구 축약 | 원격 MCP 엔드포인트가 Streamable HTTP/SSE + OAuth로 동작할 때 이상적; 복구 가능한 `--shrinkfit` | 컴파일된 Rust/PyO3/napi-rs 네이티브 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 | `stdio`, `streamable-http`, `sse` (Go 데몬 + Web UI) | BM25 기반 높은 초기 절감; Cursor 40개 및 OpenAI 128개 도구 한도 우회 | Cursor의 40개 도구 상한 우회(`libtv` 단독으로만 **70**개 도구!); TPA 격리 및 SARIF 스캔 | 데몬 + Web UI + 격리 승인이 1인 크리에이터에게는 운영 부담이 될 수 있음; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (워크스페이스 격리) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | 수동 워크스페이스 분할 단위에 따라 달라짐 | 스토리보드/AIGC 워크스페이스와 코딩 워크스페이스를 분리하는 깔끔한 Web GUI | 무거운 Docker/Node.js + DB 스택 필요; 활성 워크스페이스 내에서는 **70**개 `libtv` 도구(`38,413` tok)가 여전히 전체 로드됨; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` 전용 (Python `terse-mcp`) | GitHub API 페이로드 **59.1%**, 장황한 JSON **40%–80%+**, MCP 결과 비용 **22.6%** 절감 | `__terse_dict__` + `__terse_table__` 무손실 직렬화로 반복적인 `get_project_snapshot` / `search_models` 노드 배열 축소 | **초기 `tools/list` 스키마 미폴딩** (Layer 1 폴딩기 아래에 겹치지 않으면 `38,413` tok/턴 유지) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | `stdio` 전용 (순수 Python `>=3.11` 표준 라이브러리, 의존성 0) | LibTV **99.0%** 절감 (`70`개 도구, `38,413 → 387`); 5개 상주 서버 **99.6%** (`99,331 → 387`) | 외부 의존성 0개 및 AST 검증 네트워크 호출 0건; `<0.2ms` BM25 폴딩 + `token-autopsy` 캐시 포렌식 | **`stdio` 전용** (`stdio` 브리지 없이 원격 HTTP/SSE로 LibTV에 연결할 경우 `mcp-compressor` 또는 `mcpproxy-go` 사용); Python `>=3.11`; 무손실 Terse 재인코딩 대신 `16KB` 하드 트렁케이션 |

*Cursor 40개 도구 상한 참고:* `libtv`는 단독으로 **70개 도구**를 노출하므로 다른 서버를 하나만 함께 붙여도 클라이언트 도구 수 제한(예: Cursor의 40개 도구 임계치)을 쉽게 초과합니다. `libtv`를 폴딩 프록시(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) 뒤에 두면 노출 도구가 2–5개 메타 도구로 줄어듭니다.

---

## 60초 로컬 자가 진단 및 시나리오별 선택 가이드

### 오프라인으로 LibTV 및 다중 서버 점유율 측정하기

```bash
# 1. 서버별 tools/list 오버헤드 및 가장 무거운 스키마 상위 목록 점검
uvx hardfence mcp-audit

# 2. 영상 생성 중 5분 캐시 TTL 붕괴와 스냅샷 덤프 중 어느 쪽 피해가 더 큰지 확인
uvx hardfence autopsy --days 7

# 3. .mcp.json 내 로컬 stdio 서버를 387 tok/턴으로 폴딩
uvx hardfence mcp-diet enable --config .mcp.json
```

### 시나리오별 선택 가이드

- **LibTV를 원격 Streamable HTTP / SSE / OAuth로 연결하는 경우:** **Atlassian Labs `mcp-compressor`** 또는 **`mcpproxy-go`**를 선택하세요 (`hardfence`는 현재 `stdio` 전송만 프록시합니다).
- **순수 Claude Code / Anthropic API 워크플로우:** 로컬 프록시 프로세스를 두지 않으려면 `libtv`에 `defer_loading: true`를 설정하세요.
- **긴 스토리보드 세션에서 `get_project_snapshot` / `search_models` JSON 배열을 자주 조회하는 경우:** Layer 1 폴딩 프록시 아래에 **`Terse`**를 겹쳐 노드 그래프 목록을 무손실 압축하세요.
- **Cursor / Claude Code / Codex에서 로컬 `stdio` 크리에이티브 스택(LibTV + DaVinci Resolve + EditRoom)을 운영하는 경우:** 외부 의존성 없이 193개 상주 도구를 `99,331`에서 `387` tok/턴(`-99.6%`)으로 접어주는 **`hardfence`**를 사용하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 정적 스키마 압축으로는 `libtv`가 38,413에서 23,787 토큰(-38.1%)까지만 줄어드나요?
`libtv`는 설명문뿐만 아니라 JSON Schema의 `$defs`(`FollowupFieldInput`, `ExportClip`, `SubtitleCue`), `oneOf` 판별자(`apply_timeline_edit`), 열거형 목록, `sha256` 리비전 정규식 안에 도메인 규칙을 구조적으로 인코딩해 두었기 때문입니다. 정적 압축은 구조 필드를 보존하므로 `38,413` 원본 토큰을 압축 후 `23,787` 토큰으로 줄이는 데 그치며, `-99.0%` 절감을 위해서는 BM25 지연 폴딩(`387` tok/턴)이 필요합니다.

### 2. `libtv`를 `mcp_discover` + `mcp_invoke`로 폴딩하면 `expectedRevision`이나 `$defs` 검증이 깨지지 않나요?
깨지지 않습니다. 에이전트가 `"export video"`나 `"update canvas node"`로 `mcp_discover`를 질의하면 `mcp-diet`가 매 턴 70개 도구를 모두 사전 로딩하는 대신 상위 일치 도구의 완전한 스키마(중첩 `$defs`와 `idempotencyKey` 정규식 포함)를 반환합니다.

### 3. 모델이 `get_agent_status`만 호출하는데도 멀티 샷 LibTV 세션에서 토큰이 빠르게 소진되는 이유는 무엇인가요?
두 가지 메커니즘이 겹치기 때문입니다. `run_agent`나 `generate_video` 렌더링 대기가 5분을 넘기면 업스트림 Prompt Cache가 만료되어 `38,413` 스키마 토큰(5개 상주 서버 기준 `99,331` 토큰)이 다시 청구되며, 동시에 반복 호출된 `read_project` / `get_project_snapshot` 및 상태 폴링 JSON 페이로드가 이후 모든 턴에서 계속 재전송됩니다.

### 4. `read_project`나 `prepare_project_delivery` 응답이 `hardfence`의 `16KB` 한도를 초과하면 어떻게 되나요?
`hardfence mcp-diet`는 `16KB`(`16,384 B`) 지점에서 결정론적으로 출력을 절단하고 페이지네이션 및 범위 축소 안내(예: 전체 캔버스 덤프 대신 `read_node`로 단일 노드만 조회)를 제공합니다. `16KB` 이상의 전체 캔버스 JSON을 무손실로 압축해 유지해야 한다면 Layer 1 폴딩기에 **Terse** 또는 Atlassian `mcp-compressor --shrinkfit`을 조합하세요.

---

## 관련 벤치마크 및 탐색

- **전체 마스터 총표:** [50개 MCP 도구 토큰 벤치마크](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 벤치마크:** [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 크리에이티브 · AIGC 벤치마크:** [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **전체 색인:** [한국어 벤치마크 색인](../index.md)
