[English](../../en/roundups/dev-cloud-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/dev-cloud-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark MCP de Navegador, Desenvolvimento e Infraestrutura em Nuvem (15 Servidores): 1.064 Ferramentas, 507.596 Tokens/Rodada e 6 Soluções Comparadas

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Servidores MCP de navegador, ferramentas de desenvolvedor e infraestrutura em nuvem respondem pela maior fatia de inchaço inicial de contexto em todo o ecossistema Model Context Protocol (MCP). Entre os **50 servidores MCP** auditados no [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), apenas os **15 servidores da Categoria 2** registram **1.064 ferramentas de origem** e consomem **507.596 tokens brutos de esquema por rodada** (**228.875 tokens** mesmo após minificação JSON estrutural)—representando **47,4%** de todo o peso inicial de esquemas nos quatro domínios somados.

Mais importante ainda para o fluxo diário de engenharia, a Categoria 2 é onde os limites rígidos dos clientes quebram primeiro. Quatro servidores de desenvolvimento e nuvem ([`linear`](../tools/linear.md) com 198 ferramentas, [`cloudflare`](../tools/cloudflare.md) com 172, [`github`](../tools/github.md) com 158 e [`azure`](../tools/azure.md) com 133) excedem sozinhos o **teto de 40 ferramentas do Cursor** e o **limite de 128 funções da OpenAI**, enquanto o [`gitlab`](../tools/gitlab.md) pode expandir de 40 ferramentas principais até 288 quando conjuntos opcionais são habilitados.

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Metodologia e Fonte de dados

Todos os pesos de tokens foram medidos de forma determinística com a fórmula `estimate_tokens()` do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`), contabilizando bytes UTF-8 e pontuação estrutural JSON (`{}[]:,"`). Na Categoria 2:

- **9 servidores (`Medição local em estação` / `local_measured`):** medidos diretamente em estação de trabalho macOS via sondas `stdio` ao vivo (`mcp_probe.probe_server`) ou caches MCP do Antigravity (caminhos locais omitidos por higiene).
- **6 servidores (`Extração de esquema de repositório público` / `public_repo_extracted`):** [`cloudflare`](../tools/cloudflare.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`kubernetes`](../tools/kubernetes.md), [`docker`](../tools/docker.md) e [`aws`](../tools/aws.md)—extraídos diretamente de commits fixados do GitHub e artefatos oficiais de snapshot.

Para comparação com uma estação diária real, o [`chrome-devtools`](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tok/rodada) compõe a **linha de base fixa de 5 servidores residentes** (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` ferramentas = `99.331` tok/rodada → `387` tok/rodada `-99,6%`**; e somando o pacote de 6 servidores com `comfy-mcp` `39` ferramentas ≈ `19.341` tok/rodada—telemetria ao vivo v0.10.0 em `17.510` tok—atinge-se `232` ferramentas / `118.672` tok/rodada).

---

## Benchmark Completo dos 15 Servidores de Navegador, Dev e Nuvem

| Posição | Servidor (`slug`) | Fonte de dados | Ferramentas | Tokens Brutos | Média / Ferr. | Minificados | Dobrado | Redução | Ferramentas Mais Pesadas (Tokens Brutos) e Ressalvas |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`sentry`](../tools/sentry.md) | Medição local em estação | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6% | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [`linear`](../tools/linear.md) | Medição local em estação | 198 | 77.477 | 391 | 29.473 | 387 | 99,5% | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` expõe 5 ferramentas.* |
| 3 | [`cua-driver`](../tools/cua-driver.md) | Medição local em estação | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4% | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Binário ao vivo `cua-driver mcp` 63.122 tok vs snapshot de cache Antigravity 41.836 tok.* |
| 4 | [`cloudflare`](../tools/cloudflare.md) | Extração de esquema de repositório público | 172 | 55.112 | 320 | 30.560 | 387 | 99,3% | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Workers de domínio agregados; novo `cloudflare/mcp` usa fachada Code Mode de 2 ferramentas.* |
| 5 | [`firecrawl`](../tools/firecrawl.md) | Medição local em estação | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3% | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 6 | [`azure`](../tools/azure.md) | Extração de esquema de repositório público | 133 | 48.933 | 368 | 26.976 | 387 | 99,2% | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extraído `--mode all` (133 cmds); modo padrão `namespace` usa ~32 roteadores abaixo do teto de 128 do VS Code.* |
| 7 | [`github`](../tools/github.md) | Extração de esquema de repositório público | 158 | 48.589 | 308 | 35.342 | 387 | 99,2% | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 ferramentas únicas de 159 snapshots (excluindo 7 `*_output.snap`; `get_job_logs` tem 2 variantes).* |
| 8 | [`jira`](../tools/jira.md) | Medição local em estação | 63 | 22.490 | 357 | 11.249 | 387 | 98,3% | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`sooperset/mcp-atlassian` apenas com credenciais Jira.* |
| 9 | [`gitlab`](../tools/gitlab.md) | Medição local em estação | 40 | 14.601 | 365 | 11.068 | 387 | 97,3% | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *Padrão 40 ferramentas principais; conjuntos opcionais (`USE_PIPELINE`, `USE_GITLAB_WIKI`, etc.) expandem para 288.* |
| 10 | [`chrome-devtools`](../tools/chrome-devtools.md) | Medição local em estação | 33 | 9.165 | 278 | 6.073 | 387 | 95,8% | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587) |
| 11 | [`kubernetes`](../tools/kubernetes.md) | Extração de esquema de repositório público | 23 | 7.094 | 308 | 3.818 | 387 | 94,5% | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Padrão `core`+`config` (23); grupos opcionais (`helm`, `metrics`, `logs`) somam 43+ ferramentas.* |
| 12 | [`playwright`](../tools/playwright.md) | Medição local em estação | 25 | 6.049 | 242 | 3.782 | 387 | 93,6% | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 13 | [`filesystem`](../tools/filesystem.md) | Medição local em estação | 16 | 5.769 | 361 | 1.863 | 387 | 93,3% | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 14 | [`docker`](../tools/docker.md) | Extração de esquema de repositório público | 19 | 3.232 | 170 | 3.151 | 387 | 88,0% | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 15 | [`aws`](../tools/aws.md) | Extração de esquema de repositório público | 3 | 2.266 | 755 | 331 | 387 | 82,9% | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server` (3); `aws-iac-mcp-server` soma 8 ferramentas (4.770 tok) e `ccapi-mcp-server` soma 14.* |
| **—** | **Total (15 Servidores)** | **9 Locais / 6 Repo** | **1.064** | **507.596** | **477** | **228.875** | **387 / proxy** | **—** | **47,4% de toda a pegada bruta de 50 servidores** |

---

## Análise de Engenharia: Quatro Mecânicas de Inchaço em MCPs de Dev e Nuvem

### 1. Colisões com Tetos de Ferramentas dos Clientes (Paredes de `40` e `128`)
Se você montar [`linear`](../tools/linear.md) (`198`), [`cloudflare`](../tools/cloudflare.md) (`172`), [`github`](../tools/github.md) (`158`), [`azure`](../tools/azure.md) (`133`) ou [`gitlab`](../tools/gitlab.md) (`40` principais, até `288` completo), você colide imediatamente com limites rígidos do IDE e do modelo. Os próprios autores já começaram a criar contornos internos—o modo padrão `namespace` do Azure (~32 roteadores vs. 133 no `--mode all`) evita especificamente o teto de 128 ferramentas do VS Code, e o novo `cloudflare/mcp` consolida `172` ferramentas de workers de domínio em uma fachada Code Mode de 2 ferramentas. Um proxy BM25 de Camada 1 aplica esse exato padrão universalmente em *todos* os servidores sem esperar cada fornecedor reescrever seu esquema.

### 2. Contraste de Automação de Navegador e GUI (`63.122` vs `9.165` vs `6.049`)
Compare as três pontes de automação na Categoria 2:
- **[`playwright`](../tools/playwright.md)** (`25` ferramentas, `6.049` tokens brutos, `242` por ferramenta) mantém os parâmetros enxutos em torno de ações DOM (`browser_take_screenshot`, `browser_fill_form`).
- **[`chrome-devtools`](../tools/chrome-devtools.md)** (`33` ferramentas, `9.165` tokens brutos, `278` por ferramenta) acrescenta rede, CSS, logpoints e enums de emulação de dispositivo.
- **[`cua-driver`](../tools/cua-driver.md)** (`63` ferramentas, `63.122` tokens brutos, `1.002` por ferramenta na sonda `stdio` ao vivo vs `41.836` no cache da estação) opera sobre árvores de acessibilidade nativas de macOS/Windows/Linux, geometria de janelas e ações por coordenadas—exigindo enums ricos (`get_window_state` sozinho consome `3.995` tokens).

### 3. Extremos de Texto em Ferramenta Única (`sentry` e `firecrawl`)
[`sentry`](../tools/sentry.md) (`79` ferramentas, `90.743` tokens) é o servidor `#1` mais pesado de todo o benchmark de 50 ferramentas, puxado por `get_issue_details` (`5.295` tokens brutos → `308` minificados). [`firecrawl`](../tools/firecrawl.md) (`39` ferramentas, `52.954` tokens) registra a maior média por ferramenta na Categoria 2 (`1.358` tokens/ferramenta), onde cinco endpoints de busca e extração (`jobs_search`, `firecrawl_search`, `firecrawl_research_lookup_protein`, `shopping_search`, `firecrawl_scrape`) ficam próximos de `2.700–3.560` tokens cada.

### 4. Inchaço de Respostas na Camada 2 e Exposição de Segurança
Servidores de desenvolvimento e nuvem produzem cargas enormes na **Camada 2 (`tools/call`)**: listagens de PR/issue no GitHub, *stack traces* no Sentry, listas de pods/eventos no Kubernetes e capturas Markdown do Firecrawl inflam transcrições rapidamente em dezenas de milhares de tokens por chamada. Ao mesmo tempo, montar MCPs de terceiros amplia a superfície de injeção de prompt e vazamento de credenciais—tornando **quarentena contra *Tool Poisoning Attack* (TPA)** (`mcpproxy-go`) ou hooks locais como `egress-shield` e `slop-gate` (`hardfence`) valiosos operacionalmente junto à redução de tokens.

---

## Comparação Justa de 6 Soluções de Redução de Tokens MCP

| Solução | Alvo Principal | Transporte e Clientes | Economia Verificada | Execução / Licença | Limitações Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API gerenciada e Claude Code | **~85%** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 no servidor (`defer_loading: true`) (Proprietário) | Preso à API da Anthropic e ao Claude Code; não protege Cursor/Codex/Antigravity dos tetos 40/128; sem compressão de Camada 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; qualquer cliente MCP | **70%–97%** de redução inicial no esquema | Núcleo Rust + Python (`mcp-compressor==0.40.3`) / bindings TS (Apache-2.0) | Dependências binárias nativas Rust/PyO3/napi-rs; sem autópsia offline de sessões não-MCP ou diagnóstico de colapso de prompt cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Alta redução BM25; contorna limites Cursor 40 e OpenAI 128 | Daemon Go compilado + Web UI + quarentena SARIF/TPA (MIT) | Daemon + aprovação de quarentena adicionam peso de setup para fluxos individuais; sem compressão JSON sem perdas na Camada 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Namespaces | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Depende da granularidade de divisão dos *workspaces* | Docker Compose + Node.js + banco de dados + Web GUI (MIT) | Ferramentas dentro de um *workspace* ativo `"Backend"` ou `"Cloud Ops"` ainda carregam por completo; pilha pesada; README cita atrasos de manutenção. |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Proxy transparente `stdio` | **59,1%** menos tokens em payloads da API do GitHub; **40%–80%+** em JSON prolixo; **22,6%** no custo MCP (0,71% na fatura completa) | Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sem perdas (MIT) | Deixa os esquemas `tools/list` da Camada 1 (ex.: `github` `48.589` tok) 100% intactos; requer empilhamento com compactador de Camada 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `16KB` + Auditoria | Apenas `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6%** na linha de base de 5 servidores (`99.331 → 387`); **98,62%** na demo de 93 ferramentas (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/rodada) + `token-autopsy`; Python `>=3.11` stdlib puro, 0 deps, zero rede por AST (MIT; PyPI `hardfence v1.1.3`) | Apenas `stdio` hoje (sem Web GUI, sem proxy remoto HTTP/OAuth); Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de serialização estrutural sem perdas. |

Documentação primária: [Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go`](https://docs.mcpproxy.app/) · [MetaMCP](https://docs.metamcp.com) · [Repositório Terse](https://github.com/inth3shadows/terse) · [Repositório `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoria CLI em 60 Segundos e Matriz de Decisão de Engenharia

```bash
# Auditar todo servidor local stdio de Dev/Nuvem em modo somente leitura (zero chamadas de rede)
uvx hardfence mcp-audit

# Verificar logs históricos de 7 dias para desperdício por reenvio de esquema e colapso de cache
uvx hardfence autopsy --days 7
```

| Restrição da Pilha Dev/Nuvem | Melhor Escolha | Justificativa |
| :--- | :--- | :--- |
| Apenas Claude Code / API da Anthropic | **Anthropic Tool Search (`defer_loading: true`)** | Economia nativa de ~85% na entrada sem configurar proxy |
| MCPs SaaS remotos via Streamable HTTP / OAuth (GitHub/Linear/Jira hospedados) | **Atlassian Labs `mcp-compressor`** | Suporta `streamable-http` + OAuth + `--shrinkfit` |
| Equipes sensíveis a segurança rodando MCPs comunitários de DevOps | **`mcpproxy-go`** | BM25 contorna tetos 40/128 + quarentena TPA e SARIF |
| Isolamento multi-equipe de ambientes (`Prod` vs `Staging`) | **MetaMCP** | Namespaces em Web GUI + governança por alternância de ferramentas |
| Listas JSON pesadas de GitHub/Sentry/Kubernetes após dobrar a Camada 1 | **Terse** (empilhado sob um compactador de Camada 1) | Redução verificada de **59,1%** em cargas da API do GitHub |
| Pilha local `stdio` de Dev/Nuvem + guardrails de segurança/edição sem deps | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Proxy de `387` tok/rodada + barreira `16KB` + `autopsy` offline |

---

## Perguntas Frequentes (FAQ)

### 1. Por que servidores MCP de Dev e Nuvem disparam o limite de 40 ferramentas do Cursor tão facilmente?
Plataformas SaaS corporativas e nuvens expõem dezenas de endpoints por recurso: [`linear`](../tools/linear.md) registra `198` ferramentas, [`cloudflare`](../tools/cloudflare.md) `172`, [`github`](../tools/github.md) `158` e [`azure`](../tools/azure.md) `133` em `--mode all`. Mesmo um único servidor rompe o teto de 40 ferramentas do Cursor se não for dobrado atrás de um proxy BM25 (`mcp-diet`, `mcpproxy-go`, `mcp-compressor`) ou modo de namespace do fornecedor.

### 2. Por que `cua-driver` aparece com 63.122 tokens enquanto snapshots em cache mostram 41.836?
Ambas as medições refletem fielmente versões distintas: sondar o binário local ao vivo `cua-driver mcp` retorna `63` ferramentas totalizando `63.122` tokens brutos, enquanto um snapshot anterior no cache MCP da estação Antigravity guardava `41.836` tokens. Sempre execute `uvx hardfence mcp-audit` novamente após atualizar binários locais.

### 3. O AWS MCP (`aws-api-mcp-server`) realmente usa apenas 2.266 tokens?
Sim—porque o carro-chefe da `awslabs/mcp`, [`aws-api-mcp-server`](../tools/aws.md), usa um padrão roteador de comandos de 3 ferramentas (`suggest_aws_commands`, `call_aws`, `get_execution_plan` = `2.266` tokens brutos, `331` minificados). Contudo, adicionar servidores irmãos do mesmo monorepo (`aws-iac-mcp-server` `8` ferramentas / `4.770` tokens, `ccapi-mcp-server` `14` ferramentas) eleva o peso do esquema rapidamente.

### 4. Devo usar Terse no `github` ou `sentry` sem um proxy de Camada 1?
Não. O Terse comprime respostas da **Camada 2 (`tools/call`)** (entregando **59,1%** de economia em cargas da API do GitHub), mas deixa intactos 100% dos `48.589` tokens de `tools/list` do `github` ou os `90.743` tokens do `sentry`. Empilhe o Terse abaixo de um compactador de Camada 1 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`).

### 5. Onde estão os benchmarks individuais de todos os 15 servidores da Categoria 2?
Clique em qualquer servidor na tabela acima—como [`sentry`](../tools/sentry.md), [`linear`](../tools/linear.md), [`cua-driver`](../tools/cua-driver.md), [`cloudflare`](../tools/cloudflare.md), [`firecrawl`](../tools/firecrawl.md), [`azure`](../tools/azure.md), [`github`](../tools/github.md), [`playwright`](../tools/playwright.md) ou [`kubernetes`](../tools/kubernetes.md)—ou explore o [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), o [Benchmark MCP de Vídeo e Criação](./video-mcp-token-benchmark.md), o [Benchmark MCP de Dados e Escritório](./data-office-mcp-token-benchmark.md) e o [Índice de Benchmarks](../index.md).
