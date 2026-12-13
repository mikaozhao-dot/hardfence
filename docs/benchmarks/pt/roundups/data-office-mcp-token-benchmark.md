[English](../../en/roundups/data-office-mcp-token-benchmark.md) | [简体中文](../../zh-CN/roundups/data-office-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark MCP de Bancos de Dados, Conhecimento e Escritório/SaaS (23 Servidores): 703 Ferramentas, 329.366 Tokens/Rodada e 6 Soluções de Otimização Comparadas

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


Conectores de banco de dados e integrações de escritório/SaaS formam a espinha dorsal silenciosa dos agentes de IA corporativos—e expõem a maior **amplitude de densidade de tokens** de todo o ecossistema Model Context Protocol (MCP). Nos **23 servidores das Categorias 3 e 4** auditados em nosso [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), a pegada total alcança **703 ferramentas de origem** e **329.366 tokens brutos de esquema por rodada** (**169.619 tokens** após minificação):

- **Categoria 3 — Bancos de Dados e Data Warehouses (7 servidores):** **166 ferramentas**, **57.944 tokens brutos/rodada** (**28.957 minificados**), indo desde um wrapper [`mysql`](../tools/mysql.md) de 1 ferramenta e `77` tokens até o [`mongodb`](../tools/mongodb.md) com `34.827` tokens.
- **Categoria 4 — Escritório, Conhecimento, SaaS e Automação (16 servidores):** **537 ferramentas**, **271.422 tokens brutos/rodada** (**140.662 minificados**), indo desde [`obsidian`](../tools/obsidian.md) (`2.714` tok) e [`gbrain`](../tools/gbrain.md) (`9` ferramentas, `3.471` tok) até [`home-assistant`](../tools/home-assistant.md) (`88.301` tok) e [`google-drive`](../tools/google-drive.md) (`42.764` tok).

Essa dispersão extrema—mais de **1.146×** entre o servidor mais leve (`77` tokens) e o mais pesado (`88.301` tokens) deste comparativo—prova por que regras genéricas às cegas falham, e por que medir pesos exatos de esquema antes de implantar um proxy evita encapsulamentos de ROI negativo.

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais (incluindo o caso-limite em que dobrar isoladamente `mysql` de `77` tokens gera sobrecusto de `-402,6%`) e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

---

## Metodologia e Fonte de dados

Todas as contagens foram calculadas de maneira determinística com `estimate_tokens()` do `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`). Entre esses 23 servidores:
- **12 servidores (`Medição local em estação` / `local_measured`):** medidos diretamente em uma estação de trabalho macOS via sondas `stdio` ao vivo (`mcp_probe.probe_server`) ou caches locais MCP do Antigravity (`2` servidores de banco de dados + `10` servidores de escritório/SaaS; prefixos de diretório local omitidos para higiene).
- **11 servidores (`Extração de esquema de repositório público` / `public_repo_extracted`):** extraídos diretamente de commits fixados em repositórios públicos do GitHub ou pacotes npm publicados (`5` servidores de banco de dados + `6` servidores de escritório/SaaS).

Observe que [`gbrain`](../tools/gbrain.md) (`9` ferramentas = `3.471` tok/rodada) também faz parte da **linha de base fixa de 5 servidores residentes da estação** (`davinci-resolve` 37/39.780, `libtv` 70/38.413, `chrome-devtools` 33/9.165, `editroom` 44/8.502, `gbrain` 9/3.471 → **`193` ferramentas = `99.331` tok/rodada → `387` tok/rodada `-99,6%`**; e somando o pacote de 6 servidores com `comfy-mcp` `39` ferramentas ≈ `19.341` tok/rodada—telemetria ao vivo v0.10.0 em `17.510` tok—atinge-se `232` ferramentas / `118.672` tok/rodada).

---

## Categoria 3: Benchmark MCP de Bancos de Dados e Data Warehouses (7 Servidores)

