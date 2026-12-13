[English](../../en/tools/after-effects.md) | [简体中文](../../zh-CN/tools/after-effects.md) | [한국어 벤치마크 색인](../index.md) | [비디오·크리에이티브 MCP 총집](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Adobe After Effects MCP 토큰 벤치마크: 57개 도구, 22,250 토큰, 그리고 베지어 키프레임 스키마가 압축에 버티는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). 본 문서의 모든 수치는 로컬 환경에서 재현 가능한 `tools/list` 프로빙으로 수집되었으며, 아래의 모든 대안—Anthropic Tool Search(`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, **Terse**—은 실제 아키텍처, 강점, 트레이드오프를 기준으로 공정하게 평가했습니다. `hardfence` 역시 명확한 한계(현재 `stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 프록시 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용)를 가감 없이 밝히며, 모든 로컬 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

MCP(Model Context Protocol)를 통해 AI 에이전트가 **Adobe After Effects**를 직접 제어하면 컴포지션 생성, 데이터 기반 템플릿 바인딩, 베지어 이징 커브(Bezier easing curve) 미세 조정, 헤드리스 `aerender` 백그라운드 렌더링까지 하나의 자동화 파이프라인으로 엮을 수 있습니다. 그러나 After Effects는 크리에이티브 툴링 중에서도 손꼽힐 만큼 구조 밀도가 높은 스키마를 노출합니다. 57개 툴 전체 기준으로 `after-effects-mcp@1.13.0`은 **턴 당 22,250 토큰**을 소모하며, 단순 설명문 제거만으로는 거의 줄어들지 않습니다.

---

## 데이터 출처 경계 및 핵심 실측 지표

**데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`) — 로컬 `stdio` 프로브(`mcp_probe.probe_server`로 `npx -y after-effects-mcp@1.13.0` 직접 실행)를 통해 전체 `tools/list` 스키마를 캡처하고, `hardfence`의 결정론적 토큰 추정 공식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 산출했습니다.

| 측정 항목 | 실측 수치 | 설명 및 검증 경계 |
| :--- | :---: | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` 실시간 프로세스 `tools/list` 캡처 |
| **검증 근거 (`evidence_ref`)** | `npx -y after-effects-mcp@1.13.0` | npm `after-effects-mcp@1.13.0` (`a-y-ibrahim/after-effects-mcp`) |
| **노출 도구 수** | **57개** | 참고: GitHub 고스타 저장소 `Dakkshin/after-effects-mcp`(1,003★)는 `src/index.ts`에 `13`개 `server.tool()` 등록 |
| **원본 스키마 비용 / 턴** | **22,250 tok/턴** | Cursor의 40개 도구 제한을 단독으로 초과 |
| **도구 당 평균 토큰** | **390 tok** | 베지어 이징, 오디오 파형, 템플릿 바인딩 구조가 주도 |
| **압축 후 스키마 (`minified`)** | **16,355 tok** (`-26.5%`) | 설명문 제거 후에도 `keyframeOptions` 골격이 1.6만+ 유지 |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | `mcp_discover` + `mcp_invoke` 2개 마이크로커널로 수렴 |
| **초기 스키마 절감률** | **98.3%** (`절감 21,863` tok) | `22,250 → 387` tok/턴 |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 중복 중첩된 `keyframeOptions` 유니온 및 템플릿 바인딩 스펙 |

실제 모션 그래픽 워크스테이션에서는 After Effects가 단독으로 실행되지 않습니다. 우리의 5개 상주 서버 워크스테이션 기준선—`davinci-resolve`(`37`개 툴 / `39,780` tok/턴), `libtv`(`70`개 툴 / `38,413` tok/턴), `chrome-devtools`(`33`개 툴 / `9,165` tok/턴), `editroom`(`44`개 툴 / `8,502` tok/턴), `gbrain`(`9`개 툴 / `3,471` tok/턴)—만으로도 **193개 툴이 99,331 tok/턴**을 소모하며, `hardfence mcp-diet`로 폴딩하면 **387 tok/턴(-99.6%)**으로 축소됩니다. 여기에 `comfy-mcp`(**39개 툴 ≈ 19,341 tok/턴**, 로컬 `v0.10.0` 실측 `17,510`)와 `after-effects`(`+22,250` tok/턴)까지 함께 마운트하면 첫 턴 콜드 스타트 비용이 **140,000 토큰**을 돌파합니다.

---

## 스키마 아키텍처 해부: 왜 `22,250 → 16,355`에서 압축 한계에 부딪히는가

캡처된 3,024줄의 `after-effects-mcp@1.13.0` 스키마 스냅샷을 분석하면 IPC 설계와 설명문 제거가 한계에 부딪히는 구조적 원인이 드러납니다.

