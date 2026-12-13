# Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) 토큰 소비량 실측 벤치마크 및 깊이 18 OpenAPI 스키마 분석

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [简体中文](../../zh-CN/tools/feishu-lark.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

ByteDance의 공식 `@larksuiteoapi/lark-mcp` 서버는 AI 코딩 및 운영 에이전트를 Feishu / Lark 그룹 채팅, Bitable(다차원 표), Docs, Wiki 노드, 연락처 및 Drive 권한에 연결합니다. Claude Code, Cursor, Codex CLI, Antigravity 전반에서 이중 언어 엔지니어링 및 운영 워크플로우의 핵심 진입점으로 쓰입니다.

`@larksuiteoapi/lark-mcp`가 정제된 **19개 도구 기본 프리셋**을 제공하기 때문에 많은 팀이 컨텍스트 비용이 가벼울 것이라 가정합니다. 하지만 로컬 `stdio`로 라이브 서버를 프로빙하면 전혀 다른 결과가 나옵니다. 슬림한 **19개 도구 프리셋**조차 **깊이 18**의 OpenAPI 파생 `inputSchema` 트리로 인해 **턴당 `14,153` 토큰**(평균 **745 tokens/도구**)을 소모합니다. 전체 `-t preset.all` OpenAPI 카탈로그를 활성화하면 **100개 이상의 도구**와 턴당 ~75,000 토큰 이상으로 폭증합니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Feishu / Lark MCP (@larksuiteoapi/lark-mcp)` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` `tools/list` 라이브 프로브 (`mcp_probe.probe_server`) |
| **노출 도구 수** | **19개** *(기본 프리셋)* | `-t preset.all` 또는 커스텀 OpenAPI 플래그 적용 시 **100개 이상 도구**로 확장 |
| **원본 `tools/list` 점유량** | **14,153 tok/턴** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 기준 |
| **도구당 평균 점유량** | **745 tok/도구** | 본 배치의 IM/워크스페이스 서버 중 스키마 밀도 최고 |
| **스키마 경량화(Minified) 후** | **6,190 tok/턴** | 깊이별 설명문 및 메타데이터 정리 후 `-56.3%` |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **97.3% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Deep schemas`, `Redundant enums`, `Metadata noise` | `inputSchema`만 `12,830` tok (전체의 **90.7%**) |

---

## 1계층 분석: 깊이 18 OpenAPI 트리와 열거형 매트릭스

포착된 19개 도구 스키마를 점검하면 최상위 도구 `description` 합계가 **701 토큰**에 불과한데도 `@larksuiteoapi/lark-mcp`가 도구당 평균 `745` 토큰을 기록하는 이유가 드러납니다.

1. **극단적인 `inputSchema` 지배력 (`14,153` 중 `12,830` 토큰 = 90.7%):** 거의 모든 엔드포인트가 Feishu OpenAPI의 중첩된 `path` + `params` + `data` 구조를 그대로 반영합니다. 19개 도구에 걸쳐 `inputSchema`는 **209개 속성**, **31개 열거형(135개 열거형 값)**, 그리고 추가 `execution` 메타데이터 키(`Metadata noise`)를 담고 있습니다.
2. **JSON 중첩 깊이 18 (`bitable_v1_appTable_create`):** **2,142 raw 토큰**에 달하는 `bitable_v1_appTable_create`는 43개 속성과 4,152자 분량의 스키마 설명을 깊이 18(`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`)까지 중첩시킵니다.
3. **열거형 및 권한 매트릭스 폭발:** `im_v1_chat_create`(**2,299 raw 토큰**)는 30개 속성, 9개 열거형(19개 값), 5,630자 스키마 설명을 포함하며, `drive_v1_permissionMember_create`(**1,055 토큰**)는 `member_type` 8종, `type` 7종 및 권한 역할 열거형을 합쳐 5개 열거형(30개 값)을 인코딩합니다.
4. **`-t preset.all` 함정:** 19개 기본 프리셋이 턴당 `14,153` 토큰인 데 비해 `-t preset.all`을 켜면 100개 이상의 OpenAPI 엔드포인트가 노출되어 Cursor의 40개 도구 상한과 턴당 ~75k+ 토큰을 단숨에 돌파합니다.

### `@larksuiteoapi/lark-mcp` (19개 도구 프리셋) 상위 5개 고부하 도구

| 순위 | 도구 이름 | 원본 토큰 | 경량화 토큰 | 주요 스키마 유발 요인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2,299** | 853 | 30개 속성, 9개 열거형(19개 값), 5,630자 중첩 파라미터 문서 |
| 2 | `bitable_v1_appTable_create` | **2,142** | 782 | **깊이 18** Bitable 필드/자동 일련번호 트리 (43개 속성, 4,152자 설명) |
| 3 | `im_v1_message_create` | **1,262** | 271 | `inputSchema` 내부의 장문 메시징/카드 페이로드 가이드라인 |
| 4 | `bitable_v1_appTableRecord_search` | **1,087** | 561 | **깊이 11** 필터 AST (12개 연산자 열거형 및 정렬 조건 포함) |
| 5 | `drive_v1_permissionMember_create` | **1,055** | 494 | 5개 권한/멤버 열거형 (총 30개 열거형 값) |

공격적인 스키마 경량화로 `14,153 → 6,190` 토큰(`-56.3%`)을 줄인 뒤에도 잔여 OpenAPI AST는 매 턴 6,000 토큰 이상을 태웁니다. `hardfence mcp-diet` 뒤로 폴딩하면 19개 프리셋과 100개 이상의 `-t preset.all` 구성 모두 **387 tokens/턴(-97.3%)**으로 줄어듭니다.

---

## 2계층 분석: 중첩 페이지네이션과 500행 Bitable 덤프

`@larksuiteoapi/lark-mcp`에는 미묘한 **2계층(`tools/call` 응답)** 비대화 함정도 숨어 있습니다.

1. **숨겨진 페이지네이션 파라미터 (`params.page_size` vs 최상위 `limit`):** 10개의 읽기/목록 도구 중 최상위 `limit`이나 `page` 필드를 노출하는 도구는 **0개**이며, 대신 페이지네이션(`page_size`, `page_token`)이 `params` 또는 `data` 내부에 중첩되어 있습니다. 게다가 `bitable_v1_appTableRecord_search`는 쿼리당 최대 **500개 행**까지 허용합니다. 명시적인 작은 `page_size`와 `field_names` 프로젝션 없이 호출하면 리치 텍스트, 사용자, 첨부 파일 객체가 담긴 거대한 JSON 배열이 반환됩니다.
2. **전체 문서 및 채팅 이력 덤프:** `docx_v1_document_rawContent`는 Feishu Doc 전체 원본 텍스트/구조를 단일 페이로드로 반환하며, `im_v1_message_list`는 다수의 사용자 카드와 스레드 페이로드를 반환해 이후 모든 턴마다 재전송되게 만듭니다.

### 실전 Feishu / Lark 비대화 완화 체크리스트
- **Bitable 프로젝션을 엄격히 지정:** `bitable_v1_appTableRecord_search`에서는 항상 `params.page_size`(예: `20`–`50`)와 `data.field_names`, 좁은 `filter` 조건을 지정하십시오.
- **메시지 및 Wiki 검색 페이지네이션:** 전체 그룹 이력을 스캔하는 대신 `im_v1_message_list`에 명시적 `page_size`와 `start_time`/`end_time` 구간을 전달하십시오.
- **원본 문서 조회 상한 적용:** 수천 단어짜리 사양 문서가 활성 컨텍스트를 덮지 않도록 `docx_v1_document_rawContent`를 `16KB` 응답 잘라내기 가드레일 뒤에서 보호하십시오.

---

## Feishu / Lark 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

대형 워크스테이션(5개 서버 스택 **193개 도구 = 99,331 tok/턴** → 폴딩 후 **387 tok/턴**, `-99.6%`)이든 이중 언어 Lark/Feishu 구성이든, 여섯 가지 실제 솔루션은 1계층과 2계층을 서로 다른 방식으로 다룹니다.

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude Code 내부에서 로컬 프록시 설정 불필요 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택형 상한 | Claude Code, Cursor, Codex, Antigravity | 초기 스키마 **70%–97%** 절감 | Rust 코어 + Python / TS / Rust CLI | `stdio`, Streamable HTTP, OAuth 및 `--shrinkfit` (>20k자) 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | TPA 격리 및 SARIF 점검과 함께 40/128 도구 상한 우회 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker + DB + Web GUI | Lark Ops와 코딩 워크스페이스를 시각적으로 깔끔히 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | **40%–80%+** (GitHub API JSON **59.1%**) | Python `terse-mcp` 투명 프록시 | 500행 Bitable JSON에 대한 무손실 `__terse_table__` 직렬화 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Lark 프리셋 **97.3%** (`14,153 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | 19개 또는 100개 이상 OpenAPI 도구 `<0.2ms` BM25 폴딩 + `16KB` 가드레일 |

### 솔루션별 분석 및 정직한 트레이드오프

1. **Anthropic Tool Search (`defer_loading`):** Claude Code에서 `bitable_*`와 `drive_*` 스키마를 필요할 때까지 지연시켜 초기 오버헤드를 약 85% 줄입니다. *트레이드오프:* Claude/Anthropic API에만 묶여 있어 Cursor나 Codex CLI에서는 작동하지 않으며 `docx_v1_document_rawContent` 응답을 압축하지 못합니다.
2. **Atlassian Labs `mcp-compressor`:** `@larksuiteoapi/lark-mcp`를 Streamable HTTP로 노출하거나 대용량 Bitable 쿼리에 `--shrinkfit`(>20k자) 복구가 필요할 때 훌륭한 선택입니다. *트레이드오프:* 컴파일된 네이티브 바인딩에 의존하며 오프라인 세션 과금 분석 기능은 없습니다.
3. **`mcpproxy-go`:** 100개 이상의 `-t preset.all` 엔드포인트 전반에서 **TPA 격리**와 BM25 검색을 제공하는 중앙 Go 데몬을 원할 때 필수적입니다. *트레이드오프:* 개인 사용자에게는 데몬 수명주기와 격리 승인 절차가 무거울 수 있으며 2계층 Bitable JSON 키 중복 제거는 하지 않습니다.
4. **MetaMCP:** Web GUI 네임스페이스를 통해 `"Feishu Ops"`와 `"Backend Dev"`를 분리합니다. *트레이드오프:* Docker/Node.js + 백엔드 DB가 필요하며 활성 Lark 워크스페이스 내부에서 턴당 BM25 폴딩은 수행하지 **않습니다**(`14,153` 프리셋 토큰이 그대로 로드됨).
5. **Terse:** `bitable_v1_appTableRecord_search`나 `im_v1_message_list`가 반복적인 JSON 객체 배열을 반환할 때 `__terse_table__`로 키와 형태를 무손실 압축하는 이상적인 **2계층** 동반자입니다. *트레이드오프:* 1계층 폴딩 도구와 결합하지 않으면 `14,153`개의 1계층 토큰은 그대로 남습니다.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** `@larksuiteoapi/lark-mcp`를 **14,153 → 387 tokens/턴(-97.3%)**으로 폴딩하며 `-t preset.all`(100개 이상 도구)을 켜더라도 동일한 **387토큰** 상한을 유지하고, `16KB`(`16,384` B) 응답 가드레일과 오프라인 `token-autopsy` 진단을 제공합니다. *정직한 트레이드오프:* 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 인코딩 대신 페이지네이션 힌트가 포함된 `>16KB` 잘라내기를 수행합니다.

---

## 60초 자가 진단 및 Feishu / Lark 플레이북

프리셋을 바꾸기 전 오프라인으로 로컬 구성을 먼저 점검하십시오:

```bash
# 1. lark-mcp 및 동시 마운트 서버들의 실제 1턴 스키마 무게 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 최근 7일간 세션 비용 원인 분석 (스키마 캐시 미스 vs Bitable/Doc 덤프)
uvx hardfence autopsy --days 7
```

- **Cursor의 40개 도구 상한이나 턴당 ~75k+ 토큰을 넘기지 않으면서 전체 `-t preset.all`(100+ 도구) 기능을 쓰고 싶다면:** `@larksuiteoapi/lark-mcp`를 **`hardfence mcp-diet`**(또는 **`mcp-compressor`** / **`mcpproxy-go`**) 뒤로 감싸 **387 토큰**만 상주시키십시오.
- **대형 Bitable 테이블을 반복 조회한다면:** `mcp-diet` 아래에 **Terse**를 결합하고 명시적 `params.page_size` + `data.field_names`를 전달하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 19개 도구짜리 Feishu / Lark 프리셋이 턴당 14,153 토큰이나 소모하나요?
90.7%(`12,830` 토큰)가 OpenAPI에서 생성된 `inputSchema` 트리 내부에 있기 때문입니다. 여기에는 깊이 18 중첩 Bitable 필드 빌더(`bitable_v1_appTable_create` `2,142` tok), 31개 열거형(135개 값), `im_v1_chat_create`(`2,299` tok)가 포함됩니다. 경량화 후에도 `6,190` 토큰이 남기 때문에 지연 폴딩이 훨씬 효과적입니다.

### 2. `@larksuiteoapi/lark-mcp`에서 `-t preset.all`을 켜면 어떻게 되나요?
`-t preset.all`을 활성화하면 100개 이상의 Feishu OpenAPI 엔드포인트가 노출되어 BM25 폴딩 프록시(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`)나 Anthropic `defer_loading` 뒤에 두지 않는 한 Cursor의 40개 도구 제한과 턴당 ~75,000+ 토큰을 즉시 초과합니다.

### 3. 왜 Feishu 읽기 도구에는 최상위 `limit` 필터가 보이지 않나요?
`@larksuiteoapi/lark-mcp`에서는 페이지네이션 파라미터(`page_size`, `page_token`)가 최상위 인자가 아니라 `params` 또는 `data` 객체 내부에 중첩되어 있습니다. 중첩된 페이지네이션을 놓친 에이전트는 단 한 번의 `bitable_v1_appTableRecord_search` 호출로 최대 500개의 Bitable 레코드를 끌고 올 수 있습니다.

### 4. `hardfence`는 `docx_v1_document_rawContent` 덤프를 어떻게 처리하나요?
`hardfence mcp-diet`는 페이지네이션 안내와 함께 결정론적 `16KB`(`16,384`바이트) 응답 잘라내기 상한을 강제해, 수 메가바이트짜리 문서나 채팅 덤프가 이후 대화 턴들을 영구적으로 비대화시키는 것을 막습니다.

---

## 관련 벤치마크
- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- 동종 협업·워크스페이스 벤치마크: [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
