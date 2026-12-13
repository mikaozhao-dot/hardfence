**언어:** [English](../../en/tools/aws.md) | [简体中文](../../zh-CN/tools/aws.md) | [한국어 벤치마크 색인](../index.md) · **내비게이션:** [개발·클라우드 인프라 비교](../roundups/dev-cloud-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)

# AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) 토큰 소비 벤치마크: 프롬프트 매뉴얼 비대화, 모노레포 확산 및 배치 CLI 페이로드

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 오픈소스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 개발자(저자)입니다. 아래 모든 대안은 실제 강점, 트레이드오프, GitHub 링크를 기준으로 공정하게 평가합니다. `hardfence` 자체의 제약으로, 현재 엄격히 `stdio` 전용(Web GUI, 원격 Streamable HTTP, OAuth 프록시 미지원)이며 Python `>=3.11`이 필요하고 무손실 JSON 직렬화 대신 `16KB`(`16,384`바이트) 하드 응답 절단 상한을 적용한다는 점을 투명하게 밝힙니다. 모든 스키마 수치는 `uvx hardfence mcp-audit`로 오프라인 감사가 가능합니다.

> **데이터 출처 경계 — 공개 저장소 스키마 추출(`public_repo_extracted`):** 활성 클라우드 자격 증명이 필요한 라이브 워크스테이션 프로브와 달리, 본 벤치마크의 모든 AWS MCP 토큰 수치는 업스트림 공개 저장소 [`awslabs/mcp`](https://github.com/awslabs/mcp)의 커밋 `6c9aade7988bd352dd7a77427e60efbc087e078a`(`src/aws-api-mcp-server/awslabs/aws_api_mcp_server/server.py`)에서 직접 추출해 `hardfence`의 결정론적 토큰 추정식 `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`으로 산출했습니다.

---

## 핵심 요약 및 벤치마크 스냅샷

언뜻 보기에 `aws-api-mcp-server`는 거대한 다중 엔드포인트 클라우드 MCP 서버들에 비해 믿을 수 없을 만큼 작아 보입니다. AWS 서비스나 API 액션마다 MCP 도구를 하나씩 등록하는 대신, AWS Labs는 전체 AWS CLI 표면을 **3개의 메타 도구**(`suggest_aws_commands`, `call_aws`, `get_execution_plan`) 뒤로 압축했습니다.

하지만 그 **3개 도구만으로도 턴 당 `2,266` 원본 토큰**을 소모합니다. **도구 당 평균 `755` 토큰**으로, [Azure MCP](../tools/azure.md)(`368` 토큰/도구) 및 [Cloudflare MCP](../tools/cloudflare.md)(`320` 토큰/도구)의 도구 당 밀도보다 두 배 이상 높습니다. 더 시사적인 사실은 결정론적 스키마 경량화(`minify_tool_schema()`)를 실행하면 그 무게의 **85.4%**(`2,266 → 331` 토큰)가 벗겨진다는 점입니다. 이는 `aws-api-mcp-server`의 초기 세금 거의 전부가 파라미터 복잡도가 아니라 **프롬프트 엔지니어링 산문**임을 입증합니다.

| 지표 | 수치 | 비고 |
|---|---:|---|
| **데이터 출처** | `공개 저장소 스키마 추출` | `awslabs/mcp` @ `6c9aade7988bd352dd7a77427e60efbc087e078a` |
| **노출 도구 수(`tools/list`)** | `3` | `suggest_aws_commands`, `call_aws`, `get_execution_plan` |
| **원본 초기 스키마 세금** | `2,266` 토큰/턴 | Turn 1 및 캐시 미스마다 재주입 |
| **도구 당 평균 토큰(`avg_tokens_per_tool`)** | `755` 토큰 | 클라우드 MCP 중 도구 당 산문 밀도 최고치 |
| **경량화 스키마 토큰(`minified_tokens`)** | `331` 토큰 | 산문 및 docstring 제거만으로 **`-85.4%`** |
| **폴딩 프록시 토큰(`hardfence mcp-diet`)** | `387` 토큰/턴 | `mcp_discover` + `mcp_invoke` 고정 마이크로커널 (`-82.9%`) |
| **감지된 비대화 태그(`bloat_tags`)** | `Verbose prose`, `Deep schemas` | 반복된 폐기 배너 + 인라인 CLI 매뉴얼 |

단일 서버 계산을 솔직하게 따져 봅시다. `.mcp.json`에 들어 있는 **유일한** MCP 서버가 `aws-api-mcp-server`라면 `hardfence mcp-diet` 뒤에 폴딩할 때 `2,266 → 387` 토큰/턴(`-82.9%`, 턴 당 `1,879` 토큰 절감)으로 줄어들지만, 이는 순수 스키마 경량화(`331` 토큰)보다 실제로 `56` 토큰 더 무겁고 디스커버리 왕복 1회를 추가합니다. `aws` 폴딩은 단독으로는 극적이지 않지만, `aws-api-mcp-server`가 `aws-iac-mcp-server`(`8`개 도구, `4,770` 원본 토큰), [Kubernetes MCP](../tools/kubernetes.md)(기본 `23`개 도구, `7,094` 원본 토큰), [Azure MCP](../tools/azure.md)(`133`개 도구, `48,933` 원본 토큰), [Cloudflare MCP](../tools/cloudflare.md)(`172`개 도구, `55,112` 원본 토큰)와 나란히 실제 DevOps 스택에 올라갈 때 진가를 발휘합니다. 5개 서버 워크스테이션 기준선(`davinci-resolve` 37/39,780, `libtv` 70/38,413, `chrome-devtools` 33/9,165, `editroom` 44/8,502, `gbrain` 9/3,471 = **`193`개 도구 = `99,331` 토큰/턴**)에서 `mcp-diet`는 전체 초기 점유량을 **`387` 토큰/턴(`-99.6%`)**으로 평탄하게 고정합니다.

---

## 아키텍처, 폐기 공지 및 `top_heavy_tools` 상세 분석

`aws-api-mcp-server`가 노출하는 모든 도구의 정확한 토큰 비용 분해는 아래와 같습니다.

| 도구명 | 원본 토큰 | 경량화 후 토큰 | 경량화 증감 | 주요 비대화 메커니즘 |
|---|---:|---:|---:|---|
| `suggest_aws_commands` | `935` | `94` | `-89.9%` | `3,000`자 프롬프트 매뉴얼 + 9개 자연어 쿼리 예시 |
| `call_aws` | `907` | `152` | `-83.2%` | `2,791`자 문법 가이드, 셸 제약 사항 및 `anyOf` 유니온 타입 |
| `get_execution_plan` | `424` | `85` | `-80.0%` | `1,305`자 워크플로 강제 지침 + 폐기 헤더 |
| **합계 (`3`개 도구)** | **`2,266`** | **`331`** | **`-85.4%`** | **프롬프트 산문이 스키마 무게의 >85% 차지** |

추출된 `server.py` 스키마를 직접 검사하면 세 가지 구조적 발견이 두드러집니다.

1. **`3/3`개 도구 전부에 복사된 동일한 `DEPRECATION NOTICE`:** 세 도구(`suggest_aws_commands`, `call_aws`, `get_execution_plan`) 모두 `aws-api-mcp-server`가 개발 종료 단계에 접어들었다고 경고하고 LLM에게 대화 종료 시 `src/aws-api-mcp-server/MIGRATION.md` 링크를 안내해 새 통합 AWS MCP Server로 이전을 권장하도록 지시하는 똑같은 3줄짜리 `DEPRECATION NOTICE`로 시작합니다. 그 상용구를 세 도구에 반복함으로써 매 턴 토큰을 낭비합니다.
2. **설명으로 위장한 인라인 프롬프트 매뉴얼:** `suggest_aws_commands`의 `inputSchema`는 단일 `query` 문자열(`maxLength: 2000`)일 뿐인데도, `IMPORTANT`, `DO NOT use`, `Best practices for query formulation`, `CRITICAL: Query Granularity`, 4단계 EC2/EBS 분해 설명, **9개의 전체 예시 쿼리**(총 `3,000`자)를 내장하고 있습니다. 마찬가지로 `call_aws`는 `cli_command`를 `anyOf[string, array<string>]`로, `max_results`를 `anyOf[integer, null]`로 감싸면서 단일 vs 배치 호출, `--region *`, 금지된 셸 연산자(`|`, `grep`, `awk`, `>`, `$()`)를 훈계하는 데 `2,791`자를 씁니다.
3. **`awslabs/mcp` 내부의 모노레포 확산:** 팀들은 거의 `aws-api-mcp-server`에서 멈추지 않습니다. 동일한 `awslabs/mcp` 모노레포 안에 `aws-iac-mcp-server`(`8`개 도구, **`4,770` 원본 토큰**), `ccapi-mcp-server`(`14`개 도구), 그리고 IAM, EKS, S3, Lambda, CloudWatch, CDK를 다루는 수십 개의 서비스별 서버가 들어 있습니다. `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server`만 마운트해도 Kubernetes나 Git 서버를 추가하기 전에 조용히 25개 도구와 10,000+ 토큰이 쌓입니다.

---

## 2계층 비용 메커니즘: 왜 `aws-api-mcp-server`가 여전히 컨텍스트를 태우나

### 1계층: Prompt-Cache 붕괴 및 모노레포 적층
`55,112` 토큰짜리 카탈로그 옆에서 `2,266` 토큰은 소박해 보이므로 엔지니어들이 `.mcp.json` 속 AWS를 흔히 간과합니다. 하지만 1계층 낭비는 두 지점에서 복합 작용합니다.
- **다중 서버 프리픽스 민감도:** `awslabs/mcp` 서비스 서버를 하나 추가하거나 토글하면 결합된 도구 목록 프리픽스의 순서나 내용이 바뀌어 전체 대화에서 Anthropic 또는 OpenAI 프롬프트 캐시가 무효화됩니다.
- **Terraform/CloudFormation 적용 중 5분 TTL 미스:** 인프라 워크플로는 스택 수렴이나 CI 체크 대기로 자주 멈춥니다. 5분을 넘기는 간격이 생기면 캐시된 프리픽스가 만료되어 다음 상태 확인이 마운트된 모든 DevOps 스키마 전체에 대한 새로운 캐시 쓰기로 전환됩니다.

### 2계층: `tools/call` 페이로드 눈덩이 (`--region *` 및 배치 팬아웃)
`aws-api-mcp-server`의 훨씬 더 큰 위험은 **2계층(`tools/call`)**에 도사리고 있습니다. `call_aws` 설명은 모델에게 명시적으로 다음을 지시합니다.
- 리전별로 루프를 돌지 말고 **`--region *`를 사용해 활성화된 모든 AWS 리전**에서 명령을 실행할 것.
- 가능할 때마다 배치 모드로 `cli_command`에 **독립적인 명령 배열**을 전달할 것.

이 설계는 왕복 횟수를 아끼지만 거대한 응답 폭탄을 만듭니다. 필터 없는 `call_aws(cli_command="aws ec2 describe-instances --region *")` 한 번, IAM 정책 트리 덤프 한 번, CloudWatch 로그 테일 한 번만으로도 단일 도구 응답에 **20KB–100KB+의 중첩 AWS JSON**이 쉽게 나옵니다. 일단 메시지 기록에 쓰이면 컨텍스트 컴팩션이 발동할 때까지 이후 모든 턴마다 그 페이로드가 재전송됩니다.

---

## 클라우드 및 DevOps MCP 스택을 위한 6대 솔루션 공정 비교 매트릭스

적극적으로 유지보수되는 6개 MCP 토큰 절감 솔루션은 AWS 워크플로를 각기 다르게 다룹니다.

| 솔루션 | 주요 타깃 | 라이선스 / 런타임 | 전송 방식 | 동작 메커니즘 및 인터페이스 | 검증된 절감률 | AWS 팀 기준 솔직한 한계 (트레이드오프) |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | 1계층: 스키마 | 상용 독점; Anthropic API / Claude Code(프록시 프로세스 `0`개) | `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | 초기 약 **~85%** 절감 | Claude API / Claude Code에 종속; Cursor, Codex CLI, Antigravity에서 사용 불가; 2계층 JSON 압축 없음 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | Apache-2.0; Rust 코어 + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; 단계 조절 `low/medium/high/max`; 옵션 `--shrinkfit`(>20k자) | 초기 **70%–97%** 절감 | 컴파일된 네이티브 바이너리 필요; 오프라인 비-MCP 세션 과금 감사나 캐시 붕괴 포렌식 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | MIT; 컴파일된 Go 바이너리 + 내장 Web UI | `stdio`, `streamable-http`, `sse` | 데몬 BM25(`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + TPA 격리 + SARIF | 높은 BM25 절감(`40`/`128` 상한 우회) | 데몬 생명주기 + 격리 승인으로 무게 추가; 2계층 무손실 JSON 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | MIT; Node.js + Docker Compose + DB + Web GUI | `stdio`, `streamable-http`, `sse` | 도구별 토글과 메타데이터 오버라이드가 가능한 격리된 Namespace/Workspace | 워크스페이스 분할 세분화 수준에 의존 | 무거운 Docker/DB 스택; 활성 워크스페이스 내부 턴 당 자동 BM25 폴딩 불가; 유지보수 지연 보고 |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | MIT; Python(`terse-mcp==0.52.2`) 투명 프록시 | `stdio` | 무손실 구조화 직렬화(`__terse_dict__` + `__terse_table__`) + 호출 간 델타 | GitHub API 페이로드 **59.1%**; 장황한 JSON **40%–80%+** | **1계층 스키마 폴딩 0%**; 일회성 프라이머 오버헤드; 1계층 폴더와 반드시 적층해야 함 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(저자)* | 1계층 + `16KB` 상한 + 감사 | MIT; 순수 Python `>=3.11` 표준 라이브러리(외부 의존성 `0`, 네트워크 임포트 `0`) | `stdio` | `mcp_discover` + `mcp_invoke`(`387` 토큰/턴), `<0.2ms` BM25, `minify_tool_schema()`, `16KB` 절단 + `token-autopsy` | 5개 서버 기준선 **`99.6%`**(`99,331 → 387`); `aws` 단독 **`82.9%`** | **`stdio` 전용**(Web UI, Streamable HTTP, OAuth 미지원); Python `>=3.11` 필수; 하드 `16KB` 절단 시 초과 행 탈락 |

### AWS에서 각 경쟁 도구가 이기는 지점(그리고 지는 지점)
- **`Terse`가 빛나는 경우:** AWS CLI JSON(`Reservations`, `Instances`, `SecurityGroups`, `Tags`)은 동일한 키를 수백 번 반복하므로, `Terse`는 ARN이나 태그를 단 하나도 잃지 않고 `call_aws` 응답을 **40%–80%+** 압축합니다. 반면 `hardfence`의 하드 `16KB` 절단은 뒷부분 인스턴스를 잘라내므로 `--query`나 페이지네이션이 필요합니다.
- **`mcp-compressor` 또는 `mcpproxy-go`가 이기는 경우:** AWS 마이그레이션이 `MIGRATION.md`를 따라 원격 Streamable HTTP / OAuth 엔드포인트로 향하거나 신뢰할 수 없는 docstring을 가진 수십 개의 커뮤니티 IaC 서버를 섞어 쓴다면, `mcp-compressor`의 HTTP/OAuth 지원이나 `mcpproxy-go`의 TPA 격리 및 `call_tool_destructive` 분류가 `stdio` 전용인 `hardfence`로는 건드릴 수 없는 문제를 해결합니다.
- **`hardfence`가 이기는 경우:** 외부 서드파티 PyPI 의존성 없이 Cursor, Claude Code, Codex CLI 전반에서 로컬 `stdio` AWS, IaC, Kubernetes, Git 서버를 돌리며 `mcp-diet`로 전체 스택을 `387` 토큰/턴으로 평탄화하고, `token-autopsy`로 요금 급등 원인이 CLI 출력인지 캐시 만료인지 검증하고 싶을 때 유리합니다.

---

## 60초 CLI 자체 진단 및 시나리오별 도입 가이드

실제 AWS + DevOps MCP 점유량을 1분 이내에 오프라인으로 측정하세요(네트워크 호출 0회).

```bash
# 1. 설정된 모든 stdio MCP 서버의 Turn-1 스키마 세금 점검
uvx hardfence mcp-audit

# 2. 최근 7일간 실제 세션 소모량 귀속 분석 (스키마 vs 2계층 페이로드 vs 캐시 미스)
uvx hardfence autopsy --days 7

# 3. 무거운 다중 서버 stdio 스택을 387 토큰 마이크로커널 뒤로 폴딩 (즉시 복원 가능)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### AWS 엔지니어를 위한 결정 매트릭스
1. **`aws-api-mcp-server`(3개 도구)만 단독 실행:** 직접 연결을 유지하고 `--query` JMESPath 필터와 `max_results`를 강제하며, `call_aws` 출력이 기록을 부풀리면 **Terse**로 감싸세요.
2. **로컬 `stdio`에서 `aws-api-mcp-server` + `aws-iac-mcp-server` + `ccapi-mcp-server` + Kubernetes/Cloudflare 동시 실행:** **`hardfence mcp-diet`**(또는 **`mcp-compressor`**)을 켜 전체 스택을 ~387 토큰/턴으로 접고, 무손실 AWS JSON 페이로드를 위해 하단에 **Terse**를 적층하세요.
3. **Claude Code 단독 표준화:** 추가 프록시 프로세스 없이 **Anthropic Tool Search(`defer_loading: true`)**를 사용하세요.
4. **원격 HTTP/OAuth AWS MCP 엔드포인트로 이전하거나 비신뢰 서드파티 IaC 서버 사용:** **`mcp-compressor`**(HTTP/OAuth + `--shrinkfit`) 또는 **`mcpproxy-go`**(TPA 격리 + 파괴적 도구 게이트)를 선택하세요.
5. **GUI에서 AWS 프로덕션 운영과 프론트엔드 코딩 분리:** 무관한 작업 중 AWS 도구가 절대 로드되지 않도록 **MetaMCP** 워크스페이스를 사용하세요.

---

## 자주 묻는 질문(FAQ)

### 1. 왜 `aws-api-mcp-server`는 도구가 3개뿐인데도 도구 당 평균이 755 토큰이나 되나요?
`2,266` 토큰 점유량의 **85% 이상**이 `description` 필드 안에 들어 있는 프롬프트 엔지니어링 산문에서 나옵니다. 3개 도구 모두 똑같은 3줄짜리 `DEPRECATION NOTICE`를 반복하고, `suggest_aws_commands`는 9개의 자연어 쿼리 예시와 세분성 규칙(`3,000`자)을, `call_aws`는 배치/셸 제약(`2,791`자)을 내장하고 있습니다. `minify_tool_schema()`를 실행하면 서버 크기가 `2,266`에서 `331` 토큰(`-85.4%`)으로 떨어집니다.

### 2. `aws-api-mcp-server` 단독으로도 프록시를 붙여서 폴딩할 가치가 있나요?
단독으로 `hardfence mcp-diet`는 `aws-api-mcp-server`를 `2,266 → 387` 토큰/턴(`-82.9%`)으로 줄여 턴 당 `1,879` 토큰을 절감하지만 디스커버리 호출 1회를 추가합니다(`387`은 순수 경량화 결과 `331` 토큰보다 약간 높습니다). 폴딩은 `aws-api-mcp-server`를 하나의 `.mcp.json` 안에서 `aws-iac-mcp-server`(`4,770` 토큰), `ccapi-mcp-server`(`14`개 도구), Kubernetes, Azure 또는 Cloudflare와 적층할 때 확실한 가치를 발휘합니다.

### 3. AWS MCP 워크플로에서 2계층 토큰 폭발을 일으키는 원인은 무엇인가요?
`call_aws`가 명시적으로 `--region *`(다중 리전 팬아웃)와 CLI 명령 배치 배열을 권장하기 때문입니다. 활성화된 모든 리전에 걸쳐 필터 없는 `describe-*`나 로그 명령을 실행하면 턴 당 20KB–100KB+의 AWS JSON이 자주 반환되며, 이는 AWS CLI `--query` / `max_results`로 필터링하거나 `Terse`로 무손실 압축하거나 `mcp-diet`가 `16KB`로 상한을 걸지 않는 한 이후 매 턴마다 재전송됩니다.

### 4. `aws-api-mcp-server`는 여전히 활발히 기능 업데이트를 받나요?
아니요. 추출된 커밋(`6c9aade7988bd352dd7a77427e60efbc087e078a`)의 모든 도구 스키마가 `DEPRECATION NOTICE: The AWS API MCP server is entering end of development`로 시작하며, 사용자에게 새로운 AWS MCP Server로 마이그레이션하도록 `src/aws-api-mcp-server/MIGRATION.md`를 안내합니다.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총괄표](../roundups/50-mcp-token-benchmark.md)
- [브라우저, 개발 및 클라우드 인프라 MCP 토큰 벤치마크](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Azure MCP (`Azure/azure-mcp`) 토큰 벤치마크](../tools/azure.md)
- [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) 토큰 벤치마크](../tools/cloudflare.md)
- [Kubernetes MCP (`containers/kubernetes-mcp-server`) 토큰 벤치마크](../tools/kubernetes.md)
