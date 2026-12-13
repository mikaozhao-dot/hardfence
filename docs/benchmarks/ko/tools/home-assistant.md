# Home Assistant MCP (`homeassistant-ai/ha-mcp`) 토큰 벤치마크: 87개 도구, 턴당 88,301 토큰, 403개 `anyOf` Nullable 블록

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [简体中文](../../zh-CN/tools/home-assistant.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항(로컬 `stdio` 전용, Python `3.11+` 필요, `16KB` 초과 응답 하드 절단, Web UI 또는 원격 HTTP 프록시 미제공)도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

`homeassistant-ai/ha-mcp`는 **분류 3 및 분류 4 전체에서 스키마 크기 1위**이자 **50개 도구 전체 벤치마크에서 2위**에 해당하는 초대형 서버입니다. 기본 카탈로그(`ENABLE_TOOL_SEARCH=false`)를 대상으로 **공개 저장소 스키마 추출**을 수행한 결과, `ha-mcp`는 **87개 도구**를 등록하며 **턴당 88,301 토큰**(도구당 평균 **1,015 토큰**)을 소비합니다.

이 서버 하나만으로 스마트홈 엔티티를 단 한 번 조회하기도 전에 **표준 200k 컨텍스트 창의 44%를 1턴에 소모**하며, Cursor의 40개 도구 상한도 두 배 이상 초과합니다. 주목할 점으로 `ha-mcp` 메인테이너들도 이 크기를 인지하고 네이티브 `ENABLE_TOOL_SEARCH=true`(` /catalog/search`) 모드를 추가했습니다. 한편 `ha-mcp`를 다른 `stdio` MCP 서버들과 함께 `hardfence mcp-diet`로 감싸면 전체 초기 부하가 **턴당 387 토큰**(**-99.6%**)으로 압축됩니다.

---

## 데이터 출처 및 정량 요약

| 평가 항목 | 추출 수치 | 증거 및 방법론 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** | 전체 FastMCP 카탈로그(`ENABLE_TOOL_SEARCH=false` 기본값) 정적 추출 |
| **대상 저장소** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **노출 도구 수** | `87`개 | 다중 도메인 Home Assistant 자동화, 백업, 로그, 앱, 통합 및 엔티티 제어 |
| **원본 초기 스키마 토큰** | `88,301` tok/턴 | 최상위 `description` `38,960`(44.1%) + `inputSchema` `46,645`(52.8%) |
| **도구 당 평균 토큰** | `1,015` tok | 분류 3/4 최대 규모(`88.3k`)이자 50개 벤치마크 전체 2위 |
| **최소화(Minified) 스키마 토큰** | `30,336` tok/턴 | `minify_tool_schema()`로 `-65.6%` 감소했으나 `30,336`도 여전히 대부분 스택을 압도함 |
| **폴딩 후 토큰 (`mcp-diet`)** | **`387`** tok/턴 | `mcp_discover` + `mcp_invoke` 마이크로 커널로 **99.6% 절감** |
| **주요 비대화 원인** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | `403`개 Pydantic `T \| None` `anyOf` 블록 + 수 KB급 거대 단일 docstring |

---

## `homeassistant-ai/ha-mcp`가 88,301 토큰에 달하는 이유 (1계층 분석)

`src/ha_mcp/tools/*.py`를 점검해 보면 `88,301` 토큰의 1턴 청구서를 만드는 세 가지 중첩 구조 원인이 보입니다.

1. **거대한 다중 모드 docstring (최상위 설명 `38,960` 토큰 = 44.1%):** `ha-mcp`는 작은 동작을 가벼운 도구로 쪼개는 대신 거대한 동작 매트릭스를 단일 도구의 docstring에 몰아넣습니다. `ha_manage_backup` 하나만 해도 3개 범위 × 9개 백업 동작을 설명하는 **10,176자(`2,795` 토큰) 최상위 docstring** 때문에 **`4,208` 원본 토큰**에 달합니다. 마찬가지로 `ha_config_set_helper`는 `4,136`자, `ha_set_integration`은 `4,018`자, `ha_search`는 `3,457`자의 최상위 docstring을 내장합니다.
2. **403개의 FastMCP/Pydantic `T | None` nullable `anyOf` 래퍼 (`inputSchema` `46,645` 토큰):** `635`개 속성(최대 깊이 `9`, 총 `154`개 값을 가진 `41`개 열거형, `167`개 `default` 값)에 걸쳐 Python의 `Optional[...]` 타입 힌트가 **`411`개의 `anyOf` 블록을 생성하며, 그중 `403`개가 장황한 `anyOf: [..., {"type": "null"}]` 상용구**입니다. 여기에 `ha_manage_app`(`8,670`자 매개변수 설명), `ha_get_logs`(`7,367`자), `ha_get_integration`(`5,811`자) 같은 초대형 매개변수 docstring이 겹쳐 **최소화를 해도 `ha-mcp`는 `30,336` 토큰까지만 내려갑니다**.
3. **네이티브 `ENABLE_TOOL_SEARCH=true` 대 다중 서버 통합 폴딩:** `ha-mcp` 자체도 이 8만+ 토큰 카탈로그를 완화하기 위해 선택형 `ENABLE_TOOL_SEARCH=true`(` /catalog/search`) 플래그를 제공합니다. 하지만 `ENABLE_TOOL_SEARCH=true`는 `ha-mcp` 내부에만 적용되므로, 스마트홈·홈랩 에이전트가 GitHub, PostgreSQL, Obsidian, Playwright 등을 함께 마운트한다면 외부 폴딩(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, 또는 `defer_loading`)으로 모든 서버를 단일 탐색 계층(총 `387` 토큰) 뒤로 통합하는 편이 유리합니다.

### `homeassistant-ai/ha-mcp` 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4,208` | `1,021` | 3개 범위 × 9개 백업 동작을 다룬 `10,176`자 최상위 docstring(`2,795` tok) |
| `ha_manage_app` | `3,585` | `1,175` | 깊이 `9`, `30`개 속성, `23`개 `anyOf` 유니온, `8,670`자 매개변수 설명 |
| `ha_get_logs` | `3,146` | `1,017` | system/core/supervisor/addon 로그 모드 전반을 다룬 `7,367`자 매개변수 산문 |
| `ha_get_integration` | `3,054` | `1,133` | `5,811`자 매개변수 설명 + 진단 정보 절단/필터링 플래그 |
| `ha_set_integration` | `2,706` | `842` | `4,018`자 최상위 docstring + 중첩 통합 구성 플로우 인자 |

---

## 2계층 비용 리스크: 500–2,000개 엔티티 상태 덤프 및 무제한 읽기 도구

`ENABLE_TOOL_SEARCH=true`나 `mcp-diet`로 1계층을 `88,301`에서 `387` 토큰으로 줄여도, 실제 Home Assistant 인스턴스에서는 **2계층(`tools/call` 페이로드 폭발)**이 단 두 턴 만에 컨텍스트 창을 가득 채울 수 있습니다.

- **거대한 엔티티 카탈로그 (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`):** 실제 운영 중인 Home Assistant 가정은 흔히 **500~2,000개 이상의 엔티티**(Zigbee 센서, 조명, 전력계, 날씨 엔티티, 미디어 플레이어)를 관리합니다. `ha_get_overview`, 필터 없는 `ha_get_state`, 또는 제한 없는 `ha_get_history` / `ha_get_logs`를 호출하면 수십 KB의 엔티티 속성, ISO 타임스탬프, 자동화 추적 트리가 쏟아지며, `ha_get_camera_image` / `ha_get_dashboard_screenshot`은 대용량 바이너리/이미지 페이로드까지 첨부할 수 있습니다.
- **`limit`/`offset` 매개변수가 없는 14개 읽기 도구:** `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml`, `ha_get_zone` 같은 도구들은 스키마에 페이지네이션 제한이 없어 전체 YAML/JSON 구성을 원문 그대로 반환합니다.

### `ha-mcp` 내장 기능 + 프록시 제어를 결합한 실전 2계층 완화 수칙

1. **항상 `ha-mcp` 내장 압축/요약 플래그 전달:** 기본 전체 덤프 대신 `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)`, `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)`를 사용하세요.
2. **엔티티 읽기 전 좁은 범위 검색 우선:** 매 세션 턴마다 `ha_get_overview`를 덤프하지 말고 도메인/영역별 범위가 지정된 `ha_search` 질의를 사용하세요.
3. **`ENABLE_TOOL_SEARCH=true` 활성화 또는 `mcp-diet` 래핑:** 기본 `ENABLE_TOOL_SEARCH=false`(`88,301` tok/턴)를 LLM에 직접 노출하지 마세요. `ha-mcp`를 `hardfence mcp-diet` 뒤로 감싸면 1턴이 **387 토큰**(**-99.6%**)으로 떨어지고 폭주하는 `ha_get_history` / `ha_get_logs` 덤프를 막는 하드 `>16KB` 절단 가드가 적용됩니다(`16KB` 초과 엔티티 상태 표를 무손실 압축해야 한다면 **Terse**를 적층하세요).

---

## Home Assistant 워크플로를 위한 6개 MCP 토큰 절감 도구 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | Claude Code로 HA YAML/자동화 편집 시 로컬 미들웨어 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70%–97% 절감 | Rust 코어; Python / TS / Rust CLI + HTTP | 로컬 `stdio`와 원격 Streamable HTTP HA 인스턴스 모두 지원 (`--shrinkfit` >20k 자) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | Cursor 40개 도구 상한 깔끔히 우회 + TPA 보안 및 도구 승인 제어 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + Web GUI | GUI로 `"Smart Home Ops"`와 코딩 워크스페이스 분리 (폴딩 없으면 HA 구역 내부는 여전히 `88k`) |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 40%–80%+ (GitHub API 59.1%) | Python `terse-mcp` 투명 프록시 | 반복적인 500개 엔티티 상태/이력 JSON 배열 압축; `88,301` 1계층 세금은 못 줄임 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | HA **99.6%** (`88,301 → 387`); 5-서버 기준 **99.6%** (`193`개 도구, `99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | 87개 도구(`88.3k`)를 `387` tok으로 폴딩 + `>16KB` 상한 및 오프라인 `token-autopsy` |

