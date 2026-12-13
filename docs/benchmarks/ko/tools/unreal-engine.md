[English](../../en/tools/unreal-engine.md) | [简体中文](../../zh-CN/tools/unreal-engine.md) | [한국어 벤치마크 색인](../index.md) | [비디오·크리에이티브 MCP 총집](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Unreal Engine MCP (`flopperam/unreal-engine-mcp`) 토큰 벤치마크: 블루프린트 QA 독스트링, 절차적 도구 난립, 그리고 그래프 덤프 함정

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). 아래 6가지 토큰 절감 솔루션은 모두 강점과 현실적 한계를 기준으로 공정하게 평가했으며, `hardfence` 자체의 제약(`stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 가감 없이 밝힙니다. 모든 수치는 `uvx hardfence mcp-audit`로 로컬 검증할 수 있습니다.

**43개 툴** 기준 **11,588 원본 토큰**(도구 당 평균 **269 tok**)을 사용하는 [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp)는 3만–4만 토큰대의 영상/엔진 브리지에 비해 가벼워 보입니다. 하지만 추출된 스키마를 열어보면 하나의 서버 안에 두 가지 대표적인 MCP 안티패턴—**블루프린트 독스트링 내부에 박힌 내부 QA 검증 체크리스트**와 **12개 이상의 단일 목적 절차적 월드 빌딩 도구 난립**—이 공존하며, 런타임에는 **기본값이 전부 켜진 블루프린트 그래프 덤프 함정**까지 겹칩니다.

정적 압축으로 장황한 설명문을 걷어내면 Unreal의 초기 스키마는 **압축 후 6,193 토큰(`53.4%` 잔존)**으로 줄어듭니다(Unity의 `67.9%`보다 개선된 수치). 하지만 여전히 매 턴-1마다 6천 토큰 이상을 지불해야 하므로, 지연 탐색 폴딩(**387 tok/턴**, **`-96.7%`**, `절감 11,201` 토큰)이 필요합니다.

---

## 데이터 출처 경계 및 핵심 실측 지표

**데이터 출처:** **공개 저장소 스키마 추출** (`public_repo_extracted`)

| 측정 항목 | 검증된 수치 / 출처 |
| :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** (`public_repo_extracted`) |
| **검증 근거 (`evidence_ref`)** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (커밋 `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **노출 도구 수 (`tool_count`)** | **43개 툴** |
| **원본 스키마 비용 (`raw_tokens`)** | **11,588 토큰/턴** (도구 당 평균 **269 토큰**) |
| **압축 후 스키마 (`minified_tokens`)** | **6,193 토큰** (원본 대비 **`53.4%`**, `-46.6%`) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 토큰/턴** (원본 대비 **`-96.7%`**, `절감 11,201` 토큰) |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Tool sprawl` |
| **토큰 산출 공식** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **검증 경계 안내:** `unreal-engine` 수치는 실행 중인 로컬 Unreal Editor에 대한 직접 프로세스 프로빙 대신, 위 고정 커밋의 `Python/unreal_mcp_server_advanced.py`에서 추출한 전체 도구 스키마를 결정론적 공식으로 계산한 **공개 저장소 스키마 추출** 결과입니다.

멀티 툴 워크스테이션에서 5개 상주 서버 기준선(`davinci-resolve`: 37 / `39,780`, `libtv`: 70 / `38,413`, `chrome-devtools`: 33 / `9,165`, `editroom`: 44 / `8,502`, `gbrain`: 9 / `3,471`)이 이미 **193개 툴 = 99,331 tok/턴**(`387` 폴딩 시 `-99.6%`)을 차지하고 `comfy-mcp`(**39개 툴 ≈ 19,341 tok/턴**, `v0.10.0` 실시간 `17,510`)가 118k를 넘기는 상황에서, Unreal의 `11,588` 토큰은 이미 무거운 접두사를 한층 더 압박합니다.

---

## 1계층 해부: 하나의 43개 툴 서버에 공존하는 두 가지 스키마 악취

`unreal-engine.json`의 43개 툴을 전수 조사하면 분포가 극단적으로 치우쳐 있음을 알 수 있습니다. **단 3개의 블루프린트 그래프 도구가 전체 11,588 원본 토큰 중 4,374 토큰(`37.7%`)을 차지**합니다.

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 잔존 비율 | 구조적 비대화 원인 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1,888** | **522** | `27.6%` | 4,823자 독스트링에 QA 상태(`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) 내장 + 23개 속성(`20 anyOf`) |
| 2 | `add_node` | **1,277** | **201** | `15.7%` | 3,771자 독스트링에 6개 카테고리 23종 `K2Node` 타입 목록 인라인 수록 |
| 3 | `set_node_property` | **1,209** | **304** | `25.1%` | 3,157자 독스트링에 Phase 1–3 시맨틱 액션 + 코드 예제 4개 + 14개 속성(`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54.0%` | 960자 설명 + 13개 구조 파라미터(`span_length`, `cable_sag_ratio`, `dry_run` 등) |
| 5 | `create_aqueduct` | **529** | **277** | `52.4%` | 963자 설명 + 13개 수로 구조 파라미터(`arches`, `tiers`, `pier_width`, `dry_run` 등) |

### 악취 1: 독스트링 안에 박힌 QA 체크리스트와 `K2Node` 매뉴얼
Unity의 `manage_physics`(설명문 압축 시 7.3%만 감소)와 달리 Unreal의 상위 3개 블루프린트 도구는 산문 텍스트가 주범입니다. `set_blueprint_variable_properties`는 매 턴 **4,823자**짜리 QA 검증 로그(`✅ PASS`, `` `⚠️ NOT returned by get_variable_details()` ``, `❌ UNRESOLVED`, `/Script/...` enum)를 싣고, `add_node`와 `set_node_property`는 `K2Node` 카탈로그와 예제를 인라인으로 담습니다. 정적 압축을 적용하면 이 3개 도구는 **4,374 → 압축 후 1,027 토큰(`-76.5%`)**으로 크게 줄지만, 나머지 40개 도구가 남아 전체 서버 **6,193 토큰(`53.4%`)**이 여전히 컨텍스트에 고정됩니다.

### 악취 2: 절차적 월드 빌딩 도구 난립과 레거시 잔재
43개 툴 중 12개 이상이 단일 목적 건축 생성기(`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` `548`, `create_aqueduct` `529`)이며, 일부 설명에는 `` `"perfect for dramatic TikTok reveals"` `` 같은 데모 문구와 `get_actors_in_level`의 레거시 `random_string` 인자까지 남아 있습니다. 지연 BM25 폴딩은 실제 건축 요청이 있을 때만 이를 호출하고 평상시에는 43개 전체를 **387 tok/턴(`-96.7%`)**으로 접어줍니다.

---

## 2계층 비용 메커니즘: 블루프린트 그래프 덤프 함정

런타임에서는 **Layer 2 (`tools/call`) 응답 비대화**가 Layer 1보다 더 큰 위험을 만듭니다.
- **`read_blueprint_content` (`322` 원본):** 5개 불리언 플래그(`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`)의 기본값이 **전부 `true`**입니다. 명시적으로 끄지 않으면 블루프린트 전체를 덤프합니다.
- **`analyze_blueprint_graph` (`287` 원본):** `include_node_details`, `include_pin_connections`, `trace_execution_flow`가 **전부 `default: true`**여서 수백 개의 `K2Node`와 핀 연결 배열이 컨텍스트를 덮어버립니다.
- **`get_blueprint_function_details` (기본 `include_graph: true`) 및 페이지네이션 없는 `get_actors_in_level`:** 매 후속 턴마다 재전송되는 거대한 반복 JSON을 생성합니다.

반드시 `include_event_graph=false` 같은 플래그 제한과 함께 **Terse** 무손실 압축(반복 배열 **40%–80%+** 절감) 또는 **`hardfence`의 `16KB`(`16,384 B`) 절단 상한**을 결합해야 합니다.

---

## Unreal Engine을 위한 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주력 계층 | 지원 클라이언트 및 전송 방식 | 절감 폭 / 메커니즘 | 정직한 트레이드오프 및 요구사항 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API 및 Claude Code 전용 | `defer_loading: true`로 초기 약 **~85%** 절감 | Claude 생태계 종속(Cursor/Codex/Antigravity 불가); Layer 2 응답 압축 0 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + 선택적 상한 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`, OAuth) | `get_tool_schema` + `invoke_tool`로 초기 **70%–97%**; `--shrinkfit`(>2만 자) | Rust/PyO3/napi-rs 네이티브 바이너리 의존; 오프라인 세션 과금 및 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + 보안 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | BM25 지연 탐색 + 도구 포이즈닝(TPA) 격리 및 SARIF | Go 데몬 + Web UI + 승인 게이트 운영 부담; 무손실 Layer 2 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (격리) | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | Web GUI로 UE5 MCP를 독립 Workspace에 격리 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부 턴별 폴딩 없음; 업스트림 유지보수 둔화 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | 모든 `stdio` MCP 클라이언트 (중첩 가능) | 무손실 JSON 압축 **40%–80%+** (`__terse_dict__`/`__terse_table__`; GitHub API 59.1%) | **Layer 1 스키마 미폴딩**; Layer 1 폴더와 병행하지 않으면 UE5의 11,588 초기 토큰이 그대로 유지 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | `<0.2ms` BM25로 **`11,588 → 387` tok/턴(`-96.7%`)** + `16KB` 레일 + 오프라인 포렌식 | **`stdio` 전용** (Web UI, 원격 HTTP/OAuth 없음); **Python >=3.11** 필수; Terse식 무손실 직렬화 대신 `16KB` 하드 절단 적용 |

### UE5 개발 환경별 최적 선택
- **블루프린트 집중 디버깅 세션:** `read_blueprint_content`와 `analyze_blueprint_graph`가 노드·핀 배열을 반복 반환하므로, **Layer 1 폴더(`hardfence mcp-diet` 또는 `mcp-compressor`) 아래에 `Terse`를 직렬 연결**하면 `387` 토큰 초기 폴딩과 `40%–80%+` 무손실 그래프 압축을 동시에 얻습니다.
- **Cursor + Claude Code 기반 무의존성 `stdio` 구성:** **`hardfence`**는 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 0개)만으로 Unreal의 Layer 1 비대화를 `96.7%` 제거하고 폭주하는 액터/그래프 덤프를 `16KB`에서 차단합니다.

