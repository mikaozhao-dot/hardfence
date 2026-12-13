# Benchmark de Tokens do Google Drive MCP (`piotr-agier/google-drive-mcp`): 42.764 Tokens, Proliferação de Pacote com 131 Ferramentas e Esquemas de Aliases Duplicados

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/google-drive.md) | [简体中文](../../zh-CN/tools/google-drive.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

Instalar o `piotr-agier/google-drive-mcp` (`@piotr-agier/google-drive-mcp@2.14.1`) esperando um navegador leve de arquivos provoca um choque imediato: ele registra **131 ferramentas** consumindo **42.764 tokens/turno** logo no Turno 1. Extrair e analisar seu esquema completo `createMcpServer()` revela **três antipadrões combinados**—um pacote de 5 produtos do Google Workspace disfarçado de Drive, esquemas de aliases literalmente duplicados e uma contagem de ferramentas que viola silenciosamente tanto o teto de 40 ferramentas do Cursor quanto o limite rígido de 128 funções da OpenAI.

---

## Proveniência da Medição e Métricas da Linha de Base

| Métrica | Valor Extraído | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | `piotr-agier/google-drive-mcp` (`commit d26126ccd2d3e1145e82a6d96343b9063a84a7bb`, npm `@piotr-agier/google-drive-mcp@2.14.1`, `createMcpServer()` via `InMemoryTransport`) |
| **Ferramentas Expostas** | **131** | Excede o teto de 40 ferramentas do Cursor (3,3×) e o limite rígido de 128 funções da OpenAI |
| **Pegada Bruta do Esquema (Camada 1)** | **42.764 tokens / turno** | Média de **326 tokens / ferramenta** (`34.754` em `inputSchema`, `5.597` em `description`) |
| **Pegada com Esquema Minificado** | **29.624 tokens / turno** | A minificação economiza `-30,7%`, mas ainda deixa ~30k tokens na entrada |
| **Pegada Dobrada (`mcp-diet`)** | **387 tokens / turno** | Redução de **99,1%** na Camada 1 (economiza `42.377` tokens/turno) |
| **Tags Principais de Inchaço** | `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)`, `Proliferação de ferramentas (Tool sprawl)` | Profundidade máxima `9`; `75` enums (`294` valores enum) |

---

## Diagnóstico do Esquema da Camada 1: 3 Antipadrões Combinados

Inspecionar todas as 131 definições de ferramentas extraídas em `piotr-agier/google-drive-mcp` explica por que o `google-drive` é um dos servidores individuais mais pesados de toda a categoria escritório/SaaS:

1. **Cinco produtos Workspace empacotados em um único servidor (131 ferramentas):** Sob o nome `google-drive`, o pacote monta **Google Drive (30 ferramentas)**, **Google Docs (36 ferramentas)**, **Google Sheets (34 ferramentas)**, **Google Slides (25 ferramentas)** e **Google Calendar (6 ferramentas)**. Pedir a um agente para localizar um PDF no Drive injeta simultaneamente 34 esquemas de formatação de planilhas e 25 esquemas de layout de slides no Turno 1.
2. **Esquemas de aliases literalmente duplicados (~3.656 tokens para uma operação):** Diversos aliases de conveniência registram novamente exatamente o mesmo esquema gigante em vez de compartilhar ou ocultar nomes obsoletos:
   - `formatGoogleDocParagraph` (**1.793** tokens) é documentado explicitamente como `"Alias for applyParagraphStyle"` (**1.863** tokens)—ambos duplicam exatamente o mesmo `inputSchema` de estilização de parágrafo com 28 propriedades e 8 enums (`34` valores).
   - `formatGoogleDocText` (**648** tokens) duplica `applyTextStyle`, e `addSheet` (**160** tokens) funciona explicitamente como alias de `addSpreadsheetSheet`.
3. **Estouro silencioso de limites do cliente (tetos de 40 ferramentas e 128 funções):** Com **131 ferramentas**, conectar o `piotr-agier/google-drive-mcp` nativamente viola o limite da API de 128 funções da OpenAI antes mesmo de adicionar um segundo servidor, e deixa a recomendação de 40 ferramentas do Cursor mais de 3× para trás.

### As 5 Ferramentas Mais Pesadas em `piotr-agier/google-drive-mcp`

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Principal Fator de Esquema |
| :--- | ---: | ---: | :--- |
| `applyParagraphStyle` | **1.863** | 1.412 | 28 propriedades de alinhamento, bordas e sombreamento no Docs + 8 enums (34 valores) |
| `formatGoogleDocParagraph` | **1.793** | 1.412 | Alias duplicado exato de `applyParagraphStyle` carregando `inputSchema` idêntico |
| `styleDocTable` | **1.433** | 1.061 | Estruturas aninhadas de preenchimento de célula, cor RGB de borda e intervalo de tabela no Docs |
| `updateGoogleSheetIfUnchanged` | **1.083** | 414 | Instruções de verificação condicional de intervalo mais matrizes de atualização A1 |
| `getGoogleSheetCells` | **756** | 407 | Especificações multi-intervalo em notação A1, modos de renderização e toggles de grade |

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

Assim que um agente começa a ler documentos ou planilhas do Workspace, as cargas da Camada 2 escalam rapidamente:

- **Explosões por célula em planilhas (`getGoogleSheetCells`):** Retornar grades de células formatadas inclui coordenadas A1, fórmulas, `formattedValue` e structs de estilo para cada célula em intervalos largos—ultrapassando depressa `20KB–80KB` em planilhas operacionais.
- **Árvores JSON completas de documentos e apresentações (`getGoogleDocContent`, `getGoogleSlidesContent`):** Puxar cargas sem paginação de Docs ou Slides despeja árvores de elementos estruturais, trechos de estilo inline e notas de orador na transcrição.
- **Travessias irrestritas no Drive (`listFolder`, `search`):** Consultas amplas sem filtros estritos de `pageSize` / `query` devolvem centenas de registros de metadados de arquivos com arrays de proprietário/permissão.

**Mitigações práticas para a Camada 2:**
- Use leitores paginados de documentos (`readGoogleDocPaginated` / `getGoogleDocContentPaginated`) e intervalos A1 estreitos (`Sheet1!A1:F50`) no Sheets.
- Passe consultas `q` restritas e limites `pageSize` baixos em `listFolder` e `search`.
- Mantenha ativa a trava de truncamento em `>16KB` do `mcp-diet` (ou empilhe o **Terse** ao processar arrays repetitivos de linhas do Sheets).

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 processos extras | Carregamento preguiçoso nativo da Anthropic em catálogos gigantes |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial | Núcleo Rust; pacotes Python / TS / Rust + CLI | Compressão multi-cliente + HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Contorna tetos de 40/128 ferramentas + quarentena TPA |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende de toggles/divisão | Gateway Docker / Node.js + DB de apoio + Web GUI | Toggles por ferramenta permitem desligar Docs/Slides manualmente |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON verbosas | Proxy transparente `stdio` em Python `terse-mcp` | Compressão sem perdas `__terse_table__` em `getGoogleSheetCells` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **99,1%** no Google Drive (`42.764 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Colapsa 131 ferramentas em 2 metaferramentas (`387` tok) + teto `16KB` + auditoria |

### Contrapartidas ao Implantar com o Google Drive MCP

- **Anthropic Tool Search (`defer_loading`):** Corta a poluição inicial dentro do Claude Code, embora deixe clientes Cursor e compatíveis com o teto de 128 ferramentas da OpenAI desprotegidos.
- **Atlassian `mcp-compressor`:** Excelente proxy drop-in multi-cliente; colapsa a superfície de 131 ferramentas atrás de `get_tool_schema` + `invoke_tool` e adiciona `--shrinkfit` (>20k caracteres) para grandes leituras do Sheets.
- **`mcpproxy-go`:** Resolve explicitamente tanto o limite de 40 ferramentas do Cursor quanto o de 128 funções da OpenAI via recuperação BM25, enquanto coloca em quarentena descrições de ferramentas não confiáveis.
- **MetaMCP:** Sua interface de toggles por ferramenta é particularmente útil se você quiser desligar permanentemente todas as 25 ferramentas de Slides e 6 de Calendar no gateway—embora, para as 100 ferramentas restantes de Drive/Docs/Sheets, você ainda queira dobragem preguiçosa BM25.
- **Terse:** Valioso rio abaixo quando `getGoogleSheetCells` ou `listFolder` retornam arrays JSON tabulares repetitivos, mas inútil isoladamente contra o estouro de `42.764` tokens e do limite de ferramentas no Turno 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa todas as 131 ferramentas em `mcp_discover` + `mcp_invoke` (**387 tokens/turno, -99,1%**), resolvendo tanto o inchaço de tokens quanto o teto de 40/128 ferramentas em um único wrapper `stdio` sem dependências. **Limitações honestas:** suporta apenas `stdio` hoje (sem Web GUI, sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e aplica um teto rígido de resposta `>16KB` com dicas de paginação em vez de codificação sem perdas ao estilo do Terse.

---

## Autoauditoria CLI em 60 Segundos e Guia Prático

Meça se o seu servidor Google Drive já está ultrapassando 40k tokens ou quebrando limites de ferramentas do cliente:

```bash
uvx hardfence mcp-audit
```

Inspecione sessões históricas para separar falhas de cache de `42.764` tokens no Turno 1 de cargas superdimensionadas de `getGoogleSheetCells` / `getGoogleDocContent`:

```bash
uvx hardfence autopsy --days 7
```

1. **Correção obrigatória na Camada 1:** Dobre `piotr-agier/google-drive-mcp` atrás de `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` ou Claude `defer_loading`.
2. **Higiene na Camada 2:** Sempre pagine leituras do Docs e restrinja intervalos A1 do Sheets; empilhe o **Terse** se puxar grandes grades de planilha sem perdas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Google Drive MCP registra 131 ferramentas e 42.764 tokens?
O `piotr-agier/google-drive-mcp` é na prática uma suíte Workspace de 5 produtos: ele empacota Drive (30), Docs (36), Sheets (34), Slides (25) e Calendar (6) em um único servidor, e ainda duplica esquemas gigantes sob nomes aliases como `formatGoogleDocParagraph` (`1.793` tok) vs. `applyParagraphStyle` (`1.863` tok).

### 2. Por que o `piotr-agier/google-drive-mcp` falha ou descarta ferramentas na OpenAI e no Cursor?
Com **131 ferramentas**, ele excede silenciosamente o limite rígido da API de 128 funções da OpenAI e sobrecarrega o teto de 40 ferramentas do Cursor. Dobrá-lo atrás de um proxy de 2 ferramentas como `hardfence mcp-diet` (`387` tok/turno) ou `mcpproxy-go` torna todas as 131 capacidades descobríveis via BM25 enquanto expõe apenas 2–5 ferramentas ao modelo.

### 3. A minificação de esquema resolve o Google Drive MCP?
A minificação corta **-30,7%** (`42.764 → 29.624` tokens), mas **todas as 131 ferramentas permanecem registradas**, deixando ~30k tokens na entrada e ainda quebrando o limite de 128 funções. A dobragem preguiçosa da Camada 1 (**-99,1%** para `387` tokens) é necessária.

### 4. Como o Google Drive MCP se compara ao Gmail MCP?
Repare como o `piotr-agier/google-drive-mcp` explode por proliferação multissuperfície de 131 ferramentas (`42.764` tokens, média de `326`/ferramenta), enquanto o [Gmail MCP](./gmail.md) (`14` ferramentas = `14.167` tokens, média de `1.012`/ferramenta) explode por docstrings de 7.500 caracteres e uniões Pydantic `anyOf`. Ambos alcançam economia de >97%–99% quando dobrados atrás do `mcp-diet`.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Workspace e Docs:** [Notion MCP](./notion.md) · [Confluence MCP](./confluence.md) · [Gmail MCP](./gmail.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
