# SQLite MCP (`jparkerweb/mcp-sqlite`): Benchmark de Consumo de Tokens e Guia de Otimização

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/sqlite.md) | [简体中文](../../zh-CN/tools/sqlite.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As próprias restrições do `hardfence`—transporte apenas `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`—são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

O SQLite é a camada padrão de persistência local para protótipos, ferramentas CLI, aplicativos desktop e fixtures de teste—o que torna um servidor MCP de SQLite uma das primeiras pontes de banco de dados que desenvolvedores montam no Claude Code, Cursor, Codex CLI ou Antigravity. Durante as sondagens locais via `stdio` para este benchmark, também descobrimos um detalhe importante de compatibilidade de runtime: o pacote legado Python da Anthropic (`mcp-server-sqlite==2025.4.25`) falha imediatamente em ambientes modernos Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`), tornando a implementação ativa em Node/TypeScript [`jparkerweb/mcp-sqlite`](https://github.com/jparkerweb/mcp-sqlite) (`npx -y mcp-sqlite :memory:`) a linha de base funcional em `stdio` local.

Medido diretamente via sonda `stdio` ao vivo, o `jparkerweb/mcp-sqlite` expõe **`8` ferramentas** totalizando **`962` tokens brutos/rodada**. Embora o `hardfence mcp-diet` dobre essas `8` ferramentas para `387` tokens/rodada (`59,8%` de redução), o esquema exibe um artefato sutil do protocolo MCP 2025 (`execution: {"taskSupport": "forbidden"}`) e uma separação CRUD-mais-SQL cujos riscos reais de custo surgem nas **leituras irrestritas de tabela na Camada 2 (`tools/call`)**.

---

## Resumo do Benchmark e Fonte de Dados

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Servidor Avaliado** | `SQLite MCP (mcp-sqlite)` | Servidor `stdio` ativo JS/TS `jparkerweb/mcp-sqlite` |
| **Fonte de dados** | **Medição local em estação** | Sonda `stdio` ao vivo: `npx -y mcp-sqlite :memory:` (`mcp_probe.probe_server`) |
| **Ferramentas Expostas** | **8** | `db_info`, `query`, `list_tables`, `get_table_schema`, `create_record`, `read_records`, `update_records`, `delete_records` |
| **Consumo Bruto (`tools/list`)** | **962 tok/rodada** | `150` tokens de descrição + `577` tokens de `inputSchema` + `72` tokens de metadados `execution` (`120` em média por ferramenta) |
| **Esquema Minificado** | **742 tok/rodada** | `-22,9%` via `minify_tool_schema()` (remove metadados `execution` e encurta descrições) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 59,8%** (microkernel fixo `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Ruído de metadados` (`Metadata noise`) | `7,5%` (`72` tok) gastos em blocos de metadados `execution` do MCP 2025 nas 8 ferramentas |

---

## Análise da Camada 1: Divisão CRUD e Ruído de Metadados `execution` do MCP 2025

Ao contrário de wrappers SQL de ferramenta única como o [MySQL MCP](./mysql.md) (`77` tok, apenas `mysql_query`), o `jparkerweb/mcp-sqlite` separa operações estruturadas de tabela CRUD (`create_record`, `read_records`, `update_records`, `delete_records`) do SQL bruto (`query`) e da inspeção de catálogo (`db_info`, `list_tables`, `get_table_schema`):

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Divisão Descrição / Esquema | Fator Estrutural |
| :--- | :---: | :---: | :--- | :--- |
| `update_records` | **179** | 151 | `15` desc / `133` `inputSchema` | `table`, objeto `data` e objeto de filtro `conditions` (`profundidade 5`, `3` props) |
| `read_records` | **152** | 124 | `19` desc / `103` `inputSchema` | `table`, `conditions`, `limit` e `offset` (`profundidade 5`, `4` props) |
| `delete_records` | **135** | 108 | `16` desc / `89` `inputSchema` | `table` e objeto `conditions` (`profundidade 5`, `2` props) |
| `create_record` | **130** | 103 | `15` desc / `86` `inputSchema` | `table` e objeto `data` (`profundidade 5`, `2` props) |
| `query` | **116** | 89 | `21` desc / `68` `inputSchema` | String parametrizada `sql` e matriz `values` (`profundidade 5`, `2` props) |
| `get_table_schema` | **95** | 67 | `20` desc / `44` `inputSchema` | Parâmetro único `tableName` |
| `db_info` | **80** | 53 | `25` desc / `27` `inputSchema` | Inspeção sem argumentos de caminho/tamanho/contagem de tabelas |
| `list_tables` | **75** | 47 | `19` desc / `27` `inputSchema` | Enumerador de tabelas de usuário sem argumentos |

Principais descobertas da Camada 1 ao inspecionar o JSON bruto de `tools/list`:
1. **`execution: {"taskSupport": "forbidden"}` adiciona `72` tokens (`7,5%`) de puro ruído de metadados.** Cada uma das `8` ferramentas emite um objeto `execution` idêntico (~9 tokens por ferramenta). Embora `72` tokens pareça pouco isoladamente, explica por que a minificação cai imediatamente de `962 → 742` tokens (`-220` tokens entre `execution` e frases verbosas) sem alterar um único nome de parâmetro.
2. **ROI isolado moderado versus ROI forte em pacote.** Dobrar o `sqlite` sozinho (`962 → 387`, economizando `575` tok/rodada) entrega redução de `59,8%`—útil em sessões longas de 30 rodadas, embora bem menor do que dobrar o [MongoDB MCP](./mongodb.md) (`34.827` tok) ou o [Redis MCP](./redis.md) (`8.328` tok). Quando o `sqlite` participa de uma pilha multi-servidor na estação (como a linha de base de 5 servidores com `193` ferramentas = `99.331` → `387` tok/rodada, redução de `99,6%`), o dobramento remove todos os `962` tokens com custo marginal zero de microkernel.

---

## Análise da Camada 2: `read_records` Sem Limite e Inchaço de Estado Local em SQLite

Na depuração diária com agentes, os picos de tokens no SQLite vêm da **Camada 2 (`tools/call`)**, não de `tools/list`:

1. **`read_records` sem `limit` / `offset`:** Embora `read_records` exponha propriedades opcionais `limit` e `offset`, nenhuma delas é obrigatória no `inputSchema`. Um agente inspecionando um `cache.db`, `analytics.sqlite` ou conjunto extraído localmente sem `limit` puxa milhares de linhas em uma única carga JSON.
2. **Colunas largas `TEXT` com BLOB/JSON via `query`:** Bancos SQLite locais frequentemente armazenam cargas JSON serializadas, capturas HTML ou blobs base64 dentro de colunas `TEXT`. Um único `SELECT * FROM events LIMIT 25` pode injetar `30KB–100KB` de strings JSON escapadas no histórico da conversa.
3. **Descoberta repetida de esquema (`get_table_schema`):** Em bancos locais com 20–40 tabelas, agentes costumam chamar `list_tables` seguido por chamadas sequenciais a `get_table_schema`, acumulando rodadas redundantes de metadados de colunas.

### Checklist Prático de Mitigação para SQLite
- **Sempre forneça `limit` e `offset` em `read_records`** (ex.: `limit: 20`), ou use `query` com projeção explícita de colunas (`SELECT id, status, created_at` em vez de `SELECT *`).
- **Evite despejar blobs de texto em `TEXT`:** Inspecione tamanhos antes com `SELECT id, length(payload) FROM events LIMIT 10` antes de ler colunas brutas.
- **Limite respostas grandes automaticamente:** Mantenha ativa a barreira de truncamento `>16KB` do `hardfence mcp-diet` (com dicas de paginação) ou posicione o `Terse` à frente ao iterar sobre matrizes largas e homogêneas de linhas.

---

## Comparação de 6 Soluções de Redução de Tokens MCP para Pilhas SQLite

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Execução e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas API da Anthropic e Claude Code | ~85% inicial em catálogos grandes | Nativo (`defer_loading: true`), 0 processos extras | Zero middleware em fluxos exclusivos de Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial (`--shrinkfit` >20 mil caracteres) | Núcleo Rust; Python / TS / Rust + CLI (`stdio`, HTTP, OAuth) | Compressão multi-cliente + suporte HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Quarentena TPA + varredura de segurança SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão de *workspaces* | Node.js + Docker Compose + banco de dados + Web GUI | Isola ferramentas locais de DB de *workspaces* pesados de SaaS/vídeo |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 59,1% em JSON do GitHub; 40%–80%+ em matrizes de linhas | Proxy `stdio` transparente em Python (`terse-mcp`) | Desduplicação `__terse_table__` sem perdas em `read_records` / `query` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **59,8%** no `mcp-sqlite` (`962 → 387`); **99,6%** na pilha de 5 servidores (`99.331 → 387`) | Python `3.11+` stdlib puro, 0 deps externas, 0 chamadas de rede | Dobra BM25 sem deps + barreira `16KB` + `token-autopsy` |

### Compromissos Arquiteturais Honestos
- **Anthropic `defer_loading` / Tool Search** evita qualquer processo wrapper local dentro do Claude Code e da API da Anthropic, embora não possa ser reutilizado no Cursor, Codex CLI ou Antigravity e deixe despejos SQLite da Camada 2 sem compressão.
- **Atlassian `mcp-compressor`** remove ruído de esquema e oferece `--shrinkfit` opcional (>20 mil caracteres) em `stdio` e Streamable HTTP/OAuth, ao custo de dependências compiladas Rust/PyO3/napi-rs e ausência de forense offline de faturamento por sessão.
- **`mcpproxy-go`** adiciona quarentena contra *Tool Poisoning Attack* (TPA) e Web UI integrada, útil ao rodar servidores comunitários de terceiros, porém mais pesado do que o necessário se o `mcp-sqlite` for o único servidor local.
- **MetaMCP** isola servidores locais de banco em *workspaces* dedicados com Web GUI, embora Docker + Node.js + banco de suporte seja exagero para um arquivo SQLite leve, salvo se você já operar o MetaMCP centralmente.
- **Terse** (`terse-mcp`) mira exclusivamente na Camada 2—ideal quando `read_records` ou `query` retornam matrizes grandes de objetos uniformes, embora nunca reduza sozinho o esquema de `962` tokens na Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`)** dobra o `mcp-sqlite` junto aos seus outros servidores `stdio` para `387` tokens/rodada com zero dependências e zero chamadas de rede. **Limitações honestas:** o `hardfence` suporta apenas `stdio` hoje (sem Web UI, sem proxy remoto Streamable HTTP ou OAuth), exige Python `3.11+` e aplica um teto rígido de truncamento `>16KB` com dicas de paginação em vez de serialização estrutural sem perdas ao estilo do Terse.

