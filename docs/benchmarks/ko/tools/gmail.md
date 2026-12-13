# Gmail MCP (`taylorwilsdon/google_workspace_mcp`) 토큰 소비량 벤치마크 및 Pydantic `anyOf` 분석

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [简体中文](../../zh-CN/tools/gmail.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

[`taylorwilsdon/google_workspace_mcp`](https://github.com/taylorwilsdon/google_workspace_mcp)(`gmail/*.py`)를 통해 Gmail을 AI 워크플로우에 통합하면 Claude Code, Cursor, Codex CLI, Antigravity가 받은편지함 검색, 메시지/스레드 조회, 일괄 스레드 검사, 초안 작성, 이메일 발송, 첨부 파일, 라벨 및 필터에 직접 접근할 수 있습니다.

같은 스위트에서 Calendar, Docs, Drive를 빼고 **14개 Gmail 도구**만 단독으로 켜더라도 Gmail 모듈은 **턴당 `14,167` 토큰**(도구당 평균 **1,012 tokens**)을 소모합니다. 놀랍게도 **전체 예산의 `52.9%`**가 여러 페이지 분량의 독스트링 매뉴얼과 Pydantic nullable `anyOf` 보일러플레이트로 채워진 단 두 개의 작성 도구에서 나옵니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Gmail MCP (taylorwilsdon/google_workspace_mcp)` | 커밋 `519111dd6ab9e25c210827065185b0485f84ca4d` (`gmail/*.py`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | 저장소의 Python FastMCP 정의에서 직접 추출 |
| **노출 도구 수** | **14개** | `google_workspace_mcp`의 Gmail 하위 세트 (검색, 읽기, 일괄, 작성, 라벨, 필터) |
| **원본 `tools/list` 점유량** | **14,167 tok/턴** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` 기준 |
| **도구당 평균 점유량** | **1,012 tok/도구** | 본 배치의 5개 커뮤니케이션·CRM 도구 중 도구당 평균 최고치 |
| **스키마 경량화(Minified) 후** | **3,890 tok/턴** | 대형 독스트링 및 `anyOf` 노이즈 제거만으로 즉시 `-72.5%` 절감 |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **97.3% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Verbose prose`, `Deep schemas` | 최상위 `description` = `8,401` tok (`59.3%`); `50`개 `anyOf` 블록 (`44`개 nullable `T \| None`) |

---

## 1계층 분석: 7,500 토큰 작성 독스트링과 44개 Nullable `anyOf` 유니온

추출된 `gmail/*.py` JSON Schema를 점검하면 14개 도구짜리 서버가 14k 토큰을 넘기게 만드는 두 가지 복합적인 1계층 메커니즘이 보입니다.

1. **두 작성 도구의 독스트링 집중 (최상위 `description` 비중 `59.3%`):** 최상위 `description` 문자열이 **`14,167` 토큰 중 `8,401` 토큰(`59.3%`)**을 소비하며, `inputSchema`는 112개 속성과 13개 열거형(37개 값)에 걸쳐 **5,247 토큰**을 사용합니다. `draft_gmail_message`(**3,899 raw 토큰**, **7,667자** 설명)와 `send_gmail_message`(**3,601 raw 토큰**, **7,442자** 설명) 단 두 도구만 합쳐도 HTML 서식 규칙, 서명 처리, 스레드 답장 헤더, 사용 예시를 독스트링에 통째로 넣으면서 **7,500 토큰(전체 서버의 52.9%)**을 차지합니다.
2. **Pydantic `T | None` `anyOf` 스키마 비대화:** 14개 도구 전반에서 FastMCP/Pydantic은 **50개의 `anyOf` 유니온 블록**을 생성하며, 이 중 **44개가 단순 `Optional[T]` (`T | None`) nullable 래퍼**(`anyOf: [..., {"type": "null"}]`)입니다. `draft_gmail_message` 하나에만 **17개 `anyOf` 블록**, `send_gmail_message`에 **13개**가 들어가 스키마 중첩이 **깊이 5–7**까지 내려갑니다.

### `taylorwilsdon/google_workspace_mcp` (`gmail/`) 상위 5개 고부하 도구

| 순위 | 도구 이름 | 원본 토큰 | 경량화 토큰 | 주요 스키마 유발 요인 |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3,899** | 1,004 | 7,667자 독스트링 매뉴얼 + 17개 Pydantic `anyOf` nullable 블록 |
| 2 | `send_gmail_message` | **3,601** | 796 | 7,442자 독스트링 매뉴얼 + 13개 Pydantic `anyOf` nullable 블록 |
| 3 | `get_gmail_message_content` | **1,395** | 347 | 장황한 HTML vs 일반 텍스트 본문 추출 가이드 및 포맷 파라미터 |
| 4 | `get_gmail_thread_content` | **721** | 211 | 스레드 페이로드 포맷 옵션 및 파라미터 독스트링 |
| 5 | `manage_gmail_label` | **668** | 259 | 라벨 작업 열거형(`create`/`update`/`delete`), 가시성 열거형 및 설명문 |

`gmail/`에서는 설명문과 nullable 래퍼가 지배적이므로 스키마 경량화만으로도 서버가 **14,167 → 3,890 토큰(`-72.5%`)**으로 줄어들고, `hardfence mcp-diet` 뒤로 지연 폴딩하면 **387 tokens/턴(`-97.3%`)**까지 압축됩니다.

---

## 2계층 분석: HTML 답장 체인 연쇄와 제한 없는 일괄 엔드포인트

에이전트가 받은편지함을 읽기 시작하면 **2계층(`tools/call`)**이 14k짜리 1계층 스키마 비용을 금세 압도합니다.

1. **일괄 및 스레드 HTML 연쇄 (`get_gmail_messages_content_batch`, `get_gmail_threads_content_batch`, `get_gmail_thread_content`):** `body_format="html"` 또는 `"raw"`로 스레드나 일괄 메시지 묶음을 가져오면 전체 MIME 헤더, 뉴스레터 인라인 `<style>` 블록, 마케팅 트래킹 마크업, 그리고 스레드의 모든 메시지에 반복 포함된 중첩 인용 답장 체인이 그대로 반환됩니다.
2. **첨부 파일 및 메타데이터 목록의 스키마 상한 부재 (`get_gmail_attachment_content`, `list_gmail_labels`, `list_gmail_filters`):** 이 세 도구는 모두 `inputSchema`에 `page_size`나 `format` 제한이 정의되어 있지 않으며, 특히 `get_gmail_attachment_content`는 초대형 디코딩 파일이나 Base64 첨부 페이로드를 세션 기록에 곧바로 떨어뜨릴 수 있습니다.

### 실전 Gmail 비대화 완화 체크리스트
- **텍스트와 메타데이터 우선 사용:** HTML이나 raw MIME을 요청하기 전에 항상 `format="metadata"` 또는 `body_format="text"`로 `get_gmail_message_content`를 호출하십시오.
- **맹목적인 `*_batch` 스윕 지양:** 한 번의 일괄 호출로 20통짜리 스레드를 통째로 덤프하는 대신 작은 `page_size`로 `search_gmail_messages`를 페이지네이션한 뒤 필요한 메시지만 골라 읽으십시오.
- **첨부 파일 읽기 보호:** 대형 첨부 파일을 무조건 가져오지 말고 `16KB` 응답 잘라내기 상한을 활성화해 두십시오.

---

## Gmail 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

전체 워크스테이션 스택(5개 상주 서버 합계 **193개 도구 = 99,331 tok/턴** → 폴딩 후 **387 tok/턴**, `-99.6%`)이든 이메일 + CRM 자동화 구성이든, 여섯 가지 실제 솔루션은 Gmail의 스키마와 페이로드 오버헤드를 서로 다른 방식으로 처리합니다.

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude Code 내부에서 로컬 프록시 프로세스 0개 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + 선택형 상한 | Claude Code, Cursor, Codex, Antigravity | 초기 스키마 **70%–97%** 절감 | Rust 코어 + Python / TS / Rust CLI | `stdio`, Streamable HTTP, OAuth 및 `--shrinkfit` (>20k자) 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | BM25 지연 검색 + 도구 중독 공격(TPA) 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker + DB + Web GUI | 시각적 워크스페이스 격리 (예: Email Ops vs 개발) |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | **40%–80%+** (GitHub API JSON **59.1%**) | Python `terse-mcp` 투명 프록시 | 반복적인 메시지 목록에 대한 무손실 `__terse_dict__`/`__terse_table__` 직렬화 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | 1계층 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Gmail **97.3%** (`14,167 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | `<0.2ms` BM25 폴딩, `16KB` 첨부/스레드 상한, 오프라인 세션 포렌식 |

### 솔루션별 분석 및 정직한 트레이드오프

1. **Anthropic Tool Search (`defer_loading`):** Claude Code 내부에서 `draft_gmail_message`와 `send_gmail_message`를 지연 로딩합니다(초기 약 85% 절감). *트레이드오프:* Anthropic API / Claude Code에 종속되어 Cursor나 Codex CLI를 보호하지 못하며 HTML 이메일 스레드 덤프에도 상한을 두지 않습니다.
2. **Atlassian Labs `mcp-compressor`:** 압축 단계별로 장황한 독스트링을 걷어 내고 초대형 `get_gmail_thread_content` 페이로드에 대해 `--shrinkfit`(>20,000자) 복구를 제공합니다. *트레이드오프:* 컴파일된 Rust/PyO3/napi-rs 패키지가 필요하며 과거 세션 과금 분석 기능은 없습니다.
3. **`mcpproxy-go`:** Gmail을 신뢰할 수 없는 서드파티 서버와 함께 연결할 때 **TPA 격리**가 변조된 도구 설명을 탐지하고 승인 게이트를 강제하므로 유용합니다. *트레이드오프:* Go 데몬 관리 부담이 있고 2계층 무손실 JSON 압축은 제공하지 않습니다.
4. **MetaMCP:** Web GUI 네임스페이스로 `"Inbox & CRM"`과 `"Code"`를 격리할 수 있습니다. *트레이드오프:* Docker/Node.js + 데이터베이스가 필요하며 `"Inbox & CRM"` 워크스페이스가 활성화되면 여전히 `14,167` Gmail 토큰이 모두 선로드됩니다.
5. **Terse:** 일괄 Gmail 응답과 라벨 목록 전반에서 반복되는 구조화 필드를 데이터 손실 없이 압축합니다. *트레이드오프:* 1계층 폴딩 도구와 결합하지 않으면 1턴의 `7,500`토큰 작성 독스트링은 그대로 남습니다.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Gmail의 14개 도구를 **14,167 → 387 tokens/턴(-97.3%)**으로 압축하고, 폭주하는 HTML 스레드나 `get_gmail_attachment_content` 페이로드를 `16KB`(`16,384` 바이트)에서 차단하며, `token-autopsy`로 과거 캐시 미스 급증을 오프라인으로 점검할 수 있게 해 줍니다. *정직한 트레이드오프:* 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 인코딩 대신 `>16KB` 하드 잘라내기를 수행합니다.

---

## 60초 자가 진단 및 Gmail 비대화 완화 플레이북

```bash
# 1. Gmail + 동시 마운트 MCP 스키마 비용을 오프라인 측정
uvx hardfence mcp-audit

# 2. 최근 7일 비용에서 HTML 스레드 페이로드 vs 프리픽스 캐시 미스 비중 확인
uvx hardfence autopsy --days 7
```

- **1턴에서 작성 세금 제거:** `taylorwilsdon/google_workspace_mcp`를 **`hardfence mcp-diet`**(또는 **`mcp-compressor`** / **`defer_loading`**) 뒤로 폴딩해 `draft_gmail_message`(`3,899` tok)와 `send_gmail_message`(`3,601` tok)가 실제로 메일을 작성하거나 보낼 때만 조회되도록 하십시오.
- **2계층 스레드 비대화 차단:** `body_format="text"`를 강제하고 긴 뉴스레터 스레드에 `*_batch` 호출을 피하며 `16KB` 응답 가드레일을 유지하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Gmail MCP의 단 두 도구가 서버 전체 토큰의 52.9%를 소모하나요?
`draft_gmail_message`(`3,899` tok)와 `send_gmail_message`(`3,601` tok)가 독스트링 안에 7,400~7,600자 이상의 가이드 매뉴얼을 내장한 데다 Pydantic `anyOf: [..., {"type": "null"}]` nullable 래퍼를 합계 30개나 포함하고 있기 때문입니다. 두 도구를 합치면 서버 원본 `14,167` 토큰 중 `7,500` 토큰에 달합니다.

### 2. 왜 스키마 경량화는 Gmail에서 72.5%나 줄어드는데 일부 OpenAPI 서버에서는 거의 효과가 없나요?
Gmail MCP의 `59.3%`(`8,401` tok)가 최상위 설명문이고 `50`개 `anyOf` 유니온 중 `44`개가 불필요한 `T | None` nullable 래퍼이기 때문입니다. `hardfence` 스키마 경량화는 이 두 가지를 깔끔히 제거해 주며(`14,167 → 3,890` tok), 지연 폴딩(`mcp-diet`)은 나머지를 `387` tokens/턴(`-97.3%`)까지 줄여 줍니다.

### 3. 이 `14,167` 토큰 수치에 `google_workspace_mcp`의 Google Drive, Docs, Calendar도 포함되나요?
아니요. `14,167` 토큰은 `taylorwilsdon/google_workspace_mcp`의 **14개 Gmail 도구**(`gmail/*.py`)만 집계한 수치입니다. 전체 멀티 서비스 Google Workspace 스위트를 함께 활성화하면 초기 스키마 비용이 배로 늘어나므로 지연 폴딩이 훨씬 더 중요해집니다.

### 4. `get_gmail_thread_content`가 컨텍스트 창을 터뜨리지 않게 하려면 어떻게 해야 하나요?
`"html"`이나 `"raw"` 대신 `body_format="text"`를 전달하고, `get_gmail_message_content(format="metadata")`로 단건 메시지를 먼저 점검하며, `mcp-diet`의 `16KB` 잘라내기 가드(또는 Atlassian `--shrinkfit`) 뒤에서 실행하십시오.

---

## 관련 벤치마크
- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- 동종 협업·CRM 벤치마크: [Slack MCP](./slack.md) | [Feishu / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
