[English](../../en/tools/comfy-mcp.md) | [简体中文](../../zh-CN/tools/comfy-mcp.md) | [한국어 벤치마크 색인](../index.md)

# ComfyUI MCP (`comfy-mcp`) 토큰 벤치마크: 39개 도구, 턴당 약 19,341 토큰, 그리고 업스트림의 109 KB 출력 상한 충돌 사례

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


`comfy-cli`를 MCP 서버로 감싸면 ComfyUI 노드 파이프라인이 Claude Code나 Cursor에서 직접 제어할 수 있는 이미지·비디오 생성 팩토리로 바뀝니다. 템플릿을 검색하고 `object_info` 노드 연결을 검사하며 워크플로우 슬롯을 수정하고 그래프를 검증한 뒤 `prompt_id` 작업을 폴링할 수 있습니다. 하지만 **`comfy-mcp`를 활성화하는 순간 기존 MCP 스택 위에 39개 도구 ≈ 19,341 입력 토큰/턴** (도구 당 평균 `496` 토큰)이 즉시 추가됩니다.

여기에 `comfy-mcp`를 **5개 상주 워크스테이션 기준선**(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **`193`개 도구 / `99,331` tok/턴**, 폴딩 후 **`387` tok/턴**, `-99.6%`)과 함께 마운트하면, 6개 서버 스택은 에이전트가 단 한 프레임도 생성하기 전에 **`232`개 도구, `118,000` 토큰 이상(`118,672` tok/턴)**으로 치솟습니다. 더 시사적인 점은 `comfy-mcp` 자체 스키마가 Layer 2 출력 상한선이 왜 필요한지 직접 증언하고 있다는 것입니다. 이 서버의 `discover` 도구는 과거 기본 동작에서 `~63 KB`(정렬 포맷 시 `~109 KB`)를 반환해 클라이언트의 `MAX_MCP_OUTPUT_TOKENS` 한도를 그대로 뚫고 충돌을 일으킨 전력이 있습니다.

> **이해관계 공시:** 필자는 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 비교 대상인 모든 대안 솔루션은 검증된 아키텍처 장단점과 공식 저장소 출처를 기준으로 공정하게 평가했습니다. `hardfence` 자체의 현실적 제약(`stdio` 전송 전용, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 초과 시 하드 트렁케이션 적용, Web UI 및 원격 HTTP/OAuth 미지원) 또한 가감 없이 명시하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 재현이 가능합니다.

---

## 측정 출처 및 이중 텔레메트리 각주

