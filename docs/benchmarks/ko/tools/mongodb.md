# MongoDB MCP (`mongodb-js/mongodb-mcp-server`) 토큰 소비량 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/mongodb.md) | [简体中文](../../zh-CN/tools/mongodb.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

카테고리 3에서 벤치마크한 7개 데이터베이스 MCP 서버 중 공식 [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)(`mongodb-mcp-server@3.5.0`)는 단연 독보적인 체급을 보입니다. 전체 카탈로그를 마운트하면 **49개 도구**가 등록되며 **턴당 `34,827` raw 토큰**을 소모합니다. 도구당 평균 점유량은 **`711` 토큰**으로, [PostgreSQL MCP](./postgresql.md)(`161` tok/도구)나 [Redis MCP](./redis.md)(`154` tok/도구)의 **4.4배 이상**이며 [BigQuery MCP](./bigquery.md)(`1,964` tok) 전체 서버를 약 18개 합친 것과 맞먹는 무게입니다.

`@modelcontextprotocol/server`가 직렬화한 실제 JSON Schema를 분해해 보면 단순한 설명문 압축만으로 해결되지 않는 이유가 명확히 드러납니다. **전체 서버 토큰의 `91.0%`(`34,827` 중 `31,700` 토큰)가 `description`이 아니라 `inputSchema` 내부에 들어 있기 때문입니다.** `minify_tool_schema()`로 규칙 기반 경량화를 수행한 뒤에도 MongoDB는 여전히 **턴당 `16,233` 토큰**을 차지하며, 이는 웬만한 다중 서버 스택 전체보다 큽니다. 결국 `hardfence mcp-diet` 같은 1계층 온디맨드 폴딩을 거쳐야만 카탈로그를 **턴당 `387` 토큰(`98.9%` 절감)**으로 평탄화할 수 있습니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `MongoDB MCP (mongodb-js/mongodb-mcp-server)` | `npm mongodb-mcp-server@3.5.0` 전체 `AllTools` 카탈로그(`McpServer.listTools()`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`mongodb-js/mongodb-mcp-server`](https://github.com/mongodb-js/mongodb-mcp-server)(커밋 `e4e0374936e6a3f087a88993513828a758cb71f4`)에서 추출 |
| **노출 도구 수** | **49개** *(Atlas 인증 정보 없을 시 기본 27개)* | MongoDB 코어 + Atlas + Atlas Local + Assistant 포함(`49`개는 Cursor `40`개 도구 상한 초과) |
| **원본 `tools/list` 점유량** | **34,827 tok/턴** | `description` `2,228` tok + **`inputSchema` `31,700` tok (91.0%)** (평균 `711` tok/도구) |
| **스키마 경량화(Minified) 후** | **16,233 tok/턴** | `minify_tool_schema()` 적용 시 `-53.4%` 감소하나 `oneOf`/`anyOf` AST로 여전히 `16k` 초과 |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **98.9% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Verbose prose`, `Deep schemas`, `Redundant enums` | 단일 도구 `atlas-streams-build`만 `5,495` 토큰 차지 |

런타임 구성 참고 사항: 로컬에 Atlas API 자격 증명이 없으면 `mongodb-mcp-server`는 기본적으로 `27`개의 핵심 MongoDB 도구만 등록합니다. Atlas, Atlas Local, Assistant 도구 세트를 모두 활성화하면 `49`개 도구(`34,827` 토큰)로 증가해 Cursor의 40개 도구 권장 상한을 넘깁니다.

---

## 1계층 분석: 89개 속성 Streams 초대형 도구와 깊이 21의 쿼리 AST

`mongodb-mcp-server`에서는 상위 6개 중량 도구만으로 전체 서버 예산의 **64% 이상(`34,827` 중 `22,313` 토큰)**이 소모됩니다.

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 비대화 원인 |
| :--- | :---: | :---: | :--- | :--- |
| `atlas-streams-build` | **5,495** | 2,180 | 설명 `197` / 스키마 `5,279` | **중첩 속성 89개**, **열거형 15개(62개 값)**, 멀티클라우드 연결용 `anyOf` 5개(`Kafka`, `Cluster`, `S3`, `Https`, `AWSKinesisDataStreams`, `Databricks OAuth`) |
| `export` | **3,590** | 954 | 설명 `19` / 스키마 `3,556` | `exportTarget`의 `oneOf`가 전체 `find` + `aggregate` 파이프라인 + `$vectorSearch` AST를 내장(JSON 깊이 `21`, 논리 깊이 `11`) |
| `explain` | **3,578** | 1,017 | 설명 `56` / 스키마 `3,507` | `method`의 `oneOf`가 `find` + `aggregate` + `count` + `$vectorSearch` AST를 중복 내장(`35`개 속성, JSON 깊이 `21`) |
| `atlas-streams-manage` | **3,440** | 1,820 | 설명 `107` / 스키마 `3,314` | **속성 79개**, **열거형 11개(45개 값)**, 라이프사이클·오토스케일링·체크포인트·DLQ용 `anyOf` 5개 |
| `create-index` | **3,311** | 941 | 설명 `9` / 스키마 `3,285` | **속성 27개**, 열거형 `4`개(`11`개 값), 기본 인덱스 vs Atlas Search/Vector Search 분기(`depth 14`) |
| `aggregate` | **2,899** | 595 | 설명 `13` / 스키마 `2,869` | `22`개 속성, 전체 `$vectorSearch` + `$search` 스테이지 유니온(`depth 14`) |

이 수치는 운영 환경에서 세 가지 분명한 시사점을 줍니다.

1. **`34,827` 토큰에서는 프롬프트 캐시가 쉽게 깨집니다.** [PostgreSQL MCP](./postgresql.md), [Redis MCP](./redis.md), GitHub 같은 가벼운 개발 스택만 함께 마운트해도 5분 캐시 TTL 만료, 서브에이전트 생성, MCP 재연결이 발생할 때마다 거대한 캐시 미스가 터집니다. 게다가 `49`개 도구가 동시에 노출되면 `aggregate`와 `create-index` 내부의 파라미터 환각 가능성도 크게 높아집니다.
2. **스키마 경량화만으로는 MongoDB를 구제할 수 없습니다.** 불필요한 설명문을 전부 제거해도(`16,233` 경량화 토큰) `oneOf`/`anyOf` Zod-to-JSON-Schema 구조만으로도 5개 상주 워크스테이션 기준선(`193`개 도구 = `99,331` → `387` tok/턴, `99.6%` 절감)의 절반에 가까운 부담이 남습니다. 따라서 턴당 지연 폴딩이 필수입니다.
3. **폴딩 전 미사용 모듈 비활성화가 유리합니다.** Atlas Streams나 클러스터 프로비저닝을 쓰지 않는다면 설정에서 해당 도구 세트를 꺼 `49`개에서 `27`개 코어 도구로 줄인 뒤, 남은 `find`/`aggregate`/`explain` AST를 `387` 토큰으로 폴딩하는 편이 가장 깔끔합니다.

---

## 2계층 분석: 프로젝션 없는 BSON 문서와 `explain` 실행 트리

MongoDB의 스키마리스 유연성은 일부 스키마에 `responseBytesLimit`가 있음에도 **2계층(`tools/call` 응답)**에서 치명적인 비용 함정을 만듭니다.

1. **프로젝션 없는 `find` 및 `aggregate` 문서 덤프:** 프로덕션 MongoDB 문서에는 중첩 배열, 감사 로그, Stripe 웹훅 페이로드, 벡터 임베딩 배열 등이 흔히 포함됩니다. 명시적 `projection`과 엄격한 `limit` 없이 `find`를 호출하면 일치하는 레코드마다 수 KB짜리 EJSON 문서가 쏟아집니다.
2. **다형성 컬렉션의 `collection-schema` 대량 샘플링:** 이질적인 필드가 섞인 레거시 컬렉션에 큰 `sampleSize`를 전달하면 수십 개 선택적 하위 필드가 결합된 거대한 중첩 타입 트리가 반환됩니다.
3. **`explain`의 `allPlansExecution` 상세 모드:** 가장 높은 상세도를 요청하면 채택된 플랜뿐만 아니라 탈락한 모든 후보 실행 계획, 인덱스 범위, 단계별 실행 통계까지 한꺼번에 반환됩니다.
4. **의도치 않은 `export` 대용량 컨텍스트 주입:** 제한된 파일 저장이나 `responseBytesLimit` 상한 없이 대량 쿼리 결과를 대화 컨텍스트로 직접 내보내면 순식간에 `16KB–50KB`를 초과합니다.

### 실전 MongoDB 비대화 완화 체크리스트
- **`find`와 `aggregate`에 항상 `projection`, `limit`, `responseBytesLimit` 지정:** `$project`와 `$limit`로 필요한 필드와 행 수만 정확히 제한하십시오.
- **`collection-schema`의 `sampleSize` 축소:** 처음에는 `10–25`개 문서만 샘플링해 구조를 파악한 뒤 필요할 때만 늘리십시오.
- **`explain` 기본값은 `queryPlanner` 또는 `executionStats`로 제한:** `allPlansExecution`은 실제 인덱스 선택 회귀를 디버깅할 때만 사용하십시오.
- **2계층 안전장치 병행:** `hardfence mcp-diet`의 `>16KB` 잘라내기 가드레일을 하드 상한으로 유지하고, 반복적인 동형 BSON 문서 배열을 자주 조회한다면 `Terse`를 결합하십시오.

---

## MongoDB 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 단독 환경에서 로컬 프록시 설정 불필요 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | 깊은 Zod `inputSchema` 은닉 + 원격 HTTP/OAuth 지원 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | 40/128 도구 상한 우회 + TPA 보안 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | 비DB 워크스페이스에서 34k 토큰 MongoDB 격리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON **59.1%**; JSON 배열 **40%–80%+** | Python (`terse-mcp`) 투명 `stdio` 프록시 | 반복적인 BSON/EJSON 배열의 무손실 중복 제거 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | MongoDB **98.9%** (`34,827 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | `<0.2ms` BM25 폴딩 + `16KB` 잘라내기 + `token-autopsy` |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 별도 로컬 프로세스 없이 Claude Code와 Anthropic API 내부에서 MongoDB의 `49`개 스키마를 깔끔하게 지연 로딩합니다. 다만 Cursor, Codex CLI, Antigravity에서는 작동하지 않으며 프로젝션 없는 `find`/`aggregate` 응답은 압축하지 못합니다.
- **Atlassian `mcp-compressor`**는 `stdio`와 원격 Streamable HTTP/OAuth 모두에서 `mongodb-mcp-server`의 `31,700`토큰 `inputSchema` 장벽을 `get_tool_schema` + `invoke_tool` 뒤로 숨겨 줍니다. 대신 컴파일된 Rust/PyO3/napi-rs 의존성이 필요하고 오프라인 세션 과금 분석(`autopsy`) 기능은 없습니다.
- **`mcpproxy-go`**는 BM25로 `49`개 도구를 인덱싱해 Cursor의 40개 도구 상한을 우회하고 도구 중독 공격(TPA) 격리를 적용합니다. 단점은 상시 실행되는 Go 데몬과 Web UI를 관리해야 한다는 점입니다.
- **MetaMCP**는 Docker/Node.js 기반의 전용 `"NoSQL-Ops"` 워크스페이스에 MongoDB를 격리해 일반 코딩 세션의 토큰 부담을 `0`으로 만듭니다. 그러나 `"NoSQL-Ops"` 워크스페이스 내부로 들어오면 턴당 폴딩을 결합하지 않는 한 `34,827` 토큰이 그대로 한 번에 로드됩니다.
- **Terse**(`terse-mcp`)는 `find`나 `aggregate`가 동질적인 MongoDB 문서 배열을 반환할 때 `__terse_table__`로 2계층 페이로드를 무손실 압축하는 데 탁월하지만, 1턴의 `34,827`토큰 스키마 세금은 혼자서 줄이지 못합니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 외부 의존성과 AST 검증 기반 네트워크 호출 0회로 `mongodb-mcp-server`를 `34,827`에서 `387` tok/턴(`98.9%` 절감)으로 축소합니다. **정직한 한계:** 현재 `hardfence`는 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP 또는 OAuth 프록시 미지원)이며 Python `3.11+`가 필수이고, Terse식 무손실 구조 직렬화 대신 페이지네이션 힌트가 포함된 `>16KB` 하드 잘라내기 상한을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

