[English](../../en/roundups/50-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/50-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Consumo de Tokens de 50 Servidores MCP: 2.453 Ferramentas, 1.070.315 Tokens Brutos/Rodada e Comparativo de 6 Arquiteturas de Redução

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectar servidores Model Context Protocol (MCP) ao Claude Code, Cursor, Codex CLI ou Antigravity transforma um LLM em um operador capaz de atuar sobre linhas do tempo de vídeo, planos de controle em nuvem, painéis de observabilidade, bancos de dados e APIs SaaS corporativas. Ao mesmo tempo, isso injeta um imposto silencioso e recorrente de tokens de entrada em cada rodada. Todo cliente MCP consulta `tools/list` na inicialização e posiciona a matriz completa de JSON Schema no prefixo de sistema do modelo—muito antes de o usuário escrever um prompt ou abrir um arquivo.

Para quantificar esse imposto empiricamente em vez de depender de impressões, auditamos **50 servidores MCP reais** em quatro domínios operacionais—**Vídeo e Criação (12)**, **Navegador, Dev e Infraestrutura em Nuvem (15)**, **Bancos de Dados e Data Warehouses (7)** e **Escritório, Conhecimento, SaaS e Automação (16)**. Juntos, esses 50 servidores expõem **2.453 ferramentas de origem** consumindo **1.070.315 tokens brutos de esquema por rodada** (**522.162 tokens** mesmo após minificação estrutural JSON). Quando roteados por trás de um microkernel determinístico de duas ferramentas com descoberta sob demanda (`hardfence mcp-diet`), a sobrecarga inicial por servidor cai para um valor fixo de **387 tokens/rodada**.

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Metodologia e Fronteira de Fonte de dados

Cada número deste benchmark foi calculado deterministicamente a partir das definições JSON capturadas de `tools/list` usando o estimador sem dependências do `hardfence` (`schema_minifier.py`, `estimate_tokens()`):

```python
math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)
```

Aqui `utf8_bytes` é o comprimento serializado em bytes UTF-8 do nome, descrição e parâmetros JSON Schema da ferramenta, e `punct_count` contabiliza os caracteres estruturais de pontuação JSON (`{}[]:,"`). A minificação estrutural é medida com `minify_tool_schema()`, que remove descrições longas, chaves de metadados e dicas redundantes preservando nomes de campos obrigatórios, tipos e formatos rasos de parâmetros.

Para manter procedência empírica estrita, todas as 50 entradas são divididas em duas categorias claramente rotuladas de evidência:

1. **`Medição local em estação` (`local_measured` — 30 servidores):** capturada diretamente de processos `stdio` MCP ao vivo em uma estação de produção macOS (`mcp_probe.probe_server`) ou de caches de esquema MCP persistidos na estação Antigravity. Prefixos de diretório local são omitidos por higiene e substituídos por identificadores genéricos de sonda ou cache.
2. **`Extração de esquema de repositório público` (`public_repo_extracted` — 20 servidores):** extraída diretamente de commits fixados de repositórios GitHub de origem, arquivos oficiais de snapshot de ferramentas ou builds publicados no npm quando um daemon local, credencial SaaS em nuvem ou runtime desktop não estava disponível. Commits SHA exatos e caminhos de arquivo estão documentados em cada análise individual.

### Visão Geral por Categoria e Distribuição Entre Domínios

| Comparativo de Categoria | Servidores (`Local` / `Repo`) | Ferramentas | Tokens Brutos / Rodada | Tokens Minificados | Proxy Dobrado (`mcp-diet`) | Servidor Mais Pesado na Categoria |
| :--- | :---: | :---: | :---: | :---: | :---: | :--- |
| [Vídeo e Criação](./video-mcp-token-benchmark.md) | 12 (9 / 3) | 686 | 233.353 | 123.668 | 387 / proxy | [`davinci-resolve`](../tools/davinci-resolve.md) (37 ferramentas, 39.780) |
| [Navegador, Dev e Infra em Nuvem](./dev-cloud-mcp-token-benchmark.md) | 15 (9 / 6) | 1.064 | 507.596 | 228.875 | 387 / proxy | [`sentry`](../tools/sentry.md) (90.743) |
| [Bancos de Dados e Data Warehouses](./data-office-mcp-token-benchmark.md) | 7 (2 / 5) | 166 | 57.944 | 28.957 | 387 / proxy | [`mongodb`](../tools/mongodb.md) (34.827) |
| [Escritório, Conhecimento, SaaS e Automação](./data-office-mcp-token-benchmark.md) | 16 (10 / 6) | 537 | 271.422 | 140.662 | 387 / proxy | [`home-assistant`](../tools/home-assistant.md) (88.301) |
| **Todos os 50 Servidores Avaliados** | **50 (30 / 20)** | **2.453** | **1.070.315** | **522.162** | **387 / pilha** | **`sentry` (90.743)** |

Três descobertas estruturais saltam aos olhos nos números agregados:

- **Dev e Nuvem + SaaS dominam o volume de esquemas:** a Categoria 2 (`507.596` tokens, `47,4%` do total) e a Categoria 4 (`271.422` tokens, `25,4%`) combinam-se com a Categoria 1 (`233.353` tokens, `21,8%`) para gerar **94,6%** de todo o peso inicial de esquemas.
- **A minificação sozinha compra apenas ~51%:** remover prosa e metadados reduz o catálogo de 50 servidores de `1.070.315` para `522.162` tokens (`-51,2%`). Isso ainda deixa mais de meio milhão de tokens de JSON Schema estático—mais de 2,5× uma janela de contexto de 200k.
- **Limites rígidos de cliente disparam muito antes do limite de contexto:** cinco servidores neste estudo ultrapassam sozinhos o **teto de 40 ferramentas do Cursor** por ampla margem ([`premiere-pro`](../tools/premiere-pro.md) com 283, [`linear`](../tools/linear.md) com 198, [`cloudflare`](../tools/cloudflare.md) com 172, [`github`](../tools/github.md) com 158, [`azure`](../tools/azure.md) com 133), e esses mesmos cinco servidores também rompem sozinhos o **limite de 128 funções da OpenAI**.

---

## Linha de Base Real da Estação: 5 Servidores Residentes (99.331 → 387 Tokens/Rodada)

Antes de avaliar todos os 50 servidores individualmente, observe o que acontece em uma única estação real de produção criativa e engenharia executando cinco servidores MCP sempre ativos simultaneamente:

| Servidor MCP | Fonte de dados | Papel no Pipeline | Ferramentas | Tokens Brutos / Rodada | Média / Ferr. | Minificados | Dobrado (`387`) |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: |
| [`davinci-resolve`](../tools/davinci-resolve.md) | Medição local em estação | Linha do tempo NLE, página Color, Media Pool, Deliver | 37 | 39.780 | 1.075 | 3.411 | 387 (-99,0%) |
| [`libtv`](../tools/libtv.md) | Medição local em estação | Canvas generativo de vídeo/imagem e storyboards | 70 | 38.413 | 549 | 23.787 | 387 (-99,0%) |
| [`chrome-devtools`](../tools/chrome-devtools.md) | Medição local em estação | Inspeção ao vivo de navegador e checagens de publicação | 33 | 9.165 | 278 | 6.073 | 387 (-95,8%) |
| [`editroom`](../tools/editroom.md) | Medição local em estação | Montagem de cortes, legendas e auxiliares de áudio | 44 | 8.502 | 193 | 6.792 | 387 (-95,4%) |
| [`gbrain`](../tools/gbrain.md) | Medição local em estação | Base de conhecimento do projeto e memória persistente | 9 | 3.471 | 386 | 3.095 | 387 (-88,9%) |
| **Subtotal de 5 servidores residentes** | **Medição local em estação** | **Pilha sempre ativa na estação** | **193** | **99.331** | **515** | **43.158** | **387 (-99,6%)** |
| *(Opcional)* [`comfy-mcp`](../tools/comfy-mcp.md) | Medição local em estação | Ponte local de fluxos de nós ComfyUI | +39 | ≈ +19.341 | 496 | +3.909 | Incluído em 387 |
| **Pilha expandida de 6 servidores** | **Medição local em estação** | **Estação NLE completa + geração por nós ComfyUI** | **232** | **118.672 (>118k)** | **512** | **47.067** | **387 (-99,7%)** |

*(Nota de telemetria sobre [`comfy-mcp`](../tools/comfy-mcp.md): a linha de base canônica bloqueada é `39` ferramentas ≈ `19.341` tok/rodada; uma sonda `stdio` ao vivo contra o `comfy_mcp` v0.10.0 local mede `39` ferramentas = `17.510` tokens brutos, refletindo pequenos cortes de docstrings na origem preservando a mesma superfície de 39 ferramentas.)*

Sem dobramento preguiçoso, montar esses cinco servidores residentes consome **99.331 tokens de entrada na Rodada 1**—quase metade de uma janela de contexto de 200k tokens—antes de o modelo ler uma única linha de código do usuário ou dado do projeto. Multiplexados pelo `hardfence mcp-diet`, todas as 193 ferramentas de origem ficam atrás de duas ferramentas compactas de microkernel (`mcp_discover` + `mcp_invoke`), cortando a sobrecarga inicial de esquema de **99.331 → 387 tokens/rodada (-99,6%)**.

---

## Tabela Mestra Completa do Benchmark de 50 Ferramentas MCP

A tabela mestra abaixo classifica todos os **50 servidores MCP auditados** do maior para o menor `raw_tokens` inicial por rodada. Cada linha aponta para sua análise dedicada por ferramenta e documenta `folded_tokens` exatos (`387`), `reduction_pct` (comparação de dobra individual), etiquetas de diagnóstico de inchaço, principais definições pesadas e ressalvas críticas de configuração.

| Posição | Servidor (`slug`) | Categoria | Fonte de dados | Ferramentas | Tokens Brutos | Média / Ferr. | Minificados | Dobrado | Redução | Etiquetas de Inchaço | Ferramentas Mais Pesadas (Tok Brutos) e Ressalvas |
| :---: | :--- | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| 1 | [Sentry MCP (`sentry`)](../tools/sentry.md) | Dev e Nuvem | Medição local em estação | 79 | 90.743 | 1.149 | 29.804 | 387 | 99,6% | Texto prolixo, Esquemas profundos, Enums redundantes | `get_issue_details` (5.295); `get_alert_rule` (2.966); `get_issue_activity` (2.304) |
| 2 | [Home Assistant MCP (`home-assistant`)](../tools/home-assistant.md) | Escritório e SaaS | Extração de esquema de repositório público | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6% | Texto prolixo, Esquemas profundos, Enums redundantes | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Padrão `ENABLE_TOOL_SEARCH=false`; modo nativo `=true` mitiga isso.* |
| 3 | [Linear MCP (`linear`)](../tools/linear.md) | Dev e Nuvem | Medição local em estação | 198 | 77.477 | 391 | 29.473 | 387 | 99,5% | Esquemas profundos, Enums redundantes, Proliferação de ferramentas | `linear_searchIssues` (2.098); `linear_updateDocument` (1.134); `linear_createManagedOAuthApplication` (1.016). *`@tacticlaunch/mcp-linear`; `jerhadf/linear-mcp-server` tem 5 ferramentas.* |
| 4 | [CUA Driver MCP (`cua-driver`)](../tools/cua-driver.md) | Dev e Nuvem | Medição local em estação | 63 | 63.122 | 1.002 | 19.211 | 387 | 99,4% | Texto prolixo, Esquemas profundos, Enums redundantes | `get_window_state` (3.995); `start_session` (2.428); `drag` (2.263). *Sonda ao vivo `63.122` tok vs snapshot em cache Antigravity `41.836` tok.* |
| 5 | [Cloudflare MCP (`cloudflare`)](../tools/cloudflare.md) | Dev e Nuvem | Extração de esquema de repositório público | 172 | 55.112 | 320 | 30.560 | 387 | 99,3% | Esquemas profundos, Enums redundantes, Proliferação de ferramentas | `query_worker_observability` (1.997); `get_bots_data` (1.506); `get_http_data` (1.496). *Workers de domínio agregados; novo `cloudflare/mcp` usa fachada Code Mode de 2 ferramentas.* |
| 6 | [Firecrawl MCP (`firecrawl`)](../tools/firecrawl.md) | Dev e Nuvem | Medição local em estação | 39 | 52.954 | 1.358 | 16.174 | 387 | 99,3% | Texto prolixo, Esquemas profundos, Enums redundantes | `jobs_search` (3.562); `firecrawl_search` (3.114); `firecrawl_research_lookup_protein` (2.987) |
| 7 | [Azure MCP (`azure`)](../tools/azure.md) | Dev e Nuvem | Extração de esquema de repositório público | 133 | 48.933 | 368 | 26.976 | 387 | 99,2% | Texto prolixo, Esquemas profundos, Enums redundantes | `azmcp_cloudarchitect_design` (1.397); `azmcp_deploy_architecture_diagram_generate` (1.188). *Extraído `--mode all` (133 cmds); modo `namespace` padrão usa ~32 roteadores.* |
| 8 | [GitHub MCP (`github`)](../tools/github.md) | Dev e Nuvem | Extração de esquema de repositório público | 158 | 48.589 | 308 | 35.342 | 387 | 99,2% | Esquemas profundos, Enums redundantes, Ruído de metadados | `projects_write` (2.125); `custom_properties_write` (1.176); `issue_write` (1.138). *158 ferramentas únicas de 159 snapshots (excluindo 7 `*_output.snap`).* |
| 9 | [Google Drive MCP (`google-drive`)](../tools/google-drive.md) | Escritório e SaaS | Extração de esquema de repositório público | 131 | 42.764 | 326 | 29.624 | 387 | 99,1% | Esquemas profundos, Enums redundantes, Proliferação de ferramentas | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Agrupa Drive, Docs, Sheets, Slides, Calendar e admin.* |
| 10 | [DaVinci Resolve MCP (`davinci-resolve`)](../tools/davinci-resolve.md) | Vídeo e Criação | Medição local em estação | 37 | 39.780 | 1.075 | 3.411 | 387 | 99,0% | Texto prolixo, Ruído de metadados, Proliferação de ferramentas | `timeline` (6.142); `resolve_control` (3.342); `media_analysis` (3.036). *Linha de base de 5 servidores residentes.* |
| 11 | [LibTV MCP (`libtv`)](../tools/libtv.md) | Vídeo e Criação | Medição local em estação | 70 | 38.413 | 549 | 23.787 | 387 | 99,0% | Texto prolixo, Esquemas profundos, Enums redundantes | `ask_followup_questions` (2.049); `export_video` (1.994); `update_node` (1.740). *Linha de base de 5 servidores residentes.* |
| 12 | [Adobe Premiere Pro MCP (`premiere-pro`)](../tools/premiere-pro.md) | Vídeo e Criação | Medição local em estação | 283 | 38.042 | 134 | 29.280 | 387 | 99,0% | Esquemas profundos, Enums redundantes, Ruído de metadados | `build_brand_spot_from_mogrt_and_assets` (1.272); `assemble_product_spot` (1.140). *`PREMIERE_MCP_TOOLSET=full` (283) vs modo padrão de busca de 5 ferramentas (839 tok).* |
| 13 | [MongoDB MCP (`mongodb`)](../tools/mongodb.md) | Banco de Dados | Extração de esquema de repositório público | 49 | 34.827 | 711 | 16.233 | 387 | 98,9% | Texto prolixo, Esquemas profundos, Enums redundantes | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Catálogo de 49 vs 27 principais sem credenciais Atlas.* |
| 14 | [Unity MCP (`unity`)](../tools/unity.md) | Vídeo e Criação | Extração de esquema de repositório público | 50 | 32.856 | 657 | 22.309 | 387 | 98,8% | Texto prolixo, Esquemas profundos, Enums redundantes | `manage_physics` (2.332); `manage_ui` (2.081); `manage_graphics` (1.928) |
| 15 | [Notion MCP (`notion`)](../tools/notion.md) | Escritório e SaaS | Medição local em estação | 24 | 23.921 | 997 | 22.030 | 387 | 98,4% | Esquemas profundos | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 16 | [Jira / Atlassian MCP (`jira`)](../tools/jira.md) | Dev e Nuvem | Medição local em estação | 63 | 22.490 | 357 | 11.249 | 387 | 98,3% | Texto prolixo, Proliferação de ferramentas | `jira_update_issue` (1.210); `jira_get_issue` (1.030); `jira_update_proforma_form_answers` (829). *`mcp-atlassian` com credenciais apenas Jira.* |
| 17 | [Adobe After Effects MCP (`after-effects`)](../tools/after-effects.md) | Vídeo e Criação | Medição local em estação | 57 | 22.250 | 390 | 16.355 | 387 | 98,3% | Texto prolixo, Esquemas profundos, Enums redundantes | `animate-to-audio` (1.634); `animate-from-data` (1.592); `populate-template` (1.355). *`a-y-ibrahim/after-effects-mcp@1.13.0`; fork `Dakkshin` expõe 13 ferramentas.* |
| 18 | [ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md) | Vídeo e Criação | Medição local em estação | 39 | 19.341 | 496 | 3.909 | 387 | 98,0% | Texto prolixo, Esquemas profundos, Ruído de metadados | `search_templates` (867); `nodes` (770); `set_workflow_slot` (719). *Linha de base canônica 19.341 tok; sonda v0.10.0 local 17.510 tok.* |
| 19 | [GitLab MCP (`gitlab`)](../tools/gitlab.md) | Dev e Nuvem | Medição local em estação | 40 | 14.601 | 365 | 11.068 | 387 | 97,3% | Esquemas profundos, Enums redundantes, Proliferação de ferramentas | `create_merge_request_thread` (1.713); `list_issues` (903); `list_merge_requests` (844). *Padrão 40 principais; conjuntos opcionais expandem para 288.* |
| 20 | [Gmail MCP (`gmail`)](../tools/gmail.md) | Escritório e SaaS | Extração de esquema de repositório público | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3% | Texto prolixo, Esquemas profundos | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 21 | [Feishu / Lark MCP (`feishu-lark`)](../tools/feishu-lark.md) | Escritório e SaaS | Medição local em estação | 19 | 14.153 | 745 | 6.190 | 387 | 97,3% | Esquemas profundos, Enums redundantes, Ruído de metadados | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Padrão 19; `-t preset.all` expõe 100+ ferramentas.* |
| 22 | [Confluence MCP (`confluence`)](../tools/confluence.md) | Escritório e SaaS | Medição local em estação | 35 | 13.784 | 394 | 6.345 | 387 | 97,2% | Texto prolixo, Proliferação de ferramentas | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`mcp-atlassian` apenas com credenciais Confluence.* |
| 23 | [n8n MCP (`n8n`)](../tools/n8n.md) | Escritório e SaaS | Extração de esquema de repositório público | 29 | 13.530 | 467 | 8.989 | 387 | 97,1% | Texto prolixo, Esquemas profundos, Enums redundantes | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 24 | [HubSpot MCP (`hubspot`)](../tools/hubspot.md) | Escritório e SaaS | Medição local em estação | 21 | 11.753 | 560 | 5.037 | 387 | 96,7% | Texto prolixo, Esquemas profundos, Enums redundantes | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 25 | [Unreal Engine MCP (`unreal-engine`)](../tools/unreal-engine.md) | Vídeo e Criação | Extração de esquema de repositório público | 43 | 11.588 | 269 | 6.193 | 387 | 96,7% | Texto prolixo, Proliferação de ferramentas | `set_blueprint_variable_properties` (1.888); `add_node` (1.277); `set_node_property` (1.209) |
| 26 | [Supabase MCP (`supabase`)](../tools/supabase.md) | Banco de Dados | Medição local em estação | 37 | 10.500 | 284 | 5.215 | 387 | 96,3% | Texto prolixo, Esquemas profundos, Enums redundantes | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 27 | [WordPress MCP (`wordpress`)](../tools/wordpress.md) | Escritório e SaaS | Extração de esquema de repositório público | 73 | 10.384 | 142 | 8.623 | 387 | 96,3% | Enums redundantes, Proliferação de ferramentas | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` vs `WordPress/mcp-adapter` oficial de 3 meta-ferramentas.* |
| 28 | [Final Cut Pro MCP (`final-cut-pro`)](../tools/final-cut-pro.md) | Vídeo e Criação | Medição local em estação | 15 | 9.171 | 611 | 6.762 | 387 | 95,8% | Texto prolixo, Enums redundantes | `edit` (4.798); `inspect` (587); `gen` (386) |
| 29 | [Chrome DevTools MCP (`chrome-devtools`)](../tools/chrome-devtools.md) | Dev e Nuvem | Medição local em estação | 33 | 9.165 | 278 | 6.073 | 387 | 95,8% | Texto prolixo, Esquemas profundos, Enums redundantes | `emulate` (712); `get_css_styles` (602); `set_logpoints` (587). *Linha de base de 5 servidores residentes.* |
| 30 | [EditRoom MCP (`editroom`)](../tools/editroom.md) | Vídeo e Criação | Medição local em estação | 44 | 8.502 | 193 | 6.792 | 387 | 95,4% | Texto prolixo, Esquemas profundos, Proliferação de ferramentas | `set_transform` (1.109); `set_effects` (727); `export` (520). *Linha de base de 5 servidores residentes.* |
| 31 | [Redis MCP (`redis`)](../tools/redis.md) | Banco de Dados | Extração de esquema de repositório público | 54 | 8.328 | 154 | 4.262 | 387 | 95,4% | Texto prolixo, Esquemas profundos, Proliferação de ferramentas | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 32 | [Shopify Dev MCP (`shopify`)](../tools/shopify.md) | Escritório e SaaS | Medição local em estação | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8% | Texto prolixo, Esquemas profundos, Enums redundantes | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Maior média por ferramenta (1.492 tok) entre todos os 50 servidores.* |
| 33 | [Salesforce MCP (`salesforce`)](../tools/salesforce.md) | Escritório e SaaS | Medição local em estação | 15 | 7.351 | 490 | 3.685 | 387 | 94,7% | Texto prolixo, Esquemas profundos, Enums redundantes | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 34 | [Kubernetes MCP (`kubernetes`)](../tools/kubernetes.md) | Dev e Nuvem | Extração de esquema de repositório público | 23 | 7.094 | 308 | 3.818 | 387 | 94,5% | Texto prolixo | `resources_list` (704); `pods_top` (545); `pods_list_in_namespace` (521). *Padrão `core`+`config` (23); grupos opcionais somam 43+ ferramentas.* |
| 35 | [Jianying / CapCut MCP (`jianying-capcut`)](../tools/jianying-capcut.md) | Vídeo e Criação | Extração de esquema de repositório público | 20 | 6.718 | 336 | 2.347 | 387 | 94,2% | Texto prolixo, Esquemas profundos | `add_text_segment` (1.434); `add_video_segment` (937); `add_video_keyframe` (522) |
| 36 | [Stripe MCP (`stripe`)](../tools/stripe.md) | Escritório e SaaS | Medição local em estação | 22 | 6.357 | 289 | 3.031 | 387 | 93,9% | Texto prolixo, Esquemas profundos, Enums redundantes | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` migrou para endpoint hospedado.* |
| 37 | [Playwright MCP (`playwright`)](../tools/playwright.md) | Dev e Nuvem | Medição local em estação | 25 | 6.049 | 242 | 3.782 | 387 | 93,6% | Esquemas profundos, Ruído de metadados, Proliferação de ferramentas | `browser_take_screenshot` (476); `browser_emulate_media` (369); `browser_fill_form` (350) |
| 38 | [Filesystem MCP (`filesystem`)](../tools/filesystem.md) | Dev e Nuvem | Medição local em estação | 16 | 5.769 | 361 | 1.863 | 387 | 93,3% | Texto prolixo, Esquemas profundos, Ruído de metadados | `edit_file` (611); `directory_tree` (517); `search_files` (499) |
| 39 | [Slack MCP (`slack`)](../tools/slack.md) | Escritório e SaaS | Extração de esquema de repositório público | 22 | 5.744 | 261 | 3.693 | 387 | 93,3% | Texto prolixo | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 40 | [Airtable MCP (`airtable`)](../tools/airtable.md) | Escritório e SaaS | Medição local em estação | 16 | 5.569 | 348 | 2.541 | 387 | 93,1% | Esquemas profundos, Ruído de metadados | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 41 | [Blender MCP (`blender`)](../tools/blender.md) | Vídeo e Criação | Medição local em estação | 26 | 5.551 | 214 | 1.982 | 387 | 93,0% | Texto prolixo, Enums redundantes, Ruído de metadados | `get_python_api_docs` (806); `search_manual_docs` (481); `search_api_docs` (480) |
| 42 | [GBrain MCP (`gbrain`)](../tools/gbrain.md) | Escritório e SaaS | Medição local em estação | 9 | 3.471 | 386 | 3.095 | 387 | 88,9% | Esquemas profundos | `remember` (736); `context_pack` (632); `recall` (613). *Linha de base de 5 servidores residentes.* |
| 43 | [Docker MCP (`docker`)](../tools/docker.md) | Dev e Nuvem | Extração de esquema de repositório público | 19 | 3.232 | 170 | 3.151 | 387 | 88,0% | Esquemas profundos | `recreate_container` (544); `run_container` (511); `create_container` (495) |
| 44 | [Obsidian MCP (`obsidian`)](../tools/obsidian.md) | Escritório e SaaS | Medição local em estação | 15 | 2.714 | 181 | 1.789 | 387 | 85,7% | Texto prolixo | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| 45 | [AWS MCP (`aws`)](../tools/aws.md) | Dev e Nuvem | Extração de esquema de repositório público | 3 | 2.266 | 755 | 331 | 387 | 82,9% | Texto prolixo, Esquemas profundos | `suggest_aws_commands` (935); `call_aws` (907); `get_execution_plan` (424). *`aws-api-mcp-server`; `aws-iac` soma 8 ferramentas (4.770 tok) e `ccapi` soma 14.* |
| 46 | [BigQuery MCP (`bigquery`)](../tools/bigquery.md) | Banco de Dados | Extração de esquema de repositório público | 9 | 1.964 | 218 | 1.529 | 387 | 80,3% | Compacto | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 47 | [PostgreSQL MCP (`postgresql`)](../tools/postgresql.md) | Banco de Dados | Extração de esquema de repositório público | 8 | 1.286 | 161 | 899 | 387 | 69,9% | Compacto | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp` vs servidor arquivado de 1 ferramenta (42 tok).* |
| 48 | [Figma MCP (`figma`)](../tools/figma.md) | Vídeo e Criação | Medição local em estação | 2 | 1.141 | 570 | 541 | 387 | 66,1% | Esquemas profundos | `download_figma_images` (803); `get_figma_data` (338) |
| 49 | [SQLite MCP (`sqlite`)](../tools/sqlite.md) | Banco de Dados | Medição local em estação | 8 | 962 | 120 | 742 | 387 | 59,8% | Ruído de metadados | `update_records` (179); `read_records` (152); `delete_records` (135). *Medido `jparkerweb/mcp-sqlite`; pacote Python oficial falha em Python 3.14 / `mcp` 2.x.* |
| 50 | [MySQL MCP (`mysql`)](../tools/mysql.md) | Banco de Dados | Extração de esquema de repositório público | 1 | 77 | 77 | 77 | 387 | **-402,6%** | Compacto | `mysql_query` (77). *Dobramento isolado gera sobrecusto (77 < 387); só dobre em pilha multi-servidor. Contraste com `googleapis/mcp-toolbox` MySQL (11 ferramentas).* |

---

## Por Que Contas de Tokens Explodem: Camada 1 (`tools/list`) vs. Camada 2 (`tools/call`)

Analisar de perto a distribuição de 50 servidores expõe uma distinção crucial de engenharia: **resolver esquemas iniciais não resolve automaticamente cargas em tempo de execução**, e vice-versa.

### Camada 1: Imposto Inicial de Esquema e Por Que o Prompt Caching Falha em Salvar Você

Todo cliente MCP registra as definições de `tools/list` no prefixo imutável de sistema. Dois exemplos extremos mostram o quão rápido esse imposto se acumula:

- **[`sentry`](../tools/sentry.md) (79 ferramentas, 90.743 tokens):** uma única definição de ferramenta (`get_issue_details`) consome **5.295 tokens** sozinha porque incorpora instruções Markdown exaustivas, enums aninhados de filtros e regras de resolução de organização/projeto.
- **[`home-assistant`](../tools/home-assistant.md) (87 ferramentas, 88.301 tokens):** com `ENABLE_TOOL_SEARCH=false` (seu padrão), apenas cinco ferramentas administrativas (`ha_manage_backup`, `ha_manage_app`, `ha_get_logs`, `ha_get_integration`, `ha_set_integration`) queimam **16.699 tokens** antes mesmo de um comando de automação residencial rodar.

Muitas equipes presumem que o **Prompt Caching** da Anthropic ou OpenAI reduz isso a ruído de arredondamento. Em fluxos reais, o cache de prefixo quebra em quatro linhas de falha comuns:

1. **Expirações de TTL de 5 minutos:** ler uma revisão de código, esperar uma renderização ProRes no DaVinci ou acompanhar um build de CI expira o cache, transformando o próximo prompt de uma linha em uma escrita completa sem cache sobre 50k–100k tokens de esquema.
2. **Dispersão de subagentes e workers paralelos:** cada subagente criado ou execução headless de CLI paga os custos de prefixo frio de forma independente.
3. **Reinícios de servidor e reordenação de ferramentas:** reconectar um servidor MCP que caiu ou alternar uma flag de ambiente altera o hash do prefixo de sistema e força uma reconstrução total de cache.
4. **Diluição de atenção e limites rígidos:** mesmo em um acerto de cache, 150–280 esquemas dentro da janela ativa degradam a precisão de seleção de ferramentas e rompem as barreiras de 40 ferramentas do Cursor ou 128 funções da OpenAI.

No extremo oposto do espectro está **[`mysql`](../tools/mysql.md)** (`benborla/mcp-server-mysql`): uma única ferramenta `mysql_query` custando apenas **77 tokens**. Envolver um servidor de 77 tokens em um proxy isolado de `387` tokens produz uma **economia negativa de -402,6%**—um limite importante de equilíbrio. O dobramento preguiçoso isolado só compensa quando um servidor ultrapassa ~`400+` tokens de esquema (ou quando múltiplos servidores pequenos são agregados atrás de um proxy compartilhado de `387` tokens).

### Camada 2: Bola de Neve de Respostas em Execução (`tools/call`)

Assim que uma ferramenta executa, começa a **Camada 2**. Chamar `github` para listar pull requests, `sentry` para despejar um evento de erro, `google-drive` para ler células de planilha ou `davinci-resolve` para listar clipes de linha do tempo injeta kilobytes de matrizes JSON repetitivas na transcrição da conversa. Ao contrário de logs de shell que rolam para fora da janela, toda saída de `tools/call` permanece no histórico de mensagens e é **retransmitida em cada rodada seguinte** até ocorrer compactação de contexto.

---

## Comparação Justa de 6 Soluções de Redução de Tokens MCP

Nenhuma arquitetura única resolve todas as restrições entre transportes, clientes, segurança e compressão de payloads na Camada 2. Abaixo está uma comparação verificada de engenharia entre todas as seis abordagens líderes.

| Solução | Alvo Principal | Transporte e Clientes | Mecanismo e Interface | Economia Verificada | Execução / Licença | Limitações Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API gerenciada e Claude Code | Marca ferramentas/`mcp_toolset` com `defer_loading: true`; regex (`tool_search_tool_regex_20251119`) ou BM25 (`tool_search_tool_bm25_20251119`) | **~85%** de redução inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | API nativa no servidor (Proprietário) | Preso à API da Claude e ao Claude Code; não transfere para Cursor/Codex/Antigravity; sem compressão de respostas na Camada 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional Camada 2 | `stdio`, `streamable-http`, `sse`, OAuth; qualquer cliente MCP | Fachada `get_tool_schema` + `invoke_tool` com compressão `low`/`medium`/`high`/`max` + `--shrinkfit` (>20k caracteres) | **70%–97%** de redução inicial no esquema | Núcleo Rust compilado + Python (`mcp-compressor==0.40.3`) / bindings TS (Apache-2.0) | Depende de binários nativos compilados; sem autópsia offline de faturamento por replay de sessão ou forense de colapso de cache. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Daemon Go local com BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`/`write`/`destructive`) + quarentena TPA e SARIF | Alta redução inicial via BM25; contorna tetos 40/128 | Binário Go compilado + Web UI / bandeja macOS (MIT) | Ciclo de daemon + aprovação de quarentena adicionam peso para setups locais individuais; sem compressão JSON sem perdas na Camada 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** ([docs](https://docs.metamcp.com)) | Camada 1: Isolamento de Servidores | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Gateway Web GUI agrupando servidores em Namespaces e Workspaces (`ServerName__toolName`) + alternâncias por ferramenta | Depende da granularidade de divisão dos *workspaces* | Docker Compose + Node.js + banco de suporte (MIT) | Sem dobramento automático BM25 por rodada dentro de um *workspace* ativo; pegada pesada de infra; README cita atrasos de manutenção. |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas | Proxy transparente `stdio`; qualquer cliente `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas (`terse-mcp==0.52.2`) | **59,1%** em cargas da API GitHub; **40%–80%+** JSON prolixo; **22,6%** custo MCP (0,71% sessão completa) | Pacote Python `terse-mcp` (MIT) | Não dobra esquemas `tools/list` (imposto frio da Camada 1 permanece 100% intacto); adiciona guia inicial de formato; deve empilhar com compactador de Camada 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `16KB` + Forense | Apenas `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/rodada, `<0,2ms` Okapi BM25 `k1=1.5, b=0.75`, minificador por profundidade, teto `16KB`) + `token-autopsy` + 3 hooks | **99,6%** na pilha de 5 servidores (`99.331 → 387`); **98,62%** na demo de 93 ferramentas (`28.050 → 387`) | Python `>=3.11` stdlib puro, 0 deps, zero rede por AST (MIT; PyPI `hardfence v1.1.3`) | Apenas `stdio` hoje (sem Web GUI, sem proxy remoto HTTP/OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de recodificação JSON sem perdas. |

### Compromissos Arquiteturais Que Valem Destaque

- **Se você quer zero middleware local no Claude:** `defer_loading` da Anthropic é a opção nativa mais limpa e preserva fronteiras de cache de prefixo diretamente—embora sua redução de **~85%** fique atrás do dobramento de **99%+** do `mcp-diet` em pilhas gigantes multi-servidor e deixe de funcionar no instante em que você alterna para Cursor ou Codex.
- **Se você precisa de Streamable HTTP remoto ou OAuth:** Atlassian Labs [`mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) (`--shrinkfit` incluído) e [`mcpproxy-go`](https://docs.mcpproxy.app/) cobrem transportes remotos que `hardfence` e `terse` excluem deliberadamente de sua superfície estritamente `stdio`.
- **Se você quer quarentena de segurança para servidores comunitários não confiáveis:** [`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go) combina descoberta BM25 com quarentena contra *Tool Poisoning Attack* (TPA) e varreduras SARIF opcionais com Snyk/Semgrep/Trivy, enquanto o `hardfence` foca em hooks locais `egress-shield`, `atomic-edit-guard` e `slop-gate`.
- **Se cargas da Camada 2 dominam suas faturas:** empilhe [`terse`](https://github.com/inth3shadows/terse) abaixo de um compactador de Camada 1 (`mcp-diet`, `mcp-compressor` ou `defer_loading`). Como aponta a própria telemetria do Terse, a compressão na Camada 2 corta tokens de resultado MCP em `22,6%` (`59,1%` em listas do GitHub), traduzindo-se em `0,71%` do total da conta no Claude Code quando rodadas em cache já dominam—prova de que é preciso auditar *onde* sua sessão realmente gasta tokens antes de otimizar às cegas.

---

## Roteiro de Auditoria CLI em 60 Segundos e Matriz de Decisão

Antes de instalar qualquer proxy, meça sua configuração local exata offline sem chamadas de rede:

```bash
# 1. Medir o peso ativo de esquemas MCP por servidor e por ferramenta (somente leitura, offline)
uvx hardfence mcp-audit

# 2. Atribuir 7 dias de gasto histórico de sessão (reenvio de esquema vs colapso de cache vs respostas)
uvx hardfence autopsy --days 7
```

Use dois limiares empíricos concretos ao ler a saída do `mcp-audit`:
- **Limiar de servidor único (`>5.000 tok/rodada`):** todo servidor classificado de `#1` ([`sentry`](../tools/sentry.md), 90.743) até `#41` ([`blender`](../tools/blender.md), 5.551) ultrapassa `5.000` tokens na Rodada 1 e se beneficia imediatamente de dobramento sob demanda.
- **Limiar de pilha (`>15.000 tok/rodada` ou `>40 ferramentas`):** mesmo servidores compactos como [`postgresql`](../tools/postgresql.md) (`1.286`), [`sqlite`](../tools/sqlite.md) (`962`) e [`mysql`](../tools/mysql.md) (`77`) pertencem atrás de um proxy multiplexado compartilhado de `387` tokens quando empilhados ao lado de pontes pesadas de SaaS ou nuvem—ao passo que dobrar [`mysql`](../tools/mysql.md) *sozinho* perde tokens (`-402,6%`).

### Matriz de Decisão por Cenário

| Sua Restrição Operacional | Arquitetura Recomendada | Por Que se Encaixa |
| :--- | :--- | :--- |
| Pilha exclusiva em Claude Code / Anthropic Messages API | **Anthropic Tool Search (`defer_loading: true`)** | Redução nativa de ~85% com zero processos proxy |
| Servidores remotos Streamable HTTP / SSE / OAuth em múltiplos IDEs | **Atlassian Labs `mcp-compressor`** | Núcleo Rust, `stdio` + HTTP + OAuth + `--shrinkfit` |
| MCPs de terceiros não confiáveis exigindo quarentena TPA e SARIF | **`mcpproxy-go`** | Daemon Go + BM25 + quarentena contra *Tool Poisoning Attack* |
| Alternância de *workspaces* multi-equipe com painel no navegador | **MetaMCP** | Web GUI visual para Namespaces e Workspaces isolados |
| Grandes matrizes JSON repetitivas (`github`, `sentry`, timelines) após dobrar Camada 1 | **Terse** (empilhado sob compactador de Camada 1) | `__terse_dict__`/`__terse_table__` sem perdas (59,1% no GitHub) |
| Pilha local `stdio` sem dependências / isolada + forense de sessão | **`hardfence` (`mcp-diet` + `token-autopsy`)** | 0 deps externas, teto de `387` tok/rodada, barreira `16KB`, `autopsy` |

---

## Perguntas Frequentes (FAQ)

### 1. Quantos tokens 50 servidores MCP populares consomem se montados juntos?
Nos 50 servidores MCP auditados neste conjunto de dados (`30` medições locais em estação e `20` extrações de repositórios públicos fixados), o catálogo combinado expõe **2.453 ferramentas de origem** totalizando **1.070.315 tokens brutos de esquema por rodada** (**522.162 tokens** mesmo após minificação estrutural JSON). Dobrá-los atrás de um proxy BM25 sob demanda (`hardfence mcp-diet`) colapsa a superfície inicial para **387 tokens/rodada**.

### 2. Por que `mysql` exibiu redução de `-402,6%` quando dobrado isoladamente?
Porque `benborla/mcp-server-mysql` expõe uma única ferramenta `mysql_query` pesando apenas **77 tokens**. Qualquer proxy de descoberta de duas ferramentas (`mcp_discover` + `mcp_invoke`) carrega uma pegada fixa de microkernel (`387` tokens no `hardfence mcp-diet`). Dobrar um servidor de `77` tokens isoladamente adiciona `310` tokens de sobrecusto (`-402,6%`). Proxies sob demanda só produzem economia líquida quando a soma dos esquemas de origem excede `387` tokens—idealmente `>1.000–5.000+` tokens ou em pilhas multi-servidor.

### 3. A minificação JSON resolve o inchaço de esquemas MCP sem descoberta sob demanda?
Não. Em todos os 50 servidores, a minificação estrutural agressiva (`minify_tool_schema()`) corta os esquemas brutos de `1.070.315` para `522.162` tokens (`-51,2%`), e em APIs de alta densidade como [`notion`](../tools/notion.md) (`23.921 → 22.030`) ou [`docker`](../tools/docker.md) (`3.232 → 3.151`), as estruturas de parâmetros deixam pouco texto descritivo para cortar. Você ainda atinge o limite de 40 ferramentas do Cursor e o limite de 128 funções da OpenAI salvo se recuperar os esquemas sob demanda.

### 4. Qual categoria de MCP queima mais tokens por rodada?
**Navegador, Dev e Infraestrutura em Nuvem** é a maior categoria isolada em nossa auditoria de 50 servidores, totalizando **507.596 tokens brutos/rodada** em 15 servidores (`1.064` ferramentas)—quase metade (`47,4%`) de todo o conjunto de dados, liderada por [`sentry`](../tools/sentry.md) (`90.743`), [`linear`](../tools/linear.md) (`77.477`) e [`cua-driver`](../tools/cua-driver.md) (`63.122`). Confira o detalhamento completo no [Benchmark MCP de Navegador, Dev e Nuvem](./dev-cloud-mcp-token-benchmark.md).

### 5. Como posso reproduzir esses números no meu próprio `.mcp.json` com segurança?
Execute `uvx hardfence mcp-audit` no seu terminal. Ele inspeciona servidores `stdio` locais configurados em modo somente leitura usando módulos da biblioteca padrão do Python `>=3.11` com zero chamadas de rede externas (`arena/verify_all.py` impõe zero importações de rede via verificação AST), e então execute `uvx hardfence autopsy --days 7` para ver se o reenvio de esquemas, colapsos de cache ou respostas `tools/call` dominam seu gasto real.

---

## Navegação e Análises por Categoria

- **Comparativos por Categoria:** [Benchmark MCP de Vídeo e Criação (12 Ferramentas)](./video-mcp-token-benchmark.md) · [Benchmark MCP de Navegador, Dev e Nuvem (15 Ferramentas)](./dev-cloud-mcp-token-benchmark.md) · [Benchmark MCP de Bancos de Dados e Escritório/SaaS (23 Ferramentas)](./data-office-mcp-token-benchmark.md)
- **Índice de Benchmarks:** [Índice em Português](../index.md) · [English Benchmark Index](../../en/roundups/50-mcp-token-benchmark.md) · [简体中文总表](../../zh-CN/roundups/50-mcp-token-benchmark.md)
