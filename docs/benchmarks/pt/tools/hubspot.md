# Benchmark de Tokens do HubSpot MCP (`@hubspot/mcp-server`): Auditoria de 11.753 Tokens/Rodada e Risco de Leitura sem Paginação

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/hubspot.md) | [简体中文](../../zh-CN/tools/hubspot.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

O servidor oficial `@hubspot/mcp-server` da HubSpot permite que agentes de IA no Claude Code, Cursor, Codex CLI ou Antigravity consultem objetos de CRM, criem registros e associações em lote, editem propriedades personalizadas de CRM, registrem interações e inspecionem fluxos de trabalho diretamente via `stdio` local.

A sondagem do servidor ao vivo revela **21 ferramentas consumindo 11.753 tokens brutos por rodada** (média de **560 tokens por ferramenta**). Essa pegada vem de uma combinação distinta de engenharia de prompt estruturada com emojis nas descrições das ferramentas, árvores de associação em lote de **profundidade 13**, enums de tipo de propriedade duplicados e—mais perigosamente na Camada 2—**8 de 12 ferramentas de leitura enviadas sem quaisquer parâmetros `limit` ou `page` de paginação**.

---

## Procedência da Auditoria e Métricas Principais

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Sonda `stdio` `tools/list` ao vivo em estação local (`mcp_probe.probe_server`) |
| **Alvo upstream** | `@hubspot/mcp-server` | `PRIVATE_APP_ACCESS_TOKEN=... npx -y @hubspot/mcp-server` |
| **Ferramentas expostas** | **21** | Objetos, busca, operações em lote, associações, propriedades, interações, workflows |
| **Custo bruto do esquema (Rodada 1)** | **11.753 tok/rodada** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Média de tokens / ferramenta** | **560 tok/ferramenta** | Impulsionada por `inputSchema` (`58,0%`) + blocos de descrição estruturados |
| **Custo do esquema minificado** | **5.037 tok/rodada** | `-57,1%` após remover blocos estruturados de prompt e `annotations` |
| **Custo dobrado (`hardfence mcp-diet`)** | **387 tok/rodada** | **Redução de 96,7%** (microkernel `mcp_discover` + `mcp_invoke`) |
| **Classificação de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | `inputSchema` = `6.816` tok; profundidade máxima `13`; `144` props; `10` enums (`57` valores) |

---

## Anatomia da Camada 1: Guardrails Estruturados com Emojis e Árvores CRM de Profundidade 13

A inspeção da resposta `tools/list` ao vivo do `@hubspot/mcp-server` destaca três padrões concretos de inchaço na Camada 1 entre suas 21 ferramentas (todas as 21 ferramentas também anexam `annotations` MCP, além de 18 valores `default`):

1. **Blocos de engenharia de prompt com emojis nas descrições (`3.576` tok):** Quase toda ferramenta embute orientações multi-seção de `🎯 Purpose`, `📋 Prerequisites` e `🛡️ Guardrails` (`Data Modification Warning...`) dentro de sua `description` de topo—atingindo **1.439 caracteres** em `hubspot-search-objects`, **1.073 caracteres** em `hubspot-create-property` e **1.043 caracteres** em `hubspot-create-engagement`.
2. **Árvores em lote de profundidade 13 e ASTs de busca de profundidade 10 (`6.816` tok = 58,0% em `inputSchema`):** `hubspot-batch-create-objects` atinge **profundidade JSON 13** ao longo de `inputs.items.properties.associations.items.properties.types.items.properties.associationCategory.enum[0]`. Enquanto isso, `hubspot-search-objects` (**1.252 tokens brutos**) chega à **profundidade 10** para sua AST `filterGroups -> filters -> operator` (carregando um **enum de operadores de 13 valores**: `EQ`, `NEQ`, `LT`, `LTE`, `GT`, `GTE`, `BETWEEN`, `IN`, etc.).
3. **Enums de esquema de propriedade duplicados:** `hubspot-create-property` (**1.180 tokens brutos**) e `hubspot-update-property` (**918 tokens brutos**) duplicam enums idênticos de 6 valores em `type` e 10 valores em `fieldType` em ambas as definições de ferramenta.

### Top 5 Ferramentas Mais Pesadas em `@hubspot/mcp-server`

| Posição | Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `hubspot-search-objects` | **1.252** | 503 | Prosa Purpose/Guardrails de 1.439 caracteres + `filterGroups` de profundidade 10 (enum de 13 operadores) |
| 2 | `hubspot-create-property` | **1.180** | 624 | Descrição de 1.073 caracteres + enums `type` (6 valores) e `fieldType` (10 valores) |
| 3 | `hubspot-update-property` | **918** | 544 | Duplica os enums DDL de propriedade `type` e `fieldType` |
| 4 | `hubspot-batch-create-associations` | **834** | 385 | Esquema aninhado de payload de associação em lote + prosa de guardrail |
| 5 | `hubspot-batch-create-objects` | **743** | 365 | Árvore `inputs -> associations -> types -> associationCategory` de **profundidade 13** |

Mesmo depois de o esquema minificado (`minify_tool_schema()`) cortar `11.753 → 5.037` tokens (`-57,1%`), 5.037 tokens continuam pesados ao lado de servidores de desenvolvimento e workspace. A dobragem via `hardfence mcp-diet` comprime todas as 21 ferramentas para **387 tokens/rodada (-96,7%)**.

---

## Riscos da Camada 2: 8 de 12 Ferramentas de Leitura sem Paginação (Despejos de Propriedades >50KB)

O risco da **Camada 2 (`tools/call`)** no HubSpot MCP é estruturalmente severo porque **8 de suas 12 ferramentas de leitura não expõem parâmetros `limit` ou `page`** em seu `inputSchema`:

1. **Despejos ilimitados de esquemas e propriedades (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`):** Em qualquer portal HubSpot maduro com centenas de propriedades personalizadas de Contact/Deal/Company, `hubspot-list-properties` retorna todas as definições de propriedades do portal e arrays de opções de lista suspensa de uma só vez (**ultrapassando 50KB facilmente**), enquanto `hubspot-get-workflow` despeja árvores completas de ações de workflow multi-ramo.
2. **Arrays de objetos CRM sem projeção (`hubspot-search-objects`, `hubspot-list-objects`, `hubspot-batch-read-objects`):** Chamar consultas de objetos sem uma lista mínima explícita de `properties` retorna objetos CRM inchados cheios de timestamps, flags `archived` e `associations` aninhadas que são reproduzidas a cada rodada seguinte.

### Regras Práticas de Higiene para HubSpot

- **Prefira consulta de propriedade única:** Chame `hubspot-get-property` ao inspecionar um campo específico em vez de despejar todo o catálogo do portal via `hubspot-list-properties`.
- **Sempre projete `properties` + `limit` + `after`:** Em `hubspot-search-objects` e `hubspot-list-objects`, passe apenas os 3–5 nomes de propriedades necessários, um `limit` pequeno (ex.: `10`–`25`), e pagine via `after`.
- **Imponha um teto de resposta de `16KB`:** Proteja as sessões contra explosões acidentais de `hubspot-list-properties` ou `hubspot-get-workflow` usando a barreira de truncamento de `16KB` do `mcp-diet`.

---

## Comparativo de 6 Soluções para Redução de Tokens MCP

Em estações de trabalho pesadas (onde uma linha de base de 5 servidores residentes totalizando **193 ferramentas = 99.331 tok/rodada** dobra para **387 tok/rodada**, `-99,6%`) ou pilhas de CRM + operações de marketing, seis soluções reais atacam o inchaço do HubSpot por ângulos complementares:

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Apenas Anthropic API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 proxies extras | Zero sobrecarga de proxy local dentro do Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional | Claude Code, Cursor, Codex, Antigravity | Redução inicial de 70%–97% | Núcleo Rust + CLI Python / TS / Rust | Suporta `stdio`, Streamable HTTP, OAuth e `--shrinkfit` (>20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Recuperação lenta BM25 + quarentena contra Tool Poisoning Attack (TPA) |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker + BD + Web GUI | Isolamento visual de workspaces (ex.: Growth/CRM vs. Engenharia) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ (59,1% na API do GitHub JSON) | Proxy transparente Python `terse-mcp` | Compressão sem perdas `__terse_table__` para arrays de registros e propriedades CRM |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **96,7%** no HubSpot (11.753 → **387** tok/rodada) | Pure Python 3.11+ stdlib, 0 deps externas | Dobragem BM25 `<0.2ms`, teto `16KB` contra despejos `>50KB`, autópsia offline |

### Detalhamento das Soluções e Limitações Honestas

1. **Anthropic Tool Search (`defer_loading`):** Adia ferramentas de DDL de propriedades e workflows dentro do Claude Code (~85% de redução inicial). *Limitação:* Preso à API da Anthropic / Claude Code; não cobre Cursor nem Codex CLI, e não limita respostas `hubspot-list-properties` de 50KB.
2. **Atlassian Labs `mcp-compressor`:** Remove guardrails com emojis e enums do HubSpot por trás de `get_tool_schema` + `invoke_tool`, e sua opção `--shrinkfit` (>20.000 caracteres) captura despejos descontrolados de `hubspot-list-properties`. *Limitação:* Exige pacotes nativos compilados e não oferece autópsia offline de cobrança de sessão.
3. **`mcpproxy-go`:** Ótimo para equipes que rodam HubSpot junto de MCPs da comunidade e precisam de **quarentena TPA** e um daemon Go local. *Limitação:* Gestão extra de daemon para desenvolvedores solo e sem compactação JSON sem perdas na Camada 2.
4. **MetaMCP:** Separa `"HubSpot RevOps"` de `"Code"` via namespaces em Web GUI. *Limitação:* Exige Docker/Node.js + banco de dados e ainda carrega todos os 11.753 tokens do HubSpot na abertura dentro do workspace de CRM ativo.
5. **Terse:** Comprime os arrays repetitivos de propriedades de CRM do HubSpot e os conjuntos de resultados de `hubspot-search-objects` sem perdas via `__terse_table__`. *Limitação:* Não reduz a taxa de esquema de 11.753 tokens na Rodada 1 a menos que seja empilhado sob um dobrador de Camada 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Dobra todas as 21 ferramentas do HubSpot de **11.753 → 387 tokens/rodada (-96,7%)**, intercepta despejos sem paginação `>50KB` de `hubspot-list-properties` ou `hubspot-get-workflow` em `16KB` (`16.384` B) e rastreia inchaço histórico de replay via `token-autopsy`. *Limitações honestas:* Apenas `stdio` hoje (sem Web UI e sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+**, e aplica truncamento rígido acima de `16KB` em vez de codificação sem perdas ao estilo Terse.

---

## Autoauditoria em 60 Segundos e Roteiro de Mitigação para HubSpot

```bash
# 1. Meça offline o custo de esquema do HubSpot + MCPs co-montados
uvx hardfence mcp-audit

# 2. Verifique os últimos 7 dias para despejos de listas de propriedades ou colapsos de cache de prompt
uvx hardfence autopsy --days 7
```

- **Elimine a taxa de 11.753 tokens na Rodada 1:** Envolva `@hubspot/mcp-server` com **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`defer_loading`**) para que esquemas de DDL de propriedades e associações em lote só carreguem quando solicitados.
- **Pare explosões da Camada 2 sem paginação:** Prefira `hubspot-get-property` em vez de `hubspot-list-properties`, imponha projeção de `properties` + `limit` em chamadas de busca/listagem, e empilhe **Terse** sob o `mcp-diet` se você processa grandes exportações de CRM.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `@hubspot/mcp-server` atinge 11.753 tokens com apenas 21 ferramentas?
Dois fatores se somam: a engenharia de prompt estruturada com emojis (`🎯 Purpose`, `📋 Prerequisites`, `🛡️ Guardrails`) adiciona `3.576` tokens de prosa, enquanto `inputSchema` (`6.816` tok = 58,0%) embute objetos de associação em lote de profundidade 13, `filterGroups` de busca de profundidade 10 e enums duplicados de `type`/`fieldType` entre `hubspot-create-property` e `hubspot-update-property`.

### 2. Por que as ferramentas de leitura do HubSpot são propensas a explosões de contexto na Camada 2?
Porque **8 de 12 ferramentas de leitura** (`hubspot-list-properties`, `hubspot-get-schemas`, `hubspot-list-associations`, `hubspot-get-workflow`, etc.) não expõem nenhum parâmetro `limit` ou `page` no esquema. Em portais maduros, chamar `hubspot-list-properties` despeja mais de 50KB de JSON de propriedades personalizadas em uma única rodada.

### 3. `hubspot-search-objects` do HubSpot suporta filtragem e paginação?
Sim—`hubspot-search-objects` suporta `filterGroups`, `properties`, `limit` e `after`. Sempre passe um array restrito de `properties` e um `limit` pequeno para manter os objetos de CRM retornados compactos.

### 4. Devo usar `Terse` ou `hardfence mcp-diet` para HubSpot?
Comece com `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) para cortar os esquemas da Rodada 1 em **96,7%** (`11.753 → 387` tok) e limitar leituras descontroladas sem paginação em `16KB`. Adicione **Terse** abaixo dele se o seu fluxo extrai regularmente listas de busca CRM de múltiplos registros entre `16KB` e `50KB` com alta repetição de chaves.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks Pares de CRM e Operações: [Salesforce MCP](./salesforce.md) | [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Stripe MCP](./stripe.md) | [Airtable MCP](./airtable.md)