| Posição | Servidor (`slug`) | Fonte de dados | Ferramentas | Tokens Brutos | Média / Ferr. | Minificados | Dobrado | Redução | Ferramentas Mais Pesadas (Tokens Brutos) e Ressalvas |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`mongodb`](../tools/mongodb.md) | Extração de esquema de repositório público | 49 | 34.827 | 711 | 16.233 | 387 | 98,9% | `atlas-streams-build` (5.495); `export` (3.590); `explain` (3.578). *Catálogo completo de 49; 27 principais sem credenciais Atlas.* |
| 2 | [`supabase`](../tools/supabase.md) | Medição local em estação | 37 | 10.500 | 284 | 5.215 | 387 | 96,3% | `create_notebook` (1.414); `query_logs` (808); `run_notebook` (712) |
| 3 | [`redis`](../tools/redis.md) | Extração de esquema de repositório público | 54 | 8.328 | 154 | 4.262 | 387 | 95,4% | `scan_keys` (530); `hybrid_search` (518); `create_vector_index_hash` (351) |
| 4 | [`bigquery`](../tools/bigquery.md) | Extração de esquema de repositório público | 9 | 1.964 | 218 | 1.529 | 387 | 80,3% | `analyze_contribution` (544); `search_catalog` (305); `ask_data_insights` (217) |
| 5 | [`postgresql`](../tools/postgresql.md) | Extração de esquema de repositório público | 8 | 1.286 | 161 | 899 | 387 | 69,9% | `explain_query` (351); `analyze_db_health` (238); `get_top_queries` (159). *`crystaldba/postgres-mcp`; versão arquivada de 1 ferramenta mede 42 tok.* |
| 6 | [`sqlite`](../tools/sqlite.md) | Medição local em estação | 8 | 962 | 120 | 742 | 387 | 59,8% | `update_records` (179); `read_records` (152); `delete_records` (135). *`jparkerweb/mcp-sqlite`; pacote Python oficial falha em Python 3.14 / `mcp` 2.x.* |
| 7 | [`mysql`](../tools/mysql.md) | Extração de esquema de repositório público | 1 | 77 | 77 | 77 | 387 | **-402,6%** | `mysql_query` (77). *Veja ressalva de ponto de equilíbrio abaixo.* |
| **—** | **Subtotal Cat 3** | **2 Locais / 5 Repo** | **166** | **57.944** | **349** | **28.957** | **387 / proxy** | **—** | **`mongodb` sozinho = 60,1% de todos os tokens de esquema de banco** |

### Ressalva Honesta de Equilíbrio: Por Que `mysql` Exibe `-402,6%` Quando Dobrado Sozinho

Observe com atenção a linha `#7` ([`mysql`](../tools/mysql.md), `benborla/mcp-server-mysql`): ele expõe apenas uma única ferramenta `mysql_query` consumindo somente **77 tokens brutos**. Todo proxy de descoberta preguiçosa carrega uma pegada fixa de microkernel (`387` tokens para `mcp_discover` + `mcp_invoke` no `hardfence mcp-diet`). Envolver um servidor de 77 tokens atrás de um proxy dedicado de 387 tokens aumenta a sobrecarga inicial em **+310 tokens (`-402,6%`)**.

Duas regras práticas decorrem dessa medição:
1. **Não envolva um servidor SQL de ferramenta única isoladamente.** Deixe `benborla/mcp-server-mysql` (`77` tok) ou o servidor Postgres arquivado de 1 ferramenta da Anthropic (`42` tok) sem proxy se for o único servidor ativo—ou agrupe-o em uma **pilha multiplexada multi-servidor** onde o proxy de `387` tokens já esteja amortizado por vizinhos pesados.
2. **Atenção a pacotes SQL multi-ferramentas:** Em contrapartida, o `mysql.yaml` de `googleapis/mcp-toolbox` define **11 ferramentas MySQL tipadas** (`execute_sql`, `list_tables`, etc.), e plataformas completas de banco de dados como [`mongodb`](../tools/mongodb.md) (`34.827` tok) ou [`supabase`](../tools/supabase.md) (`10.500` tok) ultrapassam o ponto de equilíbrio do proxy por `27×–90×`.

---

## Categoria 4: Benchmark MCP de Escritório, Conhecimento, SaaS e Automação (16 Servidores)