---

## Roteiro de Autoauditoria em 60 Segundos e Configuração

```bash
# 1. Medir seus esquemas locais do SQLite + MCPs acompanhantes offline (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Identificar se cargas de query/read_records ou prefixos de esquema dominam sua conta
uvx hardfence autopsy --days 7
```

- **SQLite isolado (`962` tok):** o dobramento economiza `575` tokens/rodada (`59,8%`); dê atenção igual a passar `limit` + `offset` em `read_records` e manter colunas blob `TEXT` fora de `SELECT *`.
- **Workspace multi-servidor:** inclua o `mcp-sqlite` dentro do `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) para que todas as `8` ferramentas do SQLite se dobrem no microkernel compartilhado de `387` tokens e herdem a barreira de segurança de truncamento `>16KB`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que vocês sondaram o `jparkerweb/mcp-sqlite` em vez do `mcp-server-sqlite` oficial em Python?
Durante a sondagem local em `stdio`, o pacote PyPI `mcp-server-sqlite==2025.4.25` quebrou imediatamente sob Python 3.14 / `mcp` 2.x (`AttributeError: 'Server' object has no attribute 'list_resources'`). O pacote ativo JS/TS `jparkerweb/mcp-sqlite` (`npx -y mcp-sqlite :memory:`) inicializa de forma limpa sobre `stdio` e reflete o uso real em produção.

### 2. O que significa a classificação `Metadata noise` no benchmark do SQLite MCP?
Todas as `8` ferramentas do `jparkerweb/mcp-sqlite` incluem um bloco `execution: {"taskSupport": "forbidden"}` do MCP 2025 que consome `72` tokens (`7,5%` de todo o servidor de `962` tokens) sem adicionar nenhuma informação de esquema necessária para o modelo invocar o SQLite.

### 3. O `mcp-diet` economiza o suficiente no `mcp-sqlite` para valer a pena?
Apenas no `mcp-sqlite` (`962 → 387` tokens, redução de `59,8%`), ele economiza `575` tokens/rodada e adiciona a barreira de truncamento `>16KB` contra chamadas ilimitadas de `read_records`. Seu ROI sobe drasticamente quando o `sqlite` compartilha o microkernel de `387` tokens com servidores de banco de dados, navegador ou SaaS mais pesados.

### 4. Devo usar `read_records` ou `query` para minimizar tokens na Camada 2?
Use `read_records` com `limit` e `offset` explícitos para consultas filtradas simples e alterne para `query` sempre que precisar de projeção de colunas (para excluir colunas longas `TEXT` ou JSON) ou verificações prévias com `COUNT(*)` / `length()`.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark MCP de Bancos de Dados, Conhecimento e Escritório](../roundups/data-office-mcp-token-benchmark.md)
- [Benchmark do PostgreSQL MCP](./postgresql.md)
- [Benchmark do MySQL MCP](./mysql.md)
- [Benchmark do MongoDB MCP](./mongodb.md)
