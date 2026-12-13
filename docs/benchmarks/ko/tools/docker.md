**언어:** [English](../../en/tools/docker.md) | [简体中文](../../zh-CN/tools/docker.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Docker MCP 토큰 비용 벤치마크: 19개 도구 3,232 토큰/턴, 그리고 2계층 로그 덤프가 더 중요한 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

Linear(`77,477` 토큰)나 Jira(`22,490` 토큰) 같은 거대한 SaaS 카탈로그와 비교하면, `ckreiling/mcp-server-docker`는 언뜻 보기에 믿기 어려울 만큼 가벼워 보입니다. **19개 도구가 턴 당 총 `3,232` 원본 입력 토큰**을 쓸 뿐이기 때문입니다. 그런데 왜 실제 DevOps 세션에서 Docker가 여전히 코딩 에이전트의 컨텍스트 창을 터뜨릴까요?

스키마 추출 결과는 날카로운 두 가지 사실을 말해 줍니다. 첫째, **Docker MCP 초기 스키마 무게의 48.0%가 복사·붙여넣기된 3개의 컨테이너 Pydantic 스키마에서 나오며**, 산문 경량화는 거의 아무것도 줄이지 못합니다(`-2.5%`). 둘째, Docker *단독* 폴딩은 소박한 `2,845` 토큰/턴(`-88.0%`)을 아끼는 데 그치지만, **2계층 런타임 덤프**(`tail="all"` 상태의 `fetch_container_logs` 및 `list_containers(all=True)`)는 단 한 번의 호출로 수십에서 수백 킬로바이트의 로그와 중지된 컨테이너 JSON을 일상적으로 쏟아냅니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `공개 저장소 스키마 추출` (`public_repo_extracted`)
- **검증 근거 (`evidence_ref`):** [`https://github.com/ckreiling/mcp-server-docker`](https://github.com/ckreiling/mcp-server-docker) (커밋 `57a7df208fdc2362505835f670e53c66f3717c48`, `src/mcp_server_docker/server.py`)
- **결정론적 토큰 계산식:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`

| 지표 | 수치 | 비고 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **19** | Cursor `40`개 도구 및 OpenAI/VS Code `128`개 함수 상한을 크게 밑돎 |
| **원본 스키마 무게 (`raw_tokens`)** | **3,232** 토큰/턴 | Pydantic 도구 모델에서 추출한 `23,868`바이트 원본 UTF-8 JSON |
| **평균 무게 (`avg_tokens_per_tool`)** | **170** 토큰/도구 | 무거운 컨테이너 수명주기 도구 3종(각 `495–544` 토큰)에 의해 평균 상승 |
| **경량화 무게 (`minified_tokens`)** | **3,151** 토큰/턴 | 깎아낼 산문/메타데이터 군살이 없어 `minify_tool_schema()` 적용 시 **`-2.5%`** (`-81` 토큰)에 불과 |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-88.0%** | `3,232 -> 387` 토큰/턴 (단독 기준 `2,845` 토큰 절감) |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas` | 컨테이너 생성 도구 전반의 중첩 Pydantic `anyOf[..., null]` 블록 |

### 단독 사용 vs 다중 서버 스택 솔직한 평가

규모에 대해 완전히 솔직해질 필요가 있습니다. `mcp-server-docker`가 실행 중인 **유일한** MCP 서버라면 `3,232` 토큰/턴은 Turn 1에 200k 컨텍스트 창을 파산시키지 않습니다(폴딩 시 `2,845` 토큰/턴 절감, `-88.0%`). Docker의 1계층 비용은 Docker가 `kubernetes`(`7,094`), `github`, `linear`(`77,477`) 또는 `azure`(`48,933`)와 나란히 실제 엔지니어링 스택에 들어갈 때 의미를 갖습니다. 이는 5개 서버 워크스테이션 기준선(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 -> 폴딩 후 `387` 토큰/턴, -99.6%**, 선택적으로 단독 측정한 `comfy-mcp` `39`개 도구 ≈ `19,341` 토큰/턴)과 유사합니다. 특히 Docker에서는 **2계층 출력 안전장치**가 1계층 폴딩만큼이나 중요합니다.

---

## 왜 Docker MCP는 이런 구조를 보일까: 2계층 비용 분해

### 1계층: 복사·붙여넣기된 3개 Pydantic 컨테이너 도구에 몰린 48.0% 스키마 무게

`src/mcp_server_docker/server.py`에서 추출한 19개 스키마를 살펴보면 왜 `minify_tool_schema()`가 `-2.5%` (`3,232 -> 3,151` 토큰)밖에 줄이지 못하는지 설명됩니다.

1. **프레임워크 메타데이터 노이즈 0개:** `outputSchema`, `annotations`, `_meta`를 내보내는 FastMCP나 TypeScript SDK 서버와 달리, `ckreiling/mcp-server-docker`는 **`0/19` `outputSchema`**, **`0/19` `annotations`**, **`0/19` `_meta`** 블록만 가집니다. 19개 도구 전체의 설명 산문을 합쳐도 **`170` 토큰**뿐입니다.
2. **중복된 3개의 Pydantic `anyOf` 컨테이너 스키마 (`1,550 / 3,232 = 48.0%`):** 전체 서버 토큰 점유량의 거의 절반이 `recreate_container`(`544`), `run_container`(`511`), `create_container`(`495`)에서 나옵니다. 각 도구는 `name`, `entrypoint`, `command`, `network`, `environment`, `ports`, `volumes`, `labels`에 대해 Pydantic이 생성한 동일한 선택적 유니온 래퍼(`anyOf: [{type: ...}, {type: "null"}]`)를 복제합니다. `ports` 파라미터 하나만으로도 **4단계 중첩 스키마**(`anyOf -> object -> additionalProperties.anyOf[integer, array[integer], {}, null]`)로 확장됩니다.
3. **경량화가 실패하는 이유:** 깎아낼 장황한 docstring이나 `outputSchema` 블록이 없기 때문에, 오직 **지연 도구 폴딩**(`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, 또는 `defer_loading`)만이 그 `3,232` 토큰을 `400` 미만으로 접을 수 있습니다.

#### `ckreiling/mcp-server-docker` 가장 무거운 상위 5개 도구

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `recreate_container` | **544** | **534** | 중복된 Pydantic 컨테이너 설정(`ports` 4단계 `anyOf`, `environment`, `volumes`, `labels`) + 선택적 `container_id` |
| 2 | `run_container` | **511** | **511** | 동일한 깊은 중첩 `anyOf[..., null]` 파라미터 스키마; 경량화로 축소 가능한 토큰 `0` |
| 3 | `create_container` | **495** | **495** | 자동 시작이 없는 동일한 컨테이너 파라미터 트리; 경량화로 축소 가능한 토큰 `0` |
| 4 | `list_images` | **208** | **177** | `filters` `anyOf` 객체(`dangling`, `label`, `reference`) + `all`/`name` 옵션 |
| 5 | `create_network` | **162** | **162** | `driver`, `internal`, `labels`, `options` nullable Pydantic 필드 |

### 2계층: `fetch_container_logs(tail="all")` 및 `list_containers(all=True)` 컨텍스트 폭탄

Docker 디버깅 루프에서 **주된 과금 킬러는 2계층(`tools/call` 출력)**입니다.
- **`fetch_container_logs`:** 장애가 난 마이크로서비스에 기본값 혹은 `tail="all"`(또는 `tail=5000`)을 넘기면 거대한 스택 트레이스, 반복되는 헬스체크 줄, ANSI 색상 시퀀스가 프롬프트 대화 기록에 직행합니다.
- **`list_containers(all=True)` / `list_images(all=True)`:** 종료된 컨테이너 수십 개와 댕글링 빌드 레이어가 쌓인 워크스테이션이나 CI 러너에서 페이지네이션 없는 전체 컨테이너/이미지 메타데이터 객체를 반환하면, 이후 모든 디버깅 턴마다 재전송되는 반복 JSON 키가 주입됩니다.

---

## 6대 MCP 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | 서버 측 Anthropic API / Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속; **`fetch_container_logs` 2계층 폭발을 제한하거나 압축하지 못함** |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드 + 옵션 `--shrinkfit`(>20,000자) | 초기 **70%–97%**; `--shrinkfit`이 >20k 출력 제한 | 네이티브 Rust/PyO3/napi-rs 의존성 필요; 오프라인 세션 과금 감사나 캐시 붕괴 포렌식 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 다중 서버 스택 전반에서 높은 초기 BM25 절감 | 19개 도구짜리 로컬 Docker 서버에는 상시 데몬 + 격리 승인이 무거움; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글이 가능한 Namespace/Workspace로 서버 격리 | 수동 워크스페이스 분할에 의존 | **역설적 의존성:** MetaMCP 자체가 Docker + DB를 요구함; 워크스페이스 내 턴 당 자동 BM25 폴딩 없음; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub API **59.1%**; 반복 JSON 배열 **40%–80%+** | `list_containers` / `list_images` JSON 배열에는 이상적이지만 **비정형 일반 텍스트 `fetch_container_logs`에는 효과가 덜하며**, 1계층은 건드리지 않음 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25 + `16KB`(`16,384 B`) 절단 레일 + `token-autopsy` | Docker **88.0%**(`3,232 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(Web UI, HTTP, OAuth 미지원); **Python >=3.11** 필수; 무손실 Terse 인코딩 대신 **`16KB` 하드 절단**으로 거대 로그/목록 뒷줄 삭제 |

### Docker에 맞는 올바른 가드 선택

- 주된 고통이 **무제한 `fetch_container_logs` 텍스트**라면, `hardfence mcp-diet`의 `16KB`(`16,384`바이트) 상한이나 `mcp-compressor --shrinkfit`(>20k자)이 크래시된 단일 컨테이너가 컨텍스트에 15만 토큰을 쏟아붓는 것을 막아줍니다. 반면 `defer_loading`과 `MetaMCP`는 2계층 출력 보호가 전혀 없습니다.
- 절단 없이 **대규모 구조화 `list_containers` 또는 `list_images` 배열**을 자주 검사한다면 `mcp-diet` 또는 `mcp-compressor` 아래에 **Terse**를 적층하세요.

---

## 60초 CLI 자체 진단 및 도입 가이드

Docker + DevOps MCP 스택을 1분 이내에 오프라인으로 감사하세요.

```bash
# 1. 모든 로컬 stdio MCP 스키마 오프라인 측정 (Docker + K8s + GitHub 등)
uvx hardfence mcp-audit

# 2. 최근 7일간 소모량 중 컨테이너 로그 vs 스키마 캐시 미스 비중 확인
uvx hardfence autopsy --days 7
```

**실전 Docker 권장 사항:**
1. **Docker 단독 마운트:** 1계층을 과잉 설계하지 마세요. `fetch_container_logs`에 `tail=100`(절대 `"all"` 금지)과 `list_containers`에 `all=False`를 설정하거나, 특히 `16KB` 출력 레일 목적이라면 `hardfence mcp-diet`를 실행하세요.
2. **`kubernetes`, `aws`, `linear`, `github`와 함께 적층:** 전체 로컬 `stdio` 스택을 **`hardfence mcp-diet`**(모든 서버 합계 총 `387` 토큰/턴) 또는 **`mcp-compressor`** 뒤에 폴딩하세요.
3. **무손실 컨테이너/이미지 JSON 배열이 필요한 경우:** 1계층 프록시 아래에 **Terse**를 적층하세요.

---

## 자주 묻는 질문(FAQ)

### 1. Docker MCP의 3,232 토큰/턴은 단독으로 폴딩할 가치가 있나요?
단독으로 `ckreiling/mcp-server-docker`를 폴딩하면 `2,845` 토큰/턴(`3,232 -> 387`, `-88.0%`)을 아끼며, 이는 `linear`(`77,477`)나 `azure`(`48,933`)에 비해 소박한 편입니다. Docker 폴딩이 높은 가치를 발휘하는 경우는 두 가지입니다. 다른 무거운 DevOps MCP(`kubernetes`, `aws`, `github`)와 함께 마운트할 때, 그리고 `mcp-diet`의 `16KB` 응답 절단 가드레일로 `fetch_container_logs`를 방어하고 싶을 때입니다.

### 2. 왜 `minify_tool_schema()`는 Docker MCP를 2.5% (`3,232 -> 3,151`)밖에 줄이지 못했나요?
`ckreiling/mcp-server-docker`가 이미 최소한의 설명(19개 도구 전체 합계 `170` 토큰)만 갖고 있고 `outputSchema`/`annotations`/`_meta` 블록이 0개이기 때문입니다. 토큰의 거의 절반(`1,550 / 3,232 = 48.0%`)이 `recreate_container`, `run_container`, `create_container`에 반복되는 구조적 Pydantic `anyOf[..., null]` 정의 안에 들어 있어, 검증을 깨지 않고는 경량화로 안전하게 삭제할 수 없습니다.

### 3. Docker MCP에서 가장 큰 2계층 토큰 함정은 무엇인가요?
`tail="all"`(또는 큰 줄 수)로 호출한 `fetch_container_logs`와, 종료된 컨테이너가 많은 호스트에서의 `list_containers(all=True)`입니다. 시끄러운 스택 트레이스 덤프 단 하나가 컨텍스트 컴팩션 전까지 이후 모든 턴마다 재전송됩니다.

### 4. 이 Docker 수치는 라이브 Docker 데몬에서 측정한 것인가요, 소스에서 추출한 것인가요?
결정론적 계산식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`을 사용해 `ckreiling/mcp-server-docker`(`src/mcp_server_docker/server.py`, 커밋 `57a7df208fdc2362505835f670e53c66f3717c48`)에서 직접 도출한 **공개 저장소 스키마 추출(`public_repo_extracted`)** 지표입니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [Kubernetes MCP (`7,094` 토큰)](../tools/kubernetes.md) · [AWS MCP (`2,266` 토큰)](../tools/aws.md) · [Filesystem MCP](../tools/filesystem.md)