1. **CEP Bridge 패널 + 공유 브리지 폴더 + `aerender` 헤드리스 큐:**
   - `check-bridge`는 After Effects MCP Bridge CEP 패널, AE 버전, 그리고 파일 기반 ExtendScript IPC에 사용되는 공유 브리지 폴더(`shared bridge folder`)를 검증합니다.
   - `execute-script`는 임의의 ExtendScript(`app`, `app.project`)를 `app.beginUndoGroup` 실행 취소 블록으로 감싸 실행하며, 읽기 전용 조회는 `run-script`와 `get-results`를 사용합니다.
   - 렌더링 경로는 UI 블로킹 여부를 기준으로 이원화되어 있습니다. `start-render`는 렌더링 대기열이 끝날 때까지 AE 메인 UI를 차단하는 반면, `render-aerender`는 `.aep`를 먼저 저장(`saveFirst: true`)한 뒤 독립적인 헤드리스 `aerender` 백그라운드 프로세스를 띄우고 `render-status`로 PID 로그를 추적합니다.
2. **`keyframeOptions`의 압축 저항성(전체 -26.5%, 키프레임 도구는 15% 미만 절감):**
   - `set-effect-property`(`1,303` 원본 → 압축 후 `1,115`, **-14.4%**)와 `set-effect-keyframe`(`1,261` 원본 → 압축 후 `1,074`, **-14.8%**)는 모든 `description`을 걷어낸 뒤에도 약 85%의 토큰이 남습니다.
   - 원인은 중첩된 시간·공간 베지어 **`keyframeOptions`** JSON Schema 트리에 있습니다. `easyEase`, `easyEaseInfluence`(`0.1–100`), `interpolationIn`/`interpolationOut`(`linear`/`bezier`/`hold`), `temporalContinuous`, `temporalAutoBezier`, `roving`, `spatialTangentsIn`/`spatialTangentsOut`, `spatialContinuous`, `spatialAutoBezier`, 그리고 단일 객체 `{speed, influence}`와 차원별 배열 `[{speed, influence}]`을 모두 허용하는 `easeIn`/`easeOut` **`anyOf`** 유니온이 포함됩니다. 구조적 JSON Schema 키워드와 수치 범위 제약은 설명문 경량화 도구가 제거할 수 없습니다.
   - 1·2위인 `animate-to-audio`(`1,634` / `1,108`)와 `animate-from-data`(`1,592` / `1,114`) 역시 이 `keyframeOptions` 트리를 통째로 복제한 데다 정규화 옵션(`outputMin`, `outputMax`, `curve`: `linear`/`exponential`/`logarithmic`, `smoothingWindow`, `peakDecaySeconds`)을 추가로 탑재합니다. [Premiere Pro MCP](../tools/premiere-pro.md)와 마찬가지로 `analyze-audio-waveform` 및 `animate-to-audio`는 WAV만 네이티브로 읽고 MP3/M4A/AAC나 영상 오디오 트랙은 `AE_FFMPEG_PATH`를 통해 `ffmpeg`를 호출합니다.
3. **500행 데이터 바인딩 및 RTL 자동 판별:**
   - `populate-template`(`1,355` / `582`)은 최대 `500`행의 `rows`를 재귀적 `path` 배열로 중첩 프리컴포지션(Precomposition)의 `text`, `footage`, `property`에 바인딩하며, `create-text-layer` 및 `localize-comp`(`819` 원본)와 함께 아랍어/RTL 방향 자동 감지(`direction: auto|rtl|ltr`, `alignment`)를 공유합니다.
4. **동일 이름 저장소 간 57개 vs 13개 툴 괴리:**
   - GitHub 검색 시 상단에 노출되는 `Dakkshin/after-effects-mcp`(1,003★)는 `src/index.ts`에 `13`개의 `server.tool()`만 정의합니다. 반면 본 워크스테이션에서 실측한 npm 배포판 `after-effects-mcp@1.13.0`(`a-y-ibrahim/after-effects-mcp`)은 **57개**의 세분화된 툴을 노출해 훨씬 넓은 기능과 함께 `22,250` 토큰의 초기 스키마 비용을 발생시킵니다.

### `after-effects-mcp@1.13.0` 상위 고비용 도구 Top 5

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 압축 절감률 | 주요 스키마 비대화 원인 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `animate-to-audio` | **1,634** | **1,108** | -32.2% | 오디오 대역/스무딩 파라미터 + 중첩 복제된 `keyframeOptions` |
| 2 | `animate-from-data` | **1,592** | **1,114** | -30.0% | 데이터 배열 정규화 + `keyframeOptions` `anyOf` 유니온 |
| 3 | `populate-template` | **1,355** | **582** | -57.0% | 재귀 프리컴프 `path` 바인딩, 500행 배치, RTL 레이아웃 옵션 |
| 4 | `set-effect-property` | **1,303** | **1,115** | **-14.4%** | 시간·공간 베지어 `keyframeOptions` JSON Schema 검증 트리 |
| 5 | `set-effect-keyframe` | **1,261** | **1,074** | **-14.8%** | 동일 `keyframeOptions` 골격 + 이펙트 `matchName` 명세 |

