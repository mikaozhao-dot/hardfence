# Airtable MCP (`airtable-mcp-server`) 토큰 소비량 실측 벤치마크: 5,569 토큰, 36.2% `outputSchema` 메타데이터 및 레코드 프로젝션

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/airtable.md) | [简体中文](../../zh-CN/tools/airtable.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

언뜻 보기에 `airtable-mcp-server`는 꽤 절제되어 보입니다. **16개 도구**의 합계가 **턴당 `5,569` 토큰**(`348` tokens/도구)이고, 서버 전체의 설명문 합계도 **200 토큰**에 불과합니다. 하지만 라이브 `tools/list` 페이로드를 검사하면 지식·SaaS 배치 전체에서 **가장 높은 메타데이터 대 설명문 비율**이 드러납니다. Airtable의 1턴 예산 중 **36.2%(`2,015` 토큰)**가 비입력 프로토콜 오버헤드(`outputSchema`, `annotations`, `execution`, `title`)이며, 그중 `outputSchema` 혼자 **1,634 토큰(29.3%)**을 소모합니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Airtable MCP (airtable-mcp-server)` | `AIRTABLE_API_KEY=... npx -y airtable-mcp-server` |
| **데이터 출처** | **로컬 워크스테이션 실측** | 로컬 `stdio` 프로브 (`mcp_probe.probe_server`) |
| **노출 도구 수** | **16개** | `list_records`, `search_records`, `list_bases`, `list_tables`, `describe_table`, `get_record`, `create_record`, `update_records`, `delete_records`, `create_table`, `update_table`, `create_field`, `update_field`, `create_comment`, `list_comments`, `upload_attachment` |
| **원본 스키마 점유량 (1계층)** | **5,569 tokens / 턴** | 도구당 평균 **348 tokens** |
| **스키마 경량화(Minified) 후** | **2,541 tokens / 턴** | **-54.4%** 급감 — 거의 대부분 `outputSchema` 및 MCP 메타데이터 제거 효과 |
| **폴딩 후 점유량 (`mcp-diet`)** | **387 tokens / 턴** | **93.1%** 1계층 절감 (`5,569 → 387`, 턴당 `5,182` 토큰 절약) |
| **주요 비대화 태그** | `Deep schemas`, `Metadata noise` | `description` 합계는 `200` tok뿐인 반면 메타데이터 필드가 `2,015` tok (`36.2%`) |

---

## 1계층 스키마 진단: 200 토큰의 설명문 vs 2,015 토큰의 메타데이터

`airtable-mcp-server`를 설명문 비중이 큰 [Obsidian MCP](./obsidian.md)(`30.7%` 설명문)나 OpenAPI 거함 [Notion MCP](./notion.md)(`93.8%` `inputSchema`)와 비교하면 완전히 다른 비대화 지문이 나타납니다.

- **초간결 설명문 (전체 `200` 토큰):** 16개 도구 전체에서 `description` 평균이 도구당 **12.5 토큰**에 불과하며, `list_records`의 설명문은 단 7단어입니다!
- **`2,015` 토큰(36.2%)의 순수 프로토콜 메타데이터:** 모든 도구가 `description`과 `inputSchema` 바깥에 4가지 보조 MCP 필드를 달고 다닙니다.
  - `outputSchema`: **`1,634` 토큰(전체 서버의 29.3%)** — 대부분의 MCP 클라이언트가 실제 도구 호출 프롬프트에 노출하지도 않는 JSON 응답 형태를 선언합니다.
  - `annotations`: **`175` 토큰** (`readOnlyHint`, `destructiveHint` 등).
  - `execution`: **`144` 토큰** (`taskSupport` 메타데이터).
  - `title`: **`62` 토큰**의 중복 표시 제목.
- **경량화 vs 폴딩 곡선:** `2,821` 토큰의 `inputSchema`(최대 깊이 `7`, `3`개 열거형 / `8`개 값)와 함께 `outputSchema` 및 메타데이터가 큰 비중을 차지하므로, 경량화만으로도 Airtable은 **-54.4%**(`5,569 → 2,541` 토큰) 급감하며 `mcp-diet`로 폴딩하면 **93.1%** 절감된 **387 tokens/턴**까지 내려갑니다.

### `airtable-mcp-server` 상위 5개 고부하 도구

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 주요 스키마 유발 요인 |
| :--- | ---: | ---: | :--- |
| `list_records` | **528** | 287 | 7단어 설명문, 풍부한 필터/정렬 `inputSchema`, 장황한 `outputSchema` |
| `describe_table` | **471** | 153 | 대형 `outputSchema` 필드 옵션 정의 (메타데이터 제거 시 **-67.5%**) |
| `list_tables` | **449** | 123 | `detailLevel` 열거형 + 과대 `outputSchema` (메타데이터 제거 시 **-72.6%**) |
| `upload_attachment` | **444** | 261 | 중첩 첨부 파일 페이로드 구조 및 응답 메타데이터 |
| `list_comments` | **432** | 161 | 댓글 스레드 `outputSchema` 및 페이지네이션 필드 (경량화 시 **-62.7%**) |

---

## 2계층 응답 비대화 리스크 (`tools/call`)

프로덕션 Airtable 베이스에서는 2계층 응답 덤프가 `5,569`토큰의 1계층 점유량을 순식간에 압도합니다.

1. **프로젝션 없는 `list_records` 덤프:** `fields[]`, `maxRecords`, `filterByFormula` 없이 `list_records`를 호출하면 여러 줄 리치 텍스트 필드, 썸네일 메타데이터가 포함된 첨부 URL 배열, 연결 레코드 ID 배열까지 담긴 100개 이상의 전체 행이 반환되며 모든 레코드마다 동일한 컬럼명이 반복됩니다.
2. **전체 `detailLevel` 스키마 덤프 (`list_tables`):** 다중 테이블 베이스에서 전체 상세 정보를 요청하면 모든 단일/다중 선택 옵션 ID, 색상, 필드 설정 JSON 객체가 한꺼번에 반환됩니다.

**실무 2계층 완화 전략:**
- `list_records` / `search_records`에는 항상 `fields` 프로젝션 배열, 작은 `maxRecords`(예: `10–25`), `filterByFormula` 조건식을 전달하십시오.
- 베이스 탐색은 낮은 상세 수준의 `list_tables`로 시작한 뒤 대상 테이블 하나에 대해서만 `describe_table`을 호출하십시오.
- `mcp-diet`의 `>16KB` 잘라내기 가드레일을 활성화해 두십시오(표 형식 Airtable 레코드 목록을 반복적으로 끌어온다면 **Terse**(`__terse_table__`)를 결합하십시오).

---

## 6종 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 생태계 내 로컬 미들웨어 불필요 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 조절 가능한 압축 + `--shrinkfit` (>20k자) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | 도구 중독 공격(TPA) 격리 및 승인 게이트 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | 코딩 워크스페이스에서 CRM/Ops DB 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 **40%–80%+** | Python `terse-mcp` 투명 `stdio` 프록시 | `list_records` 배열에 대한 무손실 `__terse_table__` 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | Airtable **93.1%** (`5,569 → 387` tok/턴) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | `outputSchema` 비대화 제거(`387` tok) + `16KB` 상한 + `token-autopsy` |

### Airtable MCP 배포 시 아키텍처별 트레이드오프

- **Anthropic Tool Search (`defer_loading`):** Claude Code만 사용한다면 간편하지만 반복적인 `list_records` 2계층 JSON 행을 압축하지 않으며 Cursor/Codex CLI로 이전되지 않습니다.
- **Atlassian `mcp-compressor`:** 로컬 Airtable 작업과 원격 HTTP/OAuth MCP를 함께 쓸 때 훌륭한 크로스 클라이언트 옵션이며, `--shrinkfit`이 20,000자 초과 `list_records` 덤프를 잡아 줍니다.
- **`mcpproxy-go`:** Airtable이 TPA 격리가 필요한 신뢰할 수 없는 커뮤니티 도구들과 `.mcp.json` 카탈로그를 공유할 때 유용합니다.
- **MetaMCP:** 순수 코딩 작업 중 `"Ops & Airtable"` 워크스페이스를 꺼 두는 용도로 좋지만, 해당 워크스페이스 내부에서는 BM25 폴딩 없이 `5,569` 토큰이 모두 로드됩니다.
- **Terse:** Airtable의 2계층 출력에서 **탁월한 효율**을 보입니다! `list_records`가 동일한 형태의 `{id, createdTime, fields: {...}}` 객체를 수십 개 내보내기 때문에 Terse의 `__terse_table__` 압축이 반복되는 필드명을 무손실로 제거합니다. 단 `5,569`토큰 스키마 세금도 함께 없애려면 1계층 폴딩 도구 *아래에* 적층하십시오.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** `2,015` 토큰의 `outputSchema`/메타데이터 오버헤드를 모두 제거하고 의존성 0개로 Airtable을 **5,569 → 387 tokens/턴(-93.1%)**으로 축소합니다. **정직한 한계:** 현재 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 인코딩 대신 `>16KB` 하드 잘라내기 가드레일을 적용합니다.

---

## 60초 CLI 자가 진단 및 플레이북

Airtable의 실시간 1턴 스키마 및 메타데이터 점유량을 오프라인으로 측정하십시오:

```bash
uvx hardfence mcp-audit
```

과거 세션을 감사해 1턴 스키마 오버헤드와 프로젝션 없는 `list_records` 재전송 중 어느 쪽이 토큰 비용을 주도하는지 확인하십시오:

```bash
uvx hardfence autopsy --days 7
```

1. **1계층 정리:** `airtable-mcp-server`를 `mcp-diet`(`387` tok/턴), `mcp-compressor`, `mcpproxy-go`, 또는 Claude `defer_loading`으로 폴딩하십시오.
2. **2계층 최적화:** `list_records`에는 항상 `fields[]` + `maxRecords` + `filterByFormula`를 지정하고, 넓은 다중 행 테이블을 조회할 때는 **Terse**를 결합하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 Airtable MCP는 설명문이 아주 짧은데도 경량화 시 크기가 54.4%(`5,569 → 2,541`)나 줄어드나요?
16개 설명문 전체는 단 `200` 토큰(`list_records`는 고작 7단어!)에 불과합니다. 대신 **36.2%(`2,015` 토큰)**가 비입력 MCP 메타데이터—주로 `outputSchema`(`1,634` 토큰), `annotations`(`175`), `execution`(`144`), `title`(`62`)—에 들어 있기 때문입니다. 경량화는 이 메타데이터를 즉시 제거하며, `mcp-diet` 폴딩은 **93.1%**를 절감해 **387 tokens/턴**까지 낮춥니다.

### 2. 왜 `list_records`는 1계층에서 528 토큰뿐인데도 토큰 예산에 위험한가요?
`fields[]` 프로젝션이나 `maxRecords` 없이 `list_records`를 호출하면 2계층 응답이 급격히 팽창해 첨부 URL, 리치 텍스트, 반복적인 컬럼 키로 가득 찬 100개 이상의 행을 쏟아내며 이후 모든 턴마다 재전송되기 때문입니다.

### 3. `Terse`는 `airtable-mcp-server`와 궁합이 좋나요?
네. Airtable의 균일한 `{id, createdTime, fields}` 레코드 배열은 2계층에서 Terse의 무손실 `__terse_table__` 직렬화와 이상적인 궁합을 이룹니다. 특히 `hardfence mcp-diet`나 `mcp-compressor` 같은 1계층 폴딩 도구 뒤에 적층할 때 효과가 가장 좋습니다.

### 4. Airtable MCP는 Notion MCP 및 Supabase MCP와 어떻게 비교되나요?
Airtable(`16`개 도구, `5,569` 토큰)은 초기 스키마 기준으로 [Notion MCP](./notion.md)(`24`개 도구, `23,921` 토큰)보다 4배 이상 작고 [Supabase MCP](./supabase.md)(`37`개 도구, `10,500` 토큰)의 약 절반 크기지만, [Confluence MCP](./confluence.md)와 유사하게 높은 `outputSchema`/메타데이터 오버헤드(`36.2%` vs `19.9%`) 패턴을 공유합니다.

---

## 관련 벤치마크
- [한국어 벤치마크 색인](../index.md)
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [Notion MCP 토큰 벤치마크](./notion.md)
- [Supabase MCP 토큰 벤치마크](./supabase.md)
- [Google Drive MCP 토큰 벤치마크](./google-drive.md)
