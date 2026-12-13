[English](../../en/tools/premiere-pro.md) | [简体中文](../../zh-CN/tools/premiere-pro.md) | [비디오 및 크리에이티브 MCP 벤치마크](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# Adobe Premiere Pro MCP 토큰 벤치마크: 283개 도구, 38,042 토큰, 그리고 검색 모드의 함정

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

Model Context Protocol(MCP)을 통해 AI 에이전트를 **Adobe Premiere Pro**에 연결하면 타임라인 조립, 클립 트리밍, 오디오 덕킹(Ducking), `.mogrt` 텍스트 오버레이 작업이 결정론적 도구 호출로 바뀝니다. 하지만 실제 포스트 프로덕션 스택에서 `hetpatel-11/Adobe_Premiere_Pro_MCP`를 전체 도구 세트(`full`) 모드로 전환하면 첫 턴(Turn-1) 컨텍스트 예산이 순식간에 소진됩니다.

**데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`) — 로컬 `stdio` 라이브 프로빙(`mcp_probe.probe_server`로 `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` 실행)으로 수집했으며, `hardfence`의 결정론적 토큰 추정식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)을 사용했습니다.

---

## 핵심 지표 및 워크스테이션 맥락

| 지표 항목 | 실측 수치 | 비고 |
| :--- | :---: | :--- |
| **측정 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` `tools/list` 라이브 캡처 |
| **증거 참조 (`evidence_ref`)** | `PREMIERE_MCP_TOOLSET=... npx -y adobe-premiere-pro-mcp` | `hetpatel-11/Adobe_Premiere_Pro_MCP` (`full` 모드) |
| **노출 도구 수 (`full` 모드)** | **283개** | 기본 검색 모드는 **5개** 메타 도구(**839** 원본 토큰)만 노출 |
| **턴당 원본 스키마 토큰 (`raw_tokens`)** | **38,042** | `full` 모드에서 매 턴 시스템 컨텍스트에 주입 |
| **도구 당 평균 토큰 (`avg_tokens_per_tool`)** | **134** | 168개의 최소 스텁(stub)으로 인해 평균이 낮아짐 |
| **정적 스키마 압축 후 (`minified_tokens`)** | **29,280** (−23.0%) | 설명 제거 후에도 구조적 배열과 열거형이 그대로 남음 |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387** | 고정 2-도구 마이크로커널(`mcp_discover` + `mcp_invoke`) |
| **초기 스키마 절감률** | **99.0%** | `38,042 → 387` tok/턴 |
| **비대화 진단 태그** | `Deep schemas`, `Redundant enums`, `Metadata noise` | 복합 광고 빌더 + 트랜지션/MOGRT 옵션 |

Premiere Pro 역시 단독으로 실행되는 경우가 드뭅니다. 기준이 되는 **5개 상주 프로덕션 워크스테이션 스택**—`davinci-resolve`(`37`개 도구 / `39,780` tok/턴), `libtv`(`70`개 도구 / `38,413` tok/턴), `chrome-devtools`(`33`개 도구 / `9,165` tok/턴), `editroom`(`44`개 도구 / `8,502` tok/턴), `gbrain`(`9`개 도구 / `3,471` tok/턴)—에서는 **193개 도구가 99,331 tok/턴**을 소비하고, `hardfence mcp-diet`로 폴딩 시 **387 tok/턴(-99.6%)**으로 줄어듭니다. 여기에 `comfy-mcp`(**39개 도구 ≈ 19,341 tok/턴**, 로컬 `v0.10.0` 프로브는 `17,510`)와 `full` 모드의 Premiere Pro(`+38,042` tok/턴)까지 더하면 Turn-1 스키마 오버헤드가 **156,000 토큰**을 넘어섭니다.

---

## 아키텍처 및 스키마 감사: 283개 도구, 168개 스텁, 그리고 CEP IPC

도구 당 `134` 토큰이라는 평균치만 보면 `adobe-premiere-pro-mcp`가 `davinci-resolve`(`37`개 도구, `39,780` tok, 도구 당 `1,075` 평균)나 `after-effects`(도구 당 `390` 평균)보다 훨씬 가벼워 보입니다. 하지만 5,924줄에 달하는 `tools/list` 스키마 스냅샷을 뜯어보면 그 평균이 왜 착시인지 드러납니다.

1. **CEP 패널 하트비트 + 파일 기반 ExtendScript IPC:** `verify_premiere_connection`은 Premiere Pro를 실행하거나 감지한 뒤 **CEP 패널** MCP Bridge 하트비트를 대기합니다. 개별 변경 작업은 ExtendScript로 파일 기반 IPC 왕복을 거치므로, `add_to_timeline_batch`(`578` 원본 / `232` 압축 후)는 스키마 문서에서 *클립당 한 번씩 파일 왕복을 도는 대신 단일 ExtendScript 패스 내부에서 루프를 돌기 때문에 약 50배 빠르다*고 명시하고 있으며, `apply_audio_effect_to_all_clips` 역시 단일 ExtendScript 호출로 활성 시퀀스의 모든 클립에 오디오 이펙트를 일괄 적용합니다.
2. **내장 검색 파사드 vs `full` 모드 상한 돌파:** `PREMIERE_MCP_TOOLSET=full`(`283`개 도구, `38,042` 토큰)에서도 #1~#3번 도구는 자체 지연 탐색 계층인 `search_tools`(도구 이름, 설명, 카테고리, 인자명 대상 BM25 + 대소문자 무시 정규식), `get_tool_schema`, `invoke_tool`입니다. 기본 검색 모드는 Cursor의 40개 도구 상한과 OpenAI의 128개 함수 한도를 피하기 위해 **5개 메타 도구(`839` 원본 토큰)**만 노출합니다. 반대로 `full` 모드를 켜면 **283개 도구**가 한꺼번에 노출되어 Cursor 상한을 **7배 이상**, OpenAI 상한을 **2.2배 이상** 초과합니다.
3. **무거운 스팟 빌더를 가리는 168개 최소 스텁:** **283개 도구 중 정확히 168개**가 `"Premiere Pro expanded operation: ..."` 접두사와 `"additionalProperties": {}` 스키마를 가진 최소 스텁(예: `set_uniform_scale`, `freeze_frame`, `nest_clips`, `consolidate_and_transfer`)이어서 전체 평균을 낮추는 반면, 복합 빌더들은 거대하게 부풀어 있습니다.
4. **스키마에 문서화된 ExtendScript 우회 기법:**
   - **`detect_silence`의 `ffmpeg` 우회:** Premiere의 ExtendScript API에는 오디오 레벨이나 RMS 측정 기능이 전혀 없습니다(오디오 도구는 게인을 쓸 수만 있고 미터를 읽지 못함). 따라서 `detect_silence`는 `child_process`로 로컬 `ffmpeg`(`silencedetect`)를 실행한 뒤 `split_clip`, `ripple_delete` 또는 `razor_timeline_at_time`으로 컷을 수행합니다.
   - **필수 `.mogrt` 오버레이:** `add_text_overlay`(`601` 원본 / `422` 압축 후)는 Premiere가 순수 텍스트 문자열만으로 타이틀을 생성할 수 없음을 명시하며, 반드시 `.mogrt`(`mogrtPath`)를 넘겨 `AE.ADBE Text` 슬롯(`text`–`text4`)을 구동해야 합니다.

### 가장 무거운 상위 5개 도구 (`PREMIERE_MCP_TOOLSET=full`)

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 비대화 원인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `build_brand_spot_from_mogrt_and_assets` | **1,272** | **873** | 중첩 `clipPlan` 배열, MOGRT 슬롯, 트랜지션 열거형, `applyDefaultPolish` |
| 2 | `assemble_product_spot` | **1,140** | **732** | 멀티 에셋 타임라인 플랜, 페이싱, 오디오 및 타이틀 설정 구조 |
| 3 | `add_text_overlay` | **601** | **422** | 필수 `mogrtPath`, 4개 텍스트 슬롯, 배치 및 타이밍 파라미터 |
| 4 | `add_to_timeline_batch` | **578** | **232** | 단일 패스 ExtendScript 실행용 배치 클립 배열 |
| 5 | `setup_ducking` | **500** | **334** | `duckingWindows` 항목당 4개 키프레임을 생성하며 `add_audio_keyframes` 래핑 |

---

## Layer 1 (`tools/list`) vs Layer 2 (`tools/call`) 비용 분석

- **Layer 1 (`38,042` 원본 / `29,280` 압축 후):** 설명문 제거 압축으로는 고작 **−23.0%**만 줄어듭니다. Premiere의 기본 5-도구 검색 모드는 Premiere 단독 사용 시 `839` 토큰으로 내려주지만, `davinci-resolve`(`39,780`), `after-effects`(`22,250`), `libtv`(`38,413`)를 함께 띄운 다중 서버 워크스테이션에서는 통합되지 않은 개별 검색 파사드가 중첩됩니다. `hardfence mcp-diet`는 설정된 **모든** 로컬 `stdio` 서버를 단일 **387 토큰** 마이크로커널(`mcp_discover` + `mcp_invoke`)로 합쳐, Media Encoder 렌더링이 5분 Prompt Cache TTL을 넘기거나 CEP 패널이 재시작될 때 발생하는 `100k+` 토큰 캐시 미스 페널티를 원천 차단합니다.
- **Layer 2 (`tools/call`):** `list_project_items`(`includeBins: true, includeMetadata: true`), `list_sequence_tracks`(모든 클립 GUID 및 이펙트 속성), 그리고 `apply_audio_effect_to_all_clips`의 클립별 반환 배열이 이후 모든 턴의 대화 이력에서 반복 재생됩니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주요 계층 | 전송 방식 / 클라이언트 | 메커니즘 및 절감 효과 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 | Claude API & Claude Code 전용 | 서버 측 정규식/BM25; 초기 **~85%** 절감 | 로컬 미들웨어 0; Claude 프롬프트 캐시 보존 | Anthropic 종속; Cursor/Codex/Antigravity 미지원; Layer 2 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 | 모든 MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Rust 코어(`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70%–97%** 절감 | 원격 HTTP/SSE/OAuth + `stdio` 지원; 압축 강도 조절 가능 | 컴파일된 Rust/PyO3/napi-rs 네이티브 바이너리 필요; 오프라인 세션 과금 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 | 모든 MCP (`stdio`, HTTP, SSE) | Go 데몬 + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔; 40/128개 한도 우회 | 1인 편집기에는 데몬/Web UI 라이프사이클이 무거움; 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 격리 | 모든 MCP (`stdio`, HTTP, SSE) | Docker/Node.js + DB + Web GUI 네임스페이스/워크스페이스 분할 | `"Video"`와 `"Coding"` 프로필을 깔끔한 GUI로 분리 | 활성 워크스페이스 내부에서는 턴별 자동 폴딩 없음; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** | 모든 `stdio` 클라이언트 | 무손실 구조 JSON (`__terse_dict__` + `__terse_table__`); GitHub **59.1%** / 장황한 JSON **40%–80%+** | `list_project_items` 및 트랙 배열을 무손실 축소; 깔끔한 스택 결합 | Layer 1 스키마 절감 **0%**; 포맷 안내 오버헤드 추가; Layer 1 폴딩기 필요 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *저자*) | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` 클라이언트 | 순수 Python >=3.11 표준 라이브러리 `<0.2ms` BM25 (`387` tok/턴) + `16KB` (`16,384 B`) 상한 + `token-autopsy`; PR **99.0%** (5개 상주 서버 **99.6%**) | 외부 의존성 0개; AST 검증 네트워크 호출 0건; 폴딩과 캐시 포렌식 통합 | **`stdio` 전용** (Web GUI, HTTP, OAuth 미지원); **Python >=3.11** 필수; 무손실 JSON 압축 대신 `16KB` 하드 트렁케이션 |

---

## 60초 로컬 자가 진단 및 시나리오별 의사결정 매트릭스

```bash
# 1. 오프라인으로 콜드 스타트 스키마 측정 (Premiere Pro + CEP 패널 실행 상태 유지)
uvx hardfence mcp-audit

# 2. 최근 7일간 에이전트 로그에서 캐시 붕괴 및 초대형 도구 응답 점검
uvx hardfence autopsy --days 7
```

| Premiere Pro 워크플로우 | 권장 구성 | 이유 |
| :--- | :--- | :--- |
| **Claude Code 전용, 단독 Premiere 서버** | Premiere 검색 모드 (`839` tok) 또는 Anthropic `defer_loading` | 추가 프록시 0개; 도구 수 상한선 훨씬 하회 |
| **다중 서버 NLE 스택 (`PR` + `AE` + `Resolve` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/턴) 또는 `mcp-compressor` | 모든 로컬 `stdio` 서버를 단일 마이크로커널로 통합 폴딩 |
| **장기 편집에서 대용량 빈/트랙 JSON 덤프 빈발** | Layer 1 폴딩기 + **Terse** 스택 | Turn-1 스키마를 줄이면서 클립/트랙 배열을 무손실 압축 |
| **원격 HTTP/OAuth MCP 또는 신뢰할 수 없는 플러그인** | `mcp-compressor` 또는 `mcpproxy-go` | 네이티브 HTTP/OAuth 전송 또는 TPA 격리 지원 |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Premiere Pro MCP는 도구 당 평균이 134 토큰인데도 총 38,042 토큰이나 소비하나요?
`full` 모드의 **283개 도구 중 168개**가 비어 있는 `additionalProperties: {}` 스키마를 가진 최소 `"Premiere Pro expanded operation: ..."` 스텁이기 때문입니다. 이들이 산술 평균을 낮추는 동안 `build_brand_spot_from_mogrt_and_assets`(`1,272` tok)나 `assemble_product_spot`(`1,140` tok) 같은 복합 빌더들이 전체 카탈로그를 `38,042` 토큰까지 끌어올리며 Cursor(40)와 OpenAI(128) 한도를 초과시킵니다.

### 2. Premiere Pro에 이미 5-도구 검색 모드(839 토큰)가 있는데 왜 `mcp-diet`(387 토큰)를 쓰나요?
내장 검색 모드는 Premiere가 단독으로 돌 때는 유용합니다. 하지만 `davinci-resolve`(`39,780`), `after-effects`(`22,250`), `libtv`(`38,413`)를 함께 띄우는 다중 서버 워크스테이션에서는 서버별 검색 파사드가 따로 늘어나 메타 도구만 중복됩니다. `mcp-diet`는 모든 로컬 `stdio` 서버를 공유된 단일 `387` 토큰 인터페이스 뒤에 통합합니다.

### 3. 왜 `detect_silence`는 Premiere 오디오 미터를 읽지 않고 `ffmpeg`를 호출하나요?
Premiere Pro의 ExtendScript API는 오디오 레벨 쓰기(`adjust_audio_levels`, `setup_ducking`)만 지원할 뿐 RMS/레벨 읽기 API를 노출하지 않습니다. 따라서 `detect_silence`는 로컬 `ffmpeg`(`silencedetect`)를 실행한 뒤 ExtendScript 타임라인 명령으로 컷을 수행합니다.

### 4. 프로젝트 데이터를 업로드하지 않고도 `mcp-audit`로 Premiere Pro MCP를 측정할 수 있나요?
네. 로컬 `stdio` 서버가 전체 카탈로그를 노출하도록 Premiere Pro와 CEP 패널을 열어둔 상태에서 `uvx hardfence mcp-audit`를 실행하면 됩니다. 순수 Python 표준 라이브러리만 사용하며 외부 의존성 0개, 네트워크 호출 0건입니다.

---

## 관련 벤치마크 및 탐색

- **전체 마스터 총표:** [50개 MCP 도구 실측 토큰 벤치마크](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 벤치마크:** [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 포스트 프로덕션 도구:** [Adobe After Effects MCP](../tools/after-effects.md) · [Final Cut Pro MCP](../tools/final-cut-pro.md) · [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [EditRoom MCP](../tools/editroom.md)
- **전체 색인:** [한국어 벤치마크 색인](../index.md)
