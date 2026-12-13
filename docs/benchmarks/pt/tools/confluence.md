# Benchmark de Tokens do Confluence MCP: 13.784 Tokens, Ruído de Metadados FastMCP e `mcp-compressor` vs. `mcp-diet`

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/confluence.md) | [简体中文](../../zh-CN/tools/confluence.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

Montar `sooperset/mcp-atlassian` com credenciais do Confluence registra **35 ferramentas `confluence_*`** que consomem **13.784 tokens/rodada** na Rodada 1—e se você habilitar Jira junto com Confluence no mesmo servidor, a pegada combinada salta para **98 ferramentas (36.274 tokens/rodada)**. A dissecação da saída ao vivo de `tools/list` expõe um culpado marcante do FastMCP: quase **20% (`2.737` tokens)** de todo o payload do Confluence é puro wrapper e metadados de protocolo (`outputSchema`, `_meta`, `annotations`, `title`) antes mesmo de os parâmetros começarem.

---

## Procedência da Medição e Métricas de Linha de Base

| Métrica | Valor medido | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | `mcp_probe.probe_server`: `CONFLUENCE_API_TOKEN=... CONFLUENCE_URL=... CONFLUENCE_USERNAME=... uvx mcp-atlassian` |
| **Ferramentas expostas** | **35** | Modo somente credenciais Confluence (`confluence_*`); Jira + Confluence combinados chegam a 98 ferramentas (`36.274` tok) |
| **Pegada bruta do esquema (Camada 1)** | **13.784 tokens / rodada** | Média de **394 tokens / ferramenta** |
| **Pegada do esquema minificado** | **6.345 tokens / rodada** | Redução de **-54,0%** ao remover ruído de metadados e prosa prolixa |
| **Pegada dobrada (`mcp-diet`)** | **387 tokens / rodada** | **Redução de 97,2%** na Camada 1 (economiza `13.397` tokens/rodada) |
| **Principais tags de inchaço** | `Texto prolixo (Verbose prose)`, `Proliferação de ferramentas (Tool sprawl)` | Mais `2.737` tokens (**19,9%**) em `outputSchema`/`_meta`/`annotations`/`title` do FastMCP |

---

## Diagnóstico do Esquema na Camada 1: 19,9% de Sobrecarga de Metadados FastMCP + Proliferação de 35 Ferramentas

Diferente do [Notion MCP](../tools/notion.md) preso ao OpenAPI (`93,8%` dentro de `inputSchema`), o servidor `sooperset/mcp-atlassian` do Confluence perde **54,0% de seu volume (`13.784 → 6.345` tokens)** apenas ao ficar minificado (`minify_tool_schema()`)—porque quase metade de seu peso na Rodada 1 consiste em metadados não estruturais e docstrings de vários parágrafos:

1. **`2.737` tokens (19,9%) de ruído de wrapper FastMCP:** Em todas as 35 ferramentas, o FastMCP injeta quatro campos sem relação com entrada em cada definição de ferramenta:
   - `outputSchema` (`{"properties":{"result":{"type":"string"}},"x-fastmcp-wrap-result":true}`): **`1.152` tokens** apenas para declarar que toda ferramenta retorna uma string encapsulada!
   - `_meta.fastmcp.tags`: **`855` tokens** de arrays internos de tags.
   - `annotations`: **`556` tokens** de booleanos de dica.
   - `title`: **`174` tokens** de títulos de exibição duplicados.
2. **`2.109` tokens de prosa + proliferação de 35 ferramentas:** Descrições de topo consomem `2.109` tokens enquanto `inputSchema` leva `7.679` tokens (profundidade máxima 4, 1 enum / 5 valores). Ferramentas de anexo, restrição de página, comentário, comentário inline, template, histórico e rótulo carregam todas juntas na abertura mesmo quando você só quer ler um único documento de design.
3. **O multiplicador Jira + Confluence:** Rodar `mcp-atlassian` com Jira e Confluence habilitados monta `63 + 35 = 98` ferramentas (`36.274` tokens/rodada)—superando o teto de 40 ferramentas do Cursor em quase 2,5×.

### Top 5 Ferramentas Mais Pesadas em `sooperset/mcp-atlassian` (Modo Confluence)

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de esquema |
| :--- | ---: | ---: | :--- |
| `confluence_create_page` | **844** | 451 | Orientações de formato de conteúdo, regras de pai/espaço, mais wrapper `outputSchema`/`_meta` FastMCP |
| `confluence_update_page` | **818** | 474 | Avisos de incremento de versão, flags de edição menor e notas de storage-format |
| `confluence_upload_attachment` | **785** | 277 | Instruções multipart/caminho de arquivo e sobrecarga de metadados (`-64,7%` quando minificado) |
| `confluence_get_attachments` | **699** | 244 | Descrições de paginação/filtro além de inchaço dos wrappers `outputSchema` e `_meta` |
| `confluence_search` | **644** | 165 | Exemplos de sintaxe CQL em prosa (`-74,4%` quando docstrings e metadados são removidos) |

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

Wikis corporativos do Confluence carregam riscos severos na Camada 2 assim que as ferramentas são invocadas:

1. **XHTML Storage Format e inflação de macros (`confluence_get_page`):** Páginas do Confluence armazenam layouts ricos, macros de lista de issues do Jira, emblemas de status, tabelas HTML largas e marcadores de comentário inline em XHTML Storage Format prolixo. Uma única página de RFC de arquitetura excede rotineiramente `25KB–60KB`.
2. **Despejos recursivos de árvore e diff (`confluence_get_space_page_tree`, `confluence_get_page_history`, `confluence_get_page_diff`):** Buscar toda a árvore de páginas de um espaço ou o diff de múltiplas revisões inunda o histórico da conversa com centenas de IDs de página, cadeias ancestrais e trechos brutos de diff HTML.

**Mitigações práticas de Camada 2:**
- Passe `include_content=false` em chamadas de árvore ou busca enquanto identifica os IDs das páginas alvo.
- Pagine `confluence_get_attachments` e `confluence_get_comments` estritamente, e inspecione `confluence_get_page_children` de forma incremental em vez de despejar árvores inteiras do espaço.
- Imponha a barreira de truncamento `>16KB` do `mcp-diet` (ou Atlassian `mcp-compressor --shrinkfit` acima de 20.000 caracteres) para que páginas XHTML carregadas de macros não explodam silenciosamente o histórico de contexto.

---

## Comparativo de 6 Soluções para Redução de Tokens MCP

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local; preserva o cache de prompt do Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; pacotes e CLI Python / TS / Rust | Suporte nativo a Streamable HTTP/OAuth + `--shrinkfit` (>20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon proxy local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e varredura SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Gateway Docker / Node.js + BD de apoio + Web GUI | Isola servidores wiki Atlassian dos workspaces de programação |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON prolixas | Proxy `stdio` transparente Python `terse-mcp` | Compressão estrutural sem perdas em listas JSON de busca/anexos |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **97,2%** no Confluence (`13.784 → 387` tok/rodada) | Pure Python 3.11+ stdlib, 0 deps externas | Dobragem BM25 `<0.2ms` sem deps + teto `16KB` + `token-autopsy` |

### `mcp-compressor` vs. `hardfence mcp-diet` para Confluence

A Atlassian Labs construiu o `mcp-compressor` especificamente para catálogos corporativos extensos como Confluence e Jira—tornando essa comparação especialmente direta:

- **Escolha Atlassian `mcp-compressor`** se você se conecta ao **Atlassian Cloud / Rovo via Streamable HTTP, SSE ou OAuth remoto**, ou deseja compressão multinível em Rust além de truncamento recuperável `--shrinkfit` (>20.000 caracteres) em endpoints locais e remotos.
- **Escolha `hardfence` (`mcp-diet` + `token-autopsy`)** se você executa `sooperset/mcp-atlassian` localmente via `stdio`, deseja zero binários/dependências externas (Pure Python 3.11+ stdlib), precisa de dobragem de **97,2%** (`13.784 → 387` tok/rodada) junto de seus outros MCPs locais e quer autópsia offline `token-autopsy` para detectar colapsos de cache de prompt. **Limitações honestas:** `mcp-diet` é apenas `stdio` hoje (sem Web UI, sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e impõe uma barreira rígida de truncamento `>16KB` em vez de codificação sem perdas ao estilo Terse.
- **Outras 4 opções:** **Anthropic Tool Search (`defer_loading`)** atende usuários exclusivos de Claude; **`mcpproxy-go`** adiciona quarentena TPA para catálogos mistos de terceiros; **MetaMCP** mantém o Confluence fora de perfis puros de código via workspaces Web GUI; **Terse** combina abaixo para consultas de grandes arrays estruturados de resultados CQL (note que ele encolhe estruturas JSON mais eficazmente do que blocos brutos de corpo XHTML, e deixa todos os `13.784` tokens da Camada 1 intactos sozinho).

---

## Autoauditoria CLI em 60 Segundos e Roteiro

Meça offline o peso do esquema do seu `mcp-atlassian` local (apenas Confluence ou Jira + Confluence combinados):

```bash
uvx hardfence mcp-audit
```

Verifique transcrições históricas de sessão para comparar inchaço de esquema na Rodada 1 contra picos de replay XHTML de `confluence_get_page`:

```bash
uvx hardfence autopsy --days 7
```

1. **Ação de Camada 1:** Dobre `mcp-atlassian` via `mcp-diet` (`387` tok/rodada), `mcp-compressor` (para Streamable HTTP/OAuth) ou `defer_loading` do Claude.
2. **Ação de Camada 2:** Use `include_content=false` em buscas/árvores e mantenha tetos de resposta (`16KB` ou `--shrinkfit`) ativados ao abrir páginas carregadas de macros.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o esquema minificado do Confluence MCP já corta 54,0% (13.784 → 6.345) antes mesmo da dobragem?
`sooperset/mcp-atlassian` é construído com FastMCP, que anexa `outputSchema` (`1.152` tokens), `_meta.fastmcp.tags` (`855` tokens), `annotations` (`556` tokens) e `title` (`174` tokens) em todas as 35 ferramentas—totalizando **2.737 tokens (19,9%)** de puro ruído de wrapper—além de `2.109` tokens de prosa instrutiva. A dobragem via `mcp-diet` vai ainda mais longe, cortando **97,2%** até **387 tokens/rodada**.

### 2. O que acontece se eu habilitar Confluence e Jira ao mesmo tempo no `mcp-atlassian`?
A contagem de ferramentas salta de 35 (`13.784` tokens) para **98 ferramentas (`36.274` tokens/rodada)**, violando o teto de 40 ferramentas do Cursor a menos que passe por um proxy de dobragem BM25 como `mcp-diet`, `mcp-compressor` ou `mcpproxy-go`.

### 3. Devo usar Atlassian `mcp-compressor` ou `hardfence mcp-diet` para Confluence?
Use **`mcp-compressor`** se você se conecta a servidores remotos Atlassian Streamable HTTP/OAuth ou precisa de `--shrinkfit` recuperável (>20.000 caracteres). Use **`hardfence mcp-diet`** se você executa `uvx mcp-atlassian` localmente sobre `stdio`, prefere zero dependências externas em Python 3.11+ e deseja diagnósticos de sessão unificados com `token-autopsy`.

### 4. Por que chamadas individuais de `confluence_get_page` consomem tantos tokens mesmo após dobrar esquemas?
O Confluence retorna XHTML Storage Format bruto contendo tags de layout, macros incorporadas de Jira/status e grandes tabelas HTML. Sempre restrinja as buscas CQL primeiro (`include_content=false`) e mantenha o truncamento `16KB` habilitado para barrar despejos gigantes de macros.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Benchmark Real de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Benchmark de Tokens de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Conhecimento e Workspace:** [Notion MCP](../tools/notion.md) · [GBrain MCP](../tools/gbrain.md) · [Google Drive MCP](../tools/google-drive.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
