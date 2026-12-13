[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [한국어 벤치마크 색인](../index.md)

# 데이터베이스·지식베이스·오피스/SaaS MCP 토큰 벤치마크 (23개 서버): 703개 도구, 턴당 329,366 토큰 및 6대 최적화 도구 비교

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


데이터베이스 커넥터와 오피스/SaaS 통합은 엔터프라이즈 AI 에이전트의 보이지 않는 중추를 이루며, 동시에 전체 Model Context Protocol 생태계에서 가장 넓은 **토큰 밀도 스펙트럼**을 드러냅니다. [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md)에서 감사한 **카테고리 3 및 카테고리 4의 23개 서버** 전체 점유량은 **703개 업스트림 도구**, **턴당 329,366 raw 스키마 토큰**(경량화 후 **169,619 토큰**)에 달합니다.

- **카테고리 3 — 데이터베이스 및 데이터 웨어하우스 (7개 서버):** **166개 도구**, **턴당 57,944 raw 토큰**(경량화 **28,957**). `77`토큰짜리 1도구 [`mysql`](../tools/mysql.md) 래퍼부터 `34,827`토큰의 [`mongodb`](../tools/mongodb.md)까지 폭넓게 분포합니다.
- **카테고리 4 — 오피스, 지식베이스, SaaS 및 자동화 (16개 서버):** **537개 도구**, **턴당 271,422 raw 토큰**(경량화 **140,662**). [`obsidian`](../tools/obsidian.md)(`2,714` tok) 및 [`gbrain`](../tools/gbrain.md)(`9`개 도구, `3,471` tok)부터 [`home-assistant`](../tools/home-assistant.md)(`88,301` tok) 및 [`google-drive`](../tools/google-drive.md)(`42,764` tok)까지 포진해 있습니다.

가장 가벼운 서버(`77` 토큰)와 가장 무거운 서버(`88,301` 토큰) 사이의 **1,146배 이상**에 달하는 극단적인 격차는 맹목적인 경험 법칙이 왜 실패하는지, 그리고 프록시를 배포하기 전에 정확한 스키마 무게를 측정하는 것이 왜 음수 ROI 래핑을 방지하는지 증명합니다.

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 객관적인 엔지니어링 비교를 위해 아래에 소개된 모든 대안(Anthropic Tool Search `defer_loading`, Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse)은 검증된 강점, 정직한 트레이드오프, 공식 저장소 및 문서 링크와 함께 공정하게 평가되었습니다. `hardfence` 자체의 한계(현재 로컬 `stdio` 전송만 지원, Web GUI 및 원격 HTTP/OAuth 프록시 미지원, Python `>=3.11` 필수, 무손실 JSON 재인코딩 대신 `16KB` 하드 응답 잘라내기 적용) 역시 동일하게 투명하게 공개하며, 모든 로컬 실측 수치는 `uvx hardfence mcp-audit` 명령으로 오프라인 환경에서 재현할 수 있습니다.

---

## 방법론 및 데이터 출처

모든 수치는 `hardfence`의 `estimate_tokens()`(`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`)로 결정론적으로 계산되었습니다. 이 23개 서버의 **데이터 출처** 분포는 다음과 같습니다.

- **12개 서버 (로컬 워크스테이션 실측 / `local_measured`):** macOS 워크스테이션에서 실시간 `stdio` 프로브(`mcp_probe.probe_server`) 또는 Antigravity 워크스테이션 MCP 스키마 캐시를 통해 직접 측정했습니다(데이터베이스 2종 + 오피스/SaaS 10종; 로컬 홈 디렉터리 경로는 생략).
- **11개 서버 (공개 저장소 스키마 추출 / `public_repo_extracted`):** 고정된 GitHub 저장소 또는 배포된 npm 패키지 빌드에서 직접 추출했습니다(데이터베이스 5종 + 오피스/SaaS 6종).

참고로 [`gbrain`](../tools/gbrain.md)(`9`개 도구 = `3,471` tok/턴)는 고정된 **5개 서버 워크스테이션 기준선**(`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471 → **`193`개 도구 = `99,331` tok/턴 → `387` tok/턴 `-99.6%`**)의 구성원이기도 합니다. 여기에 `comfy-mcp` `39`개 도구 ≈ `19,341` tok/턴(v0.10.0 실시간 실측 `17,510` tok)을 더하면 `232`개 도구 / `118,672` tok/턴에 도달합니다.

---

## 카테고리 3: 데이터베이스·데이터 웨어하우스 MCP 벤치마크 (7개 서버)

| 순위 | 서버 (`slug`) | 데이터 출처 | 도구 수 | 원본 토큰 | 도구 당 평균 | 경량화 | 폴딩 후 | 절감률 | 가장 무거운 도구 (Raw 토큰) 및 모드 유의사항 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | 공개 저장소 추출 | 49 | 34,827 | 711 | 16,233 | 387 | 98.9% | `atlas-streams-build` (5,495); `export` (3,590); `explain` (3,578). *전체 49개 도구 카탈로그; Atlas API 자격 증명 미제공 시 코어 27개 등록.* |
| 2 | [`supabase`](../tools/supabase.md) | 로컬 실측 | 37 | 10,500 | 284 | 5,215 | 387 | 96.3% | `create_notebook` (1,414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | 공개 저장소 추출 | 54 | 8,328 | 154 | 4,262 | 387 | 95.4% | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | 공개 저장소 추출 | 9 | 1,964 | 218 | 1,529 | 387 | 80.3% | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | 공개 저장소 추출 | 8 | 1,286 | 161 | 899 | 387 | 69.9% | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; 아카이브된 1도구 `@modelcontextprotocol/server-postgres`는 42 tok.* |
| 6 | [`sqlite`](../tools/sqlite.md) | 로컬 실측 | 8 | 962 | 120 | 742 | 387 | 59.8% | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; 공식 Python `mcp-server-sqlite==2025.4.25`는 Python 3.14 / `mcp` 2.x에서 크래시.* |
| 7 | [`mysql`](../tools/mysql.md) | 공개 저장소 추출 | 1 | 77 | 77 | 77 | 387 | **-402.6%** | `mysql_query` (77). *아래 손익분기점 주의사항 참고.* |
| **—** | **카테고리 3 소계** | **2 실측 / 5 추출** | **166** | **57,944** | **349** | **28,957** | **387 / 프록시** | **—** | **`mongodb` 단독으로 전체 데이터베이스 스키마 토큰의 60.1% 차지** |

### 정직한 손익분기점 분석: 왜 `mysql`을 단독 폴딩하면 `-402.6%`가 되는가?

7번 행([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`)을 자세히 보십시오. 이 서버는 단 **77 raw 토큰**만 소비하는 단일 `mysql_query` 도구만 노출합니다. 모든 지연 탐색 프록시는 고정 마이크로커널 비용(`hardfence mcp-diet`의 `mcp_discover` + `mcp_invoke` 기준 `387` 토큰)을 지니므로, 77토큰 서버를 전용 387토큰 프록시 뒤에 감싸면 초기 오버헤드가 **+310 토큰(`-402.6%`)** 증가합니다.

이 실측 결과로부터 두 가지 실용적인 규칙이 도출됩니다.
1. **단일 도구 SQL 서버는 단독으로 래핑하지 마십시오.** 유일한 서버라면 `benborla/mcp-server-mysql`(`77` tok)이나 Anthropic의 아카이브된 1도구 Postgres 서버(`42` tok)는 래핑하지 않고 그대로 두거나, 더 무거운 서버들이 이미 `387`토큰 프록시 비용을 상쇄하는 **다중 서버 멀티플렉스 스택** 내부에 함께 묶으십시오.
2. **다중 도구 SQL 패키지에 유의하십시오:** 반대로 `googleapis/mcp-toolbox`의 `mysql.yaml`은 **11개 타입드 MySQL 도구**(`execute_sql`, `list_tables` 등)를 정의하며, [`mongodb`](../tools/mongodb.md)(`34,827` tok)나 [`supabase`](../tools/supabase.md)(`10,500` tok) 같은 풀 기능 데이터베이스 플랫폼은 프록시 손익분기점을 `27×–90×` 상회합니다.

---

## 카테고리 4: 오피스·지식베이스·SaaS·자동화 MCP 벤치마크 (16개 서버)

| 순위 | 서버 (`slug`) | 데이터 출처 | 도구 수 | 원본 토큰 | 도구 당 평균 | 경량화 | 폴딩 후 | 절감률 | 가장 무거운 도구 (Raw 토큰) 및 모드 유의사항 |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | 공개 저장소 추출 | 87 | 88,301 | 1,015 | 30,336 | 387 | 99.6% | `ha_manage_backup` (4,208); `ha_manage_app` (3,585); `ha_get_logs` (3,146). *기본 `ENABLE_TOOL_SEARCH=false`; `=true` 설정 시 내장 `/catalog/search` 활성화.* |
| 2 | [`google-drive`](../tools/google-drive.md) | 공개 저장소 추출 | 131 | 42,764 | 326 | 29,624 | 387 | 99.1% | `applyParagraphStyle` (1,863); `formatGoogleDocParagraph` (1,793); `styleDocTable` (1,433). *Drive, Docs, Sheets, Slides, Calendar 및 관리 도구 일괄 번들.* |
| 3 | [`notion`](../tools/notion.md) | 로컬 실측 | 24 | 23,921 | 997 | 22,030 | 387 | 98.4% | `API-update-page-markdown` (1,794); `API-post-search` (1,459); `API-patch-page` (1,215) |
| 4 | [`gmail`](../tools/gmail.md) | 공개 저장소 추출 | 14 | 14,167 | 1,012 | 3,890 | 387 | 97.3% | `draft_gmail_message` (3,899); `send_gmail_message` (3,601); `get_gmail_message_content` (1,395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | 로컬 실측 | 19 | 14,153 | 745 | 6,190 | 387 | 97.3% | `im_v1_chat_create` (2,299); `bitable_v1_appTable_create` (2,142); `im_v1_message_create` (1,262). *기본 프리셋 19개; `-t preset.all` 지정 시 100+개 노출.* |
| 6 | [`confluence`](../tools/confluence.md) | 로컬 실측 | 35 | 13,784 | 394 | 6,345 | 387 | 97.2% | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *Confluence 전용 `sooperset/mcp-atlassian`.* |
| 7 | [`n8n`](../tools/n8n.md) | 공개 저장소 추출 | 29 | 13,530 | 467 | 8,989 | 387 | 97.1% | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | 로컬 실측 | 21 | 11,753 | 560 | 5,037 | 387 | 96.7% | `hubspot-search-objects` (1,252); `hubspot-create-property` (1,180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | 공개 저장소 추출 | 73 | 10,384 | 142 | 8,623 | 387 | 96.3% | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73개) vs 공식 `WordPress/mcp-adapter` (메타 도구 3개).* |
| 10 | [`shopify`](../tools/shopify.md) | 로컬 실측 | 5 | 7,459 | 1,492 | 1,764 | 387 | 94.8% | `learn_shopify_api` (4,209); `validate` (1,167); `feedback` (1,006). *50개 서버 중 도구 당 평균(1,492 tok) 최고.* |
| 11 | [`salesforce`](../tools/salesforce.md) | 로컬 실측 | 15 | 7,351 | 490 | 3,685 | 387 | 94.7% | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | 로컬 실측 | 22 | 6,357 | 289 | 3,031 | 387 | 93.9% | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x`는 호스팅 `mcp.stripe.com`으로 이전.* |
| 13 | [`slack`](../tools/slack.md) | 공개 저장소 추출 | 22 | 5,744 | 261 | 3,693 | 387 | 93.3% | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | 로컬 실측 | 16 | 5,569 | 348 | 2,541 | 387 | 93.1% | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | 로컬 실측 | 9 | 3,471 | 386 | 3,095 | 387 | 88.9% | `remember` (736); `context_pack` (632); `recall` (613). *5개 서버 워크스테이션 기준선 구성원.* |
| 16 | [`obsidian`](../tools/obsidian.md) | 로컬 실측 | 15 | 2,714 | 181 | 1,789 | 387 | 85.7% | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **카테고리 4 소계** | **10 실측 / 6 추출** | **537** | **271,422** | **505** | **140,662** | **387 / 프록시** | **—** | **카테고리 3+4 합계 = 23개 서버, 703개 도구, 329,366 raw tok (169,619 min)** |

### 데이터 및 오피스 MCP의 주요 패턴

1. **적은 도구 수 ≠ 적은 토큰 비용:** [`shopify`](../tools/shopify.md)(`@shopify/dev-mcp`)는 도구가 단 **5개**뿐이지만 **7,459 토큰(`1,492` tok/도구)**을 소모하며, `learn_shopify_api`(`4,209` 토큰)가 전체 50개 서버 중 가장 높은 도구 당 평균을 끌어올립니다. [`gmail`](../tools/gmail.md)(`14`개 도구, `14,167` 토큰) 역시 `draft_gmail_message`(`3,899`)와 `send_gmail_message`(`3,601`)가 거대한 HTML/MIME 가이드를 담아 도구 당 평균 `1,012` 토큰을 기록합니다.
2. **올인원 번들러 vs. 단일 목적 서버:** [`google-drive`](../tools/google-drive.md)(`piotr-agier/google-drive-mcp`)는 Drive, Docs, Sheets, Slides, Calendar 및 다중 계정 관리 기능을 **131개 도구(`42,764` 토큰)**에 몰아넣어 Cursor의 40개 제한과 OpenAI의 128개 제한을 모두 넘깁니다. 반면 [`wordpress`](../tools/wordpress.md)(`docdyhr/mcp-wordpress`, `73`개 도구, `10,384` 토큰)는 3개의 탐색 메타 도구로 사전 비대화를 피하는 공식 `WordPress/mcp-adapter`와 극명한 대조를 이룹니다.
3. **SaaS 및 데이터베이스에서는 2계층(`tools/call`) 리스크가 극단적입니다:** 필터 없는 MongoDB 컬렉션 조회, 500행짜리 Airtable/Google Sheet 범위 덤프, 긴 Gmail/Slack/Confluence 스레드 읽기는 거대한 JSON이나 HTML 페이로드를 대화 기록에 주입해 이후 모든 턴마다 반복 재전송되게 만듭니다.

---

## 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주요 타깃 | 전송 및 클라이언트 | 실측 / 공식 절감 폭 | 런타임 / 라이선스 | 정직한 트레이드오프 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | 관리형 API 및 Claude Code 전용 | 초기 약 **85%** ([Anthropic 연구](https://www.anthropic.com/research/advanced-tool-use)) | 서버 측 정규식/BM25 (`defer_loading: true`, 독점 사양) | Claude API 및 Claude Code에 종속; Cursor/Codex/Antigravity로 이전 불가; 2계층 응답 압축 없음. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | 컴파일된 Rust 코어 + Python (`mcp-compressor==0.40.3`) / TS 바인딩 (Apache-2.0) | 네이티브 바이너리 의존성 필요; 호스팅 OAuth SaaS 서버(`mcp.stripe.com`, Confluence Cloud) 사용 시 필수적이지만 오프라인 세션 재전송 `autopsy` 기능은 없음. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | 높은 BM25 초기 절감; 40/128 상한 우회 | 컴파일된 Go 데몬 + Web UI + TPA 격리 (MIT) | 데몬 + 격리 승인이 단순 개인 DB/노트 환경에는 다소 무거움; 2계층 무손실 JSON 압축 없음. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 워크스페이스 격리 | `stdio`, `streamable-http`, `sse`; 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker Compose + Node.js + DB + Web GUI (MIT) | 활성화된 `"Data & CRM"` 워크스페이스 내부 도구는 여전히 전체 로드; Docker/DB 점유; 업스트림 README에 유지보수 지연 명시. |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | `stdio` 투명 프록시 | GitHub 페이로드 **59.1%**; 장황한 JSON 배열 **40%–80%+**; MCP 결과 비용 **22.6%** (전체 세션 청구액 **0.71%**) | 무손실 `__terse_dict__` + `__terse_table__` 기반 Python `terse-mcp==0.52.2` (MIT) | 초기 `tools/list` 스키마(`home-assistant` `88,301` 또는 `google-drive` `42,764`)를 단독으로는 폴딩하지 못함; 포맷 프라이머 추가; 1계층 폴딩 도구와 결합 필수. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `16KB` 상한 + 감사 | `stdio` 전용; Claude Code, Cursor, Codex CLI, Antigravity | 5서버 스택 **99.6%** (`99,331 → 387`); 93도구 데모 **98.62%** (`28,050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/턴) + `token-autopsy`; 순수 Python `>=3.11` 표준 라이브러리, 의존성 0, AST 0회 네트워크 (MIT; PyPI `hardfence v1.1.3`) | 현재 `stdio` 전용(Web GUI 미지원, 원격 HTTP/OAuth 프록시 미지원으로 호스팅 `mcp.stripe.com` 직접 프록시 불가); Python `>=3.11` 필수; 무손실 JSON 재인코딩 대신 `16KB`(`16,384 B`) 하드 잘라내기 적용. |

공식 문서 링크: [Anthropic Tool Search 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor` 문서](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go` 문서](https://docs.mcpproxy.app/) · [MetaMCP 문서](https://docs.metamcp.com) · [Terse 저장소](https://github.com/inth3shadows/terse) · [`hardfence` 저장소](https://github.com/mikaozhao-dot/hardfence).

---

## 60초 CLI 자가 진단 및 선택 매트릭스

```bash
# 1. 활성 DB/오피스/SaaS 스키마 점유량을 오프라인으로 측정 (외부 네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. 스키마 재전송과 대형 DB/SaaS 쿼리 결과 중 무엇이 7일 청구액을 주도하는지 확인
uvx hardfence autopsy --days 7
```

- **<400토큰 단일 도구 서버는 단독 폴딩을 건너뛰십시오:** [`mysql`](../tools/mysql.md)(`77` tok)이나 1도구 Postgres(`42` tok)는 다중 서버 스택 내부에 멀티플렉싱할 때만 폴딩하십시오.
- **오피스/SaaS 스택이 원격 Streamable HTTP / OAuth 엔드포인트**(호스팅 Stripe `0.3.x`나 Atlassian Cloud 등)에 의존한다면 **Atlassian Labs `mcp-compressor`**를 선택하십시오.
- **로컬 데이터베이스와 서드파티 SaaS 서버를 TPA 격리 및 SARIF 검사와 함께 통합하려면** **`mcpproxy-go`**를 선택하십시오.
- **팀에서 도구별 토글이 가능한 GUI 기반 워크스페이스 격리**(`Finance & CRM` vs `Read-Only Analytics`)가 필요하다면 **MetaMCP**를 선택하십시오.
- **SQL/MongoDB/Airtable/Sheets 쿼리가 크고 반복적인 행 배열을 반환해** `16KB` 잘라내기 대신 무손실 압축(`40%–80%+`)이 필요하다면 1계층 폴딩 도구 아래에 **Terse**를 결합하십시오.
- **로컬 `stdio` 스택**(`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`)에서 의존성 없는 `387`토큰 폴딩, `16KB` 폭주 쿼리 차단기, 오프라인 과금 포렌식이 필요하다면 **`hardfence`(`mcp-diet` + `token-autopsy`)**를 선택하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 데이터베이스 MCP 서버는 언제 폴딩 프록시 뒤에서 실제로 토큰을 절감하나요?
원본 스키마 점유량이 프록시의 마이크로커널 비용(`hardfence mcp-diet` 기준 `387` 토큰)을 초과하거나 다른 서버들과 하나의 프록시를 공유할 때만 절감됩니다. [`mongodb`](../tools/mongodb.md)(`34,827` → `387`, `-98.9%`), [`supabase`](../tools/supabase.md)(`10,500` → `387`, `-96.3%`), [`redis`](../tools/redis.md)(`8,328` → `387`, `-95.4%`)는 단독으로도 큰 폭의 절감을 달성하지만 [`mysql`](../tools/mysql.md)(`77` 토큰)은 단독 폴딩 시 손실(`-402.6%`)을 냅니다.

### 2. 프록시 없이 `home-assistant` (`88,301` 토큰)나 `feishu-lark` (`14,153` → `100+` 도구)를 줄일 수 있나요?
두 서버 모두 내장 플래그를 제공합니다. `ha-mcp`는 `ENABLE_TOOL_SEARCH=true`(` /catalog/search`)를 켜서 `87`개 스키마 전체를 초기에 로드하지 않도록 지원하며, `@larksuiteoapi/lark-mcp`는 `-t preset.all`을 전달하지 않는 한 기본 `19`개 도구 프리셋을 사용합니다. 여러 서버를 동시에 마운트할 때는 1계층 프록시를 사용해 전체를 하나의 `387`토큰 표면으로 통합하십시오.

### 3. 왜 `notion`은 구조적 경량화 후에도 22,030 토큰이나 유지되나요?
[`notion`](../tools/notion.md)(`@notionhq/notion-mcp-server`, `24`개 도구, `23,921` raw 토큰)은 장황한 설명문이 아니라 깊게 중첩된 블록, 속성, 리치 텍스트 JSON Schema 트리(`API-update-page-markdown` `1,794` raw / `1,330` minified)에서 대부분의 무게가 발생하기 때문에 실질적인 절감을 위해서는 지연 탐색이 필수적입니다.

### 4. `@stripe/mcp` 및 `mcp-server-sqlite` 호환성에는 어떤 변화가 있었나요?
`@stripe/mcp@0.2.5 --tools=all`이 마지막 로컬 `stdio` 릴리스(`22`개 도구, `6,357` 토큰)이며, `@stripe/mcp@0.3.x`는 도구 정의를 호스팅 엔드포인트 `https://mcp.stripe.com`으로 이전해 `mcp-compressor`나 `mcpproxy-go` 같은 HTTP/OAuth 지원이 필요합니다. SQLite에서는 `jparkerweb/mcp-sqlite`(`8`개 도구, `962` 토큰)가 정상 작동하는 반면 구형 공식 Python `mcp-server-sqlite==2025.4.25`는 Python 3.14 / `mcp` 2.x 환경에서 실패합니다.

### 5. 카테고리 3–4의 23개 도구 전체에 대한 개별 벤치마크는 어디서 확인할 수 있나요?
위 데이터베이스 또는 오피스/SaaS 표의 슬러그 링크—예컨대 [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md), [`gbrain`](../tools/gbrain.md)—를 클릭하거나 [50개 MCP 도구 실측 총표](./50-mcp-token-benchmark.md) 및 [한국어 벤치마크 색인](../index.md)으로 이동하십시오.

---

## 관련 탐색 링크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](./50-mcp-token-benchmark.md) · [한국어 벤치마크 색인](../index.md) · [영상·크리에이티브 MCP 종합 비교](./video-mcp-token-benchmark.md) · [브라우저·개발·클라우드 MCP 종합 비교](./dev-cloud-mcp-token-benchmark.md)
