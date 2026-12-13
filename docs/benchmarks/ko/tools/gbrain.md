# GBrain MCP 토큰 벤치마크: 3,471 원본 토큰, `parameters` 스키마 메커니즘 및 5개 서버 상주 기준선

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [简体中文](../../zh-CN/tools/gbrain.md) | [한국어 벤치마크 색인](../index.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md) | [데이터·오피스 MCP 종합 비교](../roundups/data-office-mcp-token-benchmark.md)

> **이해관계 공시**: 필자는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`)의 저자이자 개발자입니다. 아래의 모든 대안 도구는 실제 강점, 정직한 트레이드오프, 공식 GitHub 링크와 함께 공정하게 평가되었으며, 모든 로컬 벤치마크 수치는 CLI(`uvx hardfence mcp-audit`)로 오프라인에서 재현할 수 있습니다.

GBrain MCP는 다중 서버 AI 워크스테이션에서 지속적인 프로젝트 지식 베이스와 에피소드 기억 계층을 담당합니다. 거대한 SaaS OpenAPI 어댑터들과 비교하면 서류상 표면은 소박해 보입니다. **9개 도구**의 합계가 **턴당 `3,471` 토큰**에 불과합니다. 그러나 실제 프로덕션 스택에서 GBrain이 단독으로 실행되는 경우는 드뭅니다. 영상 편집기, 브라우저 인스펙터, 타임라인 보조 도구와 함께 상주하며 **193개 도구 = `99,331` tokens/턴** 규모의 상주 워크스테이션 기준선을 형성하고, `hardfence mcp-diet`는 이를 **387 tokens/턴(`-99.6%`)**으로 축소합니다.

---

## 벤치마크 요약 및 데이터 출처

| 측정 항목 | 실측 수치 | 비고 |
| :--- | :--- | :--- |
| **대상 서버** | `GBrain MCP` | 프로젝트 지식 베이스 및 교차 세션 기억 MCP |
| **데이터 출처** | **로컬 워크스테이션 실측** | Antigravity 워크스테이션 MCP 캐시(캐시된 9개 도구 JSON 정의) |
| **노출 도구 수** | **9개** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **원본 스키마 점유량 (1계층)** | **3,471 tokens / 턴** | 도구당 평균 **386 tokens** |
| **스키마 경량화(Minified) 후** | **3,095 tokens / 턴** | `3,471 → 3,095` (`-10.8%`, 스키마 경량화만으로는 절감 폭이 극히 작음) |
| **폴딩 후 점유량 (`mcp-diet`)** | **387 tokens / 턴** | **88.9%** 1계층 절감 (`3,471 → 387`, 5개 서버 스택 전체 기준 `-99.6%`) |
| **주요 비대화 태그** | `Deep schemas` | **85.4%**(`2,963` tok)가 구조화된 `parameters` 스키마 내부에 위치 |

### 불변 5개 서버 상주 워크스테이션 기준선에서의 위치

지식 베이스 서버는 모든 코딩, 집필, 편집 세션 내내 마운트된 상태를 유지하므로 GBrain의 `3,471` 토큰 스키마는 더 무거운 워크스테이션 브리지들과 함께 1턴 시스템 프리픽스에 상주합니다.

| MCP 서버 | 워크스테이션 스택 내 역할 | 도구 수 | 턴당 원본 스키마 토큰 | 도구당 평균 토큰 |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | NLE 타임라인, 컬러, 미디어 풀, 딜리버 | 37 | 39,780 | 1,075 |
| `libtv` | 생성형 영상/이미지 캔버스 및 스토리보드 | 70 | 38,413 | 549 |
| `chrome-devtools` | 브라우저 검사 및 퍼블리싱 검증 | 33 | 9,165 | 278 |
| `editroom` | 타임라인 컷 조립 및 오디오/자막 보조 | 44 | 8,502 | 193 |
| `gbrain` | 프로젝트 지식 베이스 및 스크립트 메모리 | 9 | 3,471 | 386 |
| **5개 합계(상주 기준선)** | **불변 상주 워크스테이션 기준선** | **193** | **99,331** | **515** |

다섯 개 서버를 모두 `hardfence mcp-diet` 뒤로 통합하면 193개 도구의 결합 카탈로그가 **99,331**에서 **387 tokens/턴(`-99.6%`)**으로 줄어듭니다.

---

## 1계층 스키마 진단: 경량화가 GBrain에서 거의 먹히지 않는 이유

9개 GBrain 도구 전체의 원본 JSON 정의를 점검하면 [Obsidian MCP](./obsidian.md)처럼 장황한 설명문 위주인 서버와 구분되는 두 가지 구조적 특징이 드러납니다.

1. **초간결 설명문과 고밀도 `parameters` 키(스키마 비중 85.4%):** 파라미터 스키마를 `inputSchema` 아래에 두는 일반 MCP 서버와 달리, GBrain의 워크스테이션 캐시는 `parameters` 키를 사용합니다(`3,471` 중 `2,963` 토큰, 즉 **85.4%**). 반면 최상위 도구 `description` 문자열은 9개 도구를 모두 합쳐도 **369 토큰**(도구당 약 41 토큰)뿐입니다. 전체 카탈로그에서 스키마는 **최대 중첩 깊이 7**에 **12개 열거형 블록(45개 열거형 값)**을 포함합니다. 제거할 장황한 설명문 자체가 거의 없기 때문에 스키마를 정규화·경량화해도 **`3,471 → 3,095` 토큰(-10.8%)**만 줄어들며, 결국 온디맨드 프록시 폴딩(`3,471 → 387`, **88.9%**)만이 유일하게 의미 있는 1계층 레버가 됩니다.
2. **내장 `request_tools` 점진적 공개:** GBrain 자체도 `{tools: [...]}` 또는 `{surface}`를 받아 9개 핵심 메모리 동사 바깥의 확장 기능으로 넓혀 주는 전용 `request_tools` 도구(`142` 토큰)를 노출합니다. 단 9개의 도구를 가진 지식 엔진조차 모든 특수 인터페이스를 1턴에 전부 노출하면 컨텍스트 효율과 도구 선택 정확도가 떨어진다는 점을 인정하고 있는 셈입니다.

### GBrain MCP 상위 5개 고부하 도구

| 도구 이름 | 원본 토큰 | 정규화 경량화 토큰 | 주요 스키마 유발 요인 |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | 중첩된 엔티티/클레임 기록 파라미터와 타입/범위 열거형 |
| `context_pack` | **632** | 576 | 다중 슬롯 조회 제어(엔티티 예산, 미결 스레드, 핫 팩트) |
| `recall` | **613** | 587 | 쿼리 모드, 시간/엔티티 필터, 구조화된 열거형 선택자 |
| `correct` | **474** | 435 | 수정 대상 참조, 대체 클레임 객체, 신뢰도 필드 |
| `delta` | **337** | 310 | 커서/타임스탬프 증분 범위 및 변경 유형 파라미터 |

*(나머지 4개 도구인 `entity` `258`, `forget` `155`, `request_tools` `142`, `synthesize` `124`가 `3,471`토큰 점유량의 나머지를 이룹니다.)*

---

## 2계층 응답 비대화 리스크 (`tools/call`)

9개 도구로 구성된 메모리 서버라도 다중 턴 리서치나 편집 세션 중에는 2계층 런타임 응답이 `3,471`토큰 스키마 비용을 빠르게 추월합니다.

- **`context_pack` 엔티티 폭증:** 세션 초반에 넓은 범위의 `context_pack`을 호출하면 다수의 엔티티 카드, 미결 스레드, 핫 팩트가 하나의 조밀한 JSON/Markdown 페이로드로 묶여 이후 모든 턴마다 반복 재전송됩니다.
- **범위가 넓은 `recall` 탐색:** 엄격한 엔티티 ID나 주제 필터 없이 광범위한 `recall` 쿼리를 실행하면 과거 수십 개 세션에서 추출된 중복 스니펫이 대량 반환됩니다.
- **다중 페이지 `synthesize` 출력:** `synthesize`는 여러 페이지에서 인용된 지식 요약을 취합하므로 긴 프로젝트 이력을 끌어올 때 단일 호출만으로도 쉽게 `8KB–20KB`를 넘깁니다.

**실무 2계층 완화 전략:** 광범위한 `context_pack`이나 `synthesize`를 호출하기 전에 `entity` 단건 조회나 커서로 제한된 `delta`를 먼저 호출하십시오. 또한 `mcp-diet`의 결정론적 `>16KB` 잘라내기 가드레일을 하드 상한으로 유지하고, 이미 활성 대화 기록에 고정된 엔티티 카드가 있다면 `recall`을 중복 호출하지 마십시오.

---

## 6종 MCP 토큰 절감 솔루션 비교

| 솔루션 | 주요 타깃 | 클라이언트 지원 | 실측 / 공식 절감 폭 | 런타임 및 구성 | 핵심 강점 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | 1계층: 스키마 | Anthropic API 및 Claude Code 전용 | 초기 스키마 약 **85%** 절감 | 내장(`defer_loading: true`), 추가 프로세스 0 | 추가 미들웨어 없음; 네이티브 프롬프트 캐시 정렬 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | 1계층: 스키마 | 모든 MCP 클라이언트 | 초기 스키마 **70%–97%** 절감 | Rust 코어; Python / TS / Rust 패키지 + CLI | 성숙한 압축 모드 + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | 1계층: 스키마 + 보안 | 모든 MCP 클라이언트 | BM25 기반 높은 초기 절감 | 컴파일된 Go 로컬 프록시 데몬 + Web UI | 도구 중독 공격(TPA) 격리 및 SARIF 스캔 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | 1계층: 서버 격리 | 모든 MCP 클라이언트 | 워크스페이스 분할 단위에 따라 상이 | Docker / Node.js 게이트웨이 + 백엔드 DB + Web GUI | 시각적 워크스페이스 경계(예: 영상 vs 코딩) |
| **[Terse](https://github.com/inth3shadows/terse)** | 2계층: 도구 응답 | 모든 `stdio` MCP 클라이언트 | 장황한 JSON 출력 **40%–80%+** | Python `terse-mcp` 투명 `stdio` 프록시 | 무손실 `__terse_dict__` / `__terse_table__` 직렬화 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(저자)* | 1계층 + `>16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | GBrain **88.9%** (`3,471 → 387`); 5서버 스택 **99.6%** (`99,331 → 387`) | 순수 Python 3.11+ 표준 라이브러리, 외부 의존성 0 | 무의존성 `<0.2ms` BM25 폴딩 + `token-autopsy` 원인 분석 |

