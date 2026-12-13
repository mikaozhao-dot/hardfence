# Benchmark de Tokens do WordPress MCP (`docdyhr/mcp-wordpress`): 73 Ferramentas REST Planas vs. Adaptadores de 3 Meta-Ferramentas e Como Cortar 10.384 Tokens em 96,3%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/wordpress.md) | [简体中文](../../zh-CN/tools/wordpress.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

Pontes para WordPress ilustram uma bifurcação fundamental na arquitetura MCP melhor do que quase qualquer outro ecossistema CMS. Em uma **Extração de esquema de repositório público** de `docdyhr/mcp-wordpress` (`mcp-wordpress@4.2.20`), expor cada endpoint REST do WordPress como uma ferramenta plana individual cria **73 ferramentas** totalizando **10.384 tokens por rodada**—mesmo que cada ferramenta média seja relativamente enxuta (`142` tokens/ferramenta).

Crucialmente, como essas `73` ferramentas não possuem docstrings inchadas de vários parágrafos, um simples esquema minificado mal faz diferença (`10.384` → `8.623` tokens, **-17,0%**). Em vez disso, cortar a conta da Rodada 1 exige dobragem estrutural: ou migrar para uma arquitetura como o oficial `WordPress/mcp-adapter` (GPL-2.0, que expõe apenas **3 meta-ferramentas**), ou envolver `docdyhr/mcp-wordpress` com `hardfence mcp-diet` para derrubar a carga de esquema da Rodada 1 para **387 tokens/rodada** (**-96,3%**).

---

## Procedência da Medição e Resumo Quantitativo

| Métrica | Valor extraído | Evidências e notas de metodologia |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extração estática de repositório público e artefatos de build npm |
| **Repositório alvo** | `docdyhr/mcp-wordpress` | `https://github.com/docdyhr/mcp-wordpress` (`commit 1c04144a2ed83a4a5896dd18b2bea42629f9f42a`, `mcp-wordpress@4.2.20` `dist/tools/index.js`) |
| **Ferramentas expostas** | `73` | Catálogo plano de um endpoint REST por ferramenta (supera o teto de 40 ferramentas do Cursor) |
| **Tokens brutos iniciais do esquema** | `10.384` tok/rodada | `2.584` `description` de topo + `6.405` `inputSchema` + `9` campos de metadados `title` |
| **Média de tokens / ferramenta** | `142` tok | Tamanho baixo por ferramenta, alta **proliferação de ferramentas (Tool sprawl)** acumulada em 73 endpoints |
| **Tokens do esquema minificado** | `8.623` tok/rodada | Apenas `-17,0%` via `minify_tool_schema()`—provando que minificar não resolve proliferação |
| **Tokens dobrados (`mcp-diet`)** | **`387`** tok/rodada | **Redução de 96,3%** via microkernel `mcp_discover` + `mcp_invoke` |
| **Principais fatores de inchaço** | `Enums redundantes (Redundant enums)`, `Proliferação de ferramentas (Tool sprawl)` | 73 endpoints REST planos + enums repetidos de status de post/página/comentário |

---

## Por que 73 Ferramentas Planas do WordPress Resistem à Minificação (Análise da Camada 1)

Diferente de servidores carregados de documentação como [Shopify Dev MCP](./shopify.md) (onde a versão minificada elimina `76,4%` do inchaço de prosa), `docdyhr/mcp-wordpress` sofre de **proliferação horizontal de ferramentas**:

1. **Fragmentação de um endpoint REST por ferramenta (`73` ferramentas):** O catálogo `dist/tools/index.js` divide a administração do WordPress em `11` ferramentas `wp_seo_*`, `6` `wp_performance_*`, `7` `wp_list_*`, `6` de posts, `7` de comentários, `6` de páginas, `6` de usuários, `5` de mídia, `5` de categorias, `5` de tags, `4` de cache, `3` de autenticação e `3` de senhas de aplicativo. Em `178` propriedades (`max depth 5`), `inputSchema` responde por `6.405` tokens (`61,7%`), enquanto descrições levam apenas `2.584` tokens (`24,9%`).
2. **Enums repetidos de status e papel (`15` enums, `70` valores):** `wp_create_post`, `wp_update_post`, `wp_list_posts` e endpoints paralelos de páginas/comentários declaram repetidamente os mesmos enums de status do WordPress (`publish`, `draft`, `pending`, `private`, `future`).
3. **Por que o esquema minificado falha (`-17,0%` apenas) e por que 73 ferramentas quebram tetos de IDE:** Remover prosa de 73 ferramentas já concisas deixa `8.623` tokens estruturais—ainda grande demais, e ainda **excedendo o teto rígido de 40 ferramentas do Cursor** (`73 > 40`). Apenas a dobragem em meta-ferramentas (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) corrige simultaneamente o peso de tokens e os limites de contagem de ferramentas.
4. **Contraste arquitetural com `WordPress/mcp-adapter`:** Notavelmente, o oficial `WordPress/mcp-adapter` (GPL-2.0) evita completamente a proliferação REST plana expondo apenas **3 meta-ferramentas de descoberta/execução** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`)—espelhando o padrão exato de meta-ferramentas que o `mcp-diet` fornece externamente para qualquer servidor MCP `stdio`.

### Top 5 Ferramentas Mais Pesadas em `docdyhr/mcp-wordpress`

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de inchaço do esquema |
| :--- | :---: | :---: | :--- |
| `wp_create_post` | `592` | `351` | Campos de post + enums repetidos `status`/`comment_status`/`ping_status` |
| `wp_update_post` | `581` | `367` | Espelha o esquema de `wp_create_post` + direcionamento de `id` e arrays de taxonomia |
| `wp_list_posts` | `456` | `282` | Paginação, intervalo de datas, filtros de autor/categoria/tag e enums de ordenação |
| `wp_list_users` | `271` | `120` | Parâmetros de filtro de função/contexto sem campos de paginação `per_page`/`page` |
| `wp_switch_auth_method` | `265` | `229` | Esquema de troca de múltiplos métodos de auth (`app-password`, `jwt`, `cookie`, etc.) |

---

## Risco de Custo da Camada 2: Paginação Ausente e Despejos de HTML Gutenberg Renderizado

Mesmo após dobrar o esquema de `10.384` tokens para `387` tokens, o **inchaço de payload da Camada 2 (`tools/call`)** pode sobrecarregar rapidamente uma sessão de edição no WordPress:

- **19 ferramentas de leitura/listagem sem limites de paginação `per_page`/`page` no esquema:** Especificamente, ferramentas como `wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_get_page_revisions` e `wp_seo_site_audit` não expõem limites `per_page` ou `page` em `inputSchema`. Em sites maduros com dezenas de plugins, centenas de contas de usuário ou longos históricos de revisão, uma única chamada despeja um array JSON sem limites.
- **HTML renderizado + blocos Gutenberg (`wp_list_posts`, `wp_get_post`, `wp_get_post_revisions`):** Objetos REST do WordPress retornam tanto campos brutos quanto HTML renderizado (`content.rendered`, `excerpt.rendered`), comentários prolixos de blocos Gutenberg (`<!-- wp:paragraph -->`), blocos de metadados Yoast/SEO e arrays hipermídia HAL `_links` em cada registro de post.
- **Invalidação do cache de prompt durante prévias de publicação:** Alternar entre verificações no painel do WordPress, ajustes de CSS ou depuração de plugins rotineiramente excede a janela de TTL de 5 minutos do cache de prompt, fazendo com que todo payload REST não podado no histórico de mensagens seja recobrado integralmente.

### Mitigações Práticas de Camada 2 para WordPress MCP

1. **Sempre limite `per_page` (ex.: `5`–`10`) e filtre por `status`:** Em `wp_list_posts` e outros endpoints paginados, mantenha `per_page` pequeno em vez de puxar lotes padrão de 10–100 posts.
2. **Evite auditorias completas do site e despejos de revisão no meio da edição:** Trate `wp_get_post_revisions`, `wp_search_site` e `wp_seo_site_audit` como diagnósticos direcionados e não como checagens rotineiras de pré-voo.
3. **Avalie `WordPress/mcp-adapter` vs. `mcp-diet` + `Terse`:** Se sua pilha suporta a Abilities API do WordPress 6.8+ sobre `WordPress/mcp-adapter` (GPL-2.0), você obtém descoberta com 3 meta-ferramentas nativamente; se você usa `docdyhr/mcp-wordpress` via `stdio`, envolva-o com `hardfence mcp-diet` (`10.384 → 387` tok + barreira de truncamento `>16KB`) e opcionalmente empilhe **Terse** ao ler arrays estruturados de posts em massa.

---

## Comparativo de 6 Ferramentas de Redução de Tokens MCP para Fluxos WordPress

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local para fluxos de conteúdo WordPress exclusivos no Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; CLI Python / TS / Rust | Forte ao integrar ferramentas locais junto de endpoints remotos HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Contorna o teto de 40 ferramentas do Cursor com limpeza + quarentena de segurança TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + Web GUI | Isola servidores `"WordPress CMS"` de ferramentas de programação via workspaces GUI |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em JSON prolixo (59,1% GitHub API) | Proxy transparente Python `terse-mcp` | Deduplica chaves JSON REST repetitivas do WordPress; **não** encolhe a contagem de 73 ferramentas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **96,3%** no WordPress (`10.384 → 387`); **99,6%** na base de 5 servidores (`193` ferramentas, `99.331 → 387`) | Pure Python 3.11+ stdlib, 0 deps externas | Colapsa 73 ferramentas abaixo do teto de 40 do Cursor (`387` tok) + guarda de truncamento `>16KB` |

### Limitações Arquiteturais Honestas do `hardfence` no WordPress

- **Exige transporte `stdio` e Python `3.11+`:** O `hardfence mcp-diet` envolve servidores `stdio` locais como `npx -y mcp-wordpress` de forma limpa, mas não oferece Web UI nem proxy remoto Streamable HTTP / OAuth caso você hospede o WordPress MCP remotamente para uma equipe. Use **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **MetaMCP** para endpoints HTTP remotos.
- **Truncamento rígido `>16KB` vs. serialização sem perdas:** Quando `wp_list_posts` ou `wp_get_post_revisions` retorna `>16KB` de HTML Gutenberg, `hardfence` trunca com dicas de paginação em vez de executar dobragem de chaves JSON sem perdas ao estilo **Terse**.

---

## Autoauditoria em 60 Segundos e Roteiro de Configuração

```bash
# 1. Meça se as 73 ferramentas do WordPress estão estourando seu orçamento da Rodada 1 ou teto de 40 ferramentas
uvx hardfence mcp-audit

