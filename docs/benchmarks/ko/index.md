[루트 허브](../../index.md) | [llms.txt](./llms.txt) | [전체 카탈로그 (llms-full.txt)](../../llms-full.txt) | [English](../en/index.md) | [简体中文](../zh-CN/index.md) | [繁體中文](../zh-TW/index.md) | [日本語](../ja/index.md) | [한국어](../ko/index.md) | [Deutsch](../de/index.md) | [Français](../fr/index.md) | [Español](../es/index.md) | [Português](../pt/index.md) | [Русский](../ru/index.md)

# hardfence 50+4 MCP 토큰 소비량 벤치마크 색인 (한국어)

> 증거 범위: Schema Token은 도구 카탈로그의 추정치이며 실제 청구액이나 매 턴 사용량이 아닙니다. 캐시, 탐색, 응답, 추가 요청 및 가격에 따라 비용이 달라집니다. 로컬 가드는 모델 추론이 필요 없지만 MCP 업스트림 프로세스는 네트워크를 사용하거나 비용을 발생시킬 수 있습니다. 탐색은 권한 부여가 아닙니다. 기본 16 KiB 제한은 호출 결과 JSON에만 적용됩니다. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> 50개 MCP 서버 수록 (2,453개 상위 도구, 턴당 1,070,315 raw tok, 축소 후 522,162 tok; 로컬 워크스테이션 실측 30개 / 공개 저장소 스키마 추출 20개). 상주 5개 서버 기준: 193개 도구 = 99,331 → 387 tok/턴 (-99.6%); `comfy-mcp`: 39개 도구 ≈ 19,341 tok/턴 (로컬 v0.10.0 프로브 17,510 tok).
>
> **이해관계 공시**: 필자는 오픈소스 `hardfence`(MIT 라이선스, PyPI: `hardfence v1.1.3`, Official MCP Registry: `io.github.mikaozhao-dot/hardfence`)의 저자입니다. Anthropic Tool Search(`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP, Terse와 공정하게 비교하며, `hardfence`의 제약 사항(`stdio` 전용, Python `>=3.11` 필수, `16KB` 응답 하드 절단, Web UI 및 원격 HTTP/OAuth 미지원)도 투명하게 공개합니다. `uvx hardfence mcp-audit`로 오프라인 재현이 가능합니다.

## 4편의 종합 비교 분석

| Slug | 종합 기사 제목 | 범위 |
| :--- | :--- | :--- |
| `50-mcp-token-benchmark` | [50개 MCP 서버 토큰 소비량 실측 총표: 2,453개 도구, 턴당 1,070,315 Raw 토큰 및 6대 절감 아키텍처 비교](./roundups/50-mcp-token-benchmark.md) | 마스터 총표: 50개 서버 비교, 193개 도구 기준선 및 6대 아키텍처 평가 |
| `video-mcp-token-benchmark` | [영상·3D·크리에이티브 MCP 토큰 벤치마크 (12개 서버): 686개 도구, 턴당 233,353 토큰 및 6대 절감 도구 비교](./roundups/video-mcp-token-benchmark.md) | 영상·크리에이티브 12개 서버 (686개 도구, 233,353 tok/턴) |
| `dev-cloud-mcp-token-benchmark` | [브라우저·개발·클라우드 인프라 MCP 토큰 벤치마크 (15개 서버): 1,064개 도구, 턴당 507,596 토큰 및 6대 최적화 도구 비교](./roundups/dev-cloud-mcp-token-benchmark.md) | 브라우저·개발·클라우드 15개 서버 (1,064개 도구, 507,596 tok/턴) |
| `data-office-mcp-token-benchmark` | [데이터베이스·지식베이스·오피스/SaaS MCP 토큰 벤치마크 (23개 서버): 703개 도구, 턴당 329,366 토큰 및 6대 최적화 도구 비교](./roundups/data-office-mcp-token-benchmark.md) | 데이터베이스·오피스/SaaS 23개 서버 (703개 도구, 329,366 tok/턴) |

## 50편의 개별 도구 심층 벤치마크

### 1. 영상·3D·크리에이티브 (12개 서버)

| MCP 서버 | 심층 리뷰 | 데이터 출처 | 도구 수 | 원본 tok/턴 | Minified | 접힌 후 | 절감률 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `davinci-resolve` (DaVinci Resolve MCP) | [DaVinci Resolve MCP 토큰 벤치마크: 37개 멀티플렉서, 턴당 39,780 토큰, 그리고 정적 압축이 작동을 망가뜨리는 이유](./tools/davinci-resolve.md) | 로컬 워크스테이션 실측 | 37 | 39,780 | 3,411 | 387 | 99.0% |
| `libtv` (LibTV MCP) | [LibTV MCP 토큰 벤치마크: 70개 캔버스 도구, 턴당 38,413 토큰, 그리고 `$defs`/`oneOf` 스키마가 정적 압축에 버티는 이유](./tools/libtv.md) | 로컬 워크스테이션 실측 | 70 | 38,413 | 23,787 | 387 | 99.0% |
| `comfy-mcp` (ComfyUI MCP (comfy-mcp)) | [ComfyUI MCP (`comfy-mcp`) 토큰 벤치마크: 39개 도구, 턴당 약 19,341 토큰, 그리고 업스트림의 109 KB 출력 상한 충돌 사례](./tools/comfy-mcp.md) | 로컬 워크스테이션 실측 | 39 | 19,341 | 3,909 | 387 | 98.0% |
| `editroom` (EditRoom MCP) | [EditRoom MCP 토큰 소모 벤치마크: 44개 도구, 평면 파라미터 난립과 95.4% 폴딩 실측](./tools/editroom.md) | 로컬 워크스테이션 실측 | 44 | 8,502 | 6,792 | 387 | 95.4% |
| `jianying-capcut` (Jianying / CapCut MCP (jianying-mcp)) | [Jianying / CapCut MCP (`jianying-mcp`) 토큰 소모 벤치마크: 20개 실구현 도구, Docstring 딕셔너리 함정과 94.2% 폴딩 최적화](./tools/jianying-capcut.md) | 공개 저장소 스키마 추출 | 20 | 6,718 | 2,347 | 387 | 94.2% |
| `blender` (Blender MCP (blender-mcp)) | [Blender MCP (`blender-mcp`) 토큰 소모 벤치마크: 공식 26개 도구, RST 문서 비대화 및 93.0% 폴딩 최적화](./tools/blender.md) | 로컬 워크스테이션 실측 | 26 | 5,551 | 1,982 | 387 | 93.0% |
| `premiere-pro` (Adobe Premiere Pro MCP) | [Adobe Premiere Pro MCP 토큰 벤치마크: 283개 도구, 38,042 토큰, 그리고 검색 모드의 함정](./tools/premiere-pro.md) | 로컬 워크스테이션 실측 | 283 | 38,042 | 29,280 | 387 | 99.0% |
| `after-effects` (Adobe After Effects MCP) | [Adobe After Effects MCP 토큰 벤치마크: 57개 도구, 22,250 토큰, 그리고 베지어 키프레임 스키마가 압축에 버티는 이유](./tools/after-effects.md) | 로컬 워크스테이션 실측 | 57 | 22,250 | 16,355 | 387 | 98.3% |
| `final-cut-pro` (Final Cut Pro MCP (fcp-mcp-server)) | [Final Cut Pro MCP (`fcp-mcp-server`) 토큰 벤치마크: 15개 통합 도구로 줄였는데도 9,171 토큰을 소모하는 이유](./tools/final-cut-pro.md) | 로컬 워크스테이션 실측 | 15 | 9,171 | 6,762 | 387 | 95.8% |
| `unity` (Unity MCP (CoplayDev/unity-mcp)) | [Unity MCP (`CoplayDev/unity-mcp`) 토큰 벤치마크: 50개 메가 툴, 446개 `anyOf` 래퍼, 그리고 2계층 씬 함정](./tools/unity.md) | 공개 저장소 스키마 추출 | 50 | 32,856 | 22,309 | 387 | 98.8% |
| `unreal-engine` (Unreal Engine MCP (flopperam/unreal-engine-mcp)) | [Unreal Engine MCP (`flopperam/unreal-engine-mcp`) 토큰 벤치마크: 블루프린트 QA 독스트링, 절차적 도구 난립, 그리고 그래프 덤프 함정](./tools/unreal-engine.md) | 공개 저장소 스키마 추출 | 43 | 11,588 | 6,193 | 387 | 96.7% |
| `figma` (Figma MCP (figma-developer-mcp)) | [Figma MCP (`GLips/Figma-Context-MCP`) 토큰 벤치마크: 1,141 토큰짜리 초경량 스키마도 2계층에서 컨텍스트를 터뜨리는 이유](./tools/figma.md) | 로컬 워크스테이션 실측 | 2 | 1,141 | 541 | 387 | 66.1% |

### 2. 브라우저·개발·클라우드 인프라 (15개 서버)

| MCP 서버 | 심층 리뷰 | 데이터 출처 | 도구 수 | 원본 tok/턴 | Minified | 접힌 후 | 절감률 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `chrome-devtools` (Chrome DevTools MCP) | [Chrome DevTools MCP 토큰 소비 벤치마크: 33개 도구, 턴 당 9,165 토큰과 멀티 서버 스택에서의 복리 증폭](./tools/chrome-devtools.md) | 로컬 워크스테이션 실측 | 33 | 9,165 | 6,073 | 387 | 95.8% |
| `playwright` (Playwright MCP (@playwright/mcp)) | [Playwright MCP (`@playwright/mcp`) 토큰 소비 벤치마크: 간결한 설명문, `anyOf` 압축 저항성, 그리고 접근성 트리 비대화](./tools/playwright.md) | 로컬 워크스테이션 실측 | 25 | 6,049 | 3,782 | 387 | 93.6% |
| `cua-driver` (CUA Driver MCP (cua-driver)) | [CUA Driver MCP(`cua-driver`) 토큰 소비 벤치마크: 63개 도구 63,122 토큰/턴, 클라이언트 캐시가 스키마의 33.7%를 숨기는 이유](./tools/cua-driver.md) | 로컬 워크스테이션 실측 | 63 | 63,122 | 19,211 | 387 | 99.4% |
| `firecrawl` (Firecrawl MCP (firecrawl-mcp)) | [Firecrawl MCP(`firecrawl-mcp`) 토큰 소비 벤치마크: 39개 도구 52,954 토큰/턴, `outputSchema`가 첫 턴의 43.2%를 삼키는 이유](./tools/firecrawl.md) | 로컬 워크스테이션 실측 | 39 | 52,954 | 16,174 | 387 | 99.3% |
| `github` (GitHub MCP (github/github-mcp-server)) | [GitHub MCP 토큰 비용 벤치마크: 158개 도구가 턴 당 48,589 토큰을 소모하는 이유와 스키마 경량화가 27.3%밖에 줄이지 못하는 까닭](./tools/github.md) | 공개 저장소 스키마 추출 | 158 | 48,589 | 35,342 | 387 | 99.2% |
| `gitlab` (GitLab MCP (@zereight/mcp-gitlab)) | [GitLab MCP 토큰 비용 벤치마크: 기본 40개 도구에서 14,601 토큰(동적 툴셋 활성화 시 288개로 확장)](./tools/gitlab.md) | 로컬 워크스테이션 실측 | 40 | 14,601 | 11,068 | 387 | 97.3% |
| `filesystem` (Filesystem MCP (@modelcontextprotocol/server-filesystem)) | [Filesystem MCP 토큰 비용 벤치마크: 5,769 스키마 토큰(그리고 왜 2계층 파일 재전송이 여전히 세션을 터뜨리는가)](./tools/filesystem.md) | 로컬 워크스테이션 실측 | 16 | 5,769 | 1,863 | 387 | 93.3% |
| `sentry` (Sentry MCP (@sentry/mcp-server)) | [Sentry MCP 토큰 비용 벤치마크: 79개 도구가 턴 당 90,743 토큰을 태우는 이유(51.1%가 `outputSchema`)](./tools/sentry.md) | 로컬 워크스테이션 실측 | 79 | 90,743 | 29,804 | 387 | 99.6% |
| `linear` (Linear MCP (@tacticlaunch/mcp-linear)) | [Linear MCP 토큰 비용 벤치마크: 198개 도구가 턴 당 77,477 토큰을 태우는 이유와 99.5% 절감 방법](./tools/linear.md) | 로컬 워크스테이션 실측 | 198 | 77,477 | 29,473 | 387 | 99.5% |
| `jira` (Jira / Atlassian MCP (mcp-atlassian)) | [Jira MCP 토큰 비용 벤치마크: 63개 도구, 턴 당 22,490 토큰, 그리고 FastMCP 메타데이터 비대화](./tools/jira.md) | 로컬 워크스테이션 실측 | 63 | 22,490 | 11,249 | 387 | 98.3% |
| `docker` (Docker MCP (ckreiling/mcp-server-docker)) | [Docker MCP 토큰 비용 벤치마크: 19개 도구 3,232 토큰/턴, 그리고 2계층 로그 덤프가 더 중요한 이유](./tools/docker.md) | 공개 저장소 스키마 추출 | 19 | 3,232 | 3,151 | 387 | 88.0% |
| `kubernetes` (Kubernetes MCP (containers/kubernetes-mcp-server)) | [Kubernetes MCP 토큰 비용 벤치마크: 기본 23개 도구(7,094 토큰/턴), 선택적 툴셋 및 API 객체 비대화](./tools/kubernetes.md) | 공개 저장소 스키마 추출 | 23 | 7,094 | 3,818 | 387 | 94.5% |
| `aws` (AWS MCP (awslabs/mcp — aws-api-mcp-server)) | [AWS MCP (`awslabs/mcp` — `aws-api-mcp-server`) 토큰 소비 벤치마크: 프롬프트 매뉴얼 비대화, 모노레포 확산 및 배치 CLI 페이로드](./tools/aws.md) | 공개 저장소 스키마 추출 | 3 | 2,266 | 331 | 387 | 82.9% |
| `azure` (Azure MCP (Azure/azure-mcp)) | [Azure MCP (`Azure/azure-mcp`) 토큰 소비 벤치마크: 133개 도구, 40.1% 보일러플레이트 반복 및 도구 상한 돌파](./tools/azure.md) | 공개 저장소 스키마 추출 | 133 | 48,933 | 26,976 | 387 | 99.2% |
| `cloudflare` (Cloudflare MCP (cloudflare/mcp-server-cloudflare)) | [Cloudflare MCP (`cloudflare/mcp-server-cloudflare`) 토큰 소비 벤치마크: 172개 도구, 스키마 주도 비대화 및 Code Mode 진화](./tools/cloudflare.md) | 공개 저장소 스키마 추출 | 172 | 55,112 | 30,560 | 387 | 99.3% |

### 3. 데이터베이스·데이터 웨어하우스 (7개 서버)

| MCP 서버 | 심층 리뷰 | 데이터 출처 | 도구 수 | 원본 tok/턴 | Minified | 접힌 후 | 절감률 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `postgresql` (PostgreSQL MCP (crystaldba/postgres-mcp)) | [PostgreSQL MCP (`crystaldba/postgres-mcp`) 토큰 소비량 실측 벤치마크 및 최적화 가이드](./tools/postgresql.md) | 공개 저장소 스키마 추출 | 8 | 1,286 | 899 | 387 | 69.9% |
| `mysql` (MySQL MCP (benborla/mcp-server-mysql)) | [MySQL MCP (`benborla/mcp-server-mysql`) 토큰 소비량 벤치마크 및 단독 폴딩 역효과 분석](./tools/mysql.md) | 공개 저장소 스키마 추출 | 1 | 77 | 77 | 387 | -402.6% |
| `sqlite` (SQLite MCP (mcp-sqlite)) | [SQLite MCP (`jparkerweb/mcp-sqlite`) 토큰 소비량 실측 벤치마크 및 최적화 가이드](./tools/sqlite.md) | 로컬 워크스테이션 실측 | 8 | 962 | 742 | 387 | 59.8% |
| `redis` (Redis MCP (redis/mcp-redis)) | [Redis MCP (`redis/mcp-redis`) 토큰 소비량 실측 벤치마크 및 최적화 가이드](./tools/redis.md) | 공개 저장소 스키마 추출 | 54 | 8,328 | 4,262 | 387 | 95.4% |
| `mongodb` (MongoDB MCP (mongodb-js/mongodb-mcp-server)) | [MongoDB MCP (`mongodb-js/mongodb-mcp-server`) 토큰 소비량 벤치마크 및 최적화 가이드](./tools/mongodb.md) | 공개 저장소 스키마 추출 | 49 | 34,827 | 16,233 | 387 | 98.9% |
| `bigquery` (BigQuery MCP (googleapis/mcp-toolbox)) | [BigQuery MCP (`googleapis/mcp-toolbox`) 토큰 소비량 벤치마크 및 최적화 가이드](./tools/bigquery.md) | 공개 저장소 스키마 추출 | 9 | 1,964 | 1,529 | 387 | 80.3% |
| `supabase` (Supabase MCP (@supabase/mcp-server-supabase)) | [Supabase MCP (`@supabase/mcp-server-supabase`) 토큰 소비량 실측 벤치마크 및 최적화 가이드](./tools/supabase.md) | 로컬 워크스테이션 실측 | 37 | 10,500 | 5,215 | 387 | 96.3% |

### 4. 오피스·지식베이스·SaaS·자동화 (16개 서버)

| MCP 서버 | 심층 리뷰 | 데이터 출처 | 도구 수 | 원본 tok/턴 | Minified | 접힌 후 | 절감률 |
| :--- | :--- | :--- | ---: | ---: | ---: | ---: | ---: |
| `gbrain` (GBrain MCP) | [GBrain MCP 토큰 벤치마크: 3,471 원본 토큰, `parameters` 스키마 메커니즘 및 5개 서버 상주 기준선](./tools/gbrain.md) | 로컬 워크스테이션 실측 | 9 | 3,471 | 3,095 | 387 | 88.9% |
| `notion` (Notion MCP (@notionhq/notion-mcp-server)) | [Notion MCP (`@notionhq/notion-mcp-server`) 토큰 소비량 실측 벤치마크 및 최적화 가이드](./tools/notion.md) | 로컬 워크스테이션 실측 | 24 | 23,921 | 22,030 | 387 | 98.4% |
| `slack` (Slack MCP (korotovsky/slack-mcp-server)) | [Slack MCP (`korotovsky/slack-mcp-server`) 토큰 소비량 벤치마크 및 최적화 가이드](./tools/slack.md) | 공개 저장소 스키마 추출 | 22 | 5,744 | 3,693 | 387 | 93.3% |
| `feishu-lark` (Feishu / Lark MCP (@larksuiteoapi/lark-mcp)) | [Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`) 토큰 소비량 실측 벤치마크 및 깊이 18 OpenAPI 스키마 분석](./tools/feishu-lark.md) | 로컬 워크스테이션 실측 | 19 | 14,153 | 6,190 | 387 | 97.3% |
| `google-drive` (Google Drive MCP (piotr-agier/google-drive-mcp)) | [Google Drive MCP (`piotr-agier/google-drive-mcp`) 토큰 소비량 벤치마크: 42,764 토큰, 131개 도구 번들 및 중복 별칭 스키마](./tools/google-drive.md) | 공개 저장소 스키마 추출 | 131 | 42,764 | 29,624 | 387 | 99.1% |
| `gmail` (Gmail MCP (google_workspace_mcp — gmail/)) | [Gmail MCP (`taylorwilsdon/google_workspace_mcp`) 토큰 소비량 벤치마크 및 Pydantic `anyOf` 분석](./tools/gmail.md) | 공개 저장소 스키마 추출 | 14 | 14,167 | 3,890 | 387 | 97.3% |
| `airtable` (Airtable MCP (airtable-mcp-server)) | [Airtable MCP (`airtable-mcp-server`) 토큰 소비량 실측 벤치마크: 5,569 토큰, 36.2% `outputSchema` 메타데이터 및 레코드 프로젝션](./tools/airtable.md) | 로컬 워크스테이션 실측 | 16 | 5,569 | 2,541 | 387 | 93.1% |
| `salesforce` (Salesforce MCP (@tsmztech/mcp-server-salesforce)) | [Salesforce MCP (`@tsmztech/mcp-server-salesforce`) 토큰 벤치마크: 턴당 7,351 토큰 실측 및 엔터프라이즈 SObject 페이로드 폭증 리스크](./tools/salesforce.md) | 로컬 워크스테이션 실측 | 15 | 7,351 | 3,685 | 387 | 94.7% |
| `hubspot` (HubSpot MCP (@hubspot/mcp-server)) | [HubSpot MCP (`@hubspot/mcp-server`) 토큰 벤치마크: 턴당 11,753 토큰 실측 및 페이지네이션 없는 읽기 도구 리스크](./tools/hubspot.md) | 로컬 워크스테이션 실측 | 21 | 11,753 | 5,037 | 387 | 96.7% |
| `stripe` (Stripe MCP (@stripe/mcp@0.2.5)) | [Stripe MCP (`@stripe/mcp@0.2.5`) 토큰 벤치마크: 22개 결제 도구가 턴당 6,357 토큰을 쓰는 이유와 93.9% 절감법](./tools/stripe.md) | 로컬 워크스테이션 실측 | 22 | 6,357 | 3,031 | 387 | 93.9% |
| `shopify` (Shopify Dev MCP (@shopify/dev-mcp)) | [Shopify Dev MCP (`@shopify/dev-mcp@1.19.6`) 토큰 벤치마크: 도구 5개가 턴당 7,459 토큰을 태우는 이유와 `learn_shopify_api`의 56.4% 비중](./tools/shopify.md) | 로컬 워크스테이션 실측 | 5 | 7,459 | 1,764 | 387 | 94.8% |
| `wordpress` (WordPress MCP (docdyhr/mcp-wordpress)) | [WordPress MCP (`docdyhr/mcp-wordpress`) 토큰 벤치마크: 73개 평면 REST 도구 대 3-메타도구 어댑터, 10,384 토큰 96.3% 절감법](./tools/wordpress.md) | 공개 저장소 스키마 추출 | 73 | 10,384 | 8,623 | 387 | 96.3% |
| `home-assistant` (Home Assistant MCP (homeassistant-ai/ha-mcp)) | [Home Assistant MCP (`homeassistant-ai/ha-mcp`) 토큰 벤치마크: 87개 도구, 턴당 88,301 토큰, 403개 `anyOf` Nullable 블록](./tools/home-assistant.md) | 공개 저장소 스키마 추출 | 87 | 88,301 | 30,336 | 387 | 99.6% |
| `obsidian` (Obsidian MCP (mcp-obsidian)) | [Obsidian MCP 토큰 벤치마크: 2,714 원본 토큰, JsonLogic 산문 비대화 및 볼트 가드레일](./tools/obsidian.md) | 로컬 워크스테이션 실측 | 15 | 2,714 | 1,789 | 387 | 85.7% |
| `confluence` (Confluence / Atlassian MCP (mcp-atlassian)) | [Confluence MCP 토큰 벤치마크: 13,784 토큰, FastMCP 메타데이터 노이즈 및 `mcp-compressor` 대 `mcp-diet`](./tools/confluence.md) | 로컬 워크스테이션 실측 | 35 | 13,784 | 6,345 | 387 | 97.2% |
| `n8n` (n8n MCP (czlonkowski/n8n-mcp)) | [n8n MCP (`czlonkowski/n8n-mcp`) 토큰 벤치마크: 워크플로 그래프 스키마, 46개 열거형, 13,530 토큰 97.1% 절감법](./tools/n8n.md) | 공개 저장소 스키마 추출 | 29 | 13,530 | 8,989 | 387 | 97.1% |