### GBrain 및 다중 서버 스택에서의 정직한 트레이드오프

- **Anthropic Tool Search (`defer_loading`):** Claude Code 또는 Anthropic Messages API 전용 환경에서 로컬 프로세스 없이 GBrain을 운용할 때 이상적입니다. 다만 `defer_loading`은 Cursor, Codex CLI, Antigravity로 이전되지 않으며 2계층 응답 보호 장치도 제공하지 않습니다.
- **Atlassian Labs `mcp-compressor`:** GBrain 같은 로컬 `stdio` 서버와 [Confluence MCP](./confluence.md) 같은 원격 Streamable HTTP/OAuth 게이트웨이를 혼합 운영할 때 강력한 범용 클라이언트 대안입니다. 선택형 `--shrinkfit` 플래그는 20,000자를 초과하는 응답도 잘라 주지만 오프라인 세션 과금 분석 기능은 없습니다.
- **`mcpproxy-go`:** GBrain 스택이 신뢰할 수 없는 커뮤니티 MCP 서버들과 공존해 TPA 격리와 실행 승인 게이트가 중요할 때 Go 데몬 수명주기를 감수할 가치가 있습니다.
- **MetaMCP:** Web GUI를 통해 GBrain의 지식 워크스페이스를 무거운 코딩·인프라 서버와 분리하는 데 유용하지만, 활성 워크스페이스 내부에서는 턴당 자동 BM25 폴딩을 수행하지 않습니다.
- **Terse:** GBrain의 단독 해결책이 아니라 보완재입니다. Terse는 `3,471`토큰(또는 스택 전체 `99,331`토큰)의 1계층 스키마를 그대로 두므로, `recall`이나 `context_pack`이 크고 반복적인 JSON 배열을 생성할 때만 1계층 폴딩 도구 아래에 결합하십시오.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** 외부 의존성 0개로 GBrain(`3,471` tokens)과 동시 마운트된 워크스테이션 서버(`193`개 도구 = `99,331` tokens)를 **387 tokens/턴(`-99.6%`)**으로 줄입니다. **정직한 한계:** 현재 `mcp-diet`는 `stdio` 전용(Web UI 미지원, Streamable HTTP 및 OAuth 프록시 미지원)이며 **Python 3.11+**이 필수이고, Terse식 무손실 구조 직렬화 대신 `>16KB` 하드 잘라내기 가드레일을 적용합니다.