---

## 2계층 비용 구조: Layer 1 스키마 세금 vs. Layer 2 이중 응답 비대화

- **Layer 1 (`22,250 → 16,355` 압축 후):** 설명문 제거가 `16,355` 토큰 하한선에 막히기 때문에 **지연 탐색(Lazy Discovery)**만이 턴-1 낭비를 제거할 수 있습니다. `hardfence mcp-diet`는 57개 툴을 **`387` tok/턴(-98.3%, `절감 21,863` tok)**으로 접어두고, 에이전트가 실제로 키프레임을 만질 때만 `mcp_discover`로 `set-effect-property`(`1,115` 압축 후)를 불러옵니다. 이는 RAM 프리뷰나 `aerender` 대기 시간이 5분 Prompt Cache TTL을 넘길 때마다 `22,250` 토큰(혹은 멀티 서버 `100k+`)의 캐시 쓰기 페널티가 재발하는 것을 막아줍니다.
- **Layer 2 (`tools/call`):** After Effects MCP는 런타임 응답에서도 이중 폭발 경로를 가집니다.
  - **방대한 DOM/이펙트 JSON 목록:** `list-available-effects`는 기본 `maxResults: 5000`(상한 `20,000`), `list-project-items`는 최대 `2,000`, `list-layer-effects`는 `includeProperties: true, maxDepth: 8`, `inspect-layer`는 속성당 최대 `500`개 키프레임을 반환합니다.
  - **멀티모달 프레임 이미지 주입:** `see-frame`(기본 `maxWidth: 512`, `0` 설정 시 최대 `4096px` 원본), `contact-sheet`(1회 최대 `64`프레임), `match-reference`(나란히 비교 + 차이 맵)는 대화 기록에 이미지를 직접 삽입해 컨텍스트를 빠르게 고갈시킵니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주력 계층 | 지원 클라이언트 및 전송 방식 | 핵심 메커니즘 및 절감 폭 | 강점 | 정직한 트레이드오프 및 한계 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (스키마) | Claude API / Claude Code 전용 | 서버 측 정규식/BM25 지연 로딩; 초기 약 **~85%** 절감 | 로컬 프록시 불필요; Claude 프롬프트 캐시 경계 유지 | Anthropic 생태계 종속(Cursor/Codex/Antigravity 미지원); Layer 2 응답 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + 선택적 절단 | 범용 (`stdio`, Streamable HTTP, SSE, OAuth) | Rust 코어(`get_tool_schema` + `invoke_tool`) + `--shrinkfit`(>2만 자); **70%–97%** 절감 | 원격 HTTP/SSE/OAuth 및 로컬 `stdio` 모두 지원; 압축 단계 조절 | Rust/PyO3/napi-rs 네이티브 바이너리 의존; 오프라인 세션 과금·캐시 붕괴 분석 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 격리 | 범용 (`stdio`, HTTP, SSE) | Go 데몬 + BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 | 도구 포이즈닝(TPA) 격리 및 SARIF 스캔; 40/128 툴 제한 돌파 | 상주 데몬·Web UI·승인 절차가 1인 모션 디자이너에게 무거움; 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (워크스페이스 격리) | 범용 (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI 네임스페이스/워크스페이스 분리 | `"Motion"`과 `"Dev"` 스택을 UI로 깔끔하게 분리 | 활성 워크스페이스 내부 턴별 자동 BM25 폴딩 미지원; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`) | **Layer 2 (응답 페이로드)** | 모든 `stdio` 클라이언트 (중첩 가능) | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`); GitHub JSON **59.1%**, 반복 JSON **40%–80%+** 절감 | `list-available-effects` 및 `inspect-comp` 배열 무손실 압축 | **Layer 1 스키마 절감 0%**; 초기 스키마 세금이 그대로 남으므로 Layer 1 폴더와 병행 필수 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, `1.1.3`, *저자*) | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` 클라이언트 | 순수 Python `>=3.11` 표준 라이브러리 `<0.2ms` BM25(`387` tok/턴) + `16KB`(`16,384 B`) 하드 절단 + `token-autopsy`; AE **98.3%** (5개 기준 **99.6%**) | 외부 의존성 0개; AST 검증 0 네트워크 임포트; 폴딩과 캐시 포렌식 결합 | **`stdio` 전용** (Web UI, HTTP, OAuth 미지원); **Python >=3.11** 필수; Terse식 무손실 직렬화 대신 `16KB` 하드 절단 적용 |

---

## 60초 로컬 자가 점검 및 워크플로별 선택 가이드

```bash
# 1. After Effects와 Bridge 패널을 연 상태에서 로컬 stdio 스키마 비용 오프라인 측정
uvx hardfence mcp-audit

