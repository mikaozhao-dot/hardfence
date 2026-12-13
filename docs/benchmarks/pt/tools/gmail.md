# Benchmark de Tokens do Gmail MCP (`taylorwilsdon/google_workspace_mcp`): Auditoria de 14.167 Tokens/Turno e Análise de `anyOf` do Pydantic

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gmail.md) | [简体中文](../../zh-CN/tools/gmail.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

Integrar o Gmail a um fluxo de IA via `taylorwilsdon/google_workspace_mcp` (`gmail/*.py`) concede ao Claude Code, Cursor, Codex CLI ou Antigravity acesso direto à busca na caixa de entrada, leitura de mensagens/threads, inspeção em lote de threads, criação de rascunhos, envio de e-mails, anexos, marcadores e filtros.

Mesmo quando isolado apenas às suas **14 ferramentas de Gmail** (sem montar Calendar, Docs ou Drive da mesma suíte), o módulo do Gmail queima **14.167 tokens por turno**—uma média de **1.012 tokens por ferramenta**. Surpreendentemente, **52,9% de todo esse orçamento** vem de apenas duas ferramentas de composição recheadas de manuais docstring multipágina e código repetitivo `anyOf` anulável do Pydantic.

---

## Proveniência da Auditoria e Métricas-Chave

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído diretamente das definições Python FastMCP no repositório |
| **Alvo Upstream** | `taylorwilsdon/google_workspace_mcp` | Commit `519111dd6ab9e25c210827065185b0485f84ca4d` (`gmail/*.py`) |
| **Ferramentas Expostas** | **14** | Subconjunto Gmail de `google_workspace_mcp` (busca, leitura, lote, composição, marcadores, filtros) |
| **Custo Bruto de Esquema (Turno 1)** | **14.167 tok/turno** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Média de Tokens / Ferramenta** | **1.012 tok/ferramenta** | Maior média por ferramenta entre as 5 ferramentas de Comunicação e CRM auditadas aqui |
| **Custo com Esquema Minificado** | **3.890 tok/turno** | `-72,5%` imediatamente ao remover docstrings gigantes e ruído de `anyOf` |
| **Custo Dobrado (`hardfence mcp-diet`)** | **387 tok/turno** | **Redução de 97,3%** (microkernel `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)` | Descrições de topo = `8.401` tok (`59,3%`); `50` blocos `anyOf` (`44` anuláveis `T \| None`) |

---

## Anatomia da Camada 1: Docstrings de Composição de 7.500 Tokens e 44 Uniões Anuláveis `anyOf`

Inspecionar os esquemas JSON extraídos de `gmail/*.py` revela dois mecanismos combinados na Camada 1 que empurram um servidor de 14 ferramentas para além de 14k tokens:

1. **Concentração de docstrings em duas ferramentas (`59,3%` de participação de `description` de topo):** Strings `description` de nível superior consomem **8.401 de 14.167 tokens (59,3%)**, enquanto `inputSchema` ocupa **5.247 tokens** em 112 propriedades e 13 enums (37 valores). Apenas duas ferramentas—`draft_gmail_message` (**3.899 tokens brutos**, descrição de **7.667 caracteres**) e `send_gmail_message` (**3.601 tokens brutos**, descrição de **7.442 caracteres**)—respondem por **7.500 tokens (52,9% de todo o servidor)** ao embutirem regras completas de formatação HTML, tratamento de assinatura, cabeçalhos de resposta de thread e exemplos de uso diretamente em suas docstrings.
2. **Inflação de esquema `anyOf` `T | None` do Pydantic:** Nas 14 ferramentas, o FastMCP/Pydantic emite **50 blocos de união `anyOf`**, dos quais **44 são simples invólucros anuláveis `Optional[T]` (`T | None`)** (`anyOf: [..., {"type": "null"}]`). Só `draft_gmail_message` contém **17 blocos `anyOf`** e `send_gmail_message` contém **13**, empurrando o aninhamento do esquema para **profundidade 5–7**.

### As 5 Ferramentas Mais Pesadas em `taylorwilsdon/google_workspace_mcp` (`gmail/`)

| Posição | Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Principal Fator de Esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `draft_gmail_message` | **3.899** | 1.004 | Manual docstring de 7.667 chars + 17 blocos anuláveis `anyOf` do Pydantic |
| 2 | `send_gmail_message` | **3.601** | 796 | Manual docstring de 7.442 chars + 13 blocos anuláveis `anyOf` do Pydantic |
| 3 | `get_gmail_message_content` | **1.395** | 347 | Guia verboso de extração HTML vs. texto puro e parâmetros de formato |
| 4 | `get_gmail_thread_content` | **721** | 211 | Opções de formatação de carga de thread e docstrings de parâmetros |
| 5 | `manage_gmail_label` | **668** | 259 | Enums de ação de marcador (`create`/`update`/`delete`), enums de visibilidade e docs |

Como a prosa domina `gmail/`, a minificação de esquema sozinha derruba o servidor de **14.167 → 3.890 tokens (`-72,5%`)**, e a dobragem preguiçosa atrás do `hardfence mcp-diet` comprime tudo para **387 tokens/turno (`-97,3%`)**.

---

## Riscos da Camada 2: Cascatas de Resposta HTML e Endpoints em Lote Sem Limites

Assim que o agente começa a ler sua caixa de entrada, a **Camada 2 (`tools/call`)** rapidamente ofusca o custo de 14k de esquema da Camada 1:

1. **Cascatas HTML em lote e em threads (`get_gmail_messages_content_batch`, `get_gmail_threads_content_batch`, `get_gmail_thread_content`):** Buscar threads ou lotes de mensagens com `body_format="html"` ou `"raw"` devolve cabeçalhos MIME completos, blocos `<style>` inline de newsletters, marcação de rastreamento de marketing e cadeias aninhadas de resposta citada repetidas em cada mensagem da thread.
2. **Ausência de limites no esquema para anexos e listas de metadados (`get_gmail_attachment_content`, `list_gmail_labels`, `list_gmail_filters`):** Nenhuma dessas três ferramentas define limites `page_size` ou `format` em seu `inputSchema`, e `get_gmail_attachment_content` pode despejar cargas gigantes de anexos decodificados ou em base64 direto no histórico da sessão.

### Regras Práticas de Higiene para o Gmail

- **Padronize primeiro em texto e metadados:** Chame `get_gmail_message_content` com `format="metadata"` ou `body_format="text"` antes de solicitar HTML ou MIME bruto.
- **Evite varreduras `*_batch` às cegas:** Pagine `search_gmail_messages` com valores baixos de `page_size` e inspecione mensagens individuais de forma seletiva em vez de despejar threads de 20 mensagens em uma única chamada em lote.
- **Proteja leituras de anexos:** Nunca busque anexos grandes incondicionalmente; mantenha ativo um teto de truncamento de resposta de `16KB`.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

Em uma pilha completa de estação de trabalho (onde 5 servidores residentes totalizando **193 ferramentas = 99.331 tok/turno** dobram para **387 tok/turno**, `-99,6%`) ou em uma automação de e-mail + CRM, seis soluções reais tratam a sobrecarga de esquema e payload do Gmail de forma distinta:

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 proxies extras | Zero processos de proxy locais dentro do Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional | Claude Code, Cursor, Codex, Antigravity | 70%–97% de redução inicial | Núcleo Rust + CLI Python / TS / Rust | Suporta `stdio`, Streamable HTTP, OAuth e `--shrinkfit` (>20k caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Descoberta preguiçosa BM25 + quarentena contra Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker + DB + Web GUI | Isolamento visual de workspace (ex.: Operações de E-mail vs. Dev) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ (59,1% em JSON da API do GitHub) | Proxy transparente Python `terse-mcp` | Serialização sem perdas `__terse_dict__`/`__terse_table__` para listas repetitivas |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Camada 1 + Teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **97,3%** no Gmail (`14.167 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Dobragem BM25 `<0.2ms`, teto `16KB` para anexos/threads e perícia offline |

### Detalhamento das Soluções e Contrapartidas Honestas

1. **Anthropic Tool Search (`defer_loading`):** Adia `draft_gmail_message` e `send_gmail_message` dentro do Claude Code (~85% de economia inicial). *Contrapartida:* Preso à Anthropic API / Claude Code; não protege Cursor ou Codex CLI e não limita despejos de threads HTML de e-mail.
2. **Atlassian Labs `mcp-compressor`:** Remove docstrings verbosos entre níveis de compressão e oferece recuperação `--shrinkfit` (>20.000 caracteres) para cargas grandes de `get_gmail_thread_content`. *Contrapartida:* Exige pacotes compilados Rust/PyO3/napi-rs e não oferece autópsia histórica de faturamento de sessão.
3. **`mcpproxy-go`:** Útil ao conectar o Gmail junto a servidores de terceiros não confiáveis porque sua **quarentena TPA** sinaliza descrições de ferramentas modificadas e aplica portões de aprovação. *Contrapartida:* Gerenciamento mais pesado de daemon Go e nenhuma compressão JSON sem perdas na Camada 2.
4. **MetaMCP:** Permite isolar `"Inbox & CRM"` de `"Code"` por meio de namespaces na Web GUI. *Contrapartida:* Exige Docker/Node.js + banco de dados e ainda carrega todos os 14.167 tokens do Gmail antecipadamente sempre que o workspace `"Inbox & CRM"` está ativo.
5. **Terse:** Comprime campos estruturados repetitivos em respostas de Gmail em lote e listas de marcadores sem descartar dados. *Contrapartida:* Deixa as docstrings de composição de 7.500 tokens carregadas no Turno 1 se não for pareado com um dobrador de Camada 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa as 14 ferramentas do Gmail de **14.167 → 387 tokens/turno (-97,3%)**, bloqueia threads HTML descontroladas ou cargas de `get_gmail_attachment_content` em `16KB` (`16.384` bytes) e permite inspecionar picos históricos de falha de cache offline via `token-autopsy`. *Limitações honestas:* apenas `stdio` hoje (sem Web GUI e sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e realiza truncamento rígido `>16KB` em vez de codificação sem perdas ao estilo do Terse.

---

## Autoauditoria em 60 Segundos e Manual de Mitigação para Gmail

```bash
# 1. Medir offline o custo de esquema do Gmail + MCPs montados em paralelo
uvx hardfence mcp-audit

# 2. Verificar se cargas HTML de threads ou falhas de prefixo dominam os últimos 7 dias
uvx hardfence autopsy --days 7
```

- **Tire o imposto de composição do Turno 1:** Dobre `taylorwilsdon/google_workspace_mcp` atrás do **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) para que `draft_gmail_message` (`3.899` tok) e `send_gmail_message` (`3.601` tok) só sejam buscadas ao redigir ou enviar e-mails.
- **Contenha o inchaço de threads na Camada 2:** Force `body_format="text"`, evite chamadas `*_batch` em longas threads de newsletter e mantenha ativa a trava de resposta de `16KB`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que apenas duas ferramentas do Gmail consomem 52,9% dos tokens do servidor?
`draft_gmail_message` (`3.899` tok) e `send_gmail_message` (`3.601` tok) embutem manuais instrucionais de mais de 7.400–7.600 caracteres em suas docstrings somados a 30 invólucros anuláveis `anyOf: [..., {"type": "null"}]` do Pydantic. Juntas elas respondem por `7.500` dos `14.167` tokens brutos do servidor.

### 2. Por que a minificação corta o Gmail em 72,5% enquanto mal reduz alguns servidores OpenAPI?
Porque `59,3%` (`8.401` tok) do Gmail MCP é prosa de nível superior e `44` de suas `50` uniões `anyOf` são invólucros redundantes anuláveis `T | None`—ambos removidos com limpeza pela minificação de esquema do `hardfence` (`14.167 → 3.890` tok). A dobragem preguiçosa (`mcp-diet`) faz o restante do trajeto até `387` tokens/turno (`-97,3%`).

### 3. Esse número de 14.167 tokens inclui Google Drive, Docs e Calendar do `google_workspace_mcp`?
Não—`14.167` tokens cobre apenas as **14 ferramentas do Gmail** (`gmail/*.py`) em `taylorwilsdon/google_workspace_mcp`. Habilitar toda a suíte multi-serviço do Google Workspace multiplica ainda mais o custo inicial de esquema, tornando a dobragem preguiçosa ainda mais crítica.

### 4. Como posso impedir que `get_gmail_thread_content` estoure minha janela de contexto?
Passe `body_format="text"` em vez de `"html"` ou `"raw"`, inspecione mensagens isoladas via `get_gmail_message_content(format="metadata")` primeiro e execute atrás da trava de truncamento de `16KB` do `mcp-diet` (ou `--shrinkfit` da Atlassian).

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks Pares de Comunicação e Workspace: [Slack MCP](./slack.md) | [Feishu / Lark MCP](./feishu-lark.md) | [Google Drive MCP](./google-drive.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md)
