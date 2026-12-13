**Idiomas:** [English](../../en/tools/firecrawl.md) | [简体中文](../../zh-CN/tools/firecrawl.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Firecrawl MCP (`firecrawl-mcp`): 39 Ferramentas, 52.954 Tokens/Turno e Como `outputSchema` Devora 43,2% do Turno 1

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa abaixo — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse — é avaliada de forma justa com sua arquitetura real, pontos fortes e contrapartidas, junto às próprias restrições do `hardfence` (hoje somente `stdio`, exige Python `>=3.11`, sem Web GUI/HTTP/OAuth e truncamento rígido de respostas em `16KB` / `16.384 B`). Todos os números de esquema podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Medição local em estação (`local_measured`):** Todas as métricas abaixo vêm de uma **Medição local em estação** via `stdio` executando `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`39` ferramentas autenticadas capturadas ao vivo via `tools/list`; observe que sessões sem autenticação/sem chave expõem um subconjunto menor apenas `web`) e medidas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

Se você monta o `firecrawl-mcp` esperando apenas um punhado de primitivas de web scraping, a fatura do Turno 1 assusta. Em **39 ferramentas expostas**, a carga ao vivo de `tools/list` via `stdio` do Firecrawl consome **`52.954` tokens brutos por turno** — média de **`1.358` tokens por ferramenta**, conferindo-lhe a **maior densidade de tokens por ferramenta** entre todos os servidores de navegador e extração web em nosso benchmark, à frente do `CUA Driver MCP` (`1.002` tokens por ferramenta), do [Chrome DevTools MCP](../tools/chrome-devtools.md) (`278` tokens por ferramenta), do [Playwright MCP](../tools/playwright.md) (`242` tokens por ferramenta) e até mesmo do [GitHub MCP](../tools/github.md) (`158` ferramentas = `48.589` tokens, `308` tokens por ferramenta).

O maior culpado não é a complexidade de entrada — é o **`outputSchema`**. Cada uma das `39/39` ferramentas do Firecrawl carrega um `outputSchema` exaustivo em JSON Schema somando **`22.865` tokens (`43,2%` de todo o servidor)**, além de `8.569` tokens de prosa instrucional em `description`. Embora o Firecrawl marque quatro ferramentas principais com `_meta: {"anthropic/alwaysLoad": true}` esperando carregamento diferido gerenciado pela Anthropic, clientes MCP `stdio` padrão (Cursor, Codex CLI, Antigravity) ignoram essa dica e injetam todos os `52.954` tokens no Turno 1. Dobrar o `firecrawl-mcp` atrás do `hardfence mcp-diet` reduz todo o catálogo de 39 ferramentas para **`387` tokens/turno (`-99,3%`)**.

| Métrica | Valor Medido | Contexto Técnico |
|---|---:|---|
| **Fonte de dados** | `Medição local em estação` | `FIRECRAWL_API_KEY=... npx -y firecrawl-mcp` (`stdio`, `39` ferramentas autenticadas) |
| **Ferramentas expostas (`tools/list`)** | `39` | 5 agrupamentos empacotados: scrape/crawl, Alexandria, monitores/jobs, pesquisa biomédica e verticais |
| **Imposto bruto inicial (`raw_tokens`)** | `52.954` tok/turno | `22.865` tok em `outputSchema` (`43,2%`) + `8.569` tok em descrições + `1.300` tok em `annotations` |
| **Média por ferramenta** | `1.358` tok | Maior média por ferramenta entre ferramentas de navegador/web da Categoria 2A |
| **Esquema minificado (`minified_tokens`)** | `16.174` tok | **`-69,5%`** via `minify_tool_schema()` (remove `outputSchema`, `annotations`, `_meta` e prosa) |
| **Tokens dobrados (`hardfence mcp-diet`)** | `387` tok/turno | **`-99,3%`** (`mcp_discover` + `mcp_invoke` no microkernel) |
| **Tags de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Blocos `outputSchema` em `39/39` + 5 suítes de produto distintas em um único servidor |

---

## Anatomia do Esquema, Proliferação em 5 Clusters e Detalhamento de `top_heavy_tools`

Sondar o `firecrawl-mcp` com uma chave de API revela por que um "web scraper" cresceu para `52.954` tokens: o pacote reúne **cinco verticais de produto distintas** dentro de um único catálogo `stdio`:

1. **Scrape, Crawl, Agent e Interact Principais (`11` ferramentas):** `firecrawl_scrape`, `firecrawl_map`, `firecrawl_search`, `firecrawl_crawl`, `firecrawl_check_crawl_status`, `firecrawl_agent`, `firecrawl_agent_status`, `firecrawl_interact`, `firecrawl_interact_stop`, `firecrawl_parse`, `firecrawl_credit_usage`.
2. **Biblioteca Semântica de Ferramentas Alexandria e Feedback (`5` ferramentas):** `alexandria_library_search`, `alexandria_library_read`, `firecrawl_save_skill`, `firecrawl_search_feedback`, `firecrawl_feedback`.
3. **Monitores e Tarefas Agendadas (`12` ferramentas):** `firecrawl_monitor_{create,list,get,update,delete,run,checks,check}`, `firecrawl_job_{create,run,status,export}`.
4. **Pesquisa Biomédica e Acadêmica (`5` ferramentas):** `firecrawl_research_{search_papers,inspect_paper,related_papers,read_paper,lookup_protein}`.
5. **Verticais de Busca e Enriquecimento por Domínio (`6` ferramentas):** `firecrawl_developer_search`, `firecrawl_gov_search`, `people_company_search`, `people_company_enrich`, `jobs_search`, `shopping_search`.

Como todas as `39/39` ferramentas anexam `annotations` (`1.300` tok) e definições enormes de `outputSchema` (`22.865` tok), ferramentas com entradas minúsculas dominam o Top 5 das definições mais pesadas:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Redução | Fator Principal de Peso do Esquema |
|---:|---|---:|---:|---:|---|
| 1 | `jobs_search` | `3.562` | `535` | `-85,0%` | `14` props de entrada; **`outputSchema` = `2.525` tokens (`70,9%` da ferramenta!)** |
| 2 | `firecrawl_search` | `3.114` | `1.367` | `-56,1%` | `15` props incluindo `scrapeOptions`, `jsonOptions`, `screenshotOptions`, união `sources`, enum `categories`; `description` = `545` tok; `outputSchema` = `420` tok |
| 3 | `firecrawl_research_lookup_protein` | `2.987` | `164` | **`-94,5%`** | Recebe apenas **2** args de entrada (`protein`, `organism`)! **`outputSchema` = `2.246` tok** + `description` = `450` tok |
| 4 | `shopping_search` | `2.918` | `513` | `-82,4%` | `13` props de entrada; **`outputSchema` = `1.980` tokens (`67,9%` da ferramenta!)** |
| 5 | `firecrawl_scrape` | `2.701` | `843` | `-68,8%` | `23` props (`formats` enum de 11 valores, `actions[]` enum de 9 tipos, `screenshotOptions`, `pdfOptions`, `location`, `profile`, enum `proxy`); `outputSchema` = `1.350` tok |

Observe de perto `firecrawl_research_lookup_protein`: um agente que só quer extrair uma página de documentação ainda paga **`2.987` tokens no Turno 1** apenas para carregar um contrato de resposta de busca de proteínas (`2.246` tokens de `outputSchema`) que encolhe `94,5%` para `164` tokens no instante em que `minify_tool_schema()` remove `outputSchema` e prosa extra.

---

## Mecânica de Custos em Duas Camadas: Por Que `anthropic/alwaysLoad` Não Salva Clientes `stdio`

### Camada 1: Ponto Cego de `_meta["anthropic/alwaysLoad"]` e Acúmulo Multi-Servidor
Dentro do `firecrawl-mcp`, exatamente quatro ferramentas (`firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search`, `alexandria_library_read`) definem `_meta: {"anthropic/alwaysLoad": true}` — sinalizando à camada gerenciada de busca de ferramentas da Anthropic que adie as outras 35 ferramentas verticais/de monitoria/biomédicas.

Contudo, **clientes `stdio` padrão ignoram `_meta["anthropic/alwaysLoad"]`.** No Cursor, Codex CLI, Antigravity ou hosts genéricos do SDK MCP, todas as `39` ferramentas (`52.954` tokens) carregam avidamente no Turno 1 — empurrando o Cursor contra o teto de 40 ferramentas antes mesmo de adicionar um servidor extra. Combine o `firecrawl` (`52.954` tok) com o [GitHub MCP](../tools/github.md) (`158` ferramentas / `48.589` tok) ou nossa linha de base de 5 servidores na estação (`davinci-resolve` `37`/`39.780` + `libtv` `70`/`38.413` + `chrome-devtools` `33`/`9.165` + `editroom` `44`/`8.502` + `gbrain` `9`/`3.471` = **`193` ferramentas = `99.331` tok/turno → `387` tok/turno dobrados, `-99,6%`**), e o contexto inicial sem dobramento ultrapassa `100k–150k` tokens imediatamente.

### Camada 2: Multiplicação por Markdown de Crawl e `scrapeOptions` em `tools/call`
A explosão de custo na **Camada 2 (`tools/call`)** do Firecrawl atinge sempre que o escopo de extração não é limitado:
- **Inchaço de `formats` em `firecrawl_scrape`:** Solicitar `rawHtml` ou `html` junto de `markdown` e `links` multiplica o tamanho da resposta em `3x–10x` com barras de navegação, SVGs inline e tags `<script>` — tudo reenviado em cada turno posterior.
- **`scrapeOptions` dentro de `firecrawl_search`:** O próprio esquema do Firecrawl alerta que ativar `scrapeOptions` na busca coleta e fatura o corpo completo da página para **cada** resultado da SERP, transformando uma consulta de busca em 5–10 páginas web inteiras socadas no histórico do chat.
- **`firecrawl_crawl` sem limites:** Rastrear uma árvore de documentação sem `limit` e `maxDiscoveryDepth` restritos arrasta dezenas de páginas Markdown para a janela de contexto.

**Retenção nativa do servidor vs. trilhos do cliente:** O `outputSchema` de `firecrawl_scrape` documenta tratamento de `inlineTokenBudget` no servidor (`delivery: "retained"` com um `workspaceId` quando cargas excedem o orçamento inline). Ainda assim, respostas inline de `10KB–50KB` passam rotineiramente e viram bola de neve entre turnos. Imponha `onlyMainContent: true`, `formats: ["markdown"]`, omita `scrapeOptions` na triagem inicial de `firecrawl_search`, e combine com o trilho de `16KB` do `hardfence` ou com o `Terse` ao puxar verticais estruturadas de busca.

---

## Matriz Comparativa de 6 Soluções para Pilhas de Extração Web e Pesquisa

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Reais no `firecrawl-mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; Anthropic API / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 no servidor (`tool_search_tool_bm25_20251119`) | **~85%** de redução inicial | Respeita `anthropic/alwaysLoad` dentro dos ecossistemas Claude, mas oferece zero proteção no Cursor/Codex CLI/Antigravity e 0 compressão de crawl na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige bindings nativos compilados; `--shrinkfit` limita páginas >20k chars, mas carece de perícia offline de faturamento de sessão `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário único Go compilado + Web UI embarcada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia inicial via BM25 (contorna tetos 40/128) | Boa proteção TPA ao misturar raspadores web com MCPs não confiáveis, mas configuração de daemon é mais pesada; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados com toggles por ferramenta e sobrescrita de metadados | Depende da granularidade da divisão de workspace | Permite desativar manualmente as 5 ferramentas biomédicas/de vagas/monitoria via GUI, mas exige Docker/DB e não dobra esquemas ativos por turno; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas | MIT; Python (`terse-mcp==0.52.2`) proxy transparente | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em cargas GitHub; **40%–80%+** em JSON verboso | **0%** de redução na Camada 1 (mantém intacto o imposto inicial de `52.954` tok); brilha em listas JSON de busca (`jobs_search`, `people_company_search`), ganho mínimo em Markdown em prosa |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT; stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0,2ms`, `minify_tool_schema()`, teto `16KB` + `token-autopsy` | **`99,3%`** no Firecrawl (`52.954 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (sem Web GUI, HTTP ou OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` corta páginas extraídas longas salvo se paginadas/tentadas novamente |

---

## Autoauditoria CLI em 60 Segundos e Guia de Decisão por Cenário

Audite se o esquema de `52.954` tokens do `firecrawl-mcp` ou saídas grandes de `firecrawl_scrape` / `firecrawl_search` estão impulsionando seu gasto de API:

```bash
# 1. Medir offline o imposto de esquema do Firecrawl no Turno 1 (0 chamadas de rede pelo hardfence)
uvx hardfence mcp-audit

# 2. Atribuir 7 dias de gasto histórico de sessão (imposto de esquema vs. replay de crawl)
uvx hardfence autopsy --days 7

# 3. Dobrar todas as 39 ferramentas do Firecrawl atrás do microkernel de 387 tokens (reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guia de Decisão
1. **Usando Firecrawl no Cursor, Codex CLI, Antigravity ou pilhas multi-servidor:** Envolva o `firecrawl-mcp` com **`hardfence mcp-diet`** (`52.954 → 387` tokens/turno, **`-99,3%`**) ou **`mcp-compressor`**. Isso remove imediatamente os `22.865` tokens de `outputSchema` do Turno 1 e permite manter o `firecrawl` disponível ao lado de `playwright` (`25` ferramentas, `6.049` tok), `chrome-devtools` (`33` ferramentas, `9.165` tok) ou `github` (`158` ferramentas, `48.589` tok) sem estourar limites de ferramentas.
2. **Executando consultas pesadas em verticais JSON (`jobs_search`, `shopping_search`, `people_company_search`):** Empilhe o **Terse** abaixo do seu proxy de Camada 1 para que registros JSON repetitivos sejam comprimidos em `40%–80%+` sem perder campos para o truncamento em `16KB`.
3. **SPAs interativas pesadas em JS exigindo cliques DOM, estado de autenticação ou depuração ao vivo:** Use o [Playwright MCP](../tools/playwright.md) (`25` ferramentas / `6.049` tok) ou o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas / `9.165` tok) em vez das ferramentas de scraping em nuvem do Firecrawl.
4. **Equipes exclusivamente no Claude Code:** Ative **Anthropic Tool Search (`defer_loading: true`)**, que combina nativamente com as anotações `anthropic/alwaysLoad` do Firecrawl.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o `firecrawl-mcp` tem média de 1.358 tokens por ferramenta (`52.954` no total entre 39 ferramentas), ainda maior que o `cua-driver`?
O Firecrawl empacota cinco verticais separadas (scraping/crawling principal, biblioteca Alexandria, monitores/jobs, pesquisa biomédica/acadêmica e busca de pessoas/vagas/compras) e anexa definições detalhadas de `outputSchema` em **todas as 39/39 ferramentas** (`22.865` tokens = `43,2%` do peso total) ao lado de `8.569` tokens de prosa em `description`. Em contraste, o `CUA Driver MCP` carrega `outputSchema` em `34/63` ferramentas (`1.002` tokens em média por ferramenta), e o [GitHub MCP](../tools/github.md) tem média de apenas `308` tokens por ferramenta entre `158` ferramentas.

### 2. Por que `firecrawl_research_lookup_protein` custa 2.987 tokens quando recebe apenas dois argumentos (`protein` e `organism`)?
Seu esquema de entrada é minúsculo, mas apenas seu `outputSchema` consome **`2.246` tokens** e sua `description` leva **`450` tokens**. Como `minify_tool_schema()` descarta `outputSchema` e apara docstrings, essa única ferramenta encolhe **`94,5%`** (`2.987 → 164` tokens) — e dobrar atrás do `mcp-diet` a remove completamente do Turno 1 (`387` tok/turno entre todas as 39 ferramentas).

### 3. Os metadados `anthropic/alwaysLoad` do Firecrawl protegem usuários do Cursor, Codex CLI ou Antigravity do imposto de 52.954 tokens no Turno 1?
Não. `_meta: {"anthropic/alwaysLoad": true}` (presente em `firecrawl_scrape`, `firecrawl_search`, `alexandria_library_search` e `alexandria_library_read`) é uma dica exclusiva para clientes Anthropic. Clientes MCP `stdio` padrão fora do runtime nativo Anthropic Tool Search ignoram `_meta` e injetam todas as `39` ferramentas (`52.954` tokens) no Turno 1.

### 4. Como `onlyMainContent`, evitar `scrapeOptions` em `firecrawl_search` e o trilho de 16KB do `hardfence mcp-diet` controlam o inchaço de web crawl na Camada 2?
Definir `onlyMainContent: true` com `formats: ["markdown"]` remove estrutura HTML, barras de navegação e scripts antes de entrarem no histórico da conversa; omitir `scrapeOptions` nas chamadas iniciais de `firecrawl_search` evita buscar 5–10 páginas inteiras em cada consulta; e o trilho determinístico de `16KB` do `hardfence mcp-diet` intercepta `firecrawl_crawl` descontrolados ou despejos de página sem filtro antes que virem bola de neve entre turnos.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Resumo de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do Playwright MCP](../tools/playwright.md) (`25` ferramentas = `6.049` tok/turno)
- [Benchmark de Tokens do Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tok/turno)
- [Benchmark de Tokens do GitHub MCP](../tools/github.md) (`158` ferramentas = `48.589` tok/turno)