| Posição | Servidor (`slug`) | Fonte de dados | Ferramentas | Tokens Brutos | Média / Ferr. | Minificados | Dobrado | Redução | Ferramentas Mais Pesadas (Tokens Brutos) e Ressalvas |
| :---: | :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| 1 | [`home-assistant`](../tools/home-assistant.md) | Extração de esquema de repositório público | 87 | 88.301 | 1.015 | 30.336 | 387 | 99,6% | `ha_manage_backup` (4.208); `ha_manage_app` (3.585); `ha_get_logs` (3.146). *Padrão `ENABLE_TOOL_SEARCH=false`; definir `=true` ativa `/catalog/search`.* |
| 2 | [`google-drive`](../tools/google-drive.md) | Extração de esquema de repositório público | 131 | 42.764 | 326 | 29.624 | 387 | 99,1% | `applyParagraphStyle` (1.863); `formatGoogleDocParagraph` (1.793); `styleDocTable` (1.433). *Agrupa Drive, Docs, Sheets, Slides, Calendar e admin.* |
| 3 | [`notion`](../tools/notion.md) | Medição local em estação | 24 | 23.921 | 997 | 22.030 | 387 | 98,4% | `API-update-page-markdown` (1.794); `API-post-search` (1.459); `API-patch-page` (1.215) |
| 4 | [`gmail`](../tools/gmail.md) | Extração de esquema de repositório público | 14 | 14.167 | 1.012 | 3.890 | 387 | 97,3% | `draft_gmail_message` (3.899); `send_gmail_message` (3.601); `get_gmail_message_content` (1.395) |
| 5 | [`feishu-lark`](../tools/feishu-lark.md) | Medição local em estação | 19 | 14.153 | 745 | 6.190 | 387 | 97,3% | `im_v1_chat_create` (2.299); `bitable_v1_appTable_create` (2.142); `im_v1_message_create` (1.262). *Padrão 19; `-t preset.all` expõe 100+ ferramentas.* |
| 6 | [`confluence`](../tools/confluence.md) | Medição local em estação | 35 | 13.784 | 394 | 6.345 | 387 | 97,2% | `confluence_create_page` (844); `confluence_update_page` (818); `confluence_upload_attachment` (785). *`sooperset/mcp-atlassian` apenas Confluence.* |
| 7 | [`n8n`](../tools/n8n.md) | Extração de esquema de repositório público | 29 | 13.530 | 467 | 8.989 | 387 | 97,1% | `n8n_test_workflow` (995); `n8n_manage_datatable` (987); `n8n_workflow_versions` (846) |
| 8 | [`hubspot`](../tools/hubspot.md) | Medição local em estação | 21 | 11.753 | 560 | 5.037 | 387 | 96,7% | `hubspot-search-objects` (1.252); `hubspot-create-property` (1.180); `hubspot-update-property` (918) |
| 9 | [`wordpress`](../tools/wordpress.md) | Extração de esquema de repositório público | 73 | 10.384 | 142 | 8.623 | 387 | 96,3% | `wp_create_post` (592); `wp_update_post` (581); `wp_list_posts` (456). *`docdyhr/mcp-wordpress` (73) vs `WordPress/mcp-adapter` oficial (3 meta-ferramentas).* |
| 10 | [`shopify`](../tools/shopify.md) | Medição local em estação | 5 | 7.459 | 1.492 | 1.764 | 387 | 94,8% | `learn_shopify_api` (4.209); `validate` (1.167); `feedback` (1.006). *Maior média por ferramenta (1.492 tok) entre todos os 50 servidores.* |
| 11 | [`salesforce`](../tools/salesforce.md) | Medição local em estação | 15 | 7.351 | 490 | 3.685 | 387 | 94,7% | `salesforce_aggregate_query` (899); `salesforce_search_all` (836); `salesforce_manage_field` (799) |
| 12 | [`stripe`](../tools/stripe.md) | Medição local em estação | 22 | 6.357 | 289 | 3.031 | 387 | 93,9% | `create_coupon` (602); `update_subscription` (599); `update_dispute` (570). *`@stripe/mcp@0.2.5 --tools=all`; `0.3.x` migrou para `mcp.stripe.com`.* |
| 13 | [`slack`](../tools/slack.md) | Extração de esquema de repositório público | 22 | 5.744 | 261 | 3.693 | 387 | 93,3% | `conversations_search_messages` (821); `conversations_unreads` (414); `conversations_add_message` (402) |
| 14 | [`airtable`](../tools/airtable.md) | Medição local em estação | 16 | 5.569 | 348 | 2.541 | 387 | 93,1% | `list_records` (528); `describe_table` (471); `list_tables` (449) |
| 15 | [`gbrain`](../tools/gbrain.md) | Medição local em estação | 9 | 3.471 | 386 | 3.095 | 387 | 88,9% | `remember` (736); `context_pack` (632); `recall` (613). *Membro da linha de base de 5 servidores na estação.* |
| 16 | [`obsidian`](../tools/obsidian.md) | Medição local em estação | 15 | 2.714 | 181 | 1.789 | 387 | 85,7% | `obsidian_complex_search` (575); `obsidian_patch_content` (352); `obsidian_search_by_tag` (215) |
| **—** | **Subtotal Cat 4** | **10 Locais / 6 Repo** | **537** | **271.422** | **505** | **140.662** | **387 / proxy** | **—** | **Combinado Cat 3+4 = 23 servidores, 703 ferramentas, 329.366 tok brutos (169.619 min)** |