# 2. 최근 7일 에이전트 로그에서 캐시 붕괴 및 초대형 도구 응답 점검
uvx hardfence autopsy --days 7
```

- **`mcp-audit`가 AE 단독 `22,250` tok/턴을 가리킨다면:** `hardfence mcp-diet`(`387` tok/턴), `mcp-compressor`, `mcpproxy-go` 또는 Claude `defer_loading: true`로 첫 턴 스키마를 접어두세요.
- **`autopsy`가 레이어 트리나 이펙트 목록으로 인한 폭증을 가리킨다면:** Layer 1 프록시 아래에 **Terse**를 직렬 연결하고, `list-available-effects`의 `maxResults`를 `50`–`100`으로 제한하며 키프레임 디버깅 시 `see-frame`의 `maxWidth`를 `0`(4K) 대신 `512`로 유지하세요.

| After Effects 자동화 워크플로 | 권장 구성 | 선택 이유 |
| :--- | :--- | :--- |
| **Claude Code 단독 + 경량 `Dakkshin` 13툴 서버** | Anthropic `defer_loading: true` | 로컬 미들웨어 없이 네이티브 지연 로딩 적용 |
| **멀티 클라이언트 모션 워크스테이션 (`AE` + `PR` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/턴) | 모든 크리에이티브 `stdio` 서버를 0 의존성으로 폴딩 + `16KB` 안전 상한 |
| **대규모 `populate-template` / `inspect-comp` JSON 정밀 분석** | Layer 1 폴더 + **Terse** 직렬 연결 | 첫 턴 `keyframeOptions` 세금 제거 + 반복 JSON 배열 무손실 압축 |
| **원격 HTTP/OAuth 서버 또는 미검증 커뮤니티 플러그인 혼합** | `mcp-compressor` 또는 `mcpproxy-go` | 원격 인증 전송 또는 TPA 보안 격리 제공 |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `after-effects-mcp@1.13.0`은 정적 압축을 해도 26.5%(22,250 → 16,355)밖에 줄지 않나요?
`set-effect-property`(`1,303` → 압축 후 `1,115`, -14.4%)와 `set-effect-keyframe`(`1,261` → 압축 후 `1,074`, -14.8%)의 주된 부피가 설명문이 아니라 구조화된 `keyframeOptions` JSON Schema(`anyOf` 스칼라/배열 이징 유니온, 공간 탄젠트, 수치 범위 제약)에 있기 때문에 설명문 제거만으로는 지울 수 없습니다.

### 2. 왜 어떤 자료에는 After Effects MCP 도구가 13개라고 하고 여기서는 57개인가요?
동일한 이름의 구현체가 공존하기 때문입니다. GitHub 고스타 저장소 `Dakkshin/after-effects-mcp`(1,003★)는 `src/index.ts`에 **13개**의 `server.tool()`을 정의하는 반면, 여기서 로컬 프로빙한 npm 배포판 `after-effects-mcp@1.13.0`(`a-y-ibrahim/after-effects-mcp`)은 **57개**의 세분화된 도구를 노출합니다(`22,250` 원본 토큰).

### 3. `hardfence`의 `16KB` 절단이 `list-available-effects` 응답을 망가뜨리나요?
`16,384`바이트를 초과하는 출력은 페이지네이션 안내와 함께 깔끔하게 절단되어 `maxResults: 5000` 호출 한 번으로 전체 컨텍스트가 터지는 사고를 막아줍니다. 전체 JSON이 필요하면 `maxResults`를 `50`–`100`으로 낮추거나 **Terse**를 직렬 연결하세요.

### 4. 에이전트가 `start-render`와 `render-aerender` 중 무엇을 호출해야 하나요?
대부분의 자동화에서는 `render-aerender`가 유리합니다. 저장된 `.aep`를 대상으로 헤드리스 백그라운드 `aerender` 프로세스를 띄우고 `render-status`로 PID를 폴링하므로 After Effects UI나 CEP Bridge 패널이 멈추지 않습니다.

---

## 관련 벤치마크 및 탐색

- **총괄 플래그십 벤치마크:** [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 비교:** [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 후반 작업 도구:** [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md)
- **전체 목록:** [한국어 벤치마크 색인](../index.md)
