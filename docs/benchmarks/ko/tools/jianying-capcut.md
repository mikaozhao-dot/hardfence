[English](../../en/tools/jianying-capcut.md) | [简体中文](../../zh-CN/tools/jianying-capcut.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [비디오 및 크리에이티브 MCP 벤치마크](../roundups/video-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# Jianying / CapCut MCP (`jianying-mcp`) 토큰 소모 벤치마크: 20개 실구현 도구, Docstring 딕셔너리 함정과 94.2% 폴딩 최적화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

숏폼 영상 자동화 파이프라인에서 **Jianying / CapCut MCP**([`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp))는 자연어 스크립팅과 Jianying 초안 JSON 생성을 이어주는 대표적인 구현체입니다. 공개 저장소에 대한 결정론적 Python AST 추출 결과, **실제 등록된 20개 도구가 턴당 6,718 원본 토큰을 소비**합니다(도구 당 평균 **336 토큰**).

하지만 이 `6,718` 토큰 뒤에는 전형적인 FastMCP 안티패턴이 숨어 있습니다. `add_text_segment` 하나만 **1,434 토큰**(전체 서버의 `21.3%`)을 차지하는데, JSON Schema 파라미터는 타입이 없는 `object` 블록으로 남겨둔 채 중국어 docstring 내부에 30개의 중첩 딕셔너리 키를 통째로 기술해 두었기 때문입니다. 정적 압축으로 docstring을 `2,347` 토큰(`-65.1%`)까지 공격적으로 잘라내면 파라미터 정확도가 무너지지만, 온디맨드 스키마 조회(`mcp_discover`)를 사용하면 필요할 때만 전체 사양을 불러오면서 평상시 초기 부하를 **턴당 387 토큰(-94.2%)**으로 줄일 수 있습니다.

---

## 측정 출처 및 핵심 지표

| 지표 항목 | 산출 수치 | 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** (`public_repo_extracted`) | FastMCP `@mcp.tool()` 정의에 대한 결정론적 AST 추출 |
| **증거 참조** | [`hey-jian-wei/jianying-mcp`](https://github.com/hey-jian-wei/jianying-mcp) (commit `f312beac6091c9580e85edb4094878916b7b983d`, `jianyingdraft/tool/*.py`) | 공식: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **실제 노출 도구 수 (`tool_count`)** | **20개** | 6개 모듈(`draft`, `track`, `video`, `text`, `audio`, `utility`) 구성 |
| **원본 스키마 비용 (Layer 1)** | **6,718 tok/턴** | 멀티바이트 UTF-8 중국어 docstring이 바이트 가중 토큰 밀도를 높임 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **336 tok** | `add_text_segment`(1,434)와 `add_video_segment`(937)에 의해 상승 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **2,347 tok/턴** (`-65.1%`) | **단독 사용 위험:** 설명문에 내장된 중첩 딕셔너리 계약이 삭제됨 |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** (`-94.2%`) | `mcp_discover` + `mcp_invoke`가 필요 시 전체 스키마 반환 |
| **비대화 진단 태그** | `Verbose prose`, `Deep schemas` | 평균 설명 518.3 문자(20개 중 18개가 다문단); 최대 스키마 깊이 `4` |

> **실제 구현 범위 검증:** commit `f312beac6091c9580e85edb4094878916b7b983d` 기준 `jianyingdraft/server.py` 및 `jianyingdraft/tool/*.py`를 직접 검증한 결과, **실제 구현된 도구는 20개**이며 **스티커 도구는 0개**입니다. 업스트림 `README.md`에는 `add_text_bubble`과 `add_text_effect`가 나열되어 있지만, 두 함수 모두 `jianyingdraft/tool/text_tool.py`에 존재하지 않으며 서버에도 등록되지 않았습니다.

---

## 아키텍처 심층 분석: 20개 검증 도구와 정적 압축의 함정

`jianyingdraft/tool/*.py` 전반에 걸쳐 이 서버는 순차적 초안 조립 API를 구현합니다.

- **`draft_tool.py` (3개):** `rules`, `create_draft`, `export_draft`
- **`track_tool.py` (1개):** `create_track`
- **`video_tool.py` (8개):** `add_video_segment`, `add_video_animation`, `add_video_transition`, `add_video_keyframe`, `add_video_filter`, `add_video_background_filling`, `add_video_mask`, `add_video_effect`
- **`text_tool.py` (2개):** `add_text_segment`, `add_text_animation`
- **`audio_tool.py` (4개):** `add_audio_segment`, `add_audio_effect`, `add_audio_fade`, `add_audio_keyframe`
- **`utility_tool.py` (2개):** `find_effects_by_type`, `parse_media_info`

### `jianying-mcp`에서 가장 무거운 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 | 감소율 | 스키마 및 Docstring 비대화 메커니즘 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `add_text_segment` | **1,434** | **182** | -87.3% | **2,984 문자 중국어 docstring**에 4개 Python 기본 딕셔너리(`style` 12키, `clip_settings` 7키, `border`/`stroke_style` 3키, `background` 8키 = **총 30개 중첩 키**)와 4개 `Examples:` 내장; 스키마는 4개 딕셔너리를 모두 `anyOf[object, null]`로만 표기 |
| 2 | `add_video_segment` | **937** | **194** | -79.3% | **1,815 문자 docstring**에 `target_start_end` 대 `source_start_end` 중첩 규칙, `clip_settings` 딕셔너리, `ToolResponse` 형태 및 4개 `Examples:` 수록 |
| 3 | `add_video_keyframe` | **522** | **102** | -80.5% | 스키마의 `property_name`은 단순 `string`인데 **975 문자 docstring**에 11개 `property_name` 옵션(`position_x/y`, `rotation`, `scale_x/y`, `uniform_scale`, `alpha`, `saturation`, `contrast`, `brightness`, `volume`)과 상호 배타 규칙 나열 |
| 4 | `add_audio_segment` | **463** | **174** | -62.4% | `target_start_end`, `source_start_end`, `speed`, `volume`, `change_pitch`를 다루는 **599 문자 docstring** |
| 5 | `add_video_mask` | **439** | **197** | -55.1% | **469 문자 docstring** + 10개 파라미터(`video_segment_id`, `mask_type`, `center_x/y`, `size`, `rotation`, `feather`, `invert`, `rect_width`, `round_corner`) |

### 정적 압축이 `jianying-mcp`를 망가뜨리는 두 가지 이유
1. **`Dict[str, Any]` docstring 함정 (`add_text_segment`: `1,434 → 182`):** `font`, `style`, `clip_settings`, `border`, `background`가 `Optional[Dict[str, Any]]`로 선언되어 있어 FastMCP는 **중첩 속성 스키마가 전혀 없는** `{"anyOf": [{"type": "object"}, {"type": "null"}]}`만 방출합니다. 30개 키(`style.max_line_width`, `clip_settings.transform_y`, `background.round_radius`, RGB `[0,1]` vs `#RRGGBB`)는 오직 2,984 문자 docstring 안에만 존재합니다. 설명을 자르면 토큰은 `-87.3%` 줄어들지만 스타일링 호출이 모두 깨집니다.
2. **깊이 4의 `anyOf` 중첩:** `add_audio_effect`(`334 → 126`)와 `add_video_effect`(`208 → 111`)는 `Optional[List[Optional[float]]]`를 사용하여 깊이 4의 JSON Schema(`anyOf → array → items → anyOf[number, null]`)로 확장됩니다.

지연 BM25 폴딩은 두 문제를 깔끔하게 해결합니다. `hardfence mcp-diet`는 20개 도구 전체를 **387 tok/턴(-94.2%)**으로 접어두고, 자막을 배치할 때만 `mcp_discover("text segment")`를 통해 **잘리지 않은 완전한 `add_text_segment` docstring**을 반환합니다.

---

## 2계층 비용 구조 분석: ID 체이닝과 무제한 카탈로그

### Layer 1: 다중 서버 중첩과 UTF-8 밀도
단독으로는 `jianying-mcp`가 `6,718` 원본 토큰(약 3바이트 UTF-8 중국어 설명으로 인해 도구 당 평균 `336` tok)을 씁니다. 하지만 다중 서버 크리에이티브 스택—예를 들어 5개 상주 워크스테이션 기준선(**193개 도구 = 99,331 → 387 tok/턴, `-99.6%`**: `davinci-resolve` 37/39,780; `libtv` 70/38,413; `chrome-devtools` 33/9,165; `editroom` 44/8,502; `gbrain` 9/3,471)이나 `comfy-mcp`(**39개 도구 ≈ 19,341 tok/턴**)—과 함께 마운트되면 폴딩되지 않은 스키마가 Turn-1 부하와 5분 Prompt Cache TTL 만료를 빠르게 유발합니다.

### Layer 2: `tools/call` 페이로드 눈덩이 효과와 `limit=None` 함정
초안 조립은 여러 턴에 걸쳐 순차적으로 연결됩니다:
`rules` → `create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` / `add_*_effect` / `add_video_transition` → `export_draft`.
매 단계마다 `ToolResponse` JSON(`{"success": bool, "message": str, "data": dict, ..._segment_id: str}`)이 대화 이력에 누적됩니다. 게다가 **`find_effects_by_type(limit=None)`**(`381 → 117`)는 15개 카테고리(`VIDEO_SCENE`, `TransitionType`, `Font`, `TextIntro`, `filter_type` 등)를 다루면서 기본값이 `limit=None`("None은 전체 반환을 의미")으로 설정되어 있어 거대한 카탈로그 덤프 위험이 크며, `add_text_animation` 역시 이름 불일치 시 `suggestions: all_suggestions` 전체 배열을 반환합니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 계층 및 전송 방식 | 실측 / 공개 보고 절감폭 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | 초기 **~85%** 절감 (Anthropic Engineering) | 로컬 프록시 없음; 프롬프트 캐시 경계 유지; 필요 시 딕셔너리 설명 전체 확장 | Anthropic API 및 Claude Code 전용 (Cursor/Codex/Antigravity 미지원); 인덱싱을 위해 전체 페이로드 전송; Layer 2 상한 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | 초기 **70%–97%**; 선택형 `--shrinkfit` (>2만 문자) | Rust 코어(`Apache-2.0`) + Python/TS 바인딩; HTTP/SSE/OAuth 및 복구형 `--shrinkfit` 지원 | 컴파일된 Rust/PyO3/napi-rs 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 (`stdio`, `streamable-http`, `sse`) | BM25 top-K 대폭 절감 (40/128개 도구 한도 우회) | Go 바이너리 + Web UI; Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔 | 데몬 라이프사이클과 격리 승인이 단독 초안 스크립팅에는 무거울 수 있음; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 격리 (`stdio`, `streamable-http`, `sse`) | 워크스페이스 분할 단위에 따라 달라짐 | Docker/Node.js Web GUI로 워크스페이스 격리 및 도구별 토글 제공 | Docker + DB 필요; 활성 워크스페이스 내부에서는 턴별 자동 BM25 폴딩 없음; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | GitHub 페이로드 **59.1%**, JSON **40%–80%+**, MCP 결과 비용 **22.6%** | 무손실 구조 직렬화(`__terse_dict__`, `__terse_table__`); Layer 1 폴딩기 아래에 결합 가능 | **Layer 1 `tools/list` 폴딩 없음**; 일회성 포맷 안내 오버헤드; Turn-1 절감을 위해 Layer 1 폴딩기 필요 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 (`stdio`, Python `>=3.11`) | Jianying **94.2%** (`6,718 → 387`); 5개 상주 서버 **99.6%** (`99,331 → 387`) | 순수 Python 표준 라이브러리 (의존성 0, AST 검증 네트워크 0); `<0.2ms` BM25 폴딩; `16KB` 상한으로 `limit=None` 덤프 차단; 오프라인 포렌식 | **`stdio` 전용** (Web UI, HTTP, OAuth 미지원); Python `>=3.11`; 무손실 Terse 압축 대신 `16KB` (`16,384 B`) 하드 트렁케이션 |

---

## 시나리오별 의사결정 매트릭스 및 60초 CLI 자가 진단

| 시나리오 | 최적 선택 | 선정 이유 |
| :--- | :--- | :--- |
| **Claude Code 전용**, 미들웨어 불필요 | **Anthropic Tool Search (`defer_loading`)** | 딕셔너리 전체 확장을 유지하며 네이티브로 초기 약 85% 절감 |
| **Cursor / Codex / Claude Code에서 로컬 Jianying 초안 작성** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `6,718 → 387` (`-94.2%`) 절감, `mcp_discover`로 `style` 전체 딕셔너리 문서 보존, `limit=None` 덤프를 `16KB`에서 차단 |
| **`jianying-mcp`와 원격 HTTP/OAuth MCP 혼용** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP, SSE, OAuth 및 `--shrinkfit` 지원 |
| **신뢰할 수 없는 서드파티 크리에이티브 MCP** | **`mcpproxy-go`** | BM25 지연 로딩 + TPA 격리 및 SARIF 보안 점검 |
| **절단 없이 전체 `find_effects_by_type` 목록 탐색** | **Layer 1 폴딩기 + `Terse`** | 스키마를 접으면서 JSON 이펙트 배열을 무손실 압축 |

네트워크 호출 0건인 아래 세 가지 오프라인 명령을 실행하고, `find_effects_by_type` 호출 시에는 명시적으로 `keyword`와 `limit` 인자를 전달하세요.

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 자주 묻는 질문 (FAQ)

### 1. `hey-jian-wei/jianying-mcp`에 스티커 도구나 `add_text_bubble` / `add_text_effect`가 포함되어 있나요?
아니요. commit `f312beac6091c9580e85edb4094878916b7b983d` 기준 `jianyingdraft/server.py`와 `jianyingdraft/tool/*.py`를 감사한 결과 **실제 구현된 도구는 20개**이며 **스티커 도구는 전혀 없습니다**. `README.md`에는 `add_text_bubble`과 `add_text_effect`가 언급되어 있지만 `text_tool.py`에는 두 함수 모두 존재하지 않습니다.

### 2. 왜 `jianying-mcp`에 단독으로 공격적인 정적 docstring 압축을 쓰면 안 되나요?
`add_text_segment`(`1,434` 원본 토큰)는 `style`, `clip_settings`, `border`, `background`를 비타입 `Optional[Dict[str, Any]]`로 선언하고 30개 중첩 키를 전적으로 설명문 안에만 기록해 두었습니다. 정적 트렁케이션(`→ 182`)은 해당 계약을 지워버리는 반면, `mcp_discover`는 평소에 **94.2%**(`6,718 → 387`)를 절감하면서도 필요할 때 전체 딕셔너리 문서를 반환합니다.

### 3. `jianying-mcp`에서 Layer 2 응답 비대화는 왜 발생하나요?
`create_draft` → `create_track` → `add_*_segment` → `add_*_keyframe` → `export_draft`로 이어지는 순차 ID 체이닝이 매 턴 `ToolResponse` JSON을 재전송하며, `find_effects_by_type`의 기본값이 `limit=None`("None은 전체 반환을 의미")으로 되어 있어 거대한 카탈로그 덤프를 유발하기 때문입니다.

### 4. 도구가 20개뿐인데 왜 `jianying-mcp`에 `Deep schemas` 태그가 붙나요?
FastMCP가 `Optional[List[Optional[float]]]`(`add_video_effect.params`, `add_audio_effect.params`)를 깊이 4의 JSON Schema(`anyOf → array → items → anyOf[number, null]`)로 확장하기 때문입니다.

### 5. `jianying-mcp` 수치는 로컬 측정인가요, 공개 저장소 추출인가요?
명시적으로 **공개 저장소 스키마 추출**(`public_repo_extracted`)이며, `hey-jian-wei/jianying-mcp` commit `f312beac6091c9580e85edb4094878916b7b983d`에서 워크스테이션 5개 상주 서버 기준선(`193`개 도구 = `99,331 → 387` tok/턴, `-99.6%`)과 동일한 `schema_minifier.py` 공식으로 결정론적 추출을 수행했습니다.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 토큰 소모 마스터 벤치마크](../roundups/50-mcp-token-benchmark.md)
- [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [EditRoom MCP 토큰 벤치마크](../tools/editroom.md)
- [Adobe Premiere Pro MCP 토큰 벤치마크](../tools/premiere-pro.md)
- [DaVinci Resolve MCP 토큰 벤치마크](../tools/davinci-resolve.md)
- [한국어 벤치마크 색인](../index.md)