### Padrões-Chave em MCPs de Dados e Escritório

1. **Poucas ferramentas ≠ fatura baixa de tokens:** [`shopify`](../tools/shopify.md) (`@shopify/dev-mcp`) registra apenas **5 ferramentas**, mas queima **7.459 tokens (`1.492` tok/ferramenta)**—liderado por `learn_shopify_api` (`4.209` tokens), a maior média por ferramenta entre todos os 50 servidores. [`gmail`](../tools/gmail.md) (`14` ferramentas, `14.167` tokens) de forma semelhante atinge média de `1.012` tokens/ferramenta porque `draft_gmail_message` (`3.899`) e `send_gmail_message` (`3.601`) embutem grandes blocos de orientação HTML/MIME.
2. **Pacotes suíte vs. servidores focados de aplicativo único:** [`google-drive`](../tools/google-drive.md) (`piotr-agier/google-drive-mcp`) empacota Drive, Docs, Sheets, Slides, Calendar e administração multi-conta em **131 ferramentas (`42.764` tokens)**—ultrapassando tanto o teto de 40 ferramentas do Cursor quanto o de 128 funções da OpenAI. Enquanto isso, [`wordpress`](../tools/wordpress.md) (`docdyhr/mcp-wordpress`, `73` ferramentas, `10.384` tokens) contrasta fortemente com o `WordPress/mcp-adapter` oficial, que evita inchaço inicial por meio de 3 meta-ferramentas de descoberta.
3. **O risco na Camada 2 (`tools/call`) é extremo em SaaS e Bancos de Dados:** Consultar uma coleção MongoDB sem filtro, despejar 500 linhas de uma planilha Airtable/Google Sheet ou ler longas threads no Gmail/Slack/Confluence injeta cargas massivas de JSON ou HTML no histórico da conversa—retransmitidas a cada rodada seguinte.

---

## Comparação Justa de 6 Soluções de Redução de Tokens MCP

