# Benchmark de Tokens do Stripe MCP (`@stripe/mcp@0.2.5`): Por que 22 Ferramentas de Pagamento Custam 6.357 Tokens/Rodada e Como Reduzir 93,9%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [简体中文](../../zh-CN/tools/stripe.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

Conectar um agente de IA de programação ou operação financeira diretamente ao Stripe via Model Context Protocol (MCP) torna consultas de clientes, verificação de faturas, atualizações de assinaturas e tratamento de disputas imediatos—até você inspecionar o peso do prompt na Rodada 1. Em uma **Medição local em estação** direta de `@stripe/mcp@0.2.5 --tools=all`, o servidor injeta **6.357 tokens por rodada** distribuídos em **22 ferramentas** (`289` tokens por ferramenta em média) antes mesmo de um único comando do usuário ser enviado. Dobrada por trás do `hardfence mcp-diet`, essa pegada inicial cai para **387 tokens/rodada** (**-93,9%**).

Criticamente, `@stripe/mcp@0.2.5` também é a **última versão `stdio` local** da linha `@stripe/mcp`: a partir de `@stripe/mcp@0.3.x`, a Stripe moveu as definições de ferramentas para o lado do servidor em seu endpoint remoto hospedado (`https://mcp.stripe.com`), o que altera tanto as escolhas de transporte quanto quais proxies de otimização conseguem envolvê-lo.

---

## Procedência da Medição e Resumo Quantitativo

| Métrica | Valor medido | Evidências e notas de metodologia |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Captura `stdio` `tools/list` ao vivo via `mcp_probe.probe_server` |
| **Comando de sondagem** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | Fórmula determinística de tokens: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Ferramentas expostas** | `22` | Catálogo completo `--tools=all` na última compilação `stdio` local (`0.2.5`) |
| **Tokens brutos iniciais do esquema** | `6.357` tok/rodada | `1.796` `description` de topo + `2.970` `inputSchema` + `1.591` `annotations`/`execution` |
| **Média de tokens / ferramenta** | `289` tok | Acima de APIs leves típicas devido à duplicação de prosa de argumentos e metadados |
| **Tokens do esquema minificado** | `3.031` tok/rodada | `-52,3%` apenas com remoção de esquema/metadados (`minify_tool_schema()`) |
| **Tokens dobrados (`mcp-diet`)** | **`387`** tok/rodada | **Redução de 93,9%** via microkernel `mcp_discover` + `mcp_invoke` |
| **Principais fatores de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | Duplicação de docstrings argumento a argumento + chaves universais `annotations` e `execution` |

---

## Por que o Stripe MCP Consome 6.357 Tokens Iniciais (Análise da Camada 1)

Diferente de wrappers OpenAPI gerados via REST que despejam mais de 100 endpoints brutos, `@stripe/mcp@0.2.5` registra apenas `22` ferramentas selecionadas de faturamento e documentação. Ainda assim, seu esquema bruto atinge `6.357` tokens (`289` tok/ferramenta) por causa de três mecânicas distintas na Camada 1:

1. **Duplicação de docstrings argumento por argumento (`1.796` tokens de descrição de topo):** As definições de ferramentas em TypeScript da Stripe enumeram manualmente os parâmetros em tópicos de prosa dentro da `description` de topo da ferramenta (por exemplo, `` `It takes several arguments:` `` seguido por `- name (str): ...`), e depois repetem exatamente as mesmas explicações dentro de `inputSchema.properties[*].description`. Em `create_coupon`, a prosa de topo consome 665 caracteres junto de 643 caracteres de descrições de propriedades. `update_subscription` embute 885 caracteres só em sua descrição de topo.
2. **Sobrecarga de metadados fora de `description` e `inputSchema` (`1.591` tokens = 25,0%):** Cada uma das `22` ferramentas carrega tanto `annotations` MCP (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) quanto um bloco `execution`. Juntas, essas duas chaves de metadados sem parâmetros adicionam `1.591` tokens—um quarto de toda a taxa da Rodada 1 do servidor.
3. **Esquemas aninhados de assinatura e enums de status (`Esquemas profundos`, `Enums redundantes`):** `update_subscription` atinge profundidade de aninhamento JSON `6` (`items.items.properties.id.type`) e carrega um enum `proration_behavior` de 4 valores; `list_subscriptions` embute um enum `status` de 8 valores; e `search_stripe_documentation` embute um enum de categoria de 8 valores.

### Top 5 Ferramentas Mais Pesadas em `@stripe/mcp@0.2.5`

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de inchaço do esquema |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | Prosa duplicada de argumentos (`665` + `643` caracteres) + validação de desconto/moeda |
| `update_subscription` | `599` | `239` | Docstring de topo de `885` caracteres + array `items` de profundidade 6 + enum `proration_behavior` |
| `update_dispute` | `570` | `268` | Docstring de topo de `683` caracteres + definições de envio de evidências + `annotations` |
| `list_subscriptions` | `366` | `201` | Enum `status` de assinatura de 8 valores + descrições de filtro `customer`/`price` |
| `list_disputes` | `323` | `159` | Prosa de cursor/limite de paginação + metadados de filtro `charge`/`payment_intent` |