### Home Assistant 환경에서 `hardfence`의 솔직한 아키텍처 트레이드오프

- **로컬 `stdio` 전용 (원격 HTTP/OAuth 프록시 및 Web UI 미지원):** 많은 Home Assistant 구성이 `ha-mcp`를 로컬 `stdio`가 아닌 원격 NAS나 Home Assistant Add-on 내부에서 HTTP/SSE로 실행합니다. `hardfence mcp-diet`는 Python `3.11+`가 필요하며 로컬 `stdio` 명령만 래핑할 수 있으므로, 원격 HTTP/OAuth 브리지가 필요하다면 **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, 또는 **`ha-mcp` 자체 `ENABLE_TOOL_SEARCH=true`**를 사용하세요.
- **하드 `>16KB` 절단 대 무손실 엔티티 배열:** `hardfence`는 수백 개 엔티티 상태 테이블에 **Terse**식 무손실 중복 제거를 수행하는 대신 `16KB` 초과 응답을 페이지네이션 안내와 함께 절단합니다.

---

## 60초 자가 진단 및 구성 플레이북

```bash
# 1. ha-mcp가 ENABLE_TOOL_SEARCH=false(88,301 tok/턴)로 실행 중인지 확인 (오프라인)
uvx hardfence mcp-audit

# 2. 최근 7일 기록에서 88k 콜드 스타트 세금 및 초대형 엔티티 이력 덤프 점검
uvx hardfence autopsy --days 7
```