# 2. Verifique transcrições de 7 dias em busca de colapsos de cache ou despejos wp_list_* sem paginação
uvx hardfence autopsy --days 7
```

- **Pilha de publicação e e-commerce:** Envolver `docdyhr/mcp-wordpress` (`10.384` tok) junto de [Shopify Dev MCP](./shopify.md) (`7.459` tok) e [Stripe MCP](./stripe.md) (`6.357` tok) dentro do `mcp-diet` reduz `100` ferramentas upstream (`24.200` tokens) para **2 meta-ferramentas de microkernel (`387` tokens/rodada)**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o esquema minificado só reduz `docdyhr/mcp-wordpress` em 17,0%?
Porque cada uma de suas `73` ferramentas REST já tem média de apenas `142` tokens (`2.584` tokens totais de descrição em 73 ferramentas). Remover prosa deixa `8.623` tokens de parâmetros REST estruturais—portanto a **dobragem de ferramentas** (`10.384 → 387`, **-96,3%**) ou um design de servidor de 3 meta-ferramentas (`WordPress/mcp-adapter`) é essencial.

### 2. `docdyhr/mcp-wordpress` atinge o limite de 40 ferramentas do Cursor?
Sim. Expor `73` ferramentas ativas excede o teto de 40 ferramentas do Cursor a menos que você desative grupos de ferramentas manualmente ou envolva o servidor por trás de um proxy de dobragem BM25 (`hardfence mcp-diet`, `mcpproxy-go` ou Atlassian `mcp-compressor`), que expõe apenas 2–5 meta-ferramentas ao cliente.

### 3. Como `docdyhr/mcp-wordpress` se compara ao oficial `WordPress/mcp-adapter`?
`docdyhr/mcp-wordpress` mapeia endpoints REST do WordPress diretamente para `73` ferramentas planas (`10.384` tokens), fácil de configurar via npm (`mcp-wordpress@4.2.20`), mas pesado no contexto da Camada 1. O oficial `WordPress/mcp-adapter` (GPL-2.0) usa **3 meta-ferramentas** (`mcp-adapter-discover-abilities`, `get-ability-info`, `execute-ability`) para alcançar descoberta progressiva nativamente dentro do WordPress.

### 4. Quais ferramentas do WordPress MCP causam as piores explosões de contexto na Camada 2?
Fique atento às `19` ferramentas de leitura sem limites `per_page`/`page` (`wp_list_users`, `wp_list_plugins`, `wp_list_themes`, `wp_search_site`, `wp_get_post_revisions`, `wp_seo_site_audit`) além de chamadas `wp_list_posts` sem paginação retornando HTML renderizado e comentários de blocos Gutenberg.

---

## Benchmarks Relacionados e Navegação

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Ferramentas Pares: [Shopify Dev MCP](./shopify.md) | [Stripe MCP](./stripe.md) | [Notion MCP](./notion.md) | [n8n MCP](./n8n.md)
