# Slack MCP (`korotovsky/slack-mcp-server`) 토큰 소비량 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [简体中文](../../zh-CN/tools/slack.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

코딩 또는 운영 에이전트를 [`korotovsky/slack-mcp-server`](https://github.com/korotovsky/slack-mcp-server)를 통해 Slack에 직접 연결하면 채팅 기록이 곧바로 질의 가능한 엔지니어링 컨텍스트로 바뀝니다. Claude Code, Cursor, Codex CLI, Antigravity를 벗어나지 않고도 장애 스레드를 분류하고, 채널별 미확인 멘션을 확인하며, 사용자 ID를 조회하고 상태 업데이트를 작성할 수 있습니다.

**22개 도구** 기준 **턴당 `5,744` raw 토큰**이라는 수치는 4만 토큰이 넘는 IDE나 스마트홈 서버 옆에서는 온건해 보입니다. 그러나 Jira, GitHub, Chrome DevTools 또는 CRM 커넥터와 함께 마운트하면 이 `5,744`개의 초기 스키마 토큰은 콜드 스타트와 캐시 미스마다 계속 누적되며, 특히 **2계층(`tools/call`)**의 메시지 검색 및 첨부 파일 페이로드는 단 세 번의 호출만으로도 컨텍스트 창을 급격히 부풀립니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Slack MCP (korotovsky/slack-mcp-server)` | 커밋 `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | 실시간 Slack 워크스페이스 토큰 없이 소스 정의에서 직접 추출 |
| **노출 도구 수** | **22개** | 채널, 대화, 리액션, 사용자 그룹, 저장된 항목, 첨부 파일 |
| **원본 `tools/list` 점유량** | **5,744 tok/턴** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 기준 |
| **도구당 평균 점유량** | **261 tok/도구** | 깊은 JSON 중첩이 아니라 파라미터 수준 설명문이 주원인 |
| **스키마 경량화(Minified) 후** | **3,693 tok/턴** | 깊이별 설명문 축약 적용 시 `-35.7%` 절감 |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **93.3% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Verbose prose` | `inputSchema`가 `4,224` tok 차지(전체의 **73.5%**) |

---

## 1계층 분석: 왜 `korotovsky/slack-mcp-server`는 5,744 토큰을 소모하나요?

15단계 JSON 중첩이나 수십 개 열거형 목록으로 부풀어 오르는 엔터프라이즈 OpenAPI 자동 생성 MCP 서버와 달리, `korotovsky/slack-mcp-server`는 **열거형(enum) 0개**, **`anyOf` 유니온 0개**, **MCP `annotations` 0개**이며, 전체 **78개 속성**(기본값 `default` 24개)에 걸쳐 최대 `inputSchema` 깊이도 **3**에 불과합니다.

그럼에도 Slack MCP의 1계층 비용이 발생하는 핵심 원인은 **`inputSchema` 내부의 파라미터 수준 가이드 문구**입니다.

- 최상위 도구 `description` 필드의 합계는 **1,110 토큰**(도구당 약 50 토큰)으로 비교적 간결합니다.
- 반면 `inputSchema` 내부의 파라미터 설명이 스키마 블록을 **4,224 토큰(전체 서버의 73.5%)**까지 밀어 올립니다.
- 단일 도구 `conversations_search_messages` 하나만 해도 12개 필터 파라미터(`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor`, `limit`)에 걸쳐 **1,920자 분량의 스키마 설명 텍스트**를 내장해 채널 접두사(`#general`), DM 해석, `YYYY-MM-DD` 날짜 문법을 인라인으로 설명합니다.

### `korotovsky/slack-mcp-server` 상위 5개 고부하 도구

| 순위 | 도구 이름 | 원본 토큰 | 경량화 토큰 | 주요 스키마 유발 요인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 1,920자 분량의 문법 예시가 포함된 12개 검색/필터 속성 |
| 2 | `conversations_unreads` | **414** | 257 | 다중 채널 집계 필터 (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | 채널/스레드 지정, `payload`, `content_type` 마크다운/텍스트 규칙 |
| 4 | `conversations_replies` | **390** | 246 | 스레드 타임스탬프 `thread_ts`, `cursor`, 범위 페이지네이션 시맨틱 |
| 5 | `channels_list` | **371** | 198 | `channel_types` 쉼표 구분 문자열 포맷 및 정렬/커서 규칙 |

스키마 경량화(`minify_tool_schema()`)만 적용하면 파라미터 설명을 압축해 `5,744 → 3,693` 토큰(`-35.7%`)으로 줄일 수 있으며, `hardfence mcp-diet` 뒤로 지연 폴딩하면 상주 1턴 점유량이 **387 토큰(`-93.3%`)**까지 떨어집니다.

---

## 2계층 분석: Slack이 세션 중반 컨텍스트를 실제로 소모하는 지점

단독 기준으로 `5,744` 토큰은 감당 가능한 수준이지만, Slack 대화는 장황하고 반복적이며 가드레일이 없는 경우가 많아 **2계층(`tools/call` 응답 비대화)**이 심각하게 발생합니다.

1. **다중 채널 미확인 메시지 일괄 조회 (`conversations_unreads`):** 활성화된 사내 워크스페이스에서 `include_messages`를 켜고 `max_channels`와 `max_messages_per_channel`을 크게 잡으면, 한 번의 호출로 `user_id`, `username`, `channel`, `ts`, `thread_ts`, Block Kit 메타데이터가 반복 포함된 중첩 메시지 배열이 반환됩니다.
2. **스레드 및 히스토리 덤프 (`conversations_search_messages`, `conversations_history`, `conversations_replies`):** 장애 대응 채널과 CI 알림 봇은 긴 JSON 첨부, 스택 트레이스, 다중 단락 답글을 쏟아냅니다. 모든 `tools/call` 출력은 대화 기록에 남아 압축(compaction) 전까지 매 후속 턴마다 재전송됩니다.
3. **제한 없는 첨부 파일 조회 (`attachment_get_data`):** 추출된 스키마를 점검하면 `attachment_get_data`의 `inputSchema`에는 **페이지네이션이나 바이트/크기 제한 파라미터가 전혀 없습니다**. 즉 첨부 ID로 대용량 로그 파일이나 CSV 조각을 가져오면 수십 KB가 모델 컨텍스트로 그대로 쏟아집니다.

### 실전 Slack 비대화 완화 체크리스트
- **검색 범위를 좁게 지정:** `conversations_search_messages`와 `conversations_history`에는 항상 `filter_in_channel`, `filter_date_after`, 작은 `limit`(예: `10`–`20`)를 함께 전달하고 필요할 때만 `cursor`로 페이지네이션하십시오.
- **`conversations_unreads` 상한 제한:** 초기 트리아지에서는 `include_messages=false`를 유지하거나 엄격한 `max_channels`와 `max_messages_per_channel` 상한을 전달하십시오.
- **첨부 파일 읽기 보호:** 파일 크기를 모르는 상태에서 `attachment_get_data`를 맹목적으로 호출하지 말고, 프록시 가드레일이나 2계층 직렬화기를 통해 `16KB` 응답 상한을 강제하십시오.

---

## Slack 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

Slack MCP를 무거운 엔지니어링 서버와 함께 마운트하든(5개 서버 워크스테이션 기준선 **193개 도구 = 99,331 tok/턴** → 폴딩 후 **387 tok/턴**, **99.6%** 절감) CRM/워크스페이스 브리지와 연결하든, 여섯 가지 실제 솔루션은 각기 다른 계층의 문제를 해결합니다.

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 서버 측 내장(`defer_loading: true`), 프록시 0 | 추가 로컬 프로세스 없음 및 네이티브 프롬프트 캐시 안정성 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택형 상한 | Claude Code, Cursor, Codex, Antigravity | 초기 스키마 **70%–97%** 절감 | Rust 코어 + Python / TS / Rust CLI | `stdio`, Streamable HTTP, SSE, OAuth 및 `--shrinkfit` (>20k자) 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 데몬 + Web UI | 도구 중독 공격(TPA) 격리 및 SARIF 보안 스캔 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker + DB + Web GUI | 시각적 워크스페이스 분리 (예: 커뮤니케이션 vs 프로덕션 DB) |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | **40%–80%+** (GitHub API JSON **59.1%**) | Python `terse-mcp` 투명 프록시 | 메시지 배열에 대한 무손실 `__terse_dict__`/`__terse_table__` 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Slack **93.3%** (`5,744 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | `<0.2ms` BM25 폴딩, `16KB` 응답 가드레일, 오프라인 세션 포렌식 |

### 솔루션별 분석 및 정직한 트레이드오프

1. **Anthropic Tool Search (`defer_loading`):** 비핵심 MCP 도구에 `defer_loading: true`를 표시해 Claude가 필요할 때만 Slack 검색이나 사용자 그룹 스키마를 로드하도록 합니다. *트레이드오프:* Anthropic API와 Claude Code에 종속되어 Cursor, Codex CLI, Antigravity로 이전되지 않으며 2계층 Slack 메시지 배열을 압축하지 못합니다.
2. **Atlassian Labs `mcp-compressor`:** `korotovsky/slack-mcp-server`를 `get_tool_schema` + `invoke_tool` 뒤로 감싸 조절 가능한 압축을 제공하며, `conversations_search_messages`가 20,000자를 초과할 때 선택형 `--shrinkfit` 복구를 지원합니다. *트레이드오프:* 컴파일된 네이티브 Rust/PyO3/napi-rs 의존성이 필요하며 오프라인 세션 과금 분석 기능은 없습니다.
3. **`mcpproxy-go`:** BM25 검색과 **TPA 격리**를 제공하는 Go 데몬을 실행하므로 메시지나 독스트링 인젝션이 우려되는 신뢰할 수 없는 커뮤니티 MCP 서버와 Slack을 함께 쓸 때 유용합니다. *트레이드오프:* 개인 개발자에게는 데몬 수명주기가 다소 무거우며 2계층 무손실 JSON 압축은 수행하지 않습니다.
4. **MetaMCP:** 팀이 Web GUI 네임스페이스를 통해 `"Comms & Support"`(Slack, Gmail, HubSpot)와 `"Code & Infra"`를 분리할 수 있게 해 줍니다. *트레이드오프:* Docker/Node.js + 데이터베이스 컨테이너가 필요하며 활성 워크스페이스 내부에서 턴당 자동 BM25 폴딩은 수행하지 **않습니다**.
5. **Terse:** Slack의 **2계층** 고통을 직접 겨냥해 `conversations_search_messages`와 `conversations_replies` JSON 페이로드에서 반복되는 `channel`, `user`, `ts`, `text` 키를 단 한 글자도 손실 없이 `__terse_table__`로 중복 제거합니다. *트레이드오프:* 1계층 폴딩 도구 아래에 적층하지 않으면 5,744개의 1계층 스키마 토큰은 그대로 남습니다.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** 순수 Python 표준 라이브러리 BM25(`<0.2ms`)로 Slack의 22개 도구를 **5,744 → 387 tokens/턴(-93.3%)**으로 압축하고, 폭주하는 `attachment_get_data`나 미확인 메시지 덤프를 페이지네이션 힌트와 함께 `16KB`(`16,384` 바이트)에서 차단하며, `token-autopsy`로 과거 캐시 붕괴를 진단합니다. *정직한 트레이드오프:* 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 구조 직렬화 대신 `>16KB` 하드 잘라내기 상한을 적용합니다.

---

## 60초 자가 진단 및 Slack 비대화 완화 플레이북

미들웨어를 추가하기 전에 실제 MCP 점유량부터 측정하십시오:

```bash
# 1. 로컬 stdio 서버 전반의 초기 tools/list 스키마 무게를 오프라인 점검
uvx hardfence mcp-audit

# 2. 최근 7일 에이전트 기록에서 캐시 붕괴 vs 초대형 도구 응답 비중 확인
uvx hardfence autopsy --days 7
```

- **Slack이 유일한 MCP 서버(`5,744` tok/턴)이고** 주된 소모가 반복적인 다중 채널 스레드 덤프라면 **Terse**와 엄격한 `limit`/`filter_date_after` 파라미터부터 적용하십시오.
- **Slack이 Notion, HubSpot, Salesforce 또는 Chrome DevTools와 함께 마운트되어 있다면**, 전체 스택을 **`hardfence mcp-diet`**(또는 **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) 뒤로 폴딩하고, 단 한 번의 `attachment_get_data` 호출이 세션을 망가뜨리지 않도록 `16KB` 잘라내기를 활성화해 두십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. Slack MCP만 사용하는데 5,744 토큰도 폴딩할 가치가 있나요?
짧은 5턴 채팅에 Slack만 단독으로 마운트한다면 `5,744` 토큰은 온건한 편입니다. 하지만 [Feishu / Lark](./feishu-lark.md)(`14,153` tok), [Gmail](./gmail.md)(`14,167` tok), [HubSpot](./hubspot.md)(`11,753` tok) 등과 함께 쓰는 다중 서버 스택에서는 Slack을 공유 `387`토큰 `mcp-diet` 마이크로커널로 묶는 것만으로 `<0.2ms` BM25 조회 지연 속에 매 턴 5,357 토큰의 고정 프리픽스 오버헤드를 제거할 수 있습니다.

### 2. 왜 `conversations_search_messages`는 열거형이 하나도 없는데 821 토큰이나 되나요?
`korotovsky/slack-mcp-server`가 12개 필터 속성(`filter_in_channel`, `filter_date_during`, `filter_users_with` 등) 내부에 1,920자 분량의 인라인 문법 예시를 내장했기 때문입니다. 깊이별 경량화는 이를 `821`에서 `464` 토큰으로 줄여 주며, 지연 폴딩은 에이전트가 실제로 Slack을 검색할 때까지 아예 숨겨 줍니다.

### 3. 왜 `attachment_get_data`가 컨텍스트 폭발 위험을 일으키나요?
추출된 `attachment_get_data` 스키마에는 `limit`, `offset`, `max_bytes` 파라미터가 없습니다. 업로드된 대형 디버그 로그나 내보내기 파일에 대해 이를 호출하면 원본 페이로드가 대화 기록에 그대로 쏟아져 이후 모든 턴마다 재전송됩니다.

### 4. Slack에서 `hardfence mcp-diet`와 `Terse`를 결합할 수 있나요?
네. `mcp-diet`(또는 `mcp-compressor`) 아래에서 `korotovsky/slack-mcp-server`를 `Terse`로 감싸면 1계층 스키마는 `387` tokens/턴으로 유지하면서 `16KB` 이하의 반복적인 `conversations_history` 및 `conversations_replies` JSON 배열을 무손실로 압축할 수 있습니다.

---

## 관련 벤치마크
- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- 동종 협업·CRM 벤치마크: [Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