Como `2.970` tokens ficam em `inputSchema` enquanto `3.387` tokens ficam em docstrings duplicadas e metadados `annotations`/`execution`, o minificador de esquema sem perdas do `hardfence` corta `@stripe/mcp` em **52,3%** (`6.357` → `3.031` tokens) antes mesmo da descoberta lenta começar. A dobragem por trás do `mcp-diet` reduz a pegada permanente da Rodada 1 para **387 tokens/rodada** (**-93,9%**), mantendo esse teto fixo de `387` tokens mesmo quando co-montado ao lado de servidores pesados de CRM ou automação como [HubSpot MCP](./hubspot.md) ou [n8n MCP](./n8n.md).

---

## Risco de Custo da Camada 2: Bola de Neve de Objetos Stripe em `tools/call`

Mesmo que `6.357` tokens de esquema na Camada 1 sejam modestos comparados a servidores monolíticos como [Home Assistant MCP](./home-assistant.md) (`88.301` tokens), o **inchaço de resposta da Camada 2 (`tools/call`)** escala rapidamente as sessões de faturamento:

- **Objetos JSON Stripe profundamente aninhados (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`):** Os payloads da API da Stripe são notoriamente amplos e profundamente aninhados. Cada objeto de fatura inclui blocos `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address` e `metadata`. Solicitar apenas `limit: 10` em `list_invoices` ou `list_payment_intents` retorna regularmente **16KB–40KB+** de JSON repetitivo, que então é reproduzido a cada rodada seguinte no histórico da conversa.
- **Busca de documentação sem limite (`search_stripe_documentation`):** A ferramenta de busca de documentação não expõe **nenhum parâmetro `limit`** em seu `inputSchema`—o que significa que consultas amplas (`"Stripe webhook signature verification"` ou `"Subscription proration"`) podem injetar múltiplos trechos de documentação de vários kilobytes diretamente na transcrição das mensagens.
- **Perdas de TTL de cache de prompt:** Na depuração de faturamento/suporte, engenheiros frequentemente pausam por mais de 5 minutos para inspecionar logs no Stripe Dashboard ou testar payloads de webhook localmente, invalidando caches de prompt do provedor e fazendo com que todo o prefixo `tools/list` e o JSON reproduzido de `tools/call` sejam recobrados em tarifas sem cache ou de gravação de cache.

### Mitigações Práticas de Camada 2 para Stripe MCP

1. **Aperte `limit` e pré-filtre IDs:** Sempre passe `limit: 5` a `limit: 10` em `list_invoices`, `list_payment_intents` e `list_subscriptions`, e filtre por `customer`, `payment_intent` ou `status` antes de buscar listas.
2. **Restrinja consultas de documentação:** Mantenha strings `question` em `search_stripe_documentation` estreitas e específicas a um único objeto de API ou código de erro.
3. **Limite ou comprima estruturalmente listas em lote:** Combine a dobragem da Camada 1 com a barreira determinística de truncamento `>16KB` do `hardfence` (evitando despejos acidentais de 50 faturas) ou empilhe **Terse** ao auditar listas tabulares de objetos Stripe onde preservar cada campo de item de linha sem perdas é importante.
4. **Considere o transporte v0.2.5 vs. v0.3.x:** Se você fixar `@stripe/mcp@0.2.5 --tools=all` (ou `--tools=invoices.read,customers.read`) sobre `stdio` local, qualquer proxy `stdio` (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, **Terse**) funciona diretamente. Se você migrar para o endpoint hospedado `https://mcp.stripe.com` (`@stripe/mcp@0.3.x`+), precisará de um proxy compatível com HTTP/OAuth (`mcp-compressor`, `mcpproxy-go`, MetaMCP) ou do `defer_loading` nativo da Anthropic.

---

## Comparativo de 6 Ferramentas de Redução de Tokens MCP para Fluxos Stripe

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local; funciona de forma limpa com `https://mcp.stripe.com` hospedado no Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; CLI Python / TS / Rust + OAuth/HTTP | Faz ponte tanto com `@stripe/mcp@0.2.5` (`stdio`) quanto com `https://mcp.stripe.com` (`HTTP` + OAuth) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Quarentena TPA e verificações SARIF ao misturar MCPs de pagamento e de terceiros |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + Web GUI | Isola workspaces `"Billing Ops"` dos workspaces diários de código sem editar JSON |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em JSON prolixo (59,1% GitHub API) | Proxy transparente Python `terse-mcp` | Deduplicação sem perdas `__terse_table__` / `__terse_dict__` em arrays profundos de `list_invoices` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **93,9%** no Stripe (`6.357 → 387`); **99,6%** na base de 5 servidores (`193` ferramentas, `99.331 → 387`) | Pure Python 3.11+ stdlib, 0 deps externas | Proxy BM25 offline sem dependências (`mcp-diet`) + autópsia `token-autopsy` e teto `>16KB` |

### Limitações Arquiteturais Honestas do `hardfence` no Stripe

- **Apenas `stdio` local (`@stripe/mcp@0.2.5` ou pontes `stdio` locais):** O `hardfence mcp-diet` não oferece Web UI nem proxy remoto Streamable HTTP / OAuth para o endpoint hospedado `https://mcp.stripe.com` (`0.3.x`) da Stripe. Se a sua equipe exige OAuth remoto sobre Streamable HTTP, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou **Anthropic `defer_loading`**.
- **Runtime Python `3.11+` e truncamento rígido de `16KB`:** Exige Python `3.11+` localmente e impõe um teto rígido de resposta `>16KB` com dicas de paginação em vez de codificação estrutural JSON sem perdas ao estilo **Terse**. Para fluxos que extraem arrays multi-página de `list_invoices` intactos, empilhe **Terse** ou restrinja `limit`.

---

## Autoauditoria em 60 Segundos e Roteiro de Configuração

Verifique se o esquema de `6.357` tokens do Stripe ou os payloads inchados de faturas na Camada 2 estão impulsionando o gasto da sua sessão antes de escolher o middleware:

```bash
# 1. Meça o peso exato do esquema na Rodada 1 em sua configuração MCP local (offline, 0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Inspecione os últimos 7 dias de sessões em busca de colapsos de cache de prompt e respostas grandes
uvx hardfence autopsy --days 7
```

- **Quando o Stripe roda isolado em `@stripe/mcp@0.2.5`:** Reduzir `--tools=all` (`22` ferramentas, `6.357` tok) apenas para escopos somente-leitura ou dobrar via `mcp-diet` corta a sobrecarga da Rodada 1 para **387 tokens**.
- **Quando o Stripe é co-montado com servidores de e-commerce e CRM:** Combine `@stripe/mcp@0.2.5`, [Shopify Dev MCP](./shopify.md) (`7.459` tok) e [HubSpot MCP](./hubspot.md) (`11.753` tok) atrás de um único wrapper `mcp-diet` para que o conjunto combinado de `25.569` tokens de esquema colapse para **387 tokens/rodada**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `@stripe/mcp@0.2.5` usa 6.357 tokens para apenas 22 ferramentas?
Dois padrões evitáveis inflam seu payload `tools/list`: toda ferramenta repete a documentação dos parâmetros tanto na `description` de topo quanto dentro de `inputSchema.properties[*].description` (`1.796` + `2.970` tokens), e todas as `22` ferramentas anexam `annotations` mais blocos `execution` (`1.591` tokens de pura sobrecarga de metadados).

### 2. O que mudou entre `@stripe/mcp@0.2.5` e `@stripe/mcp@0.3.x`?
`@stripe/mcp@0.2.5` é a última compilação `stdio` local com esquemas de ferramentas embutidos (`22` ferramentas sob `--tools=all`). Em `@stripe/mcp@0.3.x`, a Stripe moveu as definições de ferramentas para o endpoint remoto hospedado `https://mcp.stripe.com`, portanto proxies locais apenas `stdio` como `hardfence mcp-diet` se aplicam a configurações fixadas em `@stripe/mcp@0.2.5`, enquanto conexões OAuth remotas combinam com Atlassian `mcp-compressor`, `mcpproxy-go` ou Anthropic `defer_loading`.

### 3. Dobrar `@stripe/mcp` por trás do `mcp-diet` economiza dinheiro se eu usar apenas o Stripe?
Sim—em `@stripe/mcp@0.2.5 --tools=all`, a dobragem reduz a sobrecarga de esquema da Rodada 1 de `6.357` tokens para `387` tokens (**-93,9%**). A economia cresce ainda mais quando o Stripe compartilha um perfil `.mcp.json` com servidores como [Shopify Dev MCP](./shopify.md) ou [WordPress MCP](./wordpress.md), onde o microkernel de `387` tokens é amortizado entre todos os servidores montados.

### 4. Por que `list_invoices` e `list_payment_intents` ainda geram picos de contexto mesmo após dobrar esquemas?
Porque a dobragem da Camada 1 remove apenas os esquemas iniciais de `tools/list`. Uma única chamada `list_invoices` retornando 10–20 objetos completos de fatura Stripe injeta JSON profundamente aninhado de `lines.data`, `tax` e `payment_method_details` no histórico da conversa, onde é reproduzido a cada rodada seguinte. Passe `limit: 5`, filtre por `customer` e combine com a barreira de truncamento `16KB` do `hardfence` ou com a compressão sem perdas do **Terse**.

---

## Benchmarks Relacionados e Navegação

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Ferramentas Pares: [Shopify Dev MCP](./shopify.md) | [HubSpot MCP](./hubspot.md) | [Salesforce MCP](./salesforce.md) | [n8n MCP](./n8n.md)
