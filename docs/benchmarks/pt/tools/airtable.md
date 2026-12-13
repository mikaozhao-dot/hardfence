# Benchmark de Tokens do Airtable MCP (`airtable-mcp-server`): 5.569 Tokens, 36,2% de Sobrecarga em `outputSchema` e Projeção de Registros

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/airtable.md) | [简体中文](../../zh-CN/tools/airtable.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

À primeira vista, o `airtable-mcp-server` parece disciplinado: **16 ferramentas** totalizando **5.569 tokens/turno** (`348` tokens/ferramenta), com descrições ultraenxutas que somam apenas **200 tokens** em todo o servidor. Porém, inspecionar a carga ao vivo de `tools/list` revela a **maior razão metadado-para-prosa** de todo o nosso lote de Conhecimento e SaaS—**36,2% (`2.015` tokens)** do orçamento do Turno 1 do Airtable consiste em sobrecarga de protocolo fora de entrada (`outputSchema`, `annotations`, `execution`, `title`), com `outputSchema` sozinho consumindo **1.634 tokens (29,3%)**.

---

## Proveniência da Medição e Métricas da Linha de Base

| Métrica | Valor Medido | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | `mcp_probe.probe_server`: `AIRTABLE_API_KEY=... npx -y airtable-mcp-server` |
| **Ferramentas Expostas** | **16** | `list_records`, `search_records`, `list_bases`, `list_tables`, `describe_table`, `get_record`, `create_record`, `update_records`, `delete_records`, `create_table`, `update_table`, `create_field`, `update_field`, `create_comment`, `list_comments`, `upload_attachment` |
| **Pegada Bruta do Esquema (Camada 1)** | **5.569 tokens / turno** | Média de **348 tokens / ferramenta** |
| **Pegada com Esquema Minificado** | **2.541 tokens / turno** | Queda de **-54,4%**—quase inteiramente pela remoção de `outputSchema` e metadados MCP |
| **Pegada Dobrada (`mcp-diet`)** | **387 tokens / turno** | Redução de **93,1%** na Camada 1 (economiza `5.182` tokens/turno) |
| **Tags Principais de Inchaço** | `Esquemas profundos (Deep schemas)`, `Ruído de metadados (Metadata noise)` | `sum(desc)` soma apenas `200` tok contra `2.015` tok (`36,2%`) de campos de metadados |

---

## Diagnóstico do Esquema da Camada 1: 200 Tokens de Prosa vs. 2.015 Tokens de Metadados

Comparar o `airtable-mcp-server` a servidores cheios de prosa como o [Obsidian MCP](./obsidian.md) (`30,7%` em descrições) ou gigantes OpenAPI como o [Notion MCP](./notion.md) (`93,8%` em `inputSchema`) expõe uma assinatura de inchaço totalmente diferente:

- **Descrições ultraenxutas (`200` tokens no total):** Ao longo das 16 ferramentas, `description` tem média de apenas **12,5 tokens** por ferramenta—o próprio `list_records` usa uma descrição de 7 palavras.
- **`2.015` tokens (`36,2%`) de metadados puros de protocolo:** Cada ferramenta carrega quatro campos MCP auxiliares fora de `description` e `inputSchema`:
  - `outputSchema`: **`1.634` tokens (29,3% de todo o servidor)** descrevendo formatos de resposta JSON que a maioria dos clientes MCP nem exibe no prompt ativo de chamada de ferramenta.
  - `annotations`: **`175` tokens** (`readOnlyHint`, `destructiveHint`, etc.).
  - `execution`: **`144` tokens** (metadados `taskSupport`).
  - `title`: **`62` tokens** de títulos de exibição redundantes.
- **Curva resultante de minificação vs. dobragem:** Como `outputSchema` e metadados dominam ao lado de `2.821` tokens de `inputSchema` (profundidade máxima `7`, `3` enums / `8` valores), o esquema minificado sozinho corta o Airtable em **-54,4%** (`5.569 → 2.541` tokens), enquanto dobrar via `mcp-diet` reduz **93,1%** para **387 tokens/turno**.

### As 5 Ferramentas Mais Pesadas no `airtable-mcp-server`

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Principal Fator de Esquema |
| :--- | ---: | ---: | :--- |
| `list_records` | **528** | 287 | Descrição de 7 palavras, `inputSchema` rico de filtro/ordenação e `outputSchema` verboso |
| `describe_table` | **471** | 153 | Grande definição de opções de campo em `outputSchema` (`-67,5%` ao remover metadados) |
| `list_tables` | **449** | 123 | Enum `detailLevel` + `outputSchema` superdimensionado (`-72,6%` ao remover metadados) |
| `upload_attachment` | **444** | 261 | Estrutura aninhada de payload de anexo e metadados de resposta |
| `list_comments` | **432** | 161 | `outputSchema` de thread de comentários e campos de paginação (`-62,7%` na minificação) |

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

Em bases Airtable de produção, despejos de resposta da Camada 2 rapidamente superam a pegada de `5.569` tokens da Camada 1:

1. **Despejos de `list_records` sem projeção:** Chamar `list_records` sem `fields[]`, `maxRecords` ou `filterByFormula` retorna mais de 100 linhas completas—incluindo campos rich-text multilinha, arrays de URLs de anexos com metadados de miniatura e arrays de IDs de registros vinculados—repetindo nomes idênticos de colunas em absolutamente cada registro.
2. **Despejos completos de esquema `detailLevel` (`list_tables`):** Solicitar detalhes completos em uma base com várias tabelas retorna de uma só vez todo objeto JSON de ID de opção single-select/multi-select, cor e configuração de campo.

**Mitigações práticas para a Camada 2:**
- Sempre passe arrays de projeção `fields`, `maxRecords` restrito (ex.: `10–25`) e predicados `filterByFormula` em `list_records` / `search_records`.
- Inicie a descoberta da base com `list_tables` em nível baixo de detalhe antes de chamar `describe_table` em uma tabela-alvo específica.
- Mantenha ativa a trava de truncamento em `>16KB` do `mcp-diet`—ou empilhe o **Terse** (`__terse_table__`) ao puxar repetidamente listas tabulares de registros do Airtable.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 processos extras | Zero middleware local dentro do ecossistema Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial | Núcleo Rust; pacotes Python / TS / Rust + CLI | Compressão configurável + `--shrinkfit` (>20k caracteres) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e portões de aprovação |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Gateway Docker / Node.js + DB de apoio + Web GUI | Isola bancos de dados de CRM/Ops dos workspaces de código |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON verbosas | Proxy transparente `stdio` em Python `terse-mcp` | Deduplicação sem perdas `__terse_table__` em arrays de `list_records` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **93,1%** no Airtable (`5.569 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Remove inchaço de `outputSchema` (`387` tok) + teto `16KB` + `token-autopsy` |

### Contrapartidas ao Implantar com o Airtable MCP

- **Anthropic Tool Search (`defer_loading`):** Sem esforço se você usa apenas Claude Code, embora não comprima linhas JSON repetitivas de `list_records` na Camada 2 nem migre para Cursor/Codex CLI.
- **Atlassian `mcp-compressor`:** Excelente opção multi-cliente se você combina operações locais do Airtable com MCPs remotos HTTP/OAuth, além de `--shrinkfit` capturar despejos de `list_records` acima de 20k caracteres.
- **`mcpproxy-go`:** Útil quando o Airtable compartilha um catálogo `.mcp.json` com ferramentas comunitárias não confiáveis que exigem quarentena TPA.
- **MetaMCP:** Bom para desativar um workspace `"Ops & Airtable"` durante trabalho puro de código, embora dentro desse workspace todos os `5.569` tokens carreguem sem dobragem BM25.
- **Terse:** Excepcionalmente eficaz na saída da Camada 2 do Airtable. Como `list_records` emite dezenas de objetos `{id, createdTime, fields: {...}}` de formato idêntico, a compressão `__terse_table__` do Terse elimina nomes de campos repetidos sem perdas—basta empilhá-lo *por baixo* de um dobrador de Camada 1 para que o imposto de `5.569` tokens de esquema também desapareça.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Elimina todos os `2.015` tokens de sobrecarga de `outputSchema`/metadados e colapsa o Airtable de **5.569 → 387 tokens/turno (-93,1%)** com zero dependências. **Limitações honestas:** suporta apenas `stdio` hoje (sem Web GUI, sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e aplica uma trava rígida de truncamento `>16KB` em vez de codificação sem perdas ao estilo do Terse.

---

## Autoauditoria CLI em 60 Segundos e Guia Prático

Meça offline a pegada ao vivo de esquema e metadados do Airtable no Turno 1:

```bash
uvx hardfence mcp-audit
```

Audite sessões históricas para verificar se a sobrecarga de esquema no Turno 1 ou repetições de `list_records` sem projeção dirigem seu consumo de tokens:

```bash
uvx hardfence autopsy --days 7
```

1. **Limpeza na Camada 1:** Dobre `airtable-mcp-server` via `mcp-diet` (`387` tok/turno), `mcp-compressor`, `mcpproxy-go` ou Claude `defer_loading`.
2. **Otimização na Camada 2:** Sempre especifique `fields[]` + `maxRecords` + `filterByFormula` em `list_records`, e empilhe o **Terse** ao consultar tabelas largas de múltiplas linhas.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Airtable MCP perde 54,4% do seu tamanho (5.569 → 2.541) na minificação se as descrições são minúsculas?
Todas as 16 descrições somam apenas `200` tokens (`list_records` tem só 7 palavras). Em vez disso, **36,2% (`2.015` tokens)** reside em metadados MCP fora de entrada—principalmente `outputSchema` (`1.634` tokens), `annotations` (`175`), `execution` (`144`) e `title` (`62`). O esquema minificado remove esses metadados imediatamente, enquanto a dobragem via `mcp-diet` corta **93,1%** para **387 tokens/turno**.

### 2. Por que `list_records` ocupa apenas 528 tokens na Camada 1 e ainda assim é perigoso para o orçamento?
Respostas de Camada 2 de `list_records` expandem rapidamente quando chamadas sem projeção `fields[]` ou `maxRecords`, despejando mais de 100 linhas cheias de URLs de anexos, rich text e chaves de coluna repetidas que se reproduzem em cada turno seguinte.

### 3. O Terse funciona bem com o `airtable-mcp-server`?
Sim—os arrays uniformes de registros `{id, createdTime, fields}` do Airtable combinam perfeitamente com a serialização sem perdas `__terse_table__` do Terse na Camada 2, especialmente quando empilhado atrás de um dobrador de Camada 1 como `hardfence mcp-diet` ou `mcp-compressor`.

### 4. Como o Airtable MCP se compara ao Notion MCP e ao Supabase MCP?
O Airtable (`16` ferramentas, `5.569` tokens) é mais de 4× menor na entrada que o [Notion MCP](./notion.md) (`24` ferramentas, `23.921` tokens) e quase metade do tamanho do [Supabase MCP](./supabase.md) (`37` ferramentas, `10.500` tokens), mas compartilha o padrão do [Confluence MCP](./confluence.md) de alta sobrecarga de `outputSchema`/metadados (`36,2%` vs. `19,9%`).

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Dados e Escritório:** [Notion MCP](./notion.md) · [Supabase MCP](./supabase.md) · [Google Drive MCP](./google-drive.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
