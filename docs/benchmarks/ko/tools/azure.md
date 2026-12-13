**언어:** [English](../../en/tools/azure.md) | [简体中文](../../zh-CN/tools/azure.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# Azure MCP (`Azure/azure-mcp`) 토큰 소비 벤치마크: 133개 도구, 40.1% 보일러플레이트 반복 및 도구 상한 돌파

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, GitHub 링크를 기준으로 공정하게 평가합니다. `hardfence` 자체의 제약으로, 현재 엄격히 `stdio` 전용(Web GUI, 원격 Streamable HTTP, OAuth 프록시 미지원)이며 Python `>=3.11`이 필요하고 무손실 JSON 직렬화 대신 `16KB`(`16,384`바이트) 하드 응답 절단 상한을 적용한다는 점을 투명하게 밝힙니다. 모든 스키마 점유량은 `uvx hardfence mcp-audit`로 오프라인 감사가 가능합니다.

> **데이터 출처 경계 — 공개 저장소 스키마 추출(`public_repo_extracted`):** 라이브 Azure MCP 도구 호출에는 인증된 Azure 구독이 필요하므로, 본 벤치마크의 모든 지표는 업스트림 [`Azure/azure-mcp`](https://github.com/Azure/azure-mcp) 저장소의 커밋 `54f04ab1ade20b4adc4955cffea0833788307596`(`areas/*/src/*/Commands/**/*Command.cs` + `*Setup.cs` + `*OptionDefinitions.cs`)에서 직접 추출해 `hardfence`의 결정론적 토큰 추정식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`으로 계산했습니다.

---

## 핵심 요약 및 벤치마크 스냅샷

[`Azure/azure-mcp`](https://github.com/Azure/azure-mcp)를 전체 작업 모드(`--mode all`, `CommandFactoryToolLoader` 기반)로 실행하면 **32개 Azure 서비스 영역에 걸친 `133`개 개별 도구**(`storage`, `keyvault`, `loadtesting`, `monitor`, `mysql`, `postgres`, `appconfig`, `kusto`, `deploy`, `servicebus`, `sql`, `workbooks`, `cosmos`, `foundry`, `redis`, `search` 등)가 노출됩니다.

Turn 1에서 이 **133개 도구는 `48,933` 원본 토큰**을 시스템 프리픽스에 주입합니다. **도구 당 약 `368` 토큰**으로, 프롬프트를 단 하나도 처리하기 전에 200k 토큰 컨텍스트 창의 거의 4분의 1을 차지합니다. 더 심각한 점은 `133`개 도구가 즉시 **Cursor의 40개 도구 제한, OpenAI의 128개 함수 제한, VS Code의 128개 도구 상한을 깨뜨린다**는 것이며, 바로 이 때문에 Microsoft가 표면을 약 32개의 네임스페이스 라우터 도구로 접는 기본 `namespace` 모드(`ServerToolLoader`)를 제공합니다.

| 지표 | 수치 | 비고 |
|---|---:|---|
| **데이터 출처** | `공개 저장소 스키마 추출` | `Azure/azure-mcp` @ `54f04ab1ade20b4adc4955cffea0833788307596` |
| **노출 도구 수(`--mode all`)** | `133` | `32`개 서비스 영역 (`namespace` 모드는 ~32개 라우터로 축소) |
| **원본 초기 스키마 세금** | `48,933` 토큰/턴 | 40개 도구(Cursor) 및 128개 도구(OpenAI / VS Code) 상한 초과 |
| **도구 당 평균 토큰(`avg_tokens_per_tool`)** | `368` 토큰 | 반복된 인증/구독 플래그로 크게 부풀려짐 |
| **경량화 스키마 토큰(`minified_tokens`)** | `26,976` 토큰 | 산문 제거로 `-44.9%` 줄지만 여전히 133개 도구가 남음 |
| **폴딩 프록시 토큰(`hardfence mcp-diet`)** | `387` 토큰/턴 | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (**`-99.2%`**) |
| **감지된 비대화 태그(`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `40.1%`(`19,645` 토큰)가 3개 공용 플래그 반복에 소모됨 |

워크스테이션 관점에서 `48,933` 토큰의 비중을 보면, 5개 서버 참조 테스트베드(`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471)에서는 **`193`개 도구가 `99,331` 토큰/턴**을 기록한 뒤 **`387` 토큰/턴(`-99.6%`)**으로 폴딩되었습니다. `--mode all` 상태의 Azure MCP 서버 단 하나만으로도 5개 서버 워크스테이션 전체 예산의 거의 절반을 소모하며, [Cloudflare MCP](../tools/cloudflare.md)(`55,112` 원본 토큰), [Kubernetes MCP](../tools/kubernetes.md)(`7,094` 원본 토큰), [AWS MCP](../tools/aws.md)(`2,266` 원본 토큰)와 함께 배치할 여유를 전혀 남기지 않습니다.

---

## 아키텍처, `namespace` 모드 트레이드오프 및 `top_heavy_tools` 상세 분석

`Azure/azure-mcp` (`--mode all`) 내부에서 가장 무거운 상위 5개 도구는 두 가지 뚜렷한 비대화 패턴—문자열 내장 JSON 스키마 명세와 장황한 관측성(Observability) 쿼리 스키마—을 보여줍니다.

| 도구명 | 원본 토큰 | 경량화 후 토큰 | 경량화 증감 | 주요 비대화 메커니즘 |
|---|---:|---:|---:|---|
| `azmcp_cloudarchitect_design` | `1,397` | `309` | `-77.9%` | `state.description` 내부에 전체 원본 JSON Schema 문자열을 직접 내장 |
| `azmcp_deploy_architecture_diagram_generate` | `1,188` | `582` | `-51.0%` | 긴 워크스페이스 스캔 프롬프트 지침 + 풍부한 토폴로지 입력 |
| `azmcp_loadtesting_test_create` | `679` | `391` | `-42.4%` | 다중 파라미터 테스트 구성 + 공용 인증/구독 플래그 |
| `azmcp_monitor_resource_log_query` | `623` | `293` | `-53.0%` | KQL 쿼리 가이드 + 리소스/워크스페이스 파라미터 + 공용 플래그 |
| `azmcp_monitor_metrics_query` | `610` | `454` | `-25.6%` | 조밀한 메트릭 필터/집계 스키마 + 반복된 옵션 보일러플레이트 |

추출된 C# 명령 정의를 조사하면 왜 `azure`가 `48,933` 토큰에 도달하며 **왜 경량화만으로는 부족한지** 드러납니다.

1. **`40.1%`(`19,645` 토큰)가 동일한 3개 파라미터 반복에 소모:** 모든 명령이 공용 Azure CLI 옵션 정의를 상속하므로 `resource-group`이 **`132/133`개 도구**, `auth-method`(`'credential'`, `'key'`, `'connectionString'`)가 **`128/133`개 도구**, `subscription`이 **`115/133`개 도구**에 각각 등장합니다. 이 세 개의 동일한 속성 객체만으로도 카탈로그 전체에서 **`19,645` 토큰**을 태웁니다.
2. **문자열 내부 스키마 안티패턴:** `azmcp_cloudarchitect_design`에서 `state` 속성은 `"string"` 타입으로 선언됐지만, `state.description`에는 완전한 다단계 JSON Schema 문자열(`architectureComponents`, `architectureTiers`, `requirements.explicit/implicit/assumed`, `confidenceFactors`)이 내장되어 있습니다. 이로 인해 단일 도구가 `1,397` 원본 토큰(`309` 경량화 토큰)까지 치솟습니다.
3. **`--mode all` vs 기본 `namespace` 모드:** Azure MCP의 기본 `namespace` 모드(`ServerToolLoader`)는 특히 VS Code의 128개 도구 상한 아래에 머물기 위해 약 32개의 네임스페이스 라우터 도구만 노출합니다. 이로써 클라이언트 하드 에러는 피하지만 직관적인 평면 검색성을 희생합니다. 모델은 여전히 ~32개 라우터 도구에 대한 초기 토큰을 지불해야 하며 리프 인자를 발견하기 전에 네임스페이스 간접 단계를 한 번 더 거쳐야 합니다. 반면 BM25 지연 폴딩(`hardfence mcp-diet`)은 133개 리프 작업 전부를 직접 검색 가능하게 유지하면서 초기 비용을 **`387` 토큰/턴(`-99.2%`)**에 고정합니다.
4. **`minify_tool_schema()` 단독으로 부족한 이유:** 경량화는 `48,933 → 26,976` 토큰(`-44.9%`)으로 줄여줍니다. 도움이 되긴 하지만 턴 당 `26,976` 토큰은 여전히 거대하며 **`tools/list`에 133개 도구가 모두 남아 있어** Cursor(`40`)와 OpenAI/VS Code(`128`)가 여전히 서버를 거부하거나 잘라냅니다.

---

## 2계층 비용 메커니즘: 스키마 반복 세금 vs 텔레메트리 페이로드

### 1계층: 콜드 스타트 상한과 캐시 붕괴
Azure 워크플로에서 1계층은 구조적으로나 재무적으로나 모두 실패합니다.
- **하드 기능 거부:** 40개 또는 128개 도구 제한을 강제하는 클라이언트는 `--mode all`을 거부하거나 `storage`(15개 도구), `keyvault`(10), `monitor`(8), `loadtesting`(8), `mysql`(8), `postgres`(8) 전반의 작업을 조용히 탈락시킵니다.
- **Prompt-Cache TTL 무효화:** Cosmos DB 계정 프로비저닝, Azure Load Testing 스위트 실행, `azd` 배포 대기는 일상적으로 5분 Prompt-Cache TTL을 초과합니다. 세션이 재개되면 `48,933` 토큰 전체 카탈로그(또는 경량화 `26,976`)가 새로운 캐시 쓰기를 유발합니다.

### 2계층: `tools/call` 페이로드 눈덩이
에이전트가 진단 도구나 데이터 플레인 도구를 호출하면 2계층이 순식간에 1계층을 압도합니다.
- **`azmcp_deploy_app_logs_get`:** 기본값이 **`limit: 200` 로그 행**이며, 스키마 설명 자체에서도 로그가 토큰 한도에 도달하지 않도록 `limit`을 사용하라고 명시적으로 경고합니다(`"to avoid the retrieved logs from reaching token limit."`).
- **`azmcp_monitor_resource_log_query` & `azmcp_monitor_metrics_query` & `azmcp_kusto_*`:** 제한 없는 KQL 쿼리와 시계열 메트릭 배열은 호출 당 수십 킬로바이트의 중첩 테이블 JSON을 방출합니다.
- **`azmcp_cosmos_database_container_item_query` & `azmcp_role_assignment_list`:** 넓은 범위의 RBAC 할당 목록이나 프로젝션 없는 Cosmos JSON 문서 조회는 이후 모든 턴마다 재전송되는 장황한 메타데이터 배열을 주입합니다.

---

## Azure MCP 배포를 위한 6대 솔루션 공정 비교 매트릭스

| 솔루션 | 주요 타깃 | 라이선스 / 런타임 | 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | Azure 팀 기준 솔직한 한계 (트레이드오프) |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | 상용 독점; Anthropic API / Claude Code(로컬 프로세스 `0`개) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Claude API / Claude Code에 종속; Cursor 40개 또는 OpenAI 128개 도구 상한 미해결; 2계층 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 조절 가능한 압축 + 옵션 `--shrinkfit`(>20k자) | 초기 **70%–97%** 절감 | 컴파일된 네이티브 바이너리 필요; 오프라인 세션 과금 감사나 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | MIT; 컴파일된 Go 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감(`40`/`128` 상한 깔끔히 우회) | 데몬 생명주기 + 격리 승인으로 운영 무게 추가; 2계층 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 격리된 Namespace/Workspace + 도구별 토글 및 오버라이드 | 워크스페이스 분할 세분화 수준에 의존 | Docker/DB 필요; 활성 Azure 워크스페이스 내 **턴 당 BM25 폴딩 없음**; 유지보수 지연 보고 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | MIT; Python(`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 절감 0%**(133개 도구와 48,933 토큰 그대로 남음); 1계층 폴더 뒤에 적층 필수 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`) | `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 상한 + `token-autopsy` | Azure **`99.2%`**(`48,933 → 387`); 5개 서버 기준선 **`99.6%`**(`99,331 → 387`) | **`stdio` 전용**(Web UI, Streamable HTTP, OAuth 미지원); Python `>=3.11` 필수; `16KB` 하드 절단 시 초과 KQL/Cosmos 행 탈락 |

### Azure에 대한 솔직한 아키텍처 가이던스
- **MetaMCP 단독으로 부족한 이유:** Azure를 별도 MetaMCP 워크스페이스로 분리하면 프론트엔드 프로필이 비대해지는 것은 막을 수 있지만, 그 Azure 워크스페이스 안에서는 BM25 폴딩이나 Azure의 `--mode namespace`와 결합하지 않는 한 `133`개 `--mode all` 도구(`48,933` 토큰)가 여전히 전부 로드됩니다.
- **`mcp-compressor`와 `mcpproxy-go`가 `hardfence`를 앞서는 지점:** 두 도구 모두 원격 Streamable HTTP / SSE 및 OAuth 전송을 깔끔하게 처리합니다. 조직이 로컬 `stdio`(`npx @azure/mcp`) 대신 Entra ID / OAuth 뒤에서 원격으로 Azure MCP를 호스팅하거나 TPA 격리 및 읽기/쓰기/파괴적 작업 분리(`call_tool_destructive`)가 필요하다면 `mcp-compressor`나 `mcpproxy-go`를 사용하세요.
- **`hardfence` + `Terse` 조합이 빛나는 지점:** Kubernetes, AWS, Git 서버와 함께 로컬 `stdio` `azure-mcp`를 돌린다면, `hardfence mcp-diet`가 133개 도구 카탈로그를 `48,933 → 387` 토큰/턴(`-99.2%`)으로 압축하고 Cursor `40`개 도구 및 VS Code `128`개 도구 상한 문제를 없앱니다. `16KB` 행 절단을 감수할 수 없는 반복적인 KQL, Cosmos, RBAC JSON 배열에는 하단에 `Terse`를 적층하면 무손실 처리가 가능합니다.

---

## 60초 CLI 자체 진단 및 도입 매트릭스

로컬 Azure + 클라우드 MCP 스택을 60초 만에 오프라인으로 감사하세요.

```bash
# 1. 서버별 실제 Turn-1 토큰 부하 측정 (네트워크 호출 0회)
uvx hardfence mcp-audit

# 2. Turn-1 스키마와 KQL/로그 페이로드 중 세션 비용의 주범 확인
uvx hardfence autopsy --days 7

# 3. 133개 도구 stdio 카탈로그를 387 토큰/턴으로 폴딩 (완전 복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### 도입 매트릭스
1. **`azure-mcp --mode all`과 함께 Cursor(`40`개 도구 상한) 또는 OpenAI/VS Code(`128`개 도구 상한) 사용:** **`hardfence mcp-diet`**, **`mcpproxy-go`** 또는 **`mcp-compressor`**를 통한 1계층 폴딩이 필수입니다(프록시 없이 쓰려면 Azure를 `--mode namespace`로 전환).
2. **원격 HTTP/OAuth Azure MCP 엔드포인트 실행:** **`mcp-compressor`** 또는 **`mcpproxy-go`**를 선택하세요.
3. **대규모 `azmcp_monitor_*`, `azmcp_kusto_*`, `azmcp_cosmos_*` JSON 결과 세트 조회:** 표 형식 텔레메트리가 `40%–80%+` 무손실 압축되도록 1계층 폴더 아래에 **Terse**를 적층하세요.
4. **Claude Code 단독 사용:** **Anthropic Tool Search(`defer_loading: true`)**를 활성화하세요.
5. **외부 의존성 0개 + 세션 과금 진단이 필요한 로컬 `stdio` DevOps 스택:** **`hardfence`**(`mcp-diet` + `token-autopsy`)를 사용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `Azure/azure-mcp`는 133개 도구에서 48,933 토큰까지 치솟나요?
`--mode all`에서 `CommandFactoryToolLoader`가 32개 Azure 서비스(`storage`, `keyvault`, `monitor`, `loadtesting`, `cosmos` 등)에 걸쳐 133개 개별 작업을 등록하기 때문입니다. 거의 **40.1%(`19,645` 토큰)**가 순수하게 동일한 `resource-group`(`132/133`), `auth-method`(`128/133`), `subscription`(`115/133`) 정의를 반복하는 데 쓰이며, `azmcp_cloudarchitect_design`(`1,397` 원본 토큰)처럼 `state.description` 내부에 원본 JSON Schema 문자열 전체를 내장한 도구가 이를 가중시킵니다.

### 2. Azure MCP에는 왜 `namespace` 모드가 있으며 프록시 폴딩과는 어떻게 다른가요?
Azure MCP의 기본 `namespace` 모드(`ServerToolLoader`)는 특히 VS Code의 128개 도구 상한을 피하기 위해 133개 작업을 ~32개 네임스페이스 라우터 도구로 접습니다. 하지만 ~32개 라우터 도구도 여전히 상당한 초기 토큰을 소비하고 리프 스키마를 라우터 호출 뒤에 숨기는 반면, BM25 프록시 폴딩(`hardfence mcp-diet`)은 고정 **`387` 토큰** 마이크로커널(`-99.2%`) 안에서 133개 작업 전부를 검색 가능하게 유지합니다.

### 3. 왜 `minify_tool_schema()` 단독으로는 Azure MCP 문제를 해결하지 못하나요?
경량화는 `48,933 → 26,976` 토큰(`-44.9%`)을 줄여 장문 산문과 `azmcp_cloudarchitect_design`의 스키마 비대화(`1,397 → 309`)를 덜어내지만, **`tools/list`에 133개 도구 전부**가 그대로 노출됩니다. 여전히 Cursor의 40개 도구 및 OpenAI/VS Code의 128개 도구 제한을 넘기며 매 턴 ~27k 토큰을 지불합니다.

### 4. 어떤 Azure MCP 도구가 가장 심한 2계층 컨텍스트 폭발을 일으키나요?
`azmcp_deploy_app_logs_get`(기본값 `limit: 200` 로그 행), `azmcp_monitor_resource_log_query`, `azmcp_monitor_metrics_query`, `azmcp_kusto_*`, `azmcp_cosmos_database_container_item_query`, `azmcp_role_assignment_list`입니다. 항상 `limit`/시간 범위를 제한하고, 무손실 표 형식 JSON 압축에는 `Terse`를 쓰거나 `mcp-diet`의 `16KB` 절단 가드레일을 적용하세요.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- [AWS MCP (`awslabs/mcp`) 토큰 벤치마크](../tools/aws.md)
- [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) 토큰 벤치마크](../tools/cloudflare.md)
- [Kubernetes MCP (`containers/kubernetes-mcp-server`) 토큰 벤치마크](../tools/kubernetes.md)
