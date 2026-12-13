[English](../../en/tools/unity.md) | [简体中文](../../zh-CN/tools/unity.md) | [한국어 벤치마크 색인](../index.md) | [비디오·크리에이티브 MCP 총집](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Unity MCP (`CoplayDev/unity-mcp`) 토큰 벤치마크: 50개 메가 툴, 446개 `anyOf` 래퍼, 그리고 2계층 씬 함정

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). 아래 6가지 토큰 절감 솔루션은 모두 실제 강점과 정직한 트레이드오프를 기준으로 공정하게 평가했으며, `hardfence` 자체의 한계(`stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 숨김없이 밝힙니다. 모든 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현 가능합니다.

MCP를 통해 Claude Code, Cursor, Codex CLI 또는 Antigravity를 Unity Editor에 연결하면 AI 에이전트가 씬(Scene)을 검사하고 URP/HDRP 볼륨을 튜닝하며 물리 콜라이더, UI Toolkit 레이아웃, Blender 에셋 브리지까지 직접 다룰 수 있습니다. 하지만 [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp)를 도입한 팀은 곧 직관에 반하는 현상을 마주합니다. **액션 디스패치 방식의 50개 메가 툴**이 **턴 당 32,856 원본 토큰**(도구 당 평균 **657 tok**)을 소비하며, 계약을 보존하는 정적 압축을 적용해도 **압축 후 22,309 토큰(`67.9%`)**이나 남기 때문입니다. 원인을 파악하려면 Pydantic/FastMCP의 널 허용(Nullable) 직렬화 구조와 `batch_execute`, `mcpforunity://` URI, 런타임 캡처가 세션 비용에 미치는 영향을 함께 살펴봐야 합니다.

---

## 데이터 출처 경계 및 핵심 실측 지표

**데이터 출처:** **공개 저장소 스키마 추출** (`public_repo_extracted`)

| 측정 항목 | 검증된 수치 / 출처 |
| :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** (`public_repo_extracted`) |
| **검증 근거 (`evidence_ref`)** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (`beta` 브랜치, 커밋 `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **노출 도구 수 (`tool_count`)** | **50개 툴** |
| **원본 스키마 비용 (`raw_tokens`)** | **32,856 토큰/턴** (도구 당 평균 **657 토큰**) |
| **압축 후 스키마 (`minified_tokens`)** | **22,309 토큰** (원본 대비 **`67.9%`** 유지, `-32.1%`) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 토큰/턴** (원본 대비 **`-98.8%`**, `절감 32,469` 토큰) |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **토큰 산출 공식** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **검증 경계 안내:** 설치된 데스크톱 앱에 대한 직접 프로세스 프로빙과 달리, 위 `unity` 수치는 고정된 `CoplayDev/unity-mcp` `beta` 커밋(`Server/src/services/tools/*.py`)에서 추출한 JSON Schema를 `hardfence`의 결정론적 추정기로 산출한 **공개 저장소 스키마 추출** 결과입니다.

실제 멀티 서버 크리에이티브 워크스테이션에서는 Unity가 혼자 실행되지 않습니다. 우리의 5개 상주 서버 기준선(`davinci-resolve`: 37 / `39,780`, `libtv`: 70 / `38,413`, `chrome-devtools`: 33 / `9,165`, `editroom`: 44 / `8,502`, `gbrain`: 9 / `3,471`)에서 **193개 툴이 이미 99,331 tok/턴**을 소비하고 있으며, 여기에 `comfy-mcp`(**39개 툴 ≈ 19,341 tok/턴**, `v0.10.0` 실시간 `17,510`)와 Unity의 `32,856` 토큰을 더하면 대화 시작 전부터 컨텍스트가 절반 가까이 차오릅니다. 지연 BM25 폴딩을 적용하면 초기 `tools/list` 비용이 **387 tok/턴**(5개 서버 기준 `-99.6%`, Unity 단독 `-98.8%`)으로 수렴합니다.

---

## 1계층 해부: 50개 메가 툴로 통합했는데도 왜 32,856 토큰이나 쓰는가

언뜻 보기에 `CoplayDev/unity-mcp`는 200개 이상의 툴을 나열하는 대신 `action` 열거형으로 기능을 묶은 50개 도메인 메가 툴(`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`)을 통해 툴 개수 폭증을 피했습니다. 그러나 추출된 스키마의 상위 5개 도구를 보면 비대화의 축이 **도구 개수**에서 **파라미터 유니온 밀도**로 이동했을 뿐입니다.

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 잔존 비율 | 구조적 비대화 원인 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2,332** | **2,162** | `92.7%` | 53개 속성, **52개 `anyOf[..., null]`** 래퍼, 21개 `action` enum, 간결한 501자 상단 설명 |
| 2 | `manage_ui` | **2,081** | **1,246** | `59.9%` | 30개 속성, **29개 `anyOf`** 래퍼, 14개 `action` enum, 1,469자 UI Toolkit 문서 |
| 3 | `manage_graphics` | **1,928** | **1,549** | `80.3%` | 42개 속성, **41개 `anyOf`** 래퍼(URP/HDRP 볼륨, 스카이박스, 베이킹, 통계 포함) |
| 4 | `manage_camera` | **1,721** | **903** | `52.5%` | 19개 속성, **18개 `anyOf`** 래퍼, 2,200자 Cinemachine 및 멀티뷰 스크린샷 가이드 |
| 5 | `blender_bridge` | **1,592** | **880** | `55.3%` | 20개 속성, **19개 `anyOf`** 래퍼, 10개 `action` enum, 2,145자 Blender 소켓 워크플로 |

1위인 `manage_physics`를 보면 상단 설명 자체가 짧아 설명문을 제거해도 `2,332`에서 압축 후 **`2,162` 토큰(고작 `-7.3%`, `92.7%` 잔존)**만 줄어듭니다. 50개 툴 전체 스키마에는 무려 **446개의 `anyOf` 래퍼**(`manage_physics` 52개, `manage_graphics` 41개, `manage_ui` 29개, `manage_gameobject` 28개, `blender_bridge` 19개, `manage_camera` 18개 등)가 박혀 있습니다. Python FastMCP/Pydantic이 모든 `Optional[T]` 필드를 `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}` 형태로 직렬화하기 때문에, 속성 키·타입 유니온·enum·depth-2 힌트를 유지하는 압축기로는 압축 후에도 **22,309 토큰(`67.9%`)**이 고정됩니다. 오직 **온디맨드 폴딩(`387` tok/턴, `-98.8%`)**만이 쓰지 않는 메가 툴을 첫 턴에서 걷어냅니다. 한편 `blender_bridge`(`1,592` 원본)는 로컬 소켓(`127.0.0.1:9876`)으로 BlenderMCP와 통신해 GLB/FBX 내보내기 및 비교 스크린샷을 처리하며, 관련 세부 사항은 [Blender MCP 벤치마크](../tools/blender.md)에서 확인할 수 있습니다.

---

## 2계층 비용 메커니즘: 내장 방어선 vs. 잔존하는 컨텍스트 함정

`CoplayDev/unity-mcp`는 프로토콜 설계 단계에서 훌륭한 Layer 2 완화 장치 3가지를 내장했습니다.
1. **`batch_execute` (`324` 원본 토큰):** 여러 `commands[]`를 단일 MCP 호출로 묶어 실행(`parallel`, `fail_fast`, `max_parallelism` 지원)해 왕복 지연과 히스토리 재전송 비용을 10–100배 줄입니다.
2. **`find_gameobjects` (`353` 원본 토큰):** 전체 컴포넌트 트리를 덤프하지 않고 페이지네이션된 ID(`page_size` 50, `cursor`)만 반환합니다.
3. **`mcpforunity://` 리소스 URI 및 깊이 제한:** 세부 검사를 `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components`, `.../component/{name}` 리소스로 위임하며, `manage_scene`은 `max_nodes`, `max_depth`, `max_children_per_node`, `page_size`를 제공합니다.

그럼에도 실전에서는 4가지 **Layer 2(`tools/call`) 응답 함정**이 세션 토큰을 급격히 부풀립니다.
- **`manage_camera` 멀티뷰 스크린샷:** `include_image=true`로 `batch='surround'`(6각도) 또는 `'orbit'` 그리드를 찍으면 여러 장의 base64 PNG가 대화 기록에 직접 유입됩니다.
- **`manage_ui`의 `render_ui` / `get_visual_tree`:** UI Toolkit 시각 트리나 base64 PNG 렌더링을 반복 조회하면 턴당 재전송 크기가 급증합니다.
- **깊이 제한 없는 `manage_scene(action='get_hierarchy')`:** 대형 씬에서 `max_depth`나 `max_nodes`를 풀면 수만 바이트의 중첩 JSON이 쏟아집니다.
- **`manage_profiler` 메모리/카운터 스냅샷:** 반복 키가 많은 프레임 프로파일러 배열은 무손실 압축이나 엄격한 절단 상한이 필요합니다.

---

## Unity 워크플로를 위한 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주력 계층 | 지원 클라이언트 및 전송 방식 | 절감 폭 / 메커니즘 | 정직한 트레이드오프 및 요구사항 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API 및 Claude Code 전용 | 서버 측 정규식/BM25 `defer_loading: true`로 초기 약 **~85%** 절감 | Anthropic 생태계 종속(Cursor/Codex/Antigravity 불가); Layer 2 응답 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + 선택적 상한 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`, OAuth) | `get_tool_schema` + `invoke_tool`로 초기 **70%–97%** 절감; `--shrinkfit`(>2만 자) | Rust/PyO3/napi-rs 네이티브 바이너리 의존; 오프라인 세션 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + 보안 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | BM25 지연 탐색 + 도구 포이즈닝(TPA) 격리 및 SARIF 스캔 | Go 데몬 + Web UI + 승인 절차가 1인 Unity 개발자에게 무거움; 무손실 Layer 2 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (워크스페이스 격리) | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | Web GUI로 Unity 도구를 전용 Workspace로 분리 | Docker/Node.js + DB 필요; 활성 Unity 워크스페이스 내부 턴별 폴딩 없음; 업스트림 유지보수 지연 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | 모든 `stdio` MCP 클라이언트 (중첩 가능) | 무손실 JSON 압축 **40%–80%+** (`__terse_dict__`/`__terse_table__`; GitHub API 59.1%) | **Layer 1 스키마 미폴딩**—Layer 1 폴더와 병행하지 않으면 Unity의 32,856 초기 토큰이 그대로 남음 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | `<0.2ms` BM25로 **`32,856 → 387` tok/턴(`-98.8%`)** + `16KB` 상한 + 오프라인 포렌식 | **`stdio` 전용** (Web UI, 원격 HTTP/OAuth 없음); **Python >=3.11** 필수; Terse식 무손실 직렬화 대신 `16KB` 하드 절단 적용 |

### Unity 팀을 위한 아키텍처 핵심 요약
- **Cursor, Claude Code, Codex CLI, Antigravity의 로컬 `stdio` 환경:** `mcp-compressor`와 `hardfence`(`mcp-diet`) 모두 Unity의 `32,856` 토큰을 소형 탐색/호출 마이크로커널로 접어줍니다(`hardfence`는 `387` tok/턴, Python `>=3.11`에서 외부 의존성 0개).
- **원격 HTTP/SSE, OAuth, 또는 TPA 보안 격리:** **Atlassian `mcp-compressor`**(Streamable HTTP + OAuth) 또는 **`mcpproxy-go`**(Go 데몬 + TPA 격리)를 선택하세요.
- **깊은 씬 계층 구조나 프로파일러 JSON 조회:** Layer 1 폴더 아래에 **Terse**를 직렬 연결하면 `40%–80%+` 무손실 압축을 얻고, `hardfence`는 페이지네이션 안내와 함께 `16KB`(`16,384 B`) 절단 안전장치를 적용합니다.

---

## 60초 로컬 자가 점검 및 워크플로별 선택 가이드

```bash
# 1. Unity 및 연결된 모든 stdio 서버의 첫 턴 스키마 비용 오프라인 측정
uvx hardfence mcp-audit

# 2. 과거 세션에서 캐시 붕괴 또는 초대형 응답이 예산을 태웠는지 확인
uvx hardfence autopsy --days 7
```

| Unity 워크플로 시나리오 | 권장 구성 |
| :--- | :--- |
| Claude Code 단독으로 Unity + Blender를 쓰는 1인 개발자 | **Anthropic `defer_loading: true`** (무프록시) 또는 Cursor/Codex 병행 시 **`hardfence mcp-diet`** |
| 로컬 `stdio` 기반 멀티 클라이언트 스튜디오 (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` tok/턴 + `16KB` 안전 레일 + `token-autopsy`) 또는 **`mcp-compressor`** |
| 로컬 Unity + 원격 HTTP/OAuth 팀 서버 또는 미검증 커뮤니티 MCP 혼합 | **`Atlassian mcp-compressor`** 또는 **`mcpproxy-go`** (TPA 격리) |
| 대규모 `manage_scene` / `manage_profiler` JSON 분석 세션 | **Layer 1 폴더 + `Terse`** (무손실 Layer 2 압축) + `batch_execute` + `mcpforunity://` URI |

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `CoplayDev/unity-mcp`는 50개 도구로 통합했는데도 Layer 1 비대화가 사라지지 않았나요?
50개 메가 툴로 도구 개수는 억제했지만 각 도구마다 19–53개의 선택 인자와 총 **446개의 `anyOf[..., null]`** 유니온을 채워 넣었기 때문입니다. 정적 압축 후에도 **22,309 토큰(`67.9%`)**이 남으므로, 설명문 다듬기보다 지연 BM25 폴딩(`387` 토큰, `-98.8%`)이 훨씬 효과적입니다.

### 2. Unity MCP를 폴딩하면 `batch_execute`나 `mcpforunity://` URI가 깨지나요?
아니요. `mcp_discover`가 `batch_execute`나 `find_gameobjects`를 조회하면 `mcp_invoke`가 동일한 JSON 파라미터를 그대로 전달하며, `mcpforunity://scene/gameobject/{id}` 리소스 역시 50개 스키마를 미리 로드하지 않고도 정상 접근됩니다.

### 3. Unity MCP에서 `Terse`와 `hardfence` 중 무엇을 언제 써야 하나요?
**32,856 Layer 1 토큰**을 **387 tok/턴**으로 줄이려면 `hardfence mcp-diet`(또는 `mcp-compressor` / `defer_loading`)를 먼저 적용하세요. 이후 거대한 `manage_profiler`나 `manage_scene` JSON 트리를 `16KB` 절단 없이 무손실로 읽어야 한다면 그 아래에 **Terse**를 직렬 연결하세요.

### 4. Unity MCP는 Unreal Engine MCP와 비교해 토큰 무게가 얼마나 차이 나나요?
`CoplayDev/unity-mcp`는 촘촘한 `anyOf` 유니온 때문에 `flopperam/unreal-engine-mcp`보다 초기 스키마가 거의 **3배 무겁습니다**(**32,856** 토큰 / 50툴 vs. **11,588** 토큰 / 43툴). 자세한 비교는 [Unreal Engine MCP 벤치마크](../tools/unreal-engine.md)를 참고하세요.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 실측 총표 (총괄 벤치마크)](../roundups/50-mcp-token-benchmark.md)
- [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [Unreal Engine MCP 토큰 벤치마크](../tools/unreal-engine.md)
- [Blender MCP 토큰 벤치마크](../tools/blender.md)
- [Figma MCP 토큰 벤치마크](../tools/figma.md)
- [한국어 벤치마크 색인](../index.md)
