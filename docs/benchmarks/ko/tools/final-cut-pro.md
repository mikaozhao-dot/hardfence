[English](../../en/tools/final-cut-pro.md) | [简体中文](../../zh-CN/tools/final-cut-pro.md) | [한국어 벤치마크 색인](../index.md) | [비디오·크리에이티브 MCP 총집](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Final Cut Pro MCP (`fcp-mcp-server`) 토큰 벤치마크: 15개 통합 도구로 줄였는데도 9,171 토큰을 소모하는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). 아래 수치는 모두 재현 가능한 로컬 `tools/list` 프로빙에서 측정되었으며, Anthropic Tool Search(`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, **Terse**를 포함한 6개 대안 모두 실제 강점과 한계를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 제약(현재 `stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 프록시 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 숨김없이 공개하며, 모든 수치는 `uvx hardfence mcp-audit`로 오프라인 재현할 수 있습니다.

macOS 환경에서 **Final Cut Pro MCP (`fcp-mcp-server`)**는 Adobe 계열의 불안정한 CEP 패널 브리지 대신 디스크의 FCPXML 및 `.fcpxmld` 번들을 직접 읽고 쓰는 파일 우선(File-First) 방식을 채택했고, 수십 가지 편집 작업을 **15개의 액션 라우팅 도구**로 깔끔하게 통합했습니다. 하지만 겉보기의 간결함과 달리 로컬 실시간 프로빙 결과 **턴 당 9,171 원본 토큰**(도구 당 평균 **611 tok**)이 측정되었으며, 그 절반 이상이 단 하나의 도구 안에 몰려 있습니다.

---

## 데이터 출처 경계 및 핵심 실측 지표

**데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`) — 로컬 `stdio` 프로브(`mcp_probe.probe_server`로 `uvx fcp-mcp-server` 실행)를 통해 수집하고 `hardfence`의 결정론적 토큰 추정 공식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 계산했습니다.

| 측정 항목 | 실측 수치 | 설명 및 검증 경계 |
| :--- | :---: | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` 실시간 프로세스 `tools/list` 캡처 |
| **검증 근거 (`evidence_ref`)** | `uvx fcp-mcp-server` | `fcp-mcp-server` PyPI `stdio` 서버 |
| **노출 도구 수** | **15개** | 거친 단위의 액션 라우팅 멀티플렉서 설계 |
| **원본 스키마 비용 / 턴** | **9,171 tok/턴** | 단일 도구 `edit`이 **4,798** tok(`52.3%`) 차지 |
| **도구 당 평균 토큰** | **611 tok** | `libtv`(549)나 `after-effects`(390)보다 높은 도구 당 평균치 |
| **압축 후 스키마 (`minified`)** | **6,762 tok** (`-26.3%`) | `edit`은 `4,798 → 4,596`(-4.2%)만 축소 |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | 유휴 턴-1 스키마를 `mcp_discover` + `mcp_invoke`로 폴딩 |
| **초기 스키마 절감률** | **95.8%** (`절감 8,784` tok) | `9,171 → 387` tok/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Redundant enums` | `edit` 내부 중첩 `allOf` / `if-then` 조건 스키마 중복 |

단독으로 보면 `9,171` 토큰은 [Premiere Pro MCP](../tools/premiere-pro.md)(`38,042`)나 [DaVinci Resolve MCP](../tools/davinci-resolve.md)(`39,780`)에 비해 온건해 보입니다. 그러나 실제 5개 상주 서버 워크스테이션 기준선—`davinci-resolve`(`37` / `39,780`), `libtv`(`70` / `38,413`), `chrome-devtools`(`33` / `9,165`), `editroom`(`44` / `8,502`), `gbrain`(`9` / `3,471`)—에서 **193개 툴이 이미 99,331 tok/턴**을 소모하며(`hardfence mcp-diet` 폴딩 시 **387 tok/턴, -99.6%**), 여기에 `comfy-mcp`(**39개 툴 ≈ 19,341 tok/턴**, 로컬 `v0.10.0` 실측 `17,510`)와 `fcp-mcp-server`(`+9,171` tok/턴)까지 더하면 첫 턴 오버헤드가 **127,800 토큰**을 넘어섭니다.

---

## 아키텍처 해부: FCPXML 파일 우선 안전장치와 `edit` 멀티플렉서 실패 원인

1,609줄에 달하는 `fcp-mcp-server` 스키마 스냅샷을 분석하면 두 가지 중요한 엔지니어링 교훈이 드러납니다.

1. **FCPXML / `.fcpxmld` 파일 우선 엔진 + `expected_sha256` 낙관적 잠금:**
   - 라이브 데스크톱 UI에 ExtendScript를 주입하는 [Premiere Pro MCP](../tools/premiere-pro.md)나 [After Effects MCP](../tools/after-effects.md)와 달리 `fcp-mcp-server`는 디스크에서 직접 `.fcpxml`/`.fcpxmld`를 다룹니다.
   - 모든 쓰기 작업은 원본을 덮어쓰지 않고 **새 번호가 매겨진 형제 파일**을 출력하며, `organize.undo`(`undone/` 저널)와 로컬 SQLite 분석 캐시(`index.db`, `FCP_MCP_INDEX=off`로 비활성화 가능)가 뒷받침됩니다.
   - 거의 모든 `filepath` 작업은 **`expected_sha256`** 인자를 지원해 쓰기 결과와 `inspect.analyze_timeline`이 보고한 해시가 일치하지 않으면 외부 수정으로 간주하고 안전하게 거부합니다.
   - 라운드트립 전달은 `deliver.push_to_fcp`(`confirm_unreviewed=true`가 없으면 사전 프리뷰 검토 필수)와 `watch`(`watch_start`/`watch_pull`로 `Cmd-E` XML 내보내기 감시)를 통해 이루어집니다.
2. **15개 라우터로 줄였는데도 `9,171` 토큰을 쓰는 이유(`edit` = 52.3%):**
   - `fcp-mcp-server`는 모든 기능을 15개 라우터(`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`)로 묶었으나, **`edit` 하나가 원본 `4,798` 토큰(압축 후 `4,596` tok)으로 전체 서버의 52.3%를 차지**하며 정적 압축으로 고작 **4.2%**만 줄어듭니다.
   - 원인은 `edit`이 `action.enum`에 **27개 액션**을 다중화하면서 6개 키프레임/속도 액션(`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`)에 거대한 Draft-07/2020-12 **`allOf` / `if-then`** 트리를 내장했기 때문입니다. 더 치명적으로 `set_keyframes`와 `batch_keyframes` 내부 각각에 `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` 5개 분기가 동일한 `interp`/`curve`(`["linear"]`) 및 `not` 제약과 함께 중복 선언되어 있고, 베지어 `control_in`/`control_out`, 유리수 시간 정규식(`^\d+(?:/[1-9]\d*)?s$`), `tolerance`가 붙어 있습니다. 설명문 경량화 도구는 구조적 `allOf`/`if`/`then`/`not` 키워드를 지울 수 없습니다.
3. **멀티모달 타임라인 뷰, 전사 및 생성형 채우기:**
   - `view`는 MCP Apps UI URI(`_meta.ui.resourceUri: "ui://fcp/timeline"`)를 노출하고, `preview`는 720p `burn_in` 프록시, `phone` 콘택트 시트, `look` 컷 프레임을 생성합니다. `transcript`는 텍스트 기반 편집을 위한 로컬 음성 인식을, `scenes`는 `PySceneDetect` 또는 `ffmpeg`를 사용하며, `gen`은 `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD`(기본 `$5`), `ffprobe`로 보호되는 견적-확인 기반 생성형 채우기(`fal`: `kling-2.5`/`wan-2.5`, `gemini`: `veo-3.1`)를 제공합니다.

### `fcp-mcp-server` 상위 고비용 도구 Top 5

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 서버 내 비중 | 주요 스키마 비대화 원인 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4,798** | **4,596** | **52.3%** | 27개 액션 enum + 중첩 `allOf`/`if-then` 키프레임 및 속도 곡선 트리 |
| 2 | `inspect` | **587** | **442** | 6.4% | 15개 읽기 액션 + `list_keyframes`/`list_speed_points` `allOf` 분기 |
| 3 | `gen` | **386** | **114** | 4.2% | 견적 후 확인 옵션 및 `fal`/`gemini` 모델 설명 |
| 4 | `organize` | **363** | **124** | 4.0% | 번들 관리, `undo`, 번호 매겨진 형제 파일 정리 설명 |
| 5 | `find` | **331** | **113** | 3.6% | 클립 및 전사본 교차 검색 파라미터 |

---

## 2계층 비용 구조: Layer 1 멀티플렉서 역설 vs. Layer 2 타임라인 페이로드

- **Layer 1 (`9,171 → 387` 폴딩 후, -95.8%, `절감 8,784` tok):** `fcp-mcp-server`는 하나의 멀티플렉서에 조건부 `allOf`/`if-then` 트리를 몰아넣으면 적은 도구 수만으로는 Layer 1 비대화를 막을 수 없음을 증명합니다. `hardfence mcp-diet`는 유휴 첫 턴 비용을 `9,171 → 387` 토큰으로 낮춥니다. **정직한 런타임 주의사항:** 에이전트가 실제로 편집을 수행하려고 `mcp_discover("edit")`를 호출하는 순간, 해당 턴은 구조적으로 더 줄일 수 없는 `edit`의 **`4,596` 토큰 압축 후 스키마**를 온디맨드로 수신합니다.
- **Layer 2 (`tools/call`):** `view.view_timeline`(트랙, 마커, 캐시된 단어, 필름스트립), `inspect`(`list_clips`, `list_keyframes`), `preview` 인라인 이미지, `transcript` 단어 배열은 세션 기록을 빠르게 부풀립니다. 대량 클립 JSON을 자주 조회한다면 **Terse**를 직렬 연결해 무손실 압축을 얻고, `hardfence`의 `16KB` 절단을 최후 안전장치로 활용하는 편이 좋습니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주력 계층 | 지원 클라이언트 및 전송 방식 | 메커니즘 및 절감 폭 | 강점 | 정직한 트레이드오프 및 한계 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (스키마) | Claude API / Claude Code 전용 | 서버 측 정규식/BM25; 초기 약 **~85%** 절감 | 로컬 프록시 불필요; Claude 캐시 접두사 보존 | Anthropic 생태계 종속(Cursor/Codex/Antigravity 불가); Layer 2 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + 선택적 절단 | 범용 (`stdio`, Streamable HTTP, SSE, OAuth) | Rust 코어(`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70%–97%** 절감 | 원격 HTTP/SSE/OAuth + `stdio` 지원; 압축 단계 조절 | Rust/PyO3/napi-rs 네이티브 바이너리 의존; 오프라인 세션 과금 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 | 범용 (`stdio`, HTTP, SSE) | Go 데몬 + BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 | TPA 격리 및 SARIF 스캔; 40/128 툴 상한 우회 | 1인 macOS FCP 편집자에게 데몬/Web UI가 무거움; 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (격리) | 범용 (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI 네임스페이스/워크스페이스 분리 | `"FCP 편집"`과 `"코딩"` 스택의 시각적 분리 | 활성 워크스페이스 내부 턴별 폴딩 미지원; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **Layer 2 (응답)** | 모든 `stdio` 클라이언트 | 무손실 구조화 JSON(`__terse_dict__` + `__terse_table__`); GitHub **59.1%** / 반복 JSON **40%–80%+** | `inspect.list_clips`와 `transcript` 배열 무손실 압축 | **Layer 1 절감 0%** (`edit`의 `4,798` 스키마 미축소); Layer 1 폴더와 병행 필수 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, `1.1.3`, *저자*) | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` 클라이언트 | 순수 Python `>=3.11` 표준 라이브러리 `<0.2ms` BM25(`387` tok/턴) + `16KB`(`16,384 B`) 레일 + `token-autopsy`; FCP **95.8%** (5개 기준 **99.6%**) | 외부 의존성 0개; AST 검증 0 네트워크 임포트; 폴딩과 캐시 포렌식 결합 | **`stdio` 전용** (Web UI, HTTP, OAuth 미지원); **Python >=3.11** 필수; 무손실 JSON 직렬화 대신 `16KB` 하드 절단 적용 |

---

## 60초 로컬 자가 점검 및 워크플로별 선택 가이드

```bash
# 1. 활성 MCP 스키마 무게를 오프라인으로 측정 (네트워크 호출 0건)
uvx hardfence mcp-audit

# 2. 최근 7일 로그에서 캐시 붕괴 및 거대 타임라인 덤프 진단
uvx hardfence autopsy --days 7
```

- **`mcp-audit`에서 FCP(`9,171`)가 Resolve, AE, 브라우저 도구와 함께 잡힌다면:** `hardfence mcp-diet`(`387` tok/턴), `mcp-compressor`, 또는 `defer_loading`으로 모든 `stdio` 진입점을 일괄 폴딩하세요.
- **`autopsy`에서 긴 다큐멘터리 타임라인(`inspect`/`transcript`) 응답이 폭발한다면:** Layer 1 프록시 아래에 **Terse**를 직렬 연결하고 `FCP_MCP_INDEX`를 켜 둔 상태에서 클립 경로와 시간 구간별로 페이지 조회하세요.

| Final Cut Pro 워크플로 | 권장 구성 | 이유 |
| :--- | :--- | :--- |
| **Claude Code 단독 + FCP 단독** | Anthropic `defer_loading: true` | 로컬 프록시 없이 실제 편집 턴까지 `edit` 로딩 지연 |
| **macOS 멀티 서버 워크스테이션 (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/턴) | 모든 로컬 `stdio` 서버의 `100k+` 첫 턴 기준선 제거 |
| **긴 다큐멘터리 타임라인 (`list_clips` + `transcript`)** | Layer 1 폴더 + **Terse** 직렬 연결 | 첫 턴 스키마 차단 + 반복 클립 JSON 무손실 압축 |
| **원격 HTTP/OAuth MCP 또는 TPA 보안 규칙 필요 팀** | `mcp-compressor` 또는 `mcpproxy-go` | 네이티브 Streamable HTTP/OAuth 또는 TPA 격리 지원 |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `fcp-mcp-server`는 도구가 15개뿐인데도 9,171 토큰이나 소모하나요?
단일 도구 **`edit` 혼자서 원본 `4,798` 토큰(서버 전체의 52.3%)을 차지**하기 때문입니다. `edit`이 27개 액션을 중첩된 Draft-07/2020-12 `allOf` / `if-then` 검증 블록 안에 몰아넣고 있습니다.

### 2. 왜 스키마 정적 압축으로 `edit`이 고작 4.2%(4,798 → 4,596)밖에 줄지 않았나요?
경량화 도구는 `description` 문장을 제거하지만, `edit` 부피의 대부분은 구조적 `allOf`/`if`/`then`/`not` 키워드, 유리수 시간 정규식, 그리고 `set_keyframes`와 `batch_keyframes` 내부에 5번씩 중복 선언된 속성 조건 분기에서 나오기 때문입니다.

### 3. `uvx hardfence mcp-audit`를 실행할 때 Final Cut Pro 앱이 열려 있어야 하나요?
아니요. `fcp-mcp-server`는 FCPXML / `.fcpxmld` 파일 우선 서버이므로 FCP GUI가 닫혀 있어도 `tools/list` 프로브에 즉시 응답합니다. 이후 편집 결과는 `deliver.push_to_fcp`나 `watch`로 FCP에 반영합니다.

### 4. `mcp-diet` 적용 후 실제 편집 턴에서 `edit`을 부르면 어떻게 되나요?
비편집 턴에서는 전체 서버 비용이 `387` 토큰으로 고정됩니다. 에이전트가 `mcp_discover("edit")`를 호출하는 턴에만 `mcp-diet`가 `edit`의 `4,596` 토큰 압축 후 스키마를 온디맨드로 전달합니다.

---

## 관련 벤치마크 및 탐색

- **총괄 플래그십 벤치마크:** [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 비교:** [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 후반 작업 도구:** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **전체 목록:** [한국어 벤치마크 색인](../index.md)
