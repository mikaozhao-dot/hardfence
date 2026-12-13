# Benchmark de Tokens do Notion MCP (`@notionhq/notion-mcp-server`): 23.921 Tokens, Densidade de `inputSchema` OpenAPI e Limites da Minificação

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/notion.md) | [简体中文](../../zh-CN/tools/notion.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

Conectar o `@notionhq/notion-mcp-server` ao Claude Code, Cursor, Codex CLI ou Antigravity parece enganosamente simples—ele registra apenas **24 ferramentas**. Contudo, uma sonda `stdio` ao vivo revela **23.921 tokens/turno** logo no Turno 1, com média de **997 tokens por ferramenta**. Mais importante ainda: como **93,8%** desse peso reside dentro de cargas `inputSchema` geradas a partir da especificação OpenAPI e não em descrições longas, a minificação simples de esquema mal arranha o problema (**-7,9%**), tornando essencial a dobragem com descoberta preguiçosa (**-98,4%**).

---

## Proveniência da Medição e Métricas da Linha de Base

| Métrica | Valor Medido | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | `mcp_probe.probe_server`: `NOTION_TOKEN=... npx -y @notionhq/notion-mcp-server` |
| **Ferramentas Expostas** | **24** | Endpoints `API-*` derivados de OpenAPI (`API-post-search`, `API-patch-page`, `API-query-data-source`, etc.) |
| **Pegada Bruta do Esquema (Camada 1)** | **23.921 tokens / turno** | Média de **997 tokens / ferramenta** (maior densidade por ferramenta entre as sondas locais de KB) |
| **Pegada com Esquema Minificado** | **22.030 tokens / turno** | O esquema minificado economiza apenas **-7,9%** (`1.891` tokens) |
| **Pegada Dobrada (`mcp-diet`)** | **387 tokens / turno** | Redução de **98,4%** na Camada 1 (economiza `23.534` tokens/turno) |
| **Tag Principal de Inchaço** | `Esquemas profundos (Deep schemas)` | `22.445` de `23.921` tokens ficam dentro de `inputSchema` |

---

## Diagnóstico do Esquema da Camada 1: Por Que a Geração OpenAPI Derrota a Minificação

Diferentemente de servidores MCP cheios de prosa como o [Obsidian MCP](./obsidian.md) (onde `30,7%` dos tokens são instruções), o `@notionhq/notion-mcp-server` possui **descrições de nível superior minúsculas (`521` tokens no total nas 24 ferramentas)** e `annotations` modestos (`375` tokens). Em vez disso, **22.445 tokens (`93,8%`)** estão travados dentro de grafos `inputSchema` profundamente aninhados, gerados diretamente da especificação OpenAPI REST do Notion:

- **Árvores profundas de união e propriedades:** Os esquemas atingem **profundidade de aninhamento 10** e empacotam **100 definições enum (129 valores)** cobrindo tipos de bloco do Notion, flags de formatação rich-text, paletas de cores, operadores compostos de filtro (`and`/`or`) e uniões de patch Markdown.
- **A minificação bate em um muro rígido:** Remover docstrings e espaços em branco só reduz o catálogo de `23.921` para **`22.030` tokens (-7,9%)**. Mesmo minificado, o conjunto de 24 ferramentas do Notion continua ocupando mais de 11% de uma janela de contexto de 200k em todo turno novo ou subagente iniciado—enquanto dobrar atrás de `mcp_discover` + `mcp_invoke` reduz a sobrecarga do Turno 1 para **387 tokens/turno (-98,4%)**.

### As 5 Ferramentas Mais Pesadas no `@notionhq/notion-mcp-server`

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Por Que Continua Pesada Após a Minificação |
| :--- | ---: | ---: | :--- |
| `API-update-page-markdown` | **1.794** | 1.330 | Esquema de união de profundidade 5 com 20 propriedades para busca/substituição Markdown e atualização de página |
| `API-post-search` | **1.459** | 1.047 | Filtros de busca no workspace, uniões de objeto de ordenação e cursores de paginação |
| `API-patch-page` | **1.215** | 1.075 | Mapas aninhados de propriedades de página, uniões de ícone/capa e flags de arquivamento |
| `API-post-page` | **1.114** | 994 | Uniões de objeto pai (`page_id` / `database_id` / `data_source_id`), propriedades e matrizes de blocos filhos |
| `API-query-data-source` | **1.051** | 1.029 | AST composto de filtro de banco de dados (`and`/`or`/predicados de tipo) e ordenação multichave |

Repare em `API-query-data-source`: a minificação remove apenas **22 tokens** (`1.051 → 1.029`) porque quase todo byte é JSON Schema estrutural.

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

As respostas REST do Notion são notoriamente verbosas em sessões de múltiplos turnos, agravando os custos da Camada 1:

1. **Inflação JSON em árvore de blocos (`API-get-block-children`, `API-retrieve-a-block`):** Cada parágrafo, título, marcador ou callout retorna arrays `rich_text[]` aninhados, objetos `annotations`, ponteiros `parent` e blocos UUID de `created_by` / `last_edited_by`. Uma página de especificação média com 1.500 palavras pode expandir para `20KB–45KB` de JSON bruto de blocos do Notion.
2. **Despejos largos de linhas de banco de dados (`API-query-data-source`):** Retornar 100 linhas de banco sem filtragem de propriedades despeja dicionários completos de propriedades multicoluna (opções de select, arrays de IDs de relação, objetos de data e objetos de usuário) para cada linha.

**Mitigações práticas para a Camada 2:**
- Prefira `API-retrieve-page-markdown` a `API-get-block-children` sempre que você precisar apenas de texto legível da página em vez de UUIDs de blocos.
- Sempre passe limites estreitos de `page_size` e `filter_properties` em `API-query-data-source` / `API-retrieve-a-page`.
- Mantenha ativa a trava de truncamento em `>16KB` do `mcp-diet` (ou empilhe o **Terse** rio acima caso você execute consultas estruturadas repetidas que precisem permanecer sem perdas).

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 processos extras | Zero proxy local; integração nativa ao cache de prompt |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial | Núcleo Rust; pacotes Python / TS / Rust + CLI | Compressão configurável + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e portões de aprovação |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Gateway Docker / Node.js + DB de apoio + Web GUI | Fronteiras visuais de workspace entre projetos |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON verbosas | Proxy transparente `stdio` em Python `terse-mcp` | Compressão sem perdas `__terse_table__` em arrays de linhas/blocos do Notion |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **98,4%** no Notion (`23.921 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Dobragem BM25 `<0.2ms` zero-dep + perícia `token-autopsy` |

### Contrapartidas ao Implantar com o Notion MCP

- **Anthropic Tool Search (`defer_loading`):** Ótimo para pipelines exclusivos no Claude, eliminando grande parte do imposto de partida a frio de `23.921` tokens do Notion sem wrappers locais—embora não ajude no Cursor ou Codex CLI nem encolha cargas de `API-get-block-children`.
- **Atlassian `mcp-compressor`:** Proxy multi-cliente sólido; use dobragem máxima em vez de minificação apenas de descrição, já que as descrições do Notion somam só `521` tokens. Útil se você também conecta servidores remotos HTTP/OAuth.
- **`mcpproxy-go`:** Escolha forte se o Notion roda junto a MCPs comunitários e você quer carregamento preguiçoso BM25 somado à quarentena de segurança TPA em um único daemon Go.
- **MetaMCP:** Permite isolar o Notion em um workspace `"Docs & PM"` para que sessões de código fiquem enxutas, mas dentro desse workspace todos os `23.921` tokens continuam carregando salvo se pareado com descoberta preguiçosa.
- **Terse:** Como respostas de blocos e bancos de dados do Notion repetem chaves idênticas (`rich_text`, `annotations`, `plain_text`, `type`) dezenas de vezes por chamada, o **Terse** brilha como companheiro da Camada 2—nunca dependa dele sozinho, pois ele deixa intocados todos os `23.921` tokens de esquema da Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Dobra todas as 24 ferramentas `API-*` para **387 tokens/turno (-98,4%)** com zero dependências externas. **Limitações honestas:** suporta apenas `stdio` hoje (sem Web GUI, sem proxy remoto HTTP/OAuth), exige **Python 3.11+** e impõe um teto rígido de resposta `>16KB` com dicas de paginação em vez de serialização estrutural sem perdas no estilo do Terse.

---

## Autoauditoria CLI em 60 Segundos e Guia Prático

Verifique o custo real em tokens do Notion dentro da sua própria configuração de cliente (somente leitura, zero chamadas de rede):

```bash
uvx hardfence mcp-audit
```

Inspecione transcrições históricas para descobrir se gravações de esquema no Turno 1 ou respostas de `API-get-block-children` / `API-query-data-source` dominam sua fatura:

```bash
uvx hardfence autopsy --days 7
```

1. **Correção imediata na Camada 1:** Envolva `@notionhq/notion-mcp-server` com `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` ou Claude `defer_loading`.
2. **Higiene na Camada 2:** Padronize leituras com `API-retrieve-page-markdown`, passe `page_size` + `filter_properties` em consultas de banco de dados e empilhe o **Terse** se puxar grandes conjuntos de linhas sem perdas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Notion MCP custa 23.921 tokens com apenas 24 ferramentas?
O `@notionhq/notion-mcp-server` gera automaticamente esquemas `API-*` direto da especificação OpenAPI do Notion, embutindo filtros de propriedades aninhados em 10 níveis, objetos rich-text e **100 blocos enum** dentro de `inputSchema`—elevando o peso médio para **997 tokens/ferramenta**.

### 2. Por que o esquema minificado não reduziu muito o Notion MCP?
Porque **93,8% (`22.445` tokens)** da pegada do Notion é composta por campos estruturais de `inputSchema` e uniões aninhadas, e não por docstrings extensos (`521` tokens no total). Minificar espaços e descrições reduz apenas **-7,9%** (`23.921 → 22.030`), enquanto a dobragem preguiçosa corta **98,4%** para **387 tokens/turno**.

### 3. Devo usar `API-retrieve-page-markdown` em vez de `API-get-block-children`?
Sim, para leitura de conteúdo de página. `API-get-block-children` devolve JSON verboso por bloco (UUIDs, `rich_text[]`, `annotations`, referências de usuário) que infla o replay de conversa na Camada 2, enquanto a recuperação em Markdown permanece compacta a menos que você precise especificamente de IDs de bloco para editar blocos individuais.

### 4. Posso combinar `hardfence mcp-diet` com `Terse` no Notion MCP?
Sim. A dobragem da Camada 1 (`mcp-diet` / `mcp-compressor` / `defer_loading`) remove o imposto inicial de esquema de `23.921` tokens, enquanto o `Terse` comprime cargas JSON repetitivas da Camada 2 de `API-query-data-source` e listas de blocos antes de atingir o teto de truncamento de `16KB`.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Conhecimento e SaaS:** [Confluence MCP](./confluence.md) · [Airtable MCP](./airtable.md) · [Obsidian MCP](./obsidian.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
