# Redis MCP (`redis/mcp-redis`) 토큰 소비량 실측 벤치마크 및 최적화 가이드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/redis.md) | [简体中文](../../zh-CN/tools/redis.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

Redis는 공식 [`redis/mcp-redis`](https://github.com/redis/mcp-redis) 서버에 에이전트를 연결하기 전까지는 겉보기에 단순해 보입니다. 범용 `redis_command` 패스스루를 노출하는 대신 `redis/mcp-redis`는 **54개의 개별 자료구조 및 벡터 검색 도구**를 등록하여, 단 하나의 키도 조회하기 전에 **첫 턴에서 `8,328` raw 토큰**을 소모합니다.

`src/tools/*.py`에서 정확한 도구 정의를 추출해 보면 교과서적인 **독스트링 주도 비대화(docstring-driven bloat)** 패턴이 드러납니다. **`inputSchema`가 `2,566` 토큰에 불과한 데 비해 서버 전체의 `57.2%`(`8,328` 중 `4,767` 토큰)가 `description` 블록 내부의 장황한 영어 산문입니다.** `redis/mcp-redis`를 `hardfence mcp-diet` 뒤에 폴딩하면 첫 턴 스키마 오버헤드가 **`8,328 → 387` 토큰/턴(`95.4%` 절감)**으로 압축되며, 무분별한 `hgetall`, `scan_all_keys`, 벡터 임베딩 덤프를 막는 `>16KB` 안전 레일까지 확보됩니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `Redis MCP (redis/mcp-redis)` | 8개 자료구조·검색 계열을 포괄하는 공식 Redis Python MCP (`src/tools/*.py`) |
| **데이터 출처** | **공개 저장소 스키마 추출** | [`redis/mcp-redis`](https://github.com/redis/mcp-redis) (`commit 31b33bf82fef14bdd7121c08f75832d0b8d003d6`)에서 직접 추출 |
| **노출 도구 수** | **54개** | Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector & Hybrid Search, Server Info |
| **원본 `tools/list` 점유량** | **8,328 tok/턴** | `description` `4,767` tok (`57.2%`) + `inputSchema` `2,566` tok (도구 당 평균 `154` tok) |
| **스키마 경량화(Minified) 후** | **4,262 tok/턴** | `minify_tool_schema()` 적용 시 `-48.8%` (Python `Args:`/`Returns:` 산문 제거로 대폭 감소) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 tok/턴** | **95.4% 절감** (`mcp_discover` + `mcp_invoke` 고정 마이크로커널) |
| **비대화 분류 태그** | `Verbose prose`, `Deep schemas`, `Tool sprawl` | 직접 마운트 시 Cursor의 40개 도구 상한(`54 > 40`)도 단독 초과 |

---

## 1계층 분석: 자료구조별 54개 도구와 57.2%의 장문 독스트링

`redis/mcp-redis`는 Hashes(`hset`, `hget`, `hdel`, `hgetall`, `hexists`), JSON(`json_set`, `json_get`, `json_del`), Lists(`lpush`, `rpush`, `lpop`, `rpop`, `lrange`, `llen`, `lrem`), Sets(`sadd`, `srem`, `smembers`), Sorted Sets(`zadd`, `zrange`, `zrem`), Streams(`xadd`, `xrange`, `xdel`, `xgroup_create`, `xreadgroup`, `xack`), Pub/Sub(`publish`, `subscribe`, `psubscribe`), Redis 8 Vector/Hybrid Search 등 모든 Redis 프리미티브를 개별 타입드 FastMCP 도구로 매핑하기 때문에 도구 개수(`54`개)와 Python 독스트링 장황함이 동시에 누적됩니다.

| 도구 이름 | 원본 토큰 | 경량화 토큰 | 설명 / `inputSchema` 비중 | 구조적 드라이버 |
| :--- | :---: | :---: | :--- | :--- |
| `scan_keys` | **530** | 103 | 설명 `440` / `inputSchema` `62` | 단 3개 파라미터(`pattern`, `count`, `cursor`) 위에 `440`토큰 경고 독스트링(`Args:`, `Returns:`, 페이지네이션 예시) 포함 |
| `hybrid_search` | **518** | 173 | 설명 `360` / `inputSchema` `132` | `360`토큰 산문 가이드 + 6개 파라미터(`query_vector`, `filter_expression`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |
| `create_vector_index_hash` | **351** | 130 | 설명 `236` / `inputSchema` `91` | `236`토큰 독스트링 + 5개 인덱스 설정 파라미터(`index_name`, `prefix`, `vector_field`, `dim`, `distance_metric`) |
| `search_redis_documents` | **341** | 73 | 설명 `288` / `inputSchema` `28` | 단일 `question` 문자열 속성 주위에 RediSearch 쿼리 문법을 설명하는 `288`토큰 산문 포함 |
| `vector_search_hash` | **288** | 165 | 설명 `152` / `inputSchema` `115` | 벡터 KNN 쿼리 (`query_vector`, `index_name`, `vector_field`, `k`, `return_fields`, `depth 6`) |

세 가지 기술적 시사점이 두드러집니다.

1. **Cursor 40개 도구 상한 돌파:** `54`개 도구인 `redis/mcp-redis`를 원문 그대로 마운트하면 PostgreSQL, GitHub, 브라우저 도구를 추가하기도 전에 이미 Cursor의 40개 도구 제한을 넘겨버립니다.
2. **경량화는 절반(`8,328 → 4,262`), 폴딩은 95.4%(`8,328 → 387`) 절감:** `scan_keys`는 `62`토큰 스키마 주위에 `440`토큰 산문을 쓰므로 독스트링 제거(`530 → 103` minified) 효과가 큽니다. 그러나 지연 탐색 뒤로 폴딩하지 않으면 `54`개 도구 전체에 걸쳐 `4,262` 토큰이 여전히 주의력을 분산시키고 도구 개수 제한을 위반합니다.
3. **고차원 벡터 도구 간 파라미터 중첩:** `hybrid_search`와 `vector_search_hash` 같은 도구는 거의 동일한 파라미터 클러스터를 공유하므로 `54`개 도구가 모두 시스템 프리픽스에 동시에 올라오면 불필요한 어텐션 경합을 유발합니다.

---

## 2계층 분석: 키스페이스 스캔, `hgetall` 및 부동소수점 벡터 임베딩 덤프

1계층을 압축하더라도 Redis의 **2계층(`tools/call` 응답)**은 잘못된 호출 한 번으로 컨텍스트 창을 소진시킬 수 있습니다.

1. **`scan_all_keys` 및 상한 없는 `scan_keys`:** 50,000개의 세션 키가 들어 있는 캐시에 넓은 `pattern`(`*`)이나 좁은 프리픽스 없이 `scan_all_keys`를 호출하면 수천 개의 키 문자열이 대화 기록으로 쏟아집니다.
2. **`hgetall`, `lrange`, `xrange`, `json_get`:** 필드 필터링 없이 핫 Redis Stream(`xrange`), 전체 캐시 Hash(`hgetall`), 중첩된 RedisJSON 문서(`json_get`)를 읽으면 수 MB의 세션 블롭이나 이벤트 페이로드가 반환됩니다.
3. **벡터 검색의 원시 부동소수점 임베딩 배열 반환:** `return_fields`를 명시적으로 제한하지 않고 `vector_search_hash`나 `hybrid_search`를 호출하면 저장된 `vector_field` 자체까지 반환되는 경우가 많아, 매칭된 문서마다 1,536차원의 부동소수점 배열(`[0.012483, -0.049120, ...]`)이 LLM 컨텍스트로 직행합니다.

### 실전 Redis 비대화 완화 체크리스트
- **`vector_search_hash` / `hybrid_search`에서 항상 `return_fields` 전달:** 임베딩 벡터 컬럼을 명시적으로 제외하고 ID와 짧은 텍스트 메타데이터만 요청하십시오.
- **`scan_all_keys` 대신 커서 기반 `scan_keys` 우선 사용:** 좁은 `pattern` 프리픽스(예: `session:user:*`)와 작은 `count` 값(`20–50`)을 사용하십시오.
- **`hget` 및 범위가 제한된 `lrange` / `xrange` 윈도우 사용:** 넓은 피처 스토어 해시에 `hgetall` 사용을 피하고 `lrange`(`start=0, stop=20`)와 `xrange` 개수를 제한하십시오.
- **2계층 서킷 브레이커 활성 유지:** `hardfence mcp-diet`의 `>16KB` 잘라내기 가드레일이 우발적인 키스페이스나 임베딩 덤프가 세션을 망치는 것을 막아주며, 50KB 미만의 대규모 반복 해시/스트림 배열에는 `Terse`를 결합해 무손실 중복 제거를 적용할 수 있습니다.

---

## Redis 스택을 위한 6대 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Claude API 및 Claude Code 전용 | 초기 스키마 약 ~85% | 내장(`defer_loading: true`), 추가 프로세스 0 | Claude 전용 스택에서 로컬 프록시 불필요 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 70%–97% (`--shrinkfit` >20k자) | Rust 코어; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | `redis/mcp-redis`의 장황한 Python 독스트링을 깔끔하게 제거 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 데몬 + Web UI | 54개 도구 대상 BM25 검색 + TPA 격리 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Node.js + Docker Compose + 백엔드 DB + Web GUI | 코딩 워크스페이스에서 Redis/캐시 디버깅 분리 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | GitHub JSON 59.1%; 구조화 목록 40%–80%+ | Python (`terse-mcp`) 투명 `stdio` 프록시 | 대용량 `xrange` / `json_get` / `client_list` JSON 압축 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | `mcp-redis` **95.4%** (`8,328 → 387`); 193도구 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0, 네트워크 호출 0 | `<0.2ms` BM25 폴딩 + `16KB` 덤프 상한 + `token-autopsy` |

### 정직한 아키텍처 트레이드오프
- **Anthropic `defer_loading` / Tool Search**는 추가 로컬 프로세스 없이 Claude Code / Messages API 내부에서 `8,328`토큰 Redis 카탈로그의 약 ~85%를 제거하지만, Anthropic 생태계에 종속되며 `scan_all_keys`나 임베딩 벡터 덤프로부터는 보호하지 못합니다.
- **Atlassian `mcp-compressor`**는 `redis/mcp-redis`처럼 독스트링 비중이 높은 서버에서 탁월한 효율을 발휘하며(`4,767` 토큰의 Python 산문을 `stdio` 또는 원격 Streamable HTTP/OAuth 전반에서 간결한 파사드로 전환), 컴파일된 Rust/PyO3/napi-rs 패키지를 요구하고 오프라인 세션 과금 분석 기능은 부족합니다.
- **`mcpproxy-go`**는 Redis의 54개 도구에 걸리는 Cursor 40개 도구 제한을 해소하면서 도구 중독 공격(TPA) 격리를 추가하지만, 백그라운드 Go 데몬과 Web UI를 관리해야 하는 비용이 따릅니다.
- **MetaMCP**는 Docker/Node.js 기반의 전용 `"Infra-Debug"` 워크스페이스로 Redis를 격리할 수 있으나, 턴별 폴딩과 병행하지 않으면 해당 워크스페이스 내에서도 `54`개 도구 전체가 그대로 로드됩니다.
- **Terse**(`terse-mcp`)는 2계층(`xrange`, `hgetall`, `client_list` JSON 페이로드)에 집중하므로 1계층 폴딩 도구 뒤에 배치하지 않으면 1계층 스키마의 `8,328` 토큰은 그대로 유지됩니다.
- **`hardfence` (`mcp-diet` + `token-autopsy`)**는 외부 의존성 없이 AST로 검증된 0회 네트워크 호출 환경에서 `54`개 Redis 도구 전체(및 동시 마운트된 DB/개발 MCP)를 턴당 `387` 토큰(`95.4%` 절감)으로 폴딩합니다. **정직한 한계:** 현재 `hardfence`는 `stdio` 전용(Web UI 미지원, 원격 Streamable HTTP/OAuth 프록시 미지원)이며 Python `3.11+`가 필수이고, Terse 방식의 무손실 구조 직렬화 대신 `>16KB` 응답 잘라내기 가드레일을 적용합니다.

---

## 60초 자가 진단 및 설정 플레이북

```bash
# 1. Redis + 동반 MCP의 정확한 1계층 토큰 무게를 오프라인으로 검증
uvx hardfence mcp-audit

# 2. 최근 7일간 세션에서 캐시 미스 또는 대용량 2계층 Redis 덤프 여부 점검
uvx hardfence autopsy --days 7
```

- **1계층에서는 `redis/mcp-redis`를 항상 폴딩하십시오:** `54`개 도구(`8,328` tok)를 `387` tok(`95.4%`)로 줄이면 Cursor의 40개 도구 상한 아래로 안전하게 유지되고 독스트링 비대화가 제거됩니다.
- **2계층에서는 `return_fields`와 커서 제한을 강제하십시오:** `mcp-diet`의 `16KB` 상한 레일과 함께 좁은 `scan_keys` 패턴, 벡터 검색 시 명시적 `return_fields` 지정을 결합하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. Redis 명령어는 짧은데 왜 `redis/mcp-redis`는 8,328 토큰이나 사용하나요?
`redis/mcp-redis`가 Hashes, JSON, Lists, Sets, Sorted Sets, Streams, Pub/Sub, Vector Search 전반에 걸쳐 **54개의 개별 도구**를 생성하고, **`4,767` 토큰(전체의 57.2%)에 달하는 장황한 산문 독스트링**(`scan_keys` 하나만 해도 `62`토큰 스키마 주위에 `440`토큰 설명이 붙음)을 내장하기 때문입니다.

### 2. `redis/mcp-redis`는 Cursor의 40개 도구 제한에 걸리나요?
예. `54`개 도구를 노출하는 `redis/mcp-redis`는 단독으로도 Cursor의 40개 도구 상한을 초과합니다. `hardfence mcp-diet`(또는 `mcp-compressor` / `mcpproxy-go`) 뒤로 감싸면 클라이언트 측에 보이는 도구 수가 `2`개의 메타 도구(턴당 `387` 토큰)로 줄어듭니다.

### 3. 왜 `vector_search_hash`와 `hybrid_search`가 2계층 컨텍스트를 그렇게 빨리 터뜨리나요?
`return_fields`를 생략하면 Redis가 텍스트 필드와 함께 저장된 원본 `vector_field`—즉 매칭된 레코드마다 수백~수천 개의 부동소수점 숫자 배열—를 그대로 반환하기 때문입니다. 반드시 벡터 배열을 제외한 `return_fields`를 전달하십시오.

### 4. Redis MCP는 스키마 경량화(`8,328 → 4,262`)만으로 충분한가요, 아니면 폴딩이 여전히 필요한가요?
경량화로 독스트링을 제거하면 `redis/mcp-redis`가 거의 절반(`8,328 → 4,262` 토큰, `-48.8%`)으로 줄어들어 도움이 되긴 하지만, 여전히 `54`개 도구 전체가 활성 상태로 남습니다. 폴딩(`8,328 → 387`, `95.4%`)을 적용해야 턴당 `3,875` 토큰을 추가로 절감하는 동시에 클라이언트의 도구 개수 제한도 피할 수 있습니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [PostgreSQL MCP 토큰 벤치마크](./postgresql.md)
- [MongoDB MCP 토큰 벤치마크](./mongodb.md)
- [Supabase MCP 토큰 벤치마크](./supabase.md)