- **홈랩 / 스마트홈 + 자동화 스택:** `homeassistant-ai/ha-mcp`(`88,301` tok)을 [n8n MCP](./n8n.md)(`13,530` tok) 또는 [Obsidian MCP](./obsidian.md)(`2,714` tok)와 결합하면 원본이 `104,545` 토큰을 넘기지만, `mcp-diet`로 감싸면 1턴이 **턴당 387 토큰**으로 내려갑니다.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `homeassistant-ai/ha-mcp`는 턴당 88,301 토큰이나 소비하나요?
`87`개 도구 전반에서 세 가지 요인이 겹치기 때문입니다: 거대한 다중 모드 docstring(`38,960` 토큰, `10,176`자 설명을 가진 `ha_manage_backup`이 `4,208` 토큰으로 선두), `46,645` `inputSchema` 토큰에 걸친 `635`개 속성, 그리고 FastMCP가 삽입한 **`403`개의 Pydantic `T | None` `anyOf` nullable 래퍼**입니다.

### 2. `ha-mcp`에는 이미 `ENABLE_TOOL_SEARCH=true`가 있지 않나요?
네. `ENABLE_TOOL_SEARCH=true`를 설정하면 `ha-mcp`가 `/catalog/search` 모드로 전환되어 초기에 `87`개 스키마를 전부 덤프하지 않습니다(기본값 `ENABLE_TOOL_SEARCH=false`는 `88,301` 토큰을 소모하기 때문입니다). 다만 네이티브 도구 검색은 `ha-mcp`만 다루므로, 여러 MCP 서버를 함께 운영한다면 `hardfence mcp-diet`, `mcp-compressor`, 또는 `mcpproxy-go`로 모든 카탈로그를 하나의 탐색 예산(`mcp-diet` 기준 `387` 토큰)으로 통합하는 것이 좋습니다.

### 3. 스키마 최소화만으로 `homeassistant-ai/ha-mcp` 문제가 해결되나요?
충분하지 않습니다. 최소화로 `ha-mcp`가 `65.6%`(`88,301 → 30,336` 토큰) 줄어들지만, `87`개 도구에 `30,336` 토큰이면 여전히 Cursor의 40개 도구 상한을 넘기고 매 콜드 스타트마다 3만 토큰을 낭비합니다. 지연 폴딩(`387` 토큰, **-99.6%**)이 필수입니다.

### 4. `ha_get_state`와 `ha_get_logs`가 2계층 컨텍스트를 터뜨리지 않게 하려면 어떻게 해야 하나요?
`ha_get_logs`에는 `compact=true`와 `limit=20`을, `ha_get_history`에는 `summary=true`와 `fields`를 전달하고, 개별 엔티티를 읽기 전에 좁은 `ha_search` 필터를 사용하며, `>16KB` 절단 상한(`hardfence mcp-diet`)이나 무손실 JSON 압축(**Terse**)을 적용하세요.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- 비교 대상 도구: [n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
