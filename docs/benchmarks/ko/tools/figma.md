[English](../../en/tools/figma.md) | [简体中文](../../zh-CN/tools/figma.md) | [한국어 벤치마크 색인](../index.md) | [비디오·크리에이티브 MCP 총집](../roundups/video-mcp-token-benchmark.md) | [50개 MCP 도구 실측 총표](../roundups/50-mcp-token-benchmark.md)

# Figma MCP (`GLips/Figma-Context-MCP`) 토큰 벤치마크: 1,141 토큰짜리 초경량 스키마도 2계층에서 컨텍스트를 터뜨리는 이유

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **이해관계 공시:** 저는 오픈소스 프로젝트 [`hardfence`](https://github.com/mikaozhao-dot/hardfence)의 저자이자 개발자입니다(MIT 라이선스, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). 아래 모든 솔루션은 실제 트레이드오프를 기준으로 공정하게 평가하며, 여기에는 "Figma MCP 단독 실행 시 `hardfence`의 1계층 ROI가 낮다"는 점도 포함됩니다. `hardfence` 자체의 제약(`stdio` 전용, `Python >=3.11` 필수, Web UI 및 원격 HTTP/OAuth 미지원, 무손실 JSON 직렬화 대신 `16KB`/`16,384`바이트 하드 절단 적용) 역시 투명하게 공개하며, 모든 로컬 측정값은 `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

턴-1 스키마 무게만 놓고 보면 [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP)(`figma-developer-mcp`)는 50개 벤치마크 전체에서 가장 깔끔한 크리에이티브 MCP 서버처럼 보입니다. 로컬 `stdio` 실시간 프로빙 결과, 노출 도구는 **단 2개**이며 턴 당 원본 스키마 합계도 **1,141 토큰**(도구 당 평균 **570 tok**)에 불과합니다.

이 수치에서 곧바로 정직한 엔지니어링 결론이 도출됩니다. **Figma MCP만 단독으로 실행한다면 Layer 1 스키마 폴딩의 투자 대비 효과(ROI)는 낮습니다.** `1,141 → 387`로 폴딩해도 턴 당 **절감 754 토큰(`-66.1%`)**에 그쳐 최초 1회 `mcp_discover` 왕복 비용을 간신히 상쇄하는 수준이기 때문입니다. Figma의 진짜 컨텍스트 살인자는 거의 전적으로 **Layer 2 (`tools/call`)**에 있습니다. 바로 `get_figma_data`의 무제한 노드 트리 순회와 중첩 인스턴스 오버라이드 체인이 코딩 세션에 수만 토큰의 반복적인 JSON 레이아웃 트리를 쏟아붓는 문제입니다.

---

## 데이터 출처 경계 및 핵심 실측 지표

**데이터 출처:** **로컬 워크스테이션 실측** (`local_measured`)

| 측정 항목 | 검증된 수치 / 출처 |
| :--- | :--- |
| **데이터 출처** | **로컬 워크스테이션 실측** (`local_measured`) |
| **검증 근거 (`evidence_ref`)** | 로컬 `stdio` 프로브(`mcp_probe.probe_server`): `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **노출 도구 수 (`tool_count`)** | **2개 툴** |
| **원본 스키마 비용 (`raw_tokens`)** | **1,141 토큰/턴** (도구 당 평균 **570 토큰**) |
| **압축 후 스키마 (`minified_tokens`)** | **541 토큰** (원본 대비 **`47.4%`**, `-52.6%`) |
| **폴딩 후 (`hardfence mcp-diet`)** | **387 토큰/턴** (원본 대비 **`-66.1%`**, `절감 754` 토큰) |
| **비대화 진단 태그 (`bloat_tags`)** | `Deep schemas` |
| **토큰 산출 공식** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **검증 경계 안내:** 저장소 정적 추출 추정치와 달리, 위 `figma` 수치는 macOS 워크스테이션에서 `figma-developer-mcp`의 실시간 `tools/list` JSON-RPC 응답을 직접 캡처해 계산한 **로컬 워크스테이션 실측** 결과입니다.

---

## 1계층 분석: 단독 실행의 낮은 효율 vs. 멀티 서버 스택의 제로 한계 비용

실측된 `figma.json` 스냅샷의 전체 2개 도구 내역은 다음과 같습니다.

| 순위 | 도구 이름 | 원본 토큰 | 압축 후 토큰 | 잔존 비율 | 스키마 구조 및 비고 |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45.5%` | 8개 속성(`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, 2D 행렬 `cropTransform`, `requiresImageDimensions`, `filenameSuffix`)을 포함한 중첩 `nodes[]` + 정규식 패턴 + `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52.1%` | 단 3개 파라미터(`fileKey`, `nodeId`, `depth`); Layer 1 표면은 초소형이나 Layer 2 폭발 반경이 막대함 |

### Figma에 Layer 1 폴딩이 유리한 경우와 불필요한 경우
- **단독 Figma 세션:** `1,141` 토큰을 `387`로 접어도 턴 당 **절감 754 토큰**에 그칩니다. 2개 툴 서버에서 고작 754 토큰을 아끼자고 첫 사용 시 `mcp_discover` 조회 단계를 추가하는 것은 극단적으로 빠듯한 로컬 컨텍스트 예산이 아니라면 실익이 작습니다.
- **멀티 서버 워크스테이션 스택:** UI 엔지니어링이나 디자인-엔진 핸드오프 과정에서 Figma가 혼자 켜져 있는 경우는 드뭅니다. 우리의 5개 상주 서버 기준선(`davinci-resolve`: 37 / `39,780`, `libtv`: 70 / `38,413`, `chrome-devtools`: 33 / `9,165`, `editroom`: 44 / `8,502`, `gbrain`: 9 / `3,471`)만으로도 **193개 툴이 99,331 tok/턴**(`hardfence mcp-diet` 폴딩 시 **387 tok/턴, -99.6%**)을 쓰며, 여기에 `comfy-mcp`(**39개 툴 ≈ 19,341 tok/턴**, `v0.10.0` 실시간 `17,510`)나 [Unity MCP](../tools/unity.md)(`32,856` 토큰)까지 붙습니다. 멀티 서버 `mcp-diet` 프록시 안에서는 모든 업스트림 서버가 동일한 **387 토큰** 마이크로커널을 공유하므로, Figma를 추가할 때 **한계 Layer 1 토큰 비용이 0**이 됩니다.

---

## 2계층 해부: `get_figma_data`의 진짜 컨텍스트 폭탄

`get_figma_data`의 스키마 선언 비용은 **338 원본 토큰**에 불과하지만, 프론트엔드·Unity UI Toolkit·After Effects 워크플로에서 **Layer 2 (`tools/call`) 컨텍스트 폭발**을 상습적으로 유발하는 설계 요인 두 가지를 품고 있습니다.

1. **프롬프트가 스스로 `depth` 사용을 만류함:**
   `figma.json`의 `get_figma_data.inputSchema.properties.depth.description` 원문은 다음과 같습니다.
   > `` `"OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree."` ``
   스키마 자체가 AI 모델에게 사용자가 명시적으로 요청하지 않는 한 `depth`를 넘기지 말라고 지시하기 때문에, 여러 화면이 담긴 Figma 페이지나 복잡한 디자인 시스템에 `get_figma_data`를 호출하면 기본적으로 **무제한 재귀 트리 순회**가 발동합니다.
2. **깊게 중첩된 인스턴스 오버라이드 체인 (`nodeId`):**
   `nodeId`는 일반 ID(`1234:5678`)뿐 아니라 세미콜론으로 구분된 깊은 인스턴스 오버라이드 경로(`I5666:180910;1:10515;1:10336`)를 받습니다. 중첩 컴포넌트 인스턴스, Auto Layout 규칙, 채우기/선/그림자 배열, 타이포그래피 스타일, 벡터 지오메트리가 가득한 상용 디자인 프레임은 단일 `tools/call` 응답으로 수만 토큰짜리 JSON 트리를 반환하며, 이후 CSS/React/Unity UXML 코드를 수정하는 매 턴마다 세션 기록에서 통째로 재전송됩니다.

### Figma Design-to-Code 워크플로 3단계 완화 수칙
1. **구체적 URL `nodeId` + 얕은 `depth` 지정:** `fileKey`만 넘겨 전체 파일을 긁어오지 말고, URL에서 `node-id=...`를 추출한 뒤 `depth: 2`로 뼈대만 확인하고 리프 프레임 단위로 조회하세요.
2. **`Terse`로 노드 트리 무손실 압축:** Figma JSON은 `id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children` 키가 수없이 반복되므로, **Terse**(`__terse_dict__` / `__terse_table__`)를 쓰면 색상 코드나 간격 값을 하나도 잃지 않고 페이로드를 **40%–80%+** 축소할 수 있습니다.
3. **`hardfence`의 `16KB`(`16,384 B`) 상한을 최후 차단기로 활용:** 실수로 전체 페이지를 호출해 200k 컨텍스트 창을 망가뜨리는 사고를 막아줍니다. 다만 무손실 보존 대신 잘린 말단 노드를 위해 후속 `nodeId` 호출이 필요하다는 정직한 트레이드오프가 있습니다.

---

## Figma 워크플로를 위한 6대 MCP 토큰 절감 솔루션 공정 비교

| 솔루션 | 주력 계층 | 지원 클라이언트 및 전송 방식 | Figma MCP에서의 실질 가치 | 정직한 트레이드오프 및 요구사항 |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Layer 1 (`tools/list`) | Claude API 및 Claude Code 전용 | 초대형 멀티 서버 Claude 환경에서만 유용; **`get_figma_data` Layer 2 덤프는 막지 못함** | Anthropic 생태계 종속; Layer 2 응답 압축 0 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Layer 1 + 선택적 상한 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`, OAuth) | 멀티 서버 Layer 1 폴딩(`70%–97%`) + **선택형 `--shrinkfit`**(>2만 자 복구 가능 상한) | Rust/PyO3/napi-rs 네이티브 바이너리 의존; 오프라인 `token-autopsy` 세션 재생 진단 없음 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Layer 1 + 보안 | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | 멀티 서버 디자인/개발 스택의 BM25 통합 + TPA 보안 격리 | Go 데몬 + Web UI가 단독 Figma 사용자에게 무거움; 무손실 Layer 2 압축 없음 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Layer 1 (격리) | 모든 MCP 클라이언트 (`stdio`, `streamable-http`, `sse`) | 백엔드 워크스페이스에서 Figma를 분리; **`get_figma_data` JSON 크기는 줄이지 못함** | Docker/Node.js + DB 필요; 턴별 폴딩 및 Layer 2 압축 없음; 업스트림 유지보수 둔화 |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Layer 2 (`tools/call`)** | 모든 `stdio` MCP 클라이언트 (중첩 가능) | **Figma 단독 ROI 최고**: `get_figma_data` JSON 트리를 **40%–80%+** 무손실 압축 | Layer 1 스키마 미폴딩(Figma 단독 `1,141` tok에서는 영향 작으나 멀티 서버 스택에서는 Layer 1 폴더와 병행 필요) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(저자)* | Layer 1 + `16KB` 상한 + 감사 | 모든 `stdio` MCP 클라이언트 | 멀티 서버 스택 내 한계 Layer 1 비용 **0** (`387` tok/턴, 단독 `-66.1%`) + **`16KB` 차단기** + 세션 포렌식 | **`stdio` 전용** (Web UI/HTTP/OAuth 없음); **Python >=3.11** 필수; Terse식 무손실 압축 대신 `16KB` 하드 절단으로 말단 노드 클리핑 |

---

## 60초 로컬 자가 점검 및 워크플로별 선택 가이드

```bash
# 1. 더 큰 MCP 스택 안에서 Figma가 소형 항목인지 점검
uvx hardfence mcp-audit

# 2. 최근 7일 세션의 토큰 소모가 Layer 2 get_figma_data 응답 때문인지 확인
uvx hardfence autopsy --days 7
```

| Figma MCP 워크플로 | 권장 구성 |
| :--- | :--- |
| **Figma MCP 단독** (`1,141` tok)으로 복잡한 멀티 레이어 프레임을 UI 코드로 변환 | **Terse** (무손실 Layer 2 압축) + 엄격한 `nodeId` / `depth` 범위 제한 |
| **Figma + 대형 디자인/개발 스택** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Layer 1 폴더 (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** 직렬 연결 |
| **전체 파일 덤프 사고를 막는 무의존성 오프라인 `stdio` 안전 레일** | **`hardfence`** (`16KB` 상한 + `token-autopsy` 포렌식, 순수 Python `>=3.11`) |
| **복구 가능한 절단이 필요한 원격 HTTP/SSE 디자인 게이트웨이** | **`Atlassian mcp-compressor --shrinkfit`** |

---

## 자주 묻는 질문 (FAQ)

### 1. Figma가 유일한 MCP 서버라면 `figma-developer-mcp`를 `hardfence mcp-diet`로 감싸야 하나요?
Layer 1 절감만을 위해서라면 보통 불필요합니다. `1,141 → 387` 폴딩은 턴 당 `절감 754` 토큰에 그치는 반면 첫 사용 시 `mcp_discover` 조회가 추가됩니다. `unity`(`32,856`)나 `chrome-devtools`(`9,165`) 같은 무거운 서버와 함께 돌려 387토큰 마이크로커널을 공유하거나, `16KB` 하드 안전 상한이 꼭 필요할 때만 `mcp-diet`에 묶으세요.

### 2. 왜 `download_figma_images`(`803` 토큰)가 `get_figma_data`(`338` 토큰)보다 Layer 1에서 2배 이상 무거운가요?
`download_figma_images`는 8개 속성(`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, 2D `cropTransform` 행렬, `requiresImageDimensions`, `filenameSuffix`), 정규식 검증 규칙, `$schema` 메타데이터가 포함된 중첩 `nodes[]` 배열 스키마를 선언하는 반면, `get_figma_data`는 `fileKey`, `nodeId`, `depth`만 받기 때문입니다.

### 3. `get_figma_data` 스키마가 338 토큰뿐인데 왜 몇 턴 만에 컨텍스트 창이 꽉 차나요?
스키마가 모델에게 `` `"Do NOT use [depth] unless explicitly requested"` ``라고 지시하기 때문에, 에이전트가 깊이 제한 없이 전체 프레임이나 깊은 인스턴스 오버라이드 체인(`I5666:180910;1:10515;1:10336`)을 한꺼번에 가져와 매 코딩 턴마다 거대한 JSON 트리를 재전송하기 때문입니다.

### 4. Figma Layer 2 응답에는 `Terse`와 `hardfence` 중 무엇을 써야 하나요?
대형 컴포넌트 트리 내부의 **모든 중첩 자식 노드를 손실 없이 보존**해야 한다면 **Terse**(`40%–80%+` 무손실 구조 압축)가 더 적합합니다. 멀티 서버 `stdio` 스택 전반에 **절대적인 `16KB`(`16,384 B`) 안전 상한**과 오프라인 `token-autopsy` 추적을 원한다면 **`hardfence`**를 쓰거나 둘을 직렬로 결합하세요.

---

## 관련 벤치마크 및 탐색
- [50개 MCP 도구 실측 총표 (총괄 벤치마크)](../roundups/50-mcp-token-benchmark.md)
- [비디오·크리에이티브 MCP 토큰 벤치마크](../roundups/video-mcp-token-benchmark.md)
- [Unity MCP 토큰 벤치마크](../tools/unity.md)
- [After Effects MCP 토큰 벤치마크](../tools/after-effects.md)
- [Blender MCP 토큰 벤치마크](../tools/blender.md)
- [한국어 벤치마크 색인](../index.md)