| Solução | Alvo Principal | Transporte e Clientes | Economia Verificada | Execução / Licença | Limitações Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search (`defer_loading`)](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API gerenciada e Claude Code | **~85%** inicial ([Anthropic Research](https://www.anthropic.com/research/advanced-tool-use)) | Regex/BM25 no servidor (`defer_loading: true`) (Proprietário) | Preso à API da Anthropic e ao Claude Code; não transfere para Cursor/Codex/Antigravity; sem compressão de respostas na Camada 2. |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + `--shrinkfit` | `stdio`, `streamable-http`, `sse`, OAuth; qualquer cliente MCP | **70%–97%** de redução inicial no esquema | Núcleo Rust + Python (`mcp-compressor==0.40.3`) / bindings TS (Apache-2.0) | Dependências binárias nativas compiladas; essencial ao usar servidores SaaS OAuth hospedados (`mcp.stripe.com`, Confluence Cloud), porém sem `autopsy` offline de sessões. |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Alta redução inicial via BM25; contorna tetos 40/128 | Daemon Go compilado + Web UI + quarentena TPA (MIT) | Daemon + aprovação de quarentena adicionam peso para configurações pessoais simples de banco/notas; sem compressão JSON sem perdas na Camada 2. |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Workspaces | `stdio`, `streamable-http`, `sse`; qualquer cliente MCP | Depende da granularidade de divisão dos *workspaces* | Docker Compose + Node.js + banco de dados + Web GUI (MIT) | Ferramentas dentro de um *workspace* ativo `"Data & CRM"` ainda carregam por completo; pegada Docker/DB; README cita atrasos de manutenção. |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Proxy transparente `stdio` | **59,1%** em cargas GitHub; **40%–80%+** em matrizes JSON; **22,6%** no custo de resultados MCP (0,71% na fatura completa) | Python `terse-mcp==0.52.2` via `__terse_dict__` + `__terse_table__` sem perdas (MIT) | Não dobra esquemas iniciais `tools/list` (`home-assistant` `88.301` ou `google-drive` `42.764` permanecem intactos sozinhos); adiciona guia inicial de formato; empilhe sob um compactador de Camada 1. |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `16KB` + Auditoria | Apenas `stdio`; Claude Code, Cursor, Codex CLI, Antigravity | **99,6%** na pilha de 5 servidores (`99.331 → 387`); **98,62%** na demo de 93 ferramentas (`28.050 → 387`) | `mcp-diet` (`mcp_discover` + `mcp_invoke` = `387` tok/rodada) + `token-autopsy`; Python `>=3.11` stdlib puro, 0 deps, zero rede por AST (MIT; PyPI `hardfence v1.1.3`) | Apenas `stdio` hoje (sem Web GUI, sem proxy remoto HTTP/OAuth—não faz proxy direto de `mcp.stripe.com` hospedado); Python `>=3.11`; truncamento rígido em `16KB` (`16.384 B`) em vez de recodificação JSON sem perdas. |

Links da documentação: [Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool) · [Atlassian `mcp-compressor`](https://atlassian-labs.github.io/mcp-compressor/) · [`mcpproxy-go`](https://docs.mcpproxy.app/) · [MetaMCP](https://docs.metamcp.com) · [Repositório Terse](https://github.com/inth3shadows/terse) · [Repositório `hardfence`](https://github.com/mikaozhao-dot/hardfence).

---

## Auditoria CLI em 60 Segundos e Matriz de Decisão

```bash
# 1. Medir a pegada ativa de esquemas DB/Escritório/SaaS offline
uvx hardfence mcp-audit

# 2. Verificar se o reenvio de esquemas ou resultados gigantes de DB/SaaS dominam a conta de 7 dias
uvx hardfence autopsy --days 7
```

- **Evite o dobramento isolado em servidores de ferramenta única com `<400` tokens** como [`mysql`](../tools/mysql.md) (`77` tok) ou Postgres de 1 ferramenta (`42` tok); só os dobre quando multiplexados dentro de uma pilha multi-servidor.
- **Escolha Atlassian Labs `mcp-compressor`** quando sua pilha de Escritório/SaaS depender de endpoints remotos **Streamable HTTP / OAuth** (como Stripe `0.3.x` hospedado ou Atlassian Cloud).
- **Escolha `mcpproxy-go`** ao agregar bancos locais + servidores SaaS de terceiros com quarentena TPA e verificações SARIF.
- **Escolha MetaMCP** quando equipes precisarem de isolamento por *workspace* governado via interface web (`Finance & CRM` vs `Read-Only Analytics`) com alternância por ferramenta.
- **Empilhe Terse abaixo de um compactador de Camada 1** quando consultas SQL/MongoDB/Airtable/Sheets retornarem matrizes grandes e repetitivas de linhas que precisem de compressão sem perdas (`40%–80%+`) em vez de truncamento em `16KB`.
- **Escolha `hardfence` (`mcp-diet` + `token-autopsy`)** para pilhas locais `stdio` (`home-assistant`, `google-drive`, `mongodb`, `notion`, `feishu-lark`, `gbrain`, `obsidian`) que precisam de dobramento sem dependências para `387` tokens, disjuntor de `16KB` para consultas descontroladas e forense offline de faturamento.

---

## Perguntas Frequentes (FAQ)

### 1. Quando um servidor MCP de banco de dados realmente economiza tokens atrás de um proxy dobrador?
Apenas quando sua pegada bruta de esquema supera o custo do microkernel do proxy (`387` tokens no `hardfence mcp-diet`) ou quando compartilha um proxy com outros servidores. [`mongodb`](../tools/mongodb.md) (`34.827` → `387`, `-98,9%`), [`supabase`](../tools/supabase.md) (`10.500` → `387`, `-96,3%`) e [`redis`](../tools/redis.md) (`8.328` → `387`, `-95,4%`) economizam fortemente até sozinhos; [`mysql`](../tools/mysql.md) (`77` tokens) perde tokens (`-402,6%`) se dobrado isoladamente.

### 2. Como reduzir `home-assistant` (`88.301` tokens) ou `feishu-lark` (`14.153` → `100+` ferramentas) sem um proxy?
Ambos oferecem flags nativas no servidor: `ha-mcp` suporta `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) para evitar carregar todos os `87` esquemas de entrada, enquanto `@larksuiteoapi/lark-mcp` adota por padrão uma predefinição de `19` ferramentas a menos que você passe `-t preset.all`. Use um proxy de Camada 1 ao montar múltiplos servidores juntos para que tudo compartilhe uma única superfície de `387` tokens.

### 3. Por que o `notion` manteve 22.030 tokens mesmo após minificação estrutural?
[`notion`](../tools/notion.md) (`@notionhq/notion-mcp-server`, `24` ferramentas, `23.921` tokens brutos) deriva a maior parte do peso de árvores JSON Schema profundamente aninhadas de blocos, propriedades e rich-text (`API-update-page-markdown` `1.794` brutos / `1.330` minificados), e não de texto descritivo longo—tornando a descoberta preguiçosa obrigatória para economia real.

### 4. O que aconteceu com a compatibilidade de `@stripe/mcp` e `mcp-server-sqlite`?
`@stripe/mcp@0.2.5 --tools=all` é a última versão `stdio` local (`22` ferramentas, `6.357` tokens); `@stripe/mcp@0.3.x` moveu as definições para o endpoint hospedado `https://mcp.stripe.com` (exigindo suporte HTTP/OAuth como `mcp-compressor` ou `mcpproxy-go`). No SQLite, `jparkerweb/mcp-sqlite` (`8` ferramentas, `962` tokens) executa perfeitamente, enquanto o pacote Python oficial antigo `mcp-server-sqlite==2025.4.25` falha sob Python 3.14 / `mcp` 2.x.

### 5. Onde posso inspecionar os benchmarks individuais de todas as 23 ferramentas das Categorias 3 e 4?
Clique em qualquer slug nas tabelas de Banco de Dados ou Escritório/SaaS acima—como [`mongodb`](../tools/mongodb.md), [`mysql`](../tools/mysql.md), [`home-assistant`](../tools/home-assistant.md), [`google-drive`](../tools/google-drive.md), [`notion`](../tools/notion.md), [`feishu-lark`](../tools/feishu-lark.md), [`shopify`](../tools/shopify.md) ou [`gbrain`](../tools/gbrain.md)—ou navegue até o [Benchmark Mestre de 50 Servidores](./50-mcp-token-benchmark.md), o [Benchmark MCP de Vídeo e Criação](./video-mcp-token-benchmark.md), o [Benchmark MCP de Desenvolvimento e Nuvem](./dev-cloud-mcp-token-benchmark.md) e o [Índice de Benchmarks](../index.md).