---

## 60초 로컬 자가 점검 및 워크플로별 선택 가이드

```bash
# 1. Unreal Engine 및 멀티 서버 Layer 1 콜드 스타트 비용 오프라인 점검
uvx hardfence mcp-audit

# 2. 7일 로그에서 캐시 붕괴와 블루프린트 덤프 비대화 구분
uvx hardfence autopsy --days 7
```

| Unreal Engine MCP 시나리오 | 권장 구성 |
| :--- | :--- |
| 로컬 프록시 없는 Claude Code 전용 UE5 워크플로 | **Anthropic `defer_loading: true`** (`read_blueprint_content` 플래그 제한 병행) |
| 멀티 클라이언트 로컬 `stdio` (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` tok/턴 + `16KB` 상한 + `token-autopsy`) 또는 **`mcp-compressor`** |
| 절단 없이 거대한 UE5 블루프린트 그래프 및 액터 목록 검사 | **Layer 1 폴더 (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| 원격 HTTP/SSE 공유 게이트웨이 또는 미검증 커뮤니티 MCP 사용 | **`Atlassian mcp-compressor`** (HTTP/OAuth) 또는 **`mcpproxy-go`** (TPA 격리) |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 단 3개의 블루프린트 도구가 `unreal-engine-mcp` 원본 토큰의 37.7%를 차지하나요?
`set_blueprint_variable_properties`(`1,888` 원본), `add_node`(`1,277` 원본), `set_node_property`(`1,209` 원본)가 수천 자에 달하는 QA 검증 체크리스트(`✅ PASS`, `⚠️ NOT returned`), `K2Node` 카탈로그, 인라인 코드 예제를 설명란에 직접 넣었기 때문입니다(합계 `4,374` / `11,588` 토큰).

### 2. Layer 1을 폴딩했는데도 왜 세션 도중 `read_blueprint_content`가 컨텍스트를 터뜨리나요?
`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`가 모두 기본 `true`이고 `analyze_blueprint_graph`의 추적 플래그도 전부 `true`이기 때문입니다. 불필요한 플래그를 끄고 **Terse** 또는 `hardfence`의 `16KB` 절단 가드를 함께 사용하세요.

### 3. Unreal Engine MCP는 Unity MCP, Blender MCP에 비해 스키마 무게가 어떤가요?
원본 Layer 1 스키마 기준 `unreal-engine`(**11,588** 토큰, 43툴)은 [Blender MCP](../tools/blender.md)(**5,551** 토큰, 26툴)과 [Unity MCP](../tools/unity.md)(**32,856** 토큰, 50툴)의 중간에 위치합니다. `hardfence mcp-diet`로 폴딩하면 세 서버 모두 동일한 **387 tok/턴**으로 수렴합니다.

### 4. `uvx hardfence mcp-audit` 실행 시 Unreal Editor를 켜 두어야 하나요?
설정한 MCP 서버가 독립 Python 스크립트(`unreal_mcp_server_advanced.py`)로 Unreal C++ 플러그인 소켓 연결 전에 도구를 등록한다면 `mcp-audit`가 즉시 `tools/list`를 읽습니다. 에디터 소켓 응답 후 동적 등록하는 변형 서버라면 에디터를 연 상태로 점검하세요.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 실측 총표 (총괄 벤치마크)](../roundups/50-mcp-token-benchmark.md)
- [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP 토큰 벤치마크](../tools/unity.md)
- [Blender MCP 토큰 벤치마크](../tools/blender.md)
- [After Effects MCP 토큰 벤치마크](../tools/after-effects.md)
- [한국어 벤치마크 색인](../index.md)