---

## 60초 CLI 자가 진단 및 의사결정 가이드

클라이언트 설정을 바꾸기 전에 실제 환경에서 GBrain과 인접 서버들이 1턴 예산을 얼마나 쓰는지 먼저 측정하십시오(읽기 전용, 네트워크 호출 0회):

```bash
uvx hardfence mcp-audit
```

이어서 과거 세션 로그를 점검해 1턴 스키마 프리픽스와 다중 페이지 `synthesize` / `context_pack` 응답 중 어느 쪽이 토큰 비용을 주도하는지 확인하십시오:

```bash
uvx hardfence autopsy --days 7
```

- **GBrain만 단독 실행하는 경우 (`9`개 도구, `3,471` tok/턴):** 폴딩만으로도 **`3,471 → 387` tok/턴(`88.9%`, `3,084` 토큰 절감)** 효과가 있어 턴 수가 많거나 서브에이전트가 많은 파이프라인에서 가치가 있으며, 단기 세션에서는 `synthesize` 페이로드 관리가 더 큰 비중을 차지합니다.
- **전체 5개 서버 스택을 함께 실행하는 경우 (`193`개 도구 = `99,331` tok/턴):** 전체 `.mcp.json` 스택을 즉시 `mcp-diet`(`387` tok/턴, **-99.6%**), `mcp-compressor`, 또는 `defer_loading`으로 폴딩해 매 턴 약 10만 개의 콜드 스타트 토큰을 제거하십시오.