- **데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`)
- **증거 참조:** `comfy_mcp.server:main`(`comfy_mcp` v0.10.0)에 대한 로컬 `stdio` 프로브(`mcp_probe.probe_server`) 결과를 `hardfence`의 결정론적 토큰 추정식(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)으로 산출.
- **비대화 진단 태그:** `Verbose prose`(장황한 설명), `Deep schemas`(깊은 스키마), `Metadata noise`(메타데이터 노이즈)

| 핵심 지표 | 실측 수치 | 비고 |
| :--- | :---: | :--- |
| **노출 도구 수 (`tool_count`)** | **39개** | `comfy-cli` 템플릿, `object_info`, 워크플로우 슬롯, 작업 및 출력 래핑 |
| **원본 초기 토큰 (잠금 기준선 대표 수치)** | **≈ 19,341 tok/턴** | R2 워크스테이션 잠금 기준선 (도구 당 평균 `496` tok; 6개 서버 스택 `>118,000` 유발) |
| **정적 스키마 압축 후 (`minified_tokens`)** | **3,909 tok/턴** | 로컬 `comfy_mcp` v0.10.0 라이브 스냅샷 기준 (라이브 원본 `17,510` 대비 `-77.7%`) |
| **`hardfence mcp-diet` 폴딩 후 (`folded_tokens`)** | **387 tok/턴** | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (`19,341` 대비 **`-98.0%`**) |

*텔레메트리 및 측정 방법론 각주:* 잠금된 워크스테이션 벤치마크 모음에서 `comfy-mcp`는 **`39`개 도구 ≈ `19,341` tok/턴**(도구 당 평균 `496`, `387`로 폴딩 시 `-98.0%`, 5개 상주 서버 `99,331` 토큰 스택과 합산 시 `118,672` / `>118,000` tok/턴)을 기록합니다. 로컬에 설치된 `comfy_mcp` v0.10.0 휠을 직접 재프로빙하면 동일한 `39`개 도구에서 **`17,510` 원본 토큰(압축 후 `3,909` 토큰)**이 산출되며, 아래 가장 무거운 상위 5개 도구 수치는 이 v0.10.0 라이브 스키마 스냅샷에서 직접 추출했습니다.

---

## 아키텍처 심층 분석: `comfy-cli` 래핑, 템플릿 갤러리 및 슬롯 재정의

`comfy-mcp`는 워크플로우 탐색(`search_templates`, `get_template`, `fetch_template`, `discover`), 라이브 노드 검사(`nodes`, `node_dependencies`, `workflow_deps`), 프런트엔드 JSON 파라미터화(`list_workflow_slots`, `set_workflow_slot`, `vary_workflow`, `validate_workflow`), 실행·라이프사이클(`run_workflow`, `run_template`, `job`, `free_memory`, `get_logs`), 에셋·모델 관리(`search_models`, `download_model`, `fetch_outputs`)에 걸쳐 `comfy-cli`를 감싸는 39개 도구를 노출합니다.

구조적 `$defs` 위주인 `libtv`와 달리, `comfy-mcp`는 상세한 `Args:` / `Gotchas:` / `Freshness:` docstring에 다중 모드 쿼리 파라미터와 이중 오버라이드 스키마(`"ADDR=VALUE"` 문자열 vs 구조화 `$defs` 객체)를 결합해 Layer 1을 부풀립니다.

### `comfy-mcp`에서 가장 무거운 상위 5개 도구 (`comfy_mcp` v0.10.0 라이브 프로브)

| 순위 | 도구 이름 | 원본 토큰 | 정적 압축 후 | 역할 및 스키마 비대화 요인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `search_templates` | **867** | **153** | `comfy templates ls`(약 558개 갤러리 행)를 래핑하는 **2,401 문자 길이의 docstring**으로, 2단계 구문/전체 단어 매칭, `exclude_api` 필터링(유료 `API` 태그 클라우드 템플릿과 무료 로컬 템플릿 구분), 24시간 캐시 신선도 경고를 포함 |
| 2 | `nodes` | **770** | **259** | **13개 파라미터**(`action`, `query`, `name`, `produces`, `accepts`, `category`, `pack`, `label`, `limit`, `from_type`, `to_type`, `max_depth`, `max_paths`)를 받는 다중 모드 `object_info` 카탈로그 검사기(`search`, `get`, `list`, `upstream`, `downstream`, `path`, `types`, `categories`) |
| 3 | `set_workflow_slot` | **719** | **213** | 프런트엔드 포맷 워크플로우 슬롯 파라미터화(`comfy workflow set-slot`): `json.loads` 강제 변환이 일어나는 `"ADDR=VALUE"` 문자열 또는 `"true"` / `"123"` 같은 리터럴 문자열을 보존하는 구조화 **`$defs/SlotOverride`**(`address`, `value`) 지원 |
| 4 | `vary_workflow` | **719** | **237** | 구조화 **`$defs/SlotVariants`**(`address`, `values`) 또는 `"ADDR=[...]"` 문자열을 통해 프런트엔드 워크플로우의 슬롯 값 목록을 조합해 배치 변형 JSON을 생성(`comfy workflow vary`) |
| 5 | `run_workflow` | **694** | **112** | `comfy run --workflow`를 래핑한 **2,013 문자 길이의 docstring**: 동기 `wait` vs 비동기 `prompt_id` 폴링(`job`), `110s` 클라이언트 타임아웃 상한, `confirm_spend` 크레딧 게이트, `get_logs` 기반 OOM 크래시 디버깅 수록 |

---

## 2계층 비용 구조 분석: ComfyUI 워크플로우가 캐시와 출력 상한을 동시에 뚫는 방식

### Layer 1: 초기 Docstring 비용과 무거운 생성 작업 중 캐시 만료

약 **`19,341` tok/턴**(v0.10.0 라이브 프로브 `17,510` tok/턴)만으로도 `comfy-mcp`는 워크플로우를 고르기도 전에 200k 컨텍스트 윈도우의 거의 10%를 차지합니다. 더 나쁜 점은 `run_workflow`에 `110s` 대기 상한이 명시되어 있어 Wan/Flux/비디오 디퓨전 렌더링처럼 **5분**을 훌쩍 넘는 작업에서는 비동기 `job` 폴링이 필수라는 것입니다. ComfyUI 생성이 6–10분 걸리거나 VRAM OOM으로 `restart_comfyui` + `free_memory`가 발생하면 업스트림 5분 Prompt Cache가 만료되어, 다음 `job(action="status")` 또는 `get_logs` 턴에서 `19,341` 토큰(6개 크리에이티브 서버 스택 기준 `>118,000` 토큰) 전체에 대한 캐시 쓰기 요금이 다시 부과됩니다.

### Layer 2: 업스트림 문서가 직접 증명하는 출력 상한 참사

`comfy-mcp`는 MCP 생태계 전체에서 Layer 2 출력 상한이 왜 중요한지를 가장 명확하게 문서화한 사례 중 하나입니다. `comfy_mcp` v0.10.0의 `discover` docstring에는 과거의 사고가 그대로 적혀 있습니다(한국어 번역 요약):

> *"과거 기본값은 35개 스키마 본문 전체를 한꺼번에 반환했는데, CLI 원본 크기만 약 63 KB였고 정렬 출력(pretty-print)을 거치면 약 109 KB에 달해 표준 출력 상한선을 초과하면서 기본 설정 자체로 도구를 호출할 수 없는 상태가 되었다 (`comfy-cli` 1.15.0 기준 측정)."*

MCP 클라이언트가 `MAX_MCP_OUTPUT_TOKENS`(보통 `25,000` 토큰)를 초과하면 JSON 중간을 강제로 잘라버리기 때문에 초대형 응답은 파손된 채 도착합니다. 실제 ComfyUI 세션에서는 세 가지 추가 Layer 2 위험이 일상적으로 발생합니다.

1. **페이지네이션 없는 카탈로그 및 노드 그래프 덤프:** 약 558개 갤러리 행을 대상으로 `search_templates`를 호출하거나 커스텀 노드 팩이 가득한 워크스테이션에서 `nodes(action="list")`를 호출하면 수 킬로바이트의 `object_info` 노드 정의가 턴 이력을 뒤덮습니다.
2. **인라인 Base64 이미지 프리뷰:** `url_only=True`나 `out_dir` 디스크 경로 대신 `fetch_outputs(inline_images=True)`를 호출하면 `_INLINE_IMAGE_MAX_BYTES` 제한까지만 통제되는 Base64 인코딩 이미지 페이로드가 대화 이력에 직접 유입됩니다.
3. **재시도 루프를 부르는 검증 사각지대:** `validate_workflow`는 네 가지 사각지대를 명시적으로 경고합니다: `(1)` 누락된 필수 입력 미탐지, `(2)` `COMFY_DYNAMICCOMBO_V3` 하위 입력 미탐지, `(3)` `non_node_key` 경고를 잡지 않으면 노드 검사 0건으로도 `valid: true`를 통과시키는 구형 UI 내보내기 JSON, `(4)` VRAM 할당/OOM 미추정. 게다가 `set_workflow_slot`의 문자열 축약형 `"6.text=true"`는 `$defs/SlotOverride`를 쓰지 않으면 `json.loads`로 조용히 불리언 변환을 일으켜, 거대한 워크플로우 JSON을 안고 여러 턴을 재시도하게 만듭니다.

`hardfence mcp-diet`는 39개 도구를 `19,341` tok/턴에서 **`387` tok/턴(`-98.0%`)**으로 폴딩하고, 필요할 때만 `set_workflow_slot`이나 `validate_workflow` 스키마 원본을 불러와(정적 압축과 달리 `Gotchas:` 경고를 보존) 페이지네이션 없는 `object_info` 덤프가 시도될 때도 페이지네이션 힌트가 포함된 결정론적 `16KB`(`16,384 B`) 트렁케이션 가드레일을 적용합니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주요 타깃 계층 | 전송 방식 및 런타임 | 실측 / 공개 보고 효과 | 핵심 강점 | 현실적 한계 및 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | 관리형 API / `mcp_toolset` (로컬 프록시 없음) | 초기 스키마 **~85%** 절감 ([Anthropic Engineering](https://www.anthropic.com/research/advanced-tool-use)) | 로컬 프록시 프로세스 불필요; 서버 측 프롬프트 캐시 경계 보존 | Anthropic API 및 Claude Code에 종속 (Cursor, Codex CLI, Antigravity 미지원); Layer 2 응답 절단/압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Layer 1 + 선택적 Layer 2 (`--shrinkfit`) | `stdio`, `streamable-http`, `sse` + OAuth (Rust + Python/TS) | 초기 스키마 **70%–97%** 절감; `--shrinkfit`로 `20,000` 문자 초과 응답 복구 축약 | 원격 HTTP/SSE/OAuth 지원 (원격 GPU 포드의 ComfyUI 엔드포인트에 유용); 복구 가능한 `--shrinkfit` | 컴파일된 Rust/PyO3/napi-rs 네이티브 바이너리 필요; 오프라인 세션 과금 및 캐시 붕괴 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Layer 1 + 보안 | `stdio`, `streamable-http`, `sse` (Go 데몬 + Web UI) | BM25 기반 높은 초기 절감; Cursor 40개 도구 상한 우회 | Tool Poisoning Attack(TPA) 격리 및 SARIF 스캔 (서드파티 커스텀 노드 문서의 프롬프트 인젝션 방어에 유용) | 데몬 + Web UI + 격리 승인이 1인 워크스테이션 실행에는 운영 부담이 됨; Layer 2 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Layer 1 (워크스페이스 격리) | `stdio`, `streamable-http`, `sse` (Node.js + Docker + DB) | 수동 워크스페이스 분할 단위에 따라 달라짐 | AIGC/ComfyUI 워크스페이스와 코딩 워크스페이스를 분리하는 깔끔한 Web GUI | 무거운 Docker/Node.js + DB 스택 필요; 활성 ComfyUI 워크스페이스 내에서는 39개 도구가 폴딩되지 않음; 업스트림 유지보수 지연 공지 |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Layer 2** (`tools/call`) | `stdio` 전용 (Python `terse-mcp`) | GitHub API 페이로드 **59.1%**, 장황한 JSON **40%–80%+**, MCP 결과 비용 **22.6%** 절감 | `__terse_dict__` + `__terse_table__` 무손실 직렬화로 반복적인 `search_templates` / `nodes` JSON 배열 축소 | **초기 `tools/list` 스키마 미폴딩** (Layer 1 폴딩기와 결합하지 않으면 `19,341` tok/턴 유지) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | `stdio` 전용 (순수 Python `>=3.11` 표준 라이브러리, 의존성 0) | `comfy-mcp` **98.0%** 절감 (`39`개 도구, `19,341 → 387`); 5개 상주 서버 **99.6%** (`99,331 → 387`) | 외부 의존성 0개 및 AST 검증 네트워크 호출 0건; `<0.2ms` BM25 폴딩 + `16KB` 안전 상한 + `token-autopsy` | **`stdio` 전용** (Web GUI, Streamable HTTP, OAuth 미지원); Python `>=3.11` 필수; 무손실 Terse JSON 재인코딩 대신 `16KB` 하드 트렁케이션 |

---

## 60초 로컬 자가 진단 및 시나리오별 선택 가이드

### 오프라인으로 ComfyUI MCP 점유율 측정하기

```bash
# 1. comfy-mcp 및 모든 로컬 서버의 콜드 스타트 tools/list 오버헤드 측정
uvx hardfence mcp-audit

