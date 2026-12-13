[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [비디오 및 크리에이티브 MCP 벤치마크](../roundups/video-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# Blender MCP (`blender-mcp`) 토큰 소모 벤치마크: 공식 26개 도구, RST 문서 비대화 및 93.0% 폴딩 최적화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

크리에이티브 엔지니어가 "Blender MCP"라는 말을 들으면 흔히 Polyhaven 텍스처나 Sketchfab 모델을 연결해 주는 서드파티 마켓플레이스 플러그인을 떠올립니다. 하지만 **Blender Lab의 공식 `blender-mcp`** 확장(`ant.dir.gh.blender.blender-mcp`)을 직접 프로빙해 보면 완전히 다른 엔지니어링 중심의 **26개 도구 아키텍처**가 드러나며, 매 턴 **5,551 원본 토큰**(**도구 당 214 토큰**)을 소비합니다.

의외인 점은 Blender에서 가장 큰 초기 토큰 낭비 요인이 3D 지오메트리 파라미터가 전혀 아니라는 것입니다. **전체의 31.8%(`1,767` 토큰)가 단 세 개의 내장 RST 문서 도구**(`get_python_api_docs`, `search_manual_docs`, `search_api_docs`)에서 발생하며, 여기에 Pydantic의 `title`/`outputSchema`/`annotations` 메타데이터 노이즈와 대화형·CLI 이중 도구 쌍이 더해집니다. 이 26개 도구를 `hardfence mcp-diet`로 폴딩하면 첫 턴 부하가 **턴당 387 토큰(-93.0%)**으로 떨어집니다.

---

## 측정 출처 및 핵심 지표

| 지표 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** (`local_measured`) | `mcp_probe.probe_server`를 통한 라이브 `stdio` `tools/list` 프로빙 |
| **증거 참조** | Claude Desktop 확장 `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), 확장 `v1.0.1` / 패키지 `v1.0.0`, `GPL-3.0-or-later`) | 공식: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **노출 도구 수 (`tool_count`)** | **26개** | 대화형 + `--background` CLI `bpy`, RST 문서, `.blend` 진단, 씬/뷰포트 |
| **원본 스키마 비용 (Layer 1)** | **5,551 tok/턴** | 3개 RST 문서 도구만으로 `1,767` 토큰(`31.8%`) 소비 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **214 tok** | `get_python_api_docs`(806)와 FastMCP 메타데이터로 인해 상승 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **1,982 tok/턴** (`-64.3%`) | `title`, `outputSchema`, `annotations` 및 긴 RST 설명문 제거 |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** (`-93.0%`) | 고정 `mcp_discover` + `mcp_invoke` 마이크로커널 |
| **비대화 진단 태그** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `title` 필드 `56`개; `outputSchema` `24/26`; `annotations` `26/26`; 22개 항목 `area_ui_type` 열거형 |

> **생태계 범위 참고:** 이 벤치마크는 **Blender Lab 공식 `blender-mcp`**(`https://projects.blender.org/lab/blender_mcp`)를 측정한 결과이며, 검증된 26개 도구에는 Polyhaven, Sketchfab, Hyper3D Rodin 또는 Hunyuan3D 연동 기능이 **전혀 포함되어 있지 않습니다**. 별도의 커뮤니티 포크인 `ahujasid/blender-mcp`는 다른 스키마 표면에서 마켓플레이스 에셋 도구를 노출하므로 이번 공식 26개 도구 실측에 혼용하지 않았습니다.

---

## 아키텍처 심층 분석: 26개 도구, 이중 CLI 쌍 및 메타데이터 비대화

Blender Lab의 `blender-mcp`는 26개 도구를 여섯 개 그룹으로 구성합니다.

1. **Python 실행 (2개):** `execute_blender_code`(`result` 딕셔너리를 반환하는 라이브 대화형 Blender 애드온 `bpy`) 및 `execute_blender_code_for_cli`(`blender --background <blend_file>`).
2. **내장 RST 문서 (3개):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Blend 파일 진단 — 대화형 + `*_for_cli` 이중 쌍 (10개):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5개 `*_for_cli` 미러 도구.
4. **씬 그래프 검사 (2개):** `get_objects_summary`, `get_object_detail_summary`.
5. **뷰포트 스크린샷, 레이아웃 및 렌더 (5개):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **워크스페이스 탐색 (4개):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### Blender Lab `blender-mcp`에서 가장 무거운 상위 5개 도구

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 | 감소율 | 비대화 원인 |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90.1% | `*` / `X.*` 탐색과 6가지 응답 `kind` 변형(`exact` 32 KB 컷오프, `namespace`, `definition`, `partial`, `suggestions`, `missing`)을 설명하는 **2,459 문자 docstring** + `outputSchema` & `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76.5% | 내장 매뉴얼 RST 대상 공백 토큰화, 불용어 제거, `context`, `index` 확장을 설명하는 **1,065 문자 docstring** + `outputSchema` & `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76.3% | 내장 Python API RST에 대해 `search_manual_docs`를 미러링하는 **1,074 문자 docstring** + `outputSchema` & `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33.9% | **22개 항목 `area_ui_type` 열거형**(`VIEW_3D`부터 `PREFERENCES`까지) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71.0% | `bpy`, `result` 딕셔너리, 백그라운드 거부를 설명하는 **345 문자 docstring** + `outputSchema` + `annotations`(`destructiveHint: true`) |

세 가지 구조적 요인이 합쳐져 `5,551 → 1,982` (`-64.3%`) 압축 폭을 설명합니다: RST 검색 가이드(`1,767` 토큰 = `31.8%`), FastMCP 메타데이터(`title` 키 `56`개, `outputSchema` `24/26`, `annotations` `26/26`), 그리고 6쌍의 대화형/`*_for_cli` 이중 구조입니다.

---

## 2계층 비용 구조 분석: 다중 서버 중첩 및 Layer 2 씬/이미지 덤프

### Layer 1: 다중 서버 컨텍스트 압박 및 렌더링 캐시 붕괴
Blender(`5,551`)를 [`comfy-mcp`](../tools/comfy-mcp.md)(`39`개 도구 ≈ `19,341` tok/턴 잠금 기준선; 라이브 `v0.10.0` `17,510`)와 함께 묶기만 해도 이미 턴당 `24,800` 토큰을 넘기며, 5개 상주 워크스테이션 기준선(**193개 도구 = 99,331 → 387 tok/턴, `-99.6%`**: `davinci-resolve` 37/39,780; `libtv` 70/38,413; `chrome-devtools` 33/9,165; `editroom` 44/8,502; `gbrain` 9/3,471)에 추가하면 초기 스키마만 `104,000` 토큰을 초과합니다. Cycles/EEVEE 뷰포트 렌더링(`render_viewport_to_path`)과 백그라운드 `.blend` 실행은 **5분 Prompt Cache TTL**을 일상적으로 초과해 전체 캐시 쓰기 재로딩을 유발합니다.

### Layer 2: `blender-mcp`의 `tools/call` 페이로드 눈덩이 현상
- **`get_objects_summary` & `get_object_detail_summary`:** 대규모 씬에서는 전체 컬렉션 트리, 트랜스폼, 모디파이어, 제약 조건, 머티리얼/데이터 블록 참조가 모두 덤프됩니다.
- **`get_screenshot_of_area_as_image` & `get_screenshot_of_window_as_image`:** 두 도구 모두 기본값이 `size_limit_in_bytes=0`이어서 전체 Base64 PNG 페이로드를 대화 이력에 그대로 주입합니다. 룩뎁(lookdev) 반복 중간에는 `render_thumbnail_to_path` 또는 `get_screenshot_of_window_as_json`을 쓰는 편이 낫습니다.
- **`get_python_api_docs` & `search_*_docs`:** 최대 **32 KB** RST 텍스트 + `examples`(`{path, content}`)를 반환하거나, `index` 확장 시 `max_results=20` 결과가 대량으로 유입됩니다.
- **`execute_blender_code`:** `bpy` 조회에서 나온 무제한 `result` 딕셔너리가 이후 모든 턴에서 반복 재생됩니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 계층 및 전송 방식 | 실측 / 공개 보고 절감폭 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`managed-api`, `mcp_toolset`) | 초기 **~85%** 절감 (Anthropic Engineering) | 로컬 프록시 없음; 프롬프트 캐시 경계 유지; 선택 정확도 향상 | Anthropic API 및 Claude Code 전용 (Cursor/Codex/Antigravity 미지원); 인덱싱을 위해 전체 페이로드 전송; Layer 2 상한 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Layer 1 (`stdio`, `streamable-http`, `sse` + OAuth) | 초기 **70%–97%**; 선택형 `--shrinkfit` (>2만 문자) | Rust 코어(`Apache-2.0`) + Python/TS 바인딩; HTTP/SSE/OAuth 및 복구형 `--shrinkfit` 지원 | 컴파일된 Rust/PyO3/napi-rs 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 (`stdio`, `streamable-http`, `sse`) | BM25 top-K 대폭 절감 (40/128개 도구 한도 우회) | Go 바이너리 + Web UI; Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔 | 데몬 라이프사이클과 격리 승인이 1인 Blender 스크립팅에는 부담이 될 수 있음; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 격리 (`stdio`, `streamable-http`, `sse`) | 워크스페이스 분할 단위에 따라 달라짐 | Docker/Node.js Web GUI로 워크스페이스 격리 및 도구별 토글 제공 | Docker + DB 필요; 활성 워크스페이스 내부에서는 턴별 자동 BM25 폴딩 없음; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Layer 2 (`stdio`, Python) | GitHub 페이로드 **59.1%**, JSON **40%–80%+**, MCP 결과 비용 **22.6%** | 무손실 구조 직렬화(`__terse_dict__`, `__terse_table__`); Layer 1 폴딩기 아래에 결합 가능 | **Layer 1 `tools/list` 폴딩 없음**; 일회성 포맷 안내 오버헤드; Turn-1 절감을 위해 Layer 1 폴딩기 필요 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 (`stdio`, Python `>=3.11`) | Blender **93.0%** (`5,551 → 387`); 5개 상주 서버 **99.6%** (`99,331 → 387`) | 순수 Python 표준 라이브러리 (의존성 0, AST 검증 네트워크 0); `<0.2ms` BM25 폴딩; `16KB` 상한으로 32 KB RST/씬 덤프 방어; 오프라인 포렌식 | **`stdio` 전용** (Web UI, HTTP, OAuth 미지원); Python `>=3.11`; 무손실 Terse 압축 대신 `16KB` (`16,384 B`) 하드 트렁케이션 |

---

## 시나리오별 의사결정 매트릭스 및 60초 CLI 자가 진단

| 시나리오 | 최적 선택 | 선정 이유 |
| :--- | :--- | :--- |
| **Claude Desktop / Claude Code 전용** | **Anthropic Tool Search (`defer_loading`)** | 로컬 프록시 없이 네이티브로 초기 약 85% 절감 |
| **다중 클라이언트 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | `blender-mcp` `5,551 → 387` (`-93.0%`), `comfy-mcp`(`39`개 도구, `19,341 → 387`)와 조합, 초대형 RST/씬 덤프를 `16KB`에서 차단 |
| **로컬 Blender와 원격 HTTP/OAuth API 혼용** | **Atlassian Labs `mcp-compressor`** | Streamable HTTP, SSE, OAuth 및 `--shrinkfit` 지원 |
| **신뢰할 수 없는 커뮤니티 3D/엔진 MCP** | **`mcpproxy-go`** | BM25 지연 로딩 + TPA 격리 및 SARIF 보안 점검 |
| **거대한 `get_objects_summary` JSON을 무손실 검사** | **Layer 1 폴딩기 + `Terse`** | 스키마를 접으면서 컬렉션/오브젝트 JSON을 40–80%+ 압축 |

네트워크 호출 0건인 아래 세 가지 오프라인 명령으로 Blender 스택을 감사하고 폴딩을 활성화하세요.

```bash
uvx hardfence mcp-audit
uvx hardfence autopsy --days 7
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 이 Blender MCP 벤치마크에는 Polyhaven, Sketchfab 또는 Hyper3D Rodin 도구가 없나요?
로컬에서 프로빙한 공식 **Blender Lab `blender-mcp`** 확장(`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`)은 `bpy` 실행, 내장 RST 문서, `.blend` 진단, 씬 요약, 스크린샷/렌더 및 워크스페이스 이동을 위한 **26개 도구**를 노출하며 마켓플레이스 도구는 **0개**이기 때문입니다. 해당 연동 도구는 별도의 커뮤니티 포크인 `ahujasid/blender-mcp`에 속합니다.

### 2. 왜 세 개의 문서 도구가 Blender MCP 초기 토큰의 31.8%나 차지하나요?
`get_python_api_docs`(`806`), `search_manual_docs`(`481`), `search_api_docs`(`480`)가 `outputSchema` 및 `annotations`와 함께 검색 문법 가이드, 불용어 목록, 6종 응답 스키마(`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`)를 docstring에 포함하고 있기 때문입니다(`1,767 / 5,551 = 31.8%`).

### 3. 왜 `blender-mcp`에는 6개 도구에 대해 `*_for_cli` 중복 도구가 있나요?
대화형 도구(`execute_blender_code`와 5개 `get_blendfile_summary_*` 도구)는 실행 중인 Blender 애드온과 통신하는 반면, `*_for_cli` 미러는 `blend_file`을 받아 `blender --background`를 실행합니다. 이 이중화로 인해 도구 목록이 26개로 늘어나고 매 쌍마다 Pydantic 메타데이터가 반복됩니다.

### 4. Blender MCP에서 가장 큰 Layer 2 런타임 토큰 비대화를 일으키는 호출은 무엇인가요?
`get_objects_summary`(컬렉션 트리), `get_object_detail_summary`(모디파이어/제약/머티리얼), `get_python_api_docs`(최대 `32 KB` RST + 예시), `search_*_docs`(`max_results=20`, `index` 확장), 그리고 `size_limit_in_bytes=0`으로 호출된 `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image`입니다.

### 5. `hardfence mcp-diet`는 Blender의 22개 항목 `area_ui_type` 열거형을 보존하나요?
네. 대기 상태에서 `mcp-diet`는 26개 도구를 `5,551`에서 `387` 토큰/턴(`-93.0%`)으로 폴딩합니다. 이후 `mcp_discover("screenshot area")`를 질의하면 `VIEW_3D`부터 `PREFERENCES`까지 22개 `area_ui_type` 열거형 값을 모두 포함한 `get_screenshot_of_area_as_image` 스키마를 온디맨드로 반환합니다.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 토큰 소모 마스터 벤치마크](../roundups/50-mcp-token-benchmark.md)
- [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [ComfyUI MCP (`comfy-mcp`) 토큰 벤치마크](../tools/comfy-mcp.md)
- [Unity MCP 토큰 벤치마크](../tools/unity.md)
- [Unreal Engine MCP 토큰 벤치마크](../tools/unreal-engine.md)
- [한국어 벤치마크 색인](../index.md)