---

## 자주 묻는 질문 (FAQ)

### 1. GBrain MCP는 도구가 9개(3,471 토큰)뿐인데도 폴딩할 가치가 있나요?
완전히 단독으로 실행할 때 `3,471` 토큰은 중간 규모이지만, 9개 도구 전체로 보면:

도구당 평균 **386 tokens**

수준으로 [Obsidian MCP](./obsidian.md)(181 tok/도구)의 두 배가 넘습니다. 또한 GBrain은 더 큰 서버들과 함께 상주하는 메모리 동반 서버로 설계되었기 때문에(5개 서버 워크스테이션 기준선은 **193개 도구 = 99,331 tokens/턴**), 공유되는 **387-token** `mcp-diet` 마이크로커널(스택 전체 `-99.6%`) 안으로 묶으면 추가 오버헤드 없이 GBrain의 한계 1턴 비용을 100% 제거할 수 있습니다.

### 2. 왜 스키마 경량화만으로는 GBrain이 10.8%(`3,471 → 3,095`)밖에 줄어들지 않나요?
9개 도구(`3,471` 토큰 전체)의 설명문은 이미 간결(`369` 토큰 합계)한 반면, **`3,471` 토큰 중 `85.4%`(`2,963` 토큰)**가 `remember`, `context_pack`, `recall`에 걸친 구조화된 `parameters` 트리와 12개 열거형 정의에 들어 있기 때문입니다. 주석과 공백을 제거해도 필수 파라미터 구조는 삭제할 수 없으므로, 지연 검색(`mcp-diet`, `mcp-compressor`, 또는 `defer_loading`)만이 유휴 스키마 비용을 `387` tokens/턴까지 낮출 수 있습니다.

### 3. GBrain에 내장된 `request_tools`가 폴딩 프록시를 대체할 수 있나요?
`request_tools`는 9개 핵심 도구 밖으로 확장할 때 GBrain *내부*의 점진적 공개를 해결해 주지만, 9개 핵심 스키마(`3,471` 토큰)는 여전히 1턴에 모두 로드되며 함께 마운트된 [Notion MCP](./notion.md)(`23,921` tok)나 `davinci-resolve`(`39,780` tok) 같은 외부 서버를 폴딩하지는 못합니다. 외부 프록시가 서버 간 폴딩을 일괄 처리해 줍니다.

### 4. `context_pack`과 `synthesize`가 세션 중반 컨텍스트를 터뜨리지 않게 하려면 어떻게 해야 하나요?
전체 `context_pack` 번들을 요청하기 전에 `delta`나 단건 `entity` 조회로 범위를 좁히고, `hardfence mcp-diet`의 `16KB` 응답 상한을 활성화해 초대형 다중 페이지 `synthesize` 출력이 후속 턴을 오염시키지 않고 깔끔하게 잘리도록 유지하십시오.

---

## 관련 벤치마크
- [50개 MCP 도구 실측 총표 (플래그십 종합 분석)](../roundups/50-mcp-token-benchmark.md)
- [데이터베이스·지식베이스·오피스 MCP 토큰 벤치마크](../roundups/data-office-mcp-token-benchmark.md)
- [Obsidian MCP 토큰 벤치마크](./obsidian.md)
- [Notion MCP 토큰 벤치마크](./notion.md)
- [Confluence MCP 토큰 벤치마크](./confluence.md)