```bash
# 1. MongoDB가 27개 코어 모드인지 49개 전체 Atlas 모드인지 오프라인 측정
uvx hardfence mcp-audit

# 2. 과거 세션에서 프롬프트 캐시 미스와 2계층 BSON 페이로드 급증 여부 확인
uvx hardfence autopsy --days 7
```

- **1계층 폴딩 필수 적용:** `.mcp.json`에 `34,827` 토큰(`49`개 도구)을 그대로 두지 마십시오. `hardfence mcp-diet`(`387` tok/턴), `mcp-compressor`, `mcpproxy-go`, 또는 Claude `defer_loading`으로 폴딩하십시오.
- **미사용 Atlas 도구 세트 비활성화 + 프로젝션 강제:** Atlas Streams를 쓰지 않으면 비활성화하고, 모든 `find`/`aggregate` 호출에 `projection` + `limit` + `responseBytesLimit`를 강제하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. 왜 `mongodb-mcp-server`는 PostgreSQL이나 Redis보다 훨씬 큰 34,827 토큰을 차지하나요?
[PostgreSQL MCP](./postgresql.md)(`1,286` tok)나 설명문 비중이 큰 [Redis MCP](./redis.md)(`8,328` tok)와 달리, `mongodb-mcp-server`는 **전체 무게의 `91.0%`(`31,700` 토큰)가 깊게 중첩된 `inputSchema` AST**에 들어 있습니다. `atlas-streams-build` 하나만 `89`개 속성과 `15`개 열거형으로 `5,495` 토큰을 차지하며, `export`(`3,590` tok)와 `explain`(`3,578` tok)은 `oneOf` 분기 안에 전체 쿼리 및 `$vectorSearch` AST를 내장합니다.

