# n8n MCP (`czlonkowski/n8n-mcp`) 토큰 벤치마크: 워크플로 그래프 스키마, 46개 열거형, 13,530 토큰 97.1% 절감법

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/n8n.md) | [简体中文](../../zh-CN/tools/n8n.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터베이스·오피스 SaaS 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 `hardfence`(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자입니다. 본 평가는 독자의 실질적인 기술 선택을 돕기 위해 모든 대안 도구의 실제 강점과 한계를 공정하게 비교하며, `hardfence` 자체의 제약 사항(로컬 `stdio` 전용, Python `3.11+` 필요, `16KB` 초과 응답 하드 절단, Web UI 또는 원격 HTTP 프록시 미제공)도 투명하게 명시합니다. 모든 로컬 측정 수치는 오프라인 CLI(`uvx hardfence mcp-audit`)로 직접 재현할 수 있습니다.

`czlonkowski/n8n-mcp`로 워크플로 생성, 노드 탐색, 템플릿 검색, 실행 디버깅을 자동화하면 AI 코딩 어시스턴트가 유능한 n8n 오케스트레이터로 변신하지만, JSON Schema 안에 방향성 노드 그래프를 모델링하는 데는 무거운 구조적 세금이 따릅니다. `n8n-mcp@2.106.0`을 **공개 저장소 스키마 추출**로 분석한 결과, **29개 도구**가 단일 워크플로를 조회하기도 전에 **턴당 13,530 토큰**(도구당 평균 **467 토큰**)을 소비합니다.

이 스키마의 **75.2%**(`10,179` 토큰)가 버릴 수 있는 산문이 아니라 중첩된 `inputSchema` 트리와 `46`개 열거형 안에 들어 있기 때문에, 스키마 최소화만으로는 비용이 **33.6%**(`13,530` → `8,989` 토큰)밖에 줄지 않습니다. `czlonkowski/n8n-mcp`를 `hardfence mcp-diet` 뒤로 폴딩해야만 상시 1턴 부하가 **턴당 387 토큰**(**-97.1%**)으로 압축됩니다.

---

## 데이터 출처 및 정량 요약

| 평가 항목 | 추출 수치 | 증거 및 방법론 비고 |
| :--- | :--- | :--- |
| **데이터 출처** | **공개 저장소 스키마 추출** | 공개 저장소 및 npm 빌드 아티팩트 정적 추출 |
| **대상 저장소** | `czlonkowski/n8n-mcp` | `https://github.com/czlonkowski/n8n-mcp` (`commit 12fa823e7c5053fb3d739394ac2cb81400688846`, `n8n-mcp@2.106.0` `dist/mcp/tools.js` + `tools-n8n-manager.js`) |
| **노출 도구 수** | `29`개 | 노드 카탈로그 탐색, 템플릿 검색, 데이터테이블 및 워크플로 관리 도구 통합 |
| **원본 초기 스키마 토큰** | `13,530` tok/턴 | 최상위 `description` `2,800` + `inputSchema` `10,179`(75.2%), 총 `236`개 속성 |
| **도구 당 평균 토큰** | `467` tok | 워크플로 그래프 AST와 `46`개 열거형(총 `213`개 열거형 값)이 비용을 주도 |
| **최소화(Minified) 스키마 토큰** | `8,989` tok/턴 | 구조 열거형과 그래프가 지배적이라 `minify_tool_schema()`는 `-33.6%`에 그침 |
| **폴딩 후 토큰 (`mcp-diet`)** | **`387`** tok/턴 | `mcp_discover` + `mcp_invoke` 마이크로 커널로 **97.1% 절감** |
| **주요 비대화 원인** | `Verbose prose`(장황한 설명), `Deep schemas`(깊은 중첩 스키마), `Redundant enums`(중복 열거형) | 깊이 7 `nodes[]`/`connections{}` 스키마 + 13개 동작 데이터테이블 열거형 |

---

## `czlonkowski/n8n-mcp`가 초기에 13,530 토큰을 소비하는 이유 (1계층 분석)

`dist/mcp/tools.js`와 `tools-n8n-manager.js`를 분석하면 n8n 자동화 스키마가 단순 텍스트 트리밍에 잘 줄어들지 않는 이유가 명확히 드러납니다.

1. **워크플로 그래프 및 데이터테이블 스키마 (`Deep schemas`, `10,179` `inputSchema` 토큰):**
   - `n8n_create_workflow`(**원본 `845` / 최소화 `646` 토큰**)는 `nodes[]`, `connections{}`, 워크플로 실행 `settings` 열거형을 정의하는 **33개 속성**을 포함해 **JSON 깊이 `7`**에 도달합니다.
   - `n8n_manage_datatable`(**원본 `987` / 최소화 `708` 토큰**) 역시 **깊이 `7`**에 도달하며, `21`개 속성, 타입 지정 열거형, 그리고 `createTable`, `listTables`, `getTable`, `updateTable`, `deleteTable`, `getRows`, `insertRows`, `updateRows`, `upsertRows`, `deleteRows` 등을 포함한 **13개 동작 `action` 열거형**을 탑재합니다.
   - `n8n_test_workflow`(**원본 `995` / 최소화 `561` 토큰**)는 웹훅, 채팅, 폼 트리거 시뮬레이션용 `16`개 속성과 `4`개 열거형(`14`개 값)을 추가합니다.
2. **총 213개 값을 가진 46개 열거형 (`Redundant enums`):** 읽기 전용 검색 도구조차 열거형 비중이 큽니다. `search_templates`(`792` 토큰)는 `searchMode`, `fields`, `task`, `complexity` 등 총 **27개 값**의 `4`개 열거형을 내장하고, `n8n_workflow_versions`(`846` 토큰)는 6개 모드(`list`, `get`, `rollback`, `delete`, `prune`, `diff`)를 설명하는 `981`자 설명문을 포함합니다.
3. **최소화가 -33.6%에서 멈추는 이유:** 서술형 설명문을 제거해도 `13,530 → 8,989` 토큰까지만 내려가며, 피할 수 없는 그래프 구조와 열거형 값 약 `9,000` 토큰이 그대로 남습니다. 1턴 오버헤드를 `400` 토큰 아래로 내리려면 지연 폴딩(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, 또는 `defer_loading`)이 필요합니다.

### `czlonkowski/n8n-mcp` 최중량 상위 5개 도구

| 도구 이름 | 원본 토큰 | 최소화 후 토큰 | 주요 스키마 비대화 원인 |
| :--- | :---: | :---: | :--- |
| `n8n_test_workflow` | `995` | `561` | `16`개 속성 + `4`개 트리거/모드 열거형(`14`개 값) |
| `n8n_manage_datatable` | `987` | `708` | 깊이 `7`, `21`개 속성, **13개 동작 열거형** + 타입 컬럼 정의 |
| `n8n_workflow_versions` | `846` | `452` | `981`자 6-모드(`list`/`get`/`rollback`/`delete`/`prune`/`diff`) 설명 |
| `n8n_create_workflow` | `845` | `646` | 깊이 `7` 워크플로 그래프 (`33`개 속성의 `nodes[]`, `connections{}`, `settings` 열거형) |
| `search_templates` | `792` | `592` | 총 `27`개 값의 `4`개 열거형 (`searchMode`, `fields`, `task`, `complexity`) |

---

## 2계층 비용 리스크: 20–80KB 노드 그래프 덤프 및 실행 추적 로그

n8n 에이전트에게는 **2계층(`tools/call` 응답 페이로드)**이 1계층보다 훨씬 더 큰 토큰 승수로 작용하는 경우가 많습니다.

- **필터 없는 전체 워크플로 및 템플릿 그래프 (`n8n_get_workflow`, `get_template`):** `n8n_get_workflow`와 `get_template`은 둘 다 스키마에 `limit`이나 `fields` 프로젝션 매개변수를 제공하지 않습니다. 30개 노드로 구성된 프로덕션 워크플로나 커뮤니티 템플릿 하나를 가져오면 모든 노드의 `parameters`, 자격 증명 참조, 스티키 노트 Markdown, 캔버스 좌표, `typeVersions`까지 포함된 **전체 노드 JSON 그래프**가 반환되어 한 번에 **20KB–80KB의 JSON**이 생성되고, 이후 모든 편집 턴마다 재전송됩니다.
- **제한 없는 실행 및 노드 메타데이터 페이로드 (`n8n_executions`, `get_node`, `n8n_manage_datatable`):** 엄격한 항목 상한 없이 `n8n_executions`를 호출하면 실패한 실행의 노드별 전체 입출력 JSON이 쏟아질 수 있고, `get_node`는 `detail`과 `maxPropertyResults`를 제한하지 않으면 방대한 속성 카탈로그를 덤프하며, `n8n_manage_datatable(action="getRows")` 역시 큰 데이터테이블 행 배열을 반환할 수 있습니다.

### n8n MCP를 위한 실전 2계층 완화 수칙

1. **점진적 diff 업데이트 우선 (`n8n_update_partial_workflow`):** 전체 워크플로 JSON 그래프를 반복해서 가져와 덮어쓰지 말고, 워크플로 읽기는 최소한으로 줄인 뒤 `n8n_update_partial_workflow`로 표적 패치 작업만 적용하세요.
2. **진단 및 테이블 조회에 엄격한 제한 적용:** `n8n_executions`에는 `limit`, `itemsLimit`, `errorItemsLimit`을 전달하고, `get_node`에서는 `detail`과 `maxPropertyResults`를 제한하며, `search_templates`에는 좁은 `fields` + `limit`을, `n8n_manage_datatable`에는 `returnType="id"` 또는 `"count"`와 `limit`/`cursor`를 사용하세요.
3. **`16KB` 절단 또는 **Terse**로 기록 보호:** `czlonkowski/n8n-mcp`를 `hardfence mcp-diet`로 감싸면 1턴이 `387` 토큰(`-97.1%`)으로 줄고 예기치 않은 `n8n_get_workflow` 덤프가 들어올 때 결정론적 `>16KB` 안전 절단이 작동합니다. 다중 행 데이터테이블이나 실행 배열을 온전히 검사하는 일이 많다면 무손실 구조 압축을 위해 **Terse**를 적층하세요.

---

## n8n 워크플로를 위한 6개 MCP 토큰 절감 도구 비교

| 솔루션 | 주요 타깃 | 지원 클라이언트 | 실측 / 보고 절감 효과 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% 절감 | 내장(`defer_loading: true`), 추가 프로세스 0개 | 순수 Claude Code 워크플로 구축 시 추가 로컬 미들웨어 없음 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 70%–97% 절감 | Rust 코어; Python / TS / Rust CLI + HTTP | 원격 HTTP n8n MCP 엔드포인트 연결 시 강점 (`--shrinkfit` >20k 자) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | BM25 지연 탐색 + n8n과 커뮤니티 MCP 혼용 시 TPA 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + Web GUI | GUI로 `"Automation Ops"`를 코딩 워크스페이스와 격리 (구역 내에서는 여전히 `13.5k`) |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 40%–80%+ (GitHub API 59.1%) | Python `terse-mcp` 투명 프록시 | 반복적인 `n8n_executions` 및 `n8n_manage_datatable` JSON 배열 무손실 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | n8n **97.1%** (`13,530 → 387`); 5-서버 기준 **99.6%** (`193`개 도구, `99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0개 | `13,530` tok(`29`개 도구)을 `387` tok으로 폴딩 + `>16KB` 상한 및 오프라인 `token-autopsy` |

### n8n 환경에서 `hardfence`의 솔직한 아키텍처 트레이드오프

- **로컬 `stdio` 전용 (Web GUI 및 원격 HTTP 프록시 미지원):** `hardfence mcp-diet`는 Python `3.11+`가 필요하며 로컬 `stdio` 서버(`npx -y n8n-mcp`)를 대상으로 합니다. n8n MCP 서버가 Streamable HTTP / SSE 인증 뒤에서 원격으로 실행된다면 **Atlassian `mcp-compressor`**, **`mcpproxy-go`**, 또는 **MetaMCP**를 사용하세요.
- **`>16KB` 절단이 대형 워크플로 JSON을 자를 수 있음:** 워크플로상 실제로 40KB짜리 `n8n_get_workflow` 노드 그래프를 컨텍스트에 통째로 실어야 한다면 `hardfence`의 `16KB` 하드 절단 보호 레일이 힌트와 함께 이를 잘라냅니다. 이러한 시나리오에서는 1계층 폴딩 도구에 **Terse**를 결합하거나 하위 워크플로 / `n8n_update_partial_workflow`를 활용하세요.

---

## 60초 자가 진단 및 구성 플레이북

```bash
# 1. CRM, CMS, 데이터베이스 서버와 함께 마운트된 n8n-mcp 무게 측정 (오프라인)
uvx hardfence mcp-audit

# 2. 최근 7일 기록에서 20-80KB n8n_get_workflow 그래프 재전송 여부 점검
uvx hardfence autopsy --days 7
```

- **교차 시스템 자동화 스택:** `czlonkowski/n8n-mcp`(`13,530` tok)을 [Home Assistant MCP](./home-assistant.md)(`88,301` tok), [HubSpot MCP](./hubspot.md)(`11,753` tok), [Stripe MCP](./stripe.md)(`6,357` tok)와 함께 마운트하면 `159`개 도구에 걸쳐 총 **`119,941` 원본 토큰**이 되지만, 전체 스택을 `mcp-diet`로 폴딩하면 1턴 스키마가 **턴당 387 토큰**으로 줄어듭니다.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `czlonkowski/n8n-mcp`는 29개 도구만으로 13,530 토큰을 소비하나요?
전체 무게의 **75.2%**(`10,179` 토큰)가 깊게 중첩된 `inputSchema` 워크플로/데이터테이블 그래프(최대 깊이 `7`의 `nodes[]`, `connections{}`)와 `n8n_test_workflow`, `n8n_manage_datatable`, `n8n_create_workflow` 전반에 걸친 **총 `213`개 값의 `46`개 열거형** 안에 들어 있기 때문입니다.

### 2. 왜 도구 설명문만 제거해서는 `n8n-mcp`의 스키마 비용이 해결되지 않나요?
서술형 산문을 제거해도 `minify_tool_schema()` 뒤에는 구조적 JSON 그래프 스키마와 열거형 목록 **`8,989` 토큰**(-33.6%)이 그대로 남습니다. 사용하지 않는 스키마를 1턴에서 완전히 치우려면 `mcp-diet`(`387` 토큰, **-97.1%**) 같은 폴딩 프록시가 필요합니다.

### 3. 왜 `n8n_get_workflow`가 세션 도중에 거대한 토큰 급증을 유발하나요?
`n8n_get_workflow`와 `get_template`의 스키마에는 `fields`나 `limit` 매개변수가 없기 때문입니다. 다중 분기 워크플로를 한 번 가져오면 `20KB–80KB`짜리 노드 그래프 JSON 전체가 컨텍스트에 들어가 이후 매 턴마다 재전송됩니다. 편집할 때는 가급적 `n8n_update_partial_workflow`를 사용하세요.

### 4. 대형 n8n 워크플로를 편집하고 실행 로그를 검사할 때 가장 좋은 도구 조합은 무엇인가요?
1계층은 `hardfence mcp-diet`, **Atlassian `mcp-compressor`**, 또는 Anthropic `defer_loading`으로 폴딩해 `13,530` 토큰의 콜드 스타트 세금을 없애고, 실행 이력이나 데이터테이블을 조회할 때는 엄격한 `limit` / `itemsLimit` / `detail` 제한을 걸거나 그 위에 **Terse**를 적층하세요.

---

## 관련 벤치마크 및 탐색

- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 SaaS MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)
- 비교 대상 도구: [Home Assistant MCP](./home-assistant.md) | [HubSpot MCP](./hubspot.md) | [Stripe MCP](./stripe.md) | [Shopify Dev MCP](./shopify.md)