# 2. 과거 세션 이력에서 렌더링 중 5분 캐시 TTL 붕괴 vs Layer 2 JSON 덤프 비중 확인
uvx hardfence autopsy --days 7

# 3. .mcp.json 내 로컬 stdio MCP 서버를 387 tok/턴으로 폴딩
uvx hardfence mcp-diet enable --config .mcp.json
```

### 시나리오별 선택 가이드

- **ComfyUI가 원격 클라우드 GPU 위에서 Streamable HTTP / SSE / OAuth로 실행되는 경우:** **Atlassian Labs `mcp-compressor`**(`--shrinkfit` 활성화) 또는 **`mcpproxy-go`**를 사용하세요.
- **순수 Claude Code / Anthropic API 워크플로우:** `comfy-mcp`에 `defer_loading: true`를 설정하세요.
- **필드 손실 없이 대량의 `nodes` / `search_templates` JSON을 탐색해야 하는 경우:** Layer 1 폴딩 프록시 아래에 **`Terse`**를 겹쳐 구성하고, `fetch_outputs` 호출 시에는 `inline_images=True` 대신 항상 `url_only=True` 또는 `out_dir`을 전달하세요.
- **Cursor / Claude Code / Codex에서 로컬 워크스테이션(`comfy-mcp` + DaVinci Resolve + LibTV)을 운영하는 경우:** **`hardfence`(`mcp-diet` + `token-autopsy`)**로 전체 다중 서버 스택을 `387` 토큰/턴에 고정하세요.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 벤치마크에서는 `comfy-mcp`가 39개 도구 ≈ 19,341 tok/턴으로 표시되는데, 최신 v0.10.0 프로브는 17,510 토큰으로 나오나요?
`19,341` tok/턴은 잠금된 워크스테이션 R2 벤치마크 기준선(도구 당 평균 `496`, `387`로 폴딩 시 `-98.0%`, 6개 서버 워크스테이션 스택을 `118,000` tok/턴 이상으로 끌어올리는 기준값)입니다. 로컬에 설치된 `comfy_mcp` v0.10.0 휠을 직접 다시 프로빙하면 릴리스 간 스키마/설명문 미세 변경으로 인해 동일한 `39`개 도구에서 `17,510` 원본 토큰(정적 압축 후 `3,909`)이 산출됩니다.

### 2. 왜 `comfy-mcp`에 단순 정적 압축을 그대로 쓰면 안 되나요?
`validate_workflow`(`1,259` 문자 docstring)와 `set_workflow_slot` 같은 도구들은 4가지 검증 사각지대, `110s` 실행 타임아웃, `$defs/SlotOverride`를 쓰지 않을 때 발생하는 `json.loads` 문자열-불리언 강제 변환 같은 핵심 예외 사항을 설명문 안에 기록합니다. `mcp-diet`는 초기 토큰을 `387`로 유지하면서 에이전트가 해당 도구를 탐색할 때만 `Gotchas:` 설명문 전체를 전달합니다.

### 3. 과거 `comfy-mcp` 자체 `discover` 도구가 출력 상한선에 걸렸던 이유는 무엇인가요?
`comfy_mcp` v0.10.0 문서에 따르면 기본 설정으로 35개 CLI 스키마 본문을 모두 반환할 때 원본 기준 약 `63 KB`(정렬 포맷 시 약 `109 KB`)가 생성되어, `MAX_MCP_OUTPUT_TOKENS`(`25,000`) 같은 클라이언트 상한선을 넘겨 JSON 중간이 잘렸습니다. `hardfence`의 `16KB` 가드레일은 `nodes`나 `search_templates`에서 유사한 비페이지네이션 덤프 폭발이 일어나는 것을 차단합니다.

### 4. `run_workflow` + `fetch_outputs` 루프에서 ComfyUI 토큰 소모를 더 줄이려면 어떻게 해야 하나요?
무료 로컬 템플릿을 찾을 때는 항상 `exclude_api=True`를 지정하고, 원시 문자열 할당 대신 `$defs/SlotOverride` 객체를 사용하며, `fetch_outputs` 호출 시 `inline_images=True`의 Base64 비대화를 피해 `out_dir` 또는 `url_only=True`를 넘기세요. 또한 초기 스키마를 `387` 토큰으로 폴딩해 두면 5분을 넘는 디퓨전 렌더링 후에도 `19,341+` 토큰의 캐시 미스 페널티가 발생하지 않습니다.

---

## 관련 벤치마크 및 탐색

- **전체 마스터 총표:** [50개 MCP 도구 토큰 벤치마크](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합 벤치마크:** [비디오 및 크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- **동일 분야 AIGC · 3D 벤치마크:** [LibTV MCP](../tools/libtv.md) · [Blender MCP](../tools/blender.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **전체 색인:** [한국어 벤치마크 색인](../index.md)