### 2. 스키마 경량화(Minification)만으로 MongoDB MCP 토큰 비대화를 해결할 수 있나요?
아니요. `minify_tool_schema()`로 공백과 설명을 모두 제거해도 MongoDB는 여전히 **턴당 `16,233` 토큰**(`49`개 도구)을 소모합니다. 이는 여전히 Cursor의 40개 도구 상한을 넘으며 `hardfence mcp-diet`의 `387`토큰 폴딩 마이크로커널보다 약 42배 무겁습니다.

### 3. `mongodb-mcp-server`는 항상 49개 도구를 노출하나요?
`49`개 도구(`34,827` 토큰)는 Atlas, Atlas Local, Assistant 모듈을 모두 포함한 전체 `AllTools` 카탈로그입니다. Atlas API 자격 증명을 생략하면 기본적으로 `27`개의 핵심 MongoDB 도구만 등록되지만, 여기에도 무거운 `export`, `explain`, `create-index`, `aggregate` 스키마가 포함되어 있어 폴딩 효과가 매우 큽니다.

### 4. `find`와 `aggregate`가 컨텍스트 창을 넘치지 않게 하려면 어떻게 해야 하나요?
쿼리 호출 시 항상 `projection`(또는 `$project`), `limit`, `responseBytesLimit`를 명시하고 `hardfence mcp-diet`의 `16KB` 잘라내기 가드레일을 켜 두십시오. 동질적인 대형 문서 배열을 무손실로 읽어야 한다면 `Terse`를 함께 적층하는 것이 좋습니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [Redis MCP 토큰 벤치마크](./redis.md)
- [Supabase MCP 토큰 벤치마크](./supabase.md)
