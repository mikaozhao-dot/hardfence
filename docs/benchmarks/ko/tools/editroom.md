[English](../../en/tools/editroom.md) | [简体中文](../../zh-CN/tools/editroom.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [비디오 및 크리에이티브 MCP 벤치마크](../roundups/video-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# EditRoom MCP 토큰 소모 벤치마크: 44개 도구, 평면 파라미터 난립과 95.4% 폴딩 실측

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

언뜻 보기에 **EditRoom MCP**는 DaVinci Resolve MCP 같은 초대형 포스트 프로덕션 브리지에 비해 속이 편할 만큼 가벼워 보입니다. 도구 설명은 평균 167 문자에 불과하고, 워크스테이션 스키마 정의에도 `$schema`, `title`, `outputSchema`, `annotations` 같은 메타데이터 노이즈가 전혀 없습니다. 하지만 로컬에서 EditRoom을 직접 프로빙해 보면 **44개 도구가 턴당 8,502 토큰을 소모**하며, 정적 스키마 압축으로는 고작 **20.1%**(`6,792` 토큰)밖에 줄지 않습니다.

이처럼 간결한 NLE 서버가 왜 정적 압축에 버틸까요? EditRoom은 편집 기능을 44개의 개별 엔드포인트로 분산하면서 넓고 평면적인 파라미터 목록(`set_transform` 하나만 24개 속성 포함)을 두고 있으며, 실무에서는 더 무거운 크리에이티브 서버들과 함께 상주 실행되기 때문입니다. 이 구조와 Layer 2 타임라인·프레임 그리드 덤프를 이해하면, 평면 NLE 스키마에서 설명문 제거보다 지연 BM25 폴딩이 왜 압도적으로 유리한지 명확해집니다.

---

## 측정 출처 및 핵심 지표

| 지표 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** (`local_measured`) | 로컬 워크스테이션 MCP 정의에서 직접 프로빙 |
| **증거 참조** | Antigravity 워크스테이션 MCP 캐시(`~/.gemini/antigravity/mcp/editroom/*.json`, 44개 캐시 도구 정의) | 공식: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **노출 도구 수 (`tool_count`)** | **44개** | 미디어 라이브러리, 타임라인, 변형/이펙트/색보정/자막, 내보내기 |
| **원본 스키마 비용 (Layer 1)** | **8,502 tok/턴** | 매 턴 시스템 프리픽스에 주입 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **193 tok** | 도구 당 평균은 중간 수준이나 44개 도구 난립으로 증폭 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **6,792 tok/턴** (`-20.1%`) | 정적 압축 시 절감 1,710 토큰에 그침 |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** (`-95.4%`) | 고정 `mcp_discover` + `mcp_invoke` 마이크로커널 |
| **비대화 진단 태그** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | 넓은 파라미터 표면과 44개 도구 분산이 주원인 |

### 다중 서버 워크스테이션 맥락 (5개 상주 서버 기준선)

EditRoom은 단독으로 실행되는 경우가 거의 없습니다. 일상적인 macOS 비디오 워크스테이션에서 EditRoom은 5개 상주 서버 스택의 일부로 동작합니다.

| MCP 서버 | 스택 내 역할 | 도구 수 | 원본 토큰 / 턴 | 도구 당 평균 |
| :--- | :--- | ---: | ---: | ---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | DaVinci Resolve 타임라인, Color, 미디어 풀, Deliver | 37 | 39,780 | 1,075 |
| `libtv` | 생성형 스토리보드, 노드 캔버스, 비동기 비디오/이미지 | 70 | 38,413 | 549 |
| `chrome-devtools` | 브라우저 검사, DOM/CSS 디버깅, 퍼블리싱 | 33 | 9,165 | 278 |
| **`editroom`** | **고속 NLE 조립, 자막, 오디오, 내보내기** | **44** | **8,502** | **193** |
| `gbrain` | 영속 프로젝트 지식 베이스 및 스크립트 메모리 | 9 | 3,471 | 386 |
| **5개 상주 서버 합계** | **표준 일상 워크스테이션 기준선** | **193** | **99,331** | **515** |
| **`hardfence mcp-diet` 폴딩 후** | **5개 서버 통합 2-도구 마이크로커널** | **2** | **387** | **-99.6%** |

여기에 로컬 `comfy-mcp`(**39개 도구 ≈ 19,341 tok/턴** 잠금 기준선; 로컬 `comfy_mcp` v0.10.0 라이브 프로브는 `17,510` 원본 토큰)를 추가하면, 6개 크리에이티브 서버 스택은 첫 턴이 시작되기도 전에 **232개 도구**, **118,672 tok/턴(>118,000)**에 도달합니다.

---

## 아키텍처 심층 분석: 44개 도구와 20.1%만 줄어드는 정적 압축 한계

EditRoom은 44개 도구를 4개 기능 그룹으로 나눕니다.

1. **미디어 라이브러리 · 검색 · AI 검사 (8개):** `import_media`, `download_media`, `list_media`, `analyze_media`, `look_at_media`, `note_media`, `search_media`, `get_transcript`.
2. **타임라인 및 클립 작업 (13개):** `add_clip`, `add_solid`, `add_title`, `add_track`, `delete_clips`, `detach_audio`, `duplicate_clip`, `freeze_frame`, `move_clip`, `reverse_clip`, `split_clip`, `trim_clip`, `auto_edit`.
3. **변형 · 이펙트 · 색보정 · 오디오 · 자막 (12개):** `list_looks`, `set_audio`, `set_captions`, `set_effects`, `set_grade`, `set_solid_color`, `set_speed`, `set_speed_ramp`, `set_title_style`, `set_transform`, `set_transition`, `set_track`.
4. **프로젝트 · 시퀀스 · 마커 · 재생 · 내보내기 (11개):** `get_project`, `save_project`, `history`, `set_sequence`, `set_in_out`, `set_marker`, `delete_markers`, `playback`, `get_frame`, `export`, `export_status`.

55개 이상의 액션을 `{action, params}` 멀티플렉서에 몰아넣고 설명문에 21,000 문자 매뉴얼을 실은 `davinci-resolve`와 달리, EditRoom은 각 동작마다 평면 인자를 가진 전용 엔드포인트를 부여합니다. 덕분에 Pydantic 메타데이터(`title`, `outputSchema`, `annotations`) 쓰레기는 없지만, 동시에 **정적 압축의 단단한 하한선**이 생깁니다. 넓은 파라미터 골격(`set_transform` 24개 속성, `set_title_style` 16개 속성, `export` 12개 속성, `set_grade` 12개 속성)은 스키마를 망가뜨리지 않고는 줄일 수 없기 때문입니다.

### EditRoom MCP에서 가장 무거운 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 | 감소율 | 스키마 및 파라미터 구조 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `set_transform` | **1,109** | **862** | -22.3% | **24개 평면 속성**(`clip_id`, `focus_x/y`, `from_focus_x/y`, `reset`, `scale`, `x/x_from/x_move/x_seconds/x_smooth/x_start`, `y/y_from/y_move/y_seconds/y_smooth/y_start`, `zoom/zoom_from/zoom_seconds/zoom_smooth/zoom_start`) + 3개 열거형(`["in","in_out","out","off"]`) |
| 2 | `set_effects` | **727** | **251** | -65.5% | **6개 속성**(`clip_id` + 5개의 비타입 `object` 블록: `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`); 하위 키와 범위가 설명문(`desc_len=931`) 안에 위치 |
| 3 | `export` | **520** | **408** | -21.5% | **12개 속성**(`codec`, `format`, `height`, `include_audio`, `loudness`, `name`, `quality`, `range_only`, `reframe_x/y`, `shape`, `wait`) + 4개 열거형 + `-14/-16/-23` LUFS / `-1 dBTP` |
| 4 | `set_captions` | **508** | **315** | -38.0% | **7개 속성**(`clip_ids`, `edit`, `hidden`, `highlight`, `position`, `remove`, `size`); `edit`는 `{at, text}` 객체 배열(스키마 깊이 `3`) |
| 5 | `set_title_style` | **488** | **465** | -4.7% | **16개 속성**(`bold`, `clip_id`, `color`, `font`, `outline*`, `shadow*`, `size`, `text`, `x`, `y`), `desc_len=58` — 순수 파라미터 골격 |

`set_effects`의 함정에 주목하세요. 압축 후 토큰이 `727 → 251`로 줄어드는 이유는 **오직 중첩 키(`green_screen.threshold`, `levels.midtones`, `mask.corners`, `voice_isolation.amount`)를 설명하는 텍스트를 삭제해서** 비타입 `object` 껍데기만 남기기 때문입니다. 반면 지연 탐색(`mcp_discover`)은 44개 도구를 모두 **387 토큰(`-95.4%`)**으로 폴딩해 두고, 필요할 때만 잘리지 않은 `set_effects` 또는 `set_transform` 스키마를 반환합니다.

---

## 2계층 비용 구조 분석: Layer 1 캐시 절벽 vs Layer 2 미디어 페이로드

### Layer 1: 초기 `tools/list` 비용 및 캐시 붕괴 역학
단독으로 볼 때 EditRoom의 `8,502` tok/턴은 중간 수준이지만, 5개 상주 서버 스택 안에서는 `99,331` 토큰이라는 Turn-1 바닥 비용을 떠받치는 일부가 됩니다. 한편 `export(wait=true)`는 최대 약 4분까지 블로킹될 수 있고 `analyze_media`, `get_transcript`, `voice_isolation`은 Mac 백그라운드에서 실행됩니다. 리뷰 휴지기가 **5분**을 넘겨 Prompt Caching 프리픽스가 만료되면, 다음 한 줄짜리 트림 지시에서 비캐시 또는 전체 캐시 쓰기 요금이 다시 청구됩니다.

### Layer 2: EditRoom의 `tools/call` 페이로드 눈덩이 현상
편집이 시작되면 다섯 가지 EditRoom 도구가 대화 이력을 급격히 키웁니다.
- **`get_project`:** 전체 시퀀스 스펙, 모든 트랙, 그리고 **모든 클립**(`id`, `track`, `times`, `source`, `grade`, `sound`, `transition`)을 덤프합니다. 멀티 트랙 편집 중 반복 확인할 때마다 매 턴 수천 개의 JSON 토큰이 재전송됩니다.
- **`get_transcript(words=true)`:** 파일 전체에 대해 **모든 발화 단어의 시작/종료 타임스탬프**를 출력합니다. 평소에는 `words=false`(문장/휴지 단위)를 쓰거나 `search_media`로 먼저 범위를 좁히는 편이 훨씬 가볍습니다.
- **`list_media`:** 라이브러리 내 모든 에셋(`id`, `name`, `kind`, `folder`, `length`, `size`, `fps`, `what it shows`, `whether people talk`, 저장된 `notes`)을 반환합니다.
- **`look_at_media` & `get_frame`:** `look_at_media`는 그리드 형태로 최대 **12프레임**을 반환하며, `get_frame`은 재생 헤드 위치의 640px 이미지를 반환해 멀티모달 이력을 부풀립니다.
- **`set_captions` & `analyze_media`:** 전체 자막 배열이나 점수화된 하이라이트 및 음악 비트/마디 배열을 반환합니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 계층 및 전송 방식 | 실측 / 공개 보고 절감폭 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | 초기 **~85%** 절감 (Anthropic Engineering) | 로컬 프록시 없음; 프롬프트 캐시 경계 유지; 선택 정확도 향상 | Anthropic API 및 Claude Code 전용 (Cursor/Codex/Antigravity 미지원); 인덱싱을 위해 전체 페이로드 전송; Layer 2 상한 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | 초기 **70%–97%**; 선택형 `--shrinkfit` (>2만 문자) | Rust 코어(`Apache-2.0`) + Python/TS 바인딩; HTTP/SSE/OAuth 및 복구형 `--shrinkfit` 지원 | 컴파일된 Rust/PyO3/napi-rs 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 (`stdio`, `streamable-http`, `sse`) | BM25 top-K 대폭 절감 (40/128개 도구 한도 우회) | Go 단일 바이너리 + Web UI; Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔 | 데몬 라이프사이클과 격리 승인이 1인 편집 환경에는 과할 수 있음; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 격리 (`stdio`, `streamable-http`, `sse`) | 워크스페이스 분할 단위에 따라 달라짐 | Docker/Node.js Web GUI로 워크스페이스 격리 및 도구별 토글 제공 | Docker + DB 필요; 활성 워크스페이스 내부에서는 턴별 자동 BM25 폴딩 없음; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | GitHub 페이로드 **59.1%**, JSON **40%–80%+**, MCP 결과 비용 **22.6%** | 무손실 구조 직렬화(`__terse_dict__`, `__terse_table__`); Layer 1 폴딩기 아래에 결합 가능 | **Layer 1 `tools/list` 폴딩 없음**; 일회성 포맷 안내 오버헤드; Turn-1 절감을 위해 Layer 1 폴딩기 필요 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 (`stdio`, Python `>=3.11`) | EditRoom **95.4%** (`44`개 도구, `8,502 → 387`); 5개 상주 서버 **99.6%** (`99,331 → 387`) | 순수 Python 표준 라이브러리 (의존성 0, AST 검증 네트워크 0); `<0.2ms` BM25 폴딩; 오프라인 `mcp-audit` 및 `token-autopsy` | **`stdio` 전용** (Web UI, HTTP, OAuth 미지원); Python `>=3.11`; 무손실 Terse 압축 대신 `16KB` (`16,384 B`) 하드 트렁케이션 |

---

## 시나리오별 의사결정 매트릭스 및 60초 CLI 자가 진단

| 시나리오 | 최적 선택 | 선정 이유 |
| :--- | :--- | :--- |
| **Claude Code / Anthropic API 전용** | **Anthropic Tool Search (`defer_loading`)** | 프록시 없이 네이티브로 초기 약 85% 절감 |
| **다중 클라이언트(Cursor + Claude + Codex), 의존성 0** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | EditRoom(`44`개 도구, `8,502 → 387`, `-95.4%`)과 5개 상주 서버 `99,331 → 387` (`-99.6%`)을 오프라인 절감 |
| **로컬 EditRoom과 원격 HTTP/OAuth MCP 혼용** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP, SSE, OAuth 및 `--shrinkfit` 지원 |
| **신뢰할 수 없는 서드파티 크리에이티브 플러그인** | **`mcpproxy-go`** | BM25 지연 로딩 + TPA 격리 및 SARIF 보안 점검 |
| **빈번한 `get_project` / `get_transcript` JSON 재전송** | **Layer 1 폴딩기 + `Terse`** | 스키마를 ~387 토큰으로 접으면서 Layer 2 JSON을 40–80%+ 압축 |

네트워크 호출 0건인 아래 세 가지 오프라인 명령으로 로컬 스택을 측정하고 폴딩을 활성화하세요.

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 정적 압축으로는 EditRoom MCP가 20.1%밖에 줄지 않나요?
EditRoom은 이미 메타데이터 노이즈(`$schema`, `title`, `outputSchema`, `annotations`)를 배제하고 간결한 설명(평균 167.1 문자)을 사용합니다. `8,502` 토큰의 대부분은 `set_transform`(24개 속성 / 압축 후 `862`)이나 `set_title_style`(16개 속성 / 압축 후 `465`) 같은 평면 속성 표면에 들어 있습니다. 따라서 Turn 1에서 미사용 스키마를 제거하려면 지연 BM25 폴딩(`8,502 → 387`, `-95.4%`)이 필수적입니다.

### 2. `hardfence mcp-diet`로 폴딩하면 `set_effects`의 하위 파라미터가 누락되나요?
아니요. 정적 압축은 `set_effects`를 `251` 토큰으로 줄이는 과정에서 `green_screen`, `hue_saturation`, `levels`, `mask`, `voice_isolation`의 중첩 키 설명을 지워버립니다. 반면 `mcp-diet`의 `mcp_discover`는 이펙트를 편집할 때 온디맨드로 전체 스키마를 반환합니다.

### 3. EditRoom에서 Layer 2 토큰 급증을 유발하는 주된 호출은 무엇인가요?
`get_project`(전체 클립/트랙 배열), `get_transcript(words=true)`(단어별 타임스탬프), `list_media`(전체 에셋 및 메모), `look_at_media`(최대 12프레임 그리드), `get_frame`(640px PNG)입니다. 기본값을 `words=false`로 두고 `search_media`를 우선 사용하면 세션을 가볍게 유지할 수 있습니다.

### 4. 다중 서버 비디오 워크스테이션에서 EditRoom이 차지하는 비중은 어느 정도인가요?
단독으로는 `8,502` 토큰(`44`개 도구, 도구 당 평균 `193` tok)입니다. `davinci-resolve`(`39,780`), `libtv`(`38,413`), `chrome-devtools`(`9,165`), `gbrain`(`3,471`)과 함께 5개 상주 워크스테이션 기준선 안에 놓이면 총 초기 부하가 **193개 도구 = 99,331 tok/턴**에 달하며, 폴딩 시 **387 tok/턴(-99.6%)**으로 줄어듭니다.

### 5. EditRoom에서 `Terse`와 `hardfence mcp-diet`를 함께 겹쳐 쓸 수 있나요?
네. `mcp-diet`가 Layer 1(`tools/list`)을 폴딩하고, `Terse`가 16KB–50KB 미만의 Layer 2(`tools/call`) JSON 배열을 무손실 압축하므로 초기 스키마 비용과 세션 중반 재전송 비대화를 동시에 줄일 수 있습니다.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 토큰 소모 마스터 벤치마크](../roundups/50-mcp-token-benchmark.md)
- [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [DaVinci Resolve MCP 토큰 벤치마크](../tools/davinci-resolve.md)
- [Jianying / CapCut MCP 토큰 벤치마크](../tools/jianying-capcut.md)
- [Final Cut Pro MCP 토큰 벤치마크](../tools/final-cut-pro.md)
- [한국어 벤치마크 색인](../index.md)
