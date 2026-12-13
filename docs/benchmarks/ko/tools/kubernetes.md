**언어:** [English](../../en/tools/kubernetes.md) | [简体中文](../../zh-CN/tools/kubernetes.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Kubernetes MCP 토큰 비용 벤치마크: 기본 23개 도구(7,094 토큰/턴), 선택적 툴셋 및 API 객체 비대화

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, 저장소 링크와 함께 공정하게 평가하며, `hardfence` 자체의 한계(현재 `stdio` 전용으로 원격 HTTP/OAuth 미지원, Python `>=3.11` 필수, Web UI 부재, `16KB` 하드 절단)도 숨김없이 공개합니다. 모든 로컬 벤치마크 수치는 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

`containers/kubernetes-mcp-server`는 클러스터 점검, 파드 로그 테일링, 리소스 메트릭 확인, 매니페스트 적용을 위한 고성능 Go MCP 서버입니다. 기본 구성(`["core", "config"]`)에서는 **23개 도구를 등록해 턴 당 총 7,094 원본 입력 토큰**을 소모합니다. 그러나 선택적 툴셋(`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`)을 켜면 카탈로그에 **43개 이상 도구가 추가(`66+`개 합계)**되어 Cursor의 `40`개 도구 상한을 즉시 넘기며, 거대한 Kubernetes API JSON 덤프(`managedFields`, `last-applied-configuration`, 무제한 `pods_log` 스트림)를 대화 기록에 쏟아붓습니다.

---

## 데이터 출처 경계 및 벤치마크 요약

- **데이터 출처:** `공개 저장소 스키마 추출` (`public_repo_extracted`)
- **검증 근거 (`evidence_ref`):** [`https://github.com/containers/kubernetes-mcp-server`](https://github.com/containers/kubernetes-mcp-server) (커밋 `d9728455ef83efe770529a3e674412e55de74ad8`, `pkg/toolsets/{core,config}/*.go`)
- **결정론적 토큰 계산식:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`
- **툴셋 범위 참고:** `pkg/config/config.go` 기준 기본 활성화된 `["core", "config"]` 툴셋(`23`개 도구)을 추출했습니다. 선택적 툴셋(`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`)을 활성화하면 `43+`개 도구가 추가됩니다.

| 지표 | 수치 | 비고 |
| :--- | ---: | :--- |
| **노출 도구 수 (`tool_count`)** | **23** | 기본 `["core", "config"]`; 선택적 툴셋 활성화 시 `66+`개 도구로 확장 |
| **원본 스키마 무게 (`raw_tokens`)** | **7,094** 토큰/턴 | Turn 1에 `31,754`바이트 원본 UTF-8 JSON 전송 |
| **평균 무게 (`avg_tokens_per_tool`)** | **308** 토큰/도구 | 중복된 루트/속성 설명 및 정규식 패턴으로 상승 |
| **경량화 무게 (`minified_tokens`)** | **3,818** 토큰/턴 | `outputSchema`가 0개임에도 `minify_tool_schema()` 적용 시 **`-46.2%`** |
| **폴딩 프록시 무게 (`folded_tokens`)** | **387** 토큰/턴 | `mcp_discover` + `mcp_invoke` 마이크로커널 (`hardfence mcp-diet`) |
| **첫 턴 총 절감률 (`reduction_pct`)** | **-94.5%** | `7,094 -> 387` 토큰/턴 (선택적 툴셋 활성화 시 절감 폭 더 큼) |
| **비대화 진단 태그 (`bloat_tags`)** | `Verbose prose` | 루트+속성 중복 및 반복되는 `fieldSelector`/`limit`/`continue` 블록 |

다중 서버 클라우드/DevOps 스택에서는—5개 서버 워크스테이션 벤치마크(`davinci-resolve` `37` / `39,780`, `libtv` `70` / `38,413`, `chrome-devtools` `33` / `9,165`, `editroom` `44` / `8,502`, `gbrain` `9` / `3,471` = **193개 도구, 99,331 토큰/턴 -> 폴딩 후 `387` 토큰/턴, -99.6%**, 또는 단독 측정한 `comfy-mcp` `39`개 도구 ≈ `19,341` 토큰/턴)와 마찬가지로—Kubernetes(기본 `7,094` 토큰, 선택적 툴셋 포함 시 `~20k+`)가 Docker, AWS, Azure, GitHub와 결합해 무거운 Turn-1 프리픽스를 형성합니다.

---

## 왜 Kubernetes MCP가 컨텍스트를 태울까: 2계층 비용 분해

### 1계층: 루트/속성 중복과 반복되는 페이지네이션 산문

추출한 `23`개 Go 도구 정의를 살펴보면 독특한 스키마 습관이 보입니다. `containers/kubernetes-mcp-server`는 **`0/23` `outputSchema`**, **`0/23` `annotations`**, **`0/23` `_meta`** 블록만 내보내는데도 `minify_tool_schema()`가 여전히 **46.2% (`7,094 -> 3,818` 토큰)**를 깎아냅니다. 왜 그럴까요?

1. **`inputSchema` 루트(`depth=0`)와 `properties.*`(`depth=1`) 양쪽에 `description`과 `pattern` 정규식 문자열을 중복 배치:** `events_list`, `namespaces_list`, `nodes_log`, `nodes_top`, `pods_list`, `resources_list` 같은 도구에서 Go 스키마 생성기가 속성의 `description`과 검증용 `pattern`(예: `^[.\-A-Za-z0-9]+([=!,]{1,2}[./\-A-Za-z0-9]+)+$`)을 루트 `inputSchema` 객체로 끌어올리면서 동시에 `properties.*` 내부에도 똑같은 문자열을 유지합니다.
2. **반복되는 `fieldSelector`, `limit`, `continue` 에세이 (`1,273` 설명 토큰):** 7개의 목록/상위 조회 도구(`events_list`, `namespaces_list`, `pods_list`, `pods_list_in_namespace`, `pods_top`, `nodes_top`, `resources_list`)가 `limit`(`max_backend_response_bytes`), 불투명한 `continue` 페이지네이션 토큰, `kubernetes.io/docs/.../field-selectors/` 링크를 설명하는 동일한 다문장 문서를 되풀이합니다.
3. **선택적 툴셋 절벽 (`23 -> 66+`개 도구):** `helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`를 켜면 `43+`개 도구가 추가되어 `tools/list`가 Cursor의 `40`개 도구 제한을 넘고 Turn-1 토큰이 두세 배로 뜁니다.

#### `containers/kubernetes-mcp-server` 가장 무거운 상위 5개 도구 (기본 `core` + `config`)

| 순위 | 도구명 | 원본 토큰 | 경량화 후 토큰 | 구조적 원인 |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `resources_list` | **704** | **346** | 중복된 루트/속성 `pattern` + `apiVersion`/`kind`/`namespace`/`labelSelector`/`fieldSelector`/`limit`/`continue` 장문 설명 |
| 2 | `pods_top` | **545** | **278** | 중복된 루트/속성 정규식 및 설명 + `all_namespaces`/`namespace`/`name`/`label_selector` 파라미터 |
| 3 | `pods_list_in_namespace` | **521** | **257** | 중복된 `fieldSelector` 지원 필드 목록 + `limit`/`continue` 페이지네이션 에세이 |
| 4 | `pods_list` | **519** | **221** | 전체 네임스페이스에 걸친 동일한 `fieldSelector`/`labelSelector`/`limit`/`continue` 반복 |
| 5 | `events_list` | **477** | **220** | 중복된 `namespace` 루트 설명 + 11개 필드 `fieldSelector` 목록 + `limit`/`continue` |

### 2계층: `managedFields`, `last-applied-configuration` 및 로그 덤프 (`nodes_log` `tailLines: 0` / `pods_log` `tail`)

Kubernetes MCP의 **2계층(`tools/call` 출력)**은 프로덕션 클러스터 디버깅에서 폭발력이 악명 높습니다.
- **장황한 API 객체 비대화:** `pods_list`, `pods_list_in_namespace`, `pods_get`, `resources_list`는 종종 전체 컨테이너 명세보다 긴 `metadata.managedFields`, `status.conditions`, 거대한 `kubectl.kubernetes.io/last-applied-configuration` 어노테이션이 포함된 원본 Kubernetes YAML/JSON 리소스를 반환합니다. 바쁜 네임스페이스에서 파드 `50`개만 나열해도 응답 한 번에 `40,000–120,000+` 토큰이 쉽게 쏟아집니다.
- **무제한 목록 및 로그 스트림:** 스키마 자체에서도 `limit`을 생략하거나 `limit: 0`을 설정하면 전체를 나열하려 시도한다고 경고합니다(`"fails if the response exceeds max_backend_response_bytes"`). 로그의 경우 `nodes_log`는 `tailLines`(`"Optional, 0 means all logs"`)를 사용하고 `pods_log`는 `tail`(`"Optional, default: 100"`)을 사용하므로, `nodes_log(tailLines=0)`이나 과도하게 큰 `pods_log(tail=...)` 값을 넘기면 수 메가바이트의 kubelet 또는 crashloop 출력이 대화 기록에 직행합니다.

---

## 6대 MCP 토큰 절감 도구 공정 비교

| 솔루션 | 주요 타깃 | 라이선스 및 출처 | 런타임 및 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | 솔직한 한계 (트레이드오프) |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | 1계층: 스키마 | 상용 독점 ([Anthropic 공식 문서](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | 서버 측 Anthropic API / Claude Code(로컬 프록시 `0`개); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Anthropic API 및 Claude Code에 종속; **2계층 `pods_list` / `pods_log` 덤프를 방어하지 못함** |
| **Atlassian Labs `mcp-compressor`** | 1계층: 스키마 | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Rust 코어 + PyO3 Python / napi-rs TS / Rust CLI; `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool` 파사드 + 옵션 `--shrinkfit`(>20,000자) | 초기 **70%–97%**; `--shrinkfit`이 >20k 출력 상한 | 네이티브 Rust/PyO3/napi-rs 의존성 필요; 원격 HTTP로 `kubernetes-mcp-server`를 운영할 때 유리하나 오프라인 세션 감사 없음 |
| **`mcpproxy-go`** | 1계층: 스키마 + 보안 | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | 컴파일된 Go 단일 바이너리(+ Web UI / macOS 트레이); `stdio`, `streamable-http`, `sse` | 로컬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA 격리 및 SARIF | 높은 초기 BM25 절감(`40`/`128` 상한 우회) | 데몬 생명주기 + 격리 승인으로 운영 무게 증가; 2계층 무손실 JSON 압축 없음 |
| **MetaMCP** | 1계층: 격리 | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + DB + Web GUI; `stdio`, `streamable-http`, `sse` | 도구별 토글이 가능한 Namespace/Workspace로 서버 격리 | 수동 분할/토글에 의존 | Docker/Node.js + DB 필요; 활성 워크스페이스 내부 턴 당 자동 BM25 폴딩 없음; 유지보수 지연 보고 |
| **Terse** | 2계층: 응답 본문 | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Python(`terse-mcp==0.52.2`) 투명 `stdio` 프록시 | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub API **59.1%**; 반복 JSON **40%–80%+** | 반복적인 `pods_list` / `events_list` JSON 배열에는 탁월하지만 **1계층 스키마를 폴딩하지 않으며**, 비정형 `pods_log` 텍스트에는 효과가 덜함 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`); `stdio` | `<0.2ms` BM25 기반 `mcp_discover` + `mcp_invoke`(`387` 토큰/턴) + `minify_tool_schema()` + `16KB` 상한 + `token-autopsy` | K8s **94.5%**(`7,094 -> 387`); 5개 서버 워크스테이션 **99.6%**(`99,331 -> 387`) | **`stdio` 전용**(클러스터 내부 원격 HTTP/SSE `kubernetes-mcp-server` 프록시 불가); **Python >=3.11** 필수; 무손실 Terse 인코딩 대신 **`16KB` 하드 절단**으로 긴 파드 목록/로그 뒷부분 잘림 |

### 원격 클러스터 HTTP vs 로컬 `kubeconfig` `stdio`

`containers/kubernetes-mcp-server`는 (`~/.kube/config`를 읽으며) **로컬 `stdio`**로 실행하거나 클러스터/배스천 호스트 내부에서 **원격 Streamable HTTP/SSE**로 실행할 수 있으므로 상황에 맞게 선택하세요.
- **로컬 `stdio` 모드:** `hardfence mcp-diet`가 `23`개(또는 `66+`개) 도구를 `387` 토큰/턴(`-94.5%`)으로 접고 우발적인 `pods_list` / `pods_log` 홍수를 `16KB`에서 차단합니다. 대형 파드 테이블을 무손실로 봐야 한다면 하단에 **Terse**를 적층하세요.
- **원격 HTTP/SSE 클러스터 엔드포인트:** `hardfence`는 현재 `stdio` 전용이므로 **Atlassian Labs `mcp-compressor`**(`--shrinkfit` 활성화) 또는 **`mcpproxy-go`**를 사용하세요.

---

## 60초 CLI 자체 진단 및 도입 가이드

```bash
# 1. 로컬 stdio MCP 스키마 오프라인 측정 (선택적 K8s 툴셋 활성화 여부 확인)
uvx hardfence mcp-audit

# 2. 최근 7일간 토큰 낭비 귀속 분석 (스키마 캐시 미스 vs pods_list / pods_log 덤프)
uvx hardfence autopsy --days 7
```

**Kubernetes 비용 통제 체크리스트:**
1. **`tekton`, `kcp`, `otelcol`, `alertmanagement`가 당장 필요 없다면 미사용 선택적 툴셋을 비활성화하세요.** `["core", "config"]`만 유지하면 원본 스키마가 `66+`개 대신 `23`개 도구(`7,094` 토큰)로 억제됩니다.
2. **에이전트 지침에서 `limit`(예: `20–50`), `pods_log` `tail`(기본값 `100`; 큰 `tail` 값 회피), `nodes_log` `tailLines`(예: `100`, 절대 `0` 금지)를 항상 강제해** `pods_list`, `pods_log`, `nodes_log`가 클러스터 전체 상태나 수 MB 로그 스트림을 덤프하지 않도록 막으세요.
3. **1계층 폴딩 + 2계층 가드 결합:** 로컬 `stdio` `kubeconfig` 워크플로에는 **`hardfence mcp-diet`**(`387` 토큰/턴 + `16KB` 레일)를, 원격 HTTP 엔드포인트에는 **`mcp-compressor`**를 쓰고, 거대한 구조화 클러스터 테이블을 무손실로 검사할 때는 **Terse**를 적층하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `outputSchema`가 없는데도 `minify_tool_schema()`가 Kubernetes MCP를 46.2% (`7,094 -> 3,818`)나 줄이나요?
`containers/kubernetes-mcp-server`가 루트 `inputSchema` 레벨(`depth=0`)과 개별 `properties.*` 내부(`depth=1`) 양쪽에 동일한 `description`과 `pattern` 정규식 문자열을 중복 생성하고, 7개의 목록/상위 조회 도구 전반에 `fieldSelector`, `limit`, `continue` 페이지네이션 산문을 반복하기 때문입니다. 루트 중복을 벗겨 내고 장문 설명을 다듬으면 `3,276` 토큰(`-46.2%`)이 제거되며, BM25 폴딩은 `7,094` 전체를 `387`(`-94.5%`)로 줄입니다.

### 2. 선택적 툴셋을 활성화하면 `kubernetes-mcp-server`는 몇 개 도구를 노출하나요?
`23`개 도구(`7,094` 토큰) 기준선은 기본 `["core", "config"]` 툴셋(`pkg/config/config.go`)만을 다룹니다. 선택적 툴셋(`helm`, `metrics`, `logs`, `traces`, `alertmanagement`, `tekton`, `otelcol`, `kcp`)을 켜면 `43+`개 도구가 추가되어 `66`개 도구를 넘기며 Cursor의 `40`개 도구 제한을 깨뜨립니다.

### 3. 왜 스키마 폴딩 후에도 `pods_list`와 `resources_list`가 그렇게 많은 토큰을 태우나요?
2계층 응답 비대화 때문입니다. Kubernetes API 객체는 장황한 `metadata.managedFields`, `status.conditions`, `last-applied-configuration` 어노테이션을 포함합니다. 항상 `limit`과 `labelSelector`/`fieldSelector` 필터를 전달하고 `nodes_log(tailLines=0)` 및 큰 `pods_log(tail=...)` 값(기본 `100`)을 피하며, 안전망으로 `16KB` 절단 레일(`hardfence mcp-diet`)이나 `--shrinkfit`(`mcp-compressor`)을 사용하세요.

### 4. 클러스터 내부에서 HTTP로 원격 배포된 `kubernetes-mcp-server`도 `hardfence`로 프록시할 수 있나요?
아니요. `hardfence`의 `mcp-diet` 프록시는 엄격히 `stdio` 전용이며 Python `>=3.11`이 필요합니다. `kubernetes-mcp-server`가 로컬 `stdio`로 실행될 때 작동하며, 원격 Streamable HTTP 또는 SSE 배포 환경에서는 `Atlassian Labs mcp-compressor` 또는 `mcpproxy-go`를 사용해야 합니다.

---

## 관련 벤치마크
- **전체 총괄:** [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- **카테고리 종합:** [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- **동종 도구 벤치마크:** [Docker MCP (`3,232` 토큰)](../tools/docker.md) · [AWS MCP (`2,266` 토큰)](../tools/aws.md) · [Azure MCP (`48,933` 토큰)](../tools/azure.md)
