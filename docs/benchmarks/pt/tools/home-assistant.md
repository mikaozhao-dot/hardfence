# Benchmark de Tokens do Home Assistant MCP (`homeassistant-ai/ha-mcp`): 87 Ferramentas, 88.301 Tokens/Rodada e 403 Blocos Anuláveis `anyOf`

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/home-assistant.md) | [简体中文](../../zh-CN/tools/home-assistant.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

`homeassistant-ai/ha-mcp` é o **#1 maior esquema de todas as Categorias 3 e 4**—e o **#2 maior servidor em todo o nosso benchmark de 50 ferramentas**. Em uma **Extração de esquema de repositório público** de seu catálogo padrão (`ENABLE_TOOL_SEARCH=false`), `ha-mcp` registra **87 ferramentas** totalizando **88.301 tokens por rodada** (`1.015` tokens por ferramenta em média).

Esse único servidor consome **44% de uma janela padrão de 200k de contexto na Rodada 1** antes que uma única entidade de casa inteligente seja consultada—e ultrapassa o teto de 40 ferramentas do Cursor em mais do que o dobro. Notavelmente, os mantenedores do `ha-mcp` reconheceram essa pegada e adicionaram um modo nativo `ENABLE_TOOL_SEARCH=true` (`/catalog/search`); enquanto isso, envolver o `ha-mcp` (ao lado de quaisquer outros servidores MCP `stdio`) dentro do `hardfence mcp-diet` comprime toda a pegada inicial para **387 tokens/rodada** (**-99,6%**).

---

## Procedência da Medição e Resumo Quantitativo

| Métrica | Valor extraído | Evidências e notas de metodologia |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extração estática do catálogo FastMCP completo (padrão `ENABLE_TOOL_SEARCH=false`) |
| **Repositório alvo** | `homeassistant-ai/ha-mcp` | `https://github.com/homeassistant-ai/ha-mcp` (`commit 8a94fece772e99be34ad539462a459c8659f5d7e`, `src/ha_mcp/tools/*.py` + `server.py`) |
| **Ferramentas expostas** | `87` | Automação multi-domínio Home Assistant, backup, logs, apps, integrações e controle de entidades |
| **Tokens brutos iniciais do esquema** | `88.301` tok/rodada | `38.960` `description` de topo (44,1%) + `46.645` `inputSchema` (52,8%) |
| **Média de tokens / ferramenta** | `1.015` tok | Maior esquema total na Categoria 3/4 (`88,3k`) e #2 no geral entre todas as 50 ferramentas avaliadas |
| **Tokens do esquema minificado** | `30.336` tok/rodada | `-65,6%` via `minify_tool_schema()`, porém `30.336` ainda supera pilhas inteiras |
| **Tokens dobrados (`mcp-diet`)** | **`387`** tok/rodada | **Redução de 99,6%** via microkernel `mcp_discover` + `mcp_invoke` |
| **Principais fatores de inchaço** | `Texto prolixo (Verbose prose)`, `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)` | `403` blocos `anyOf` Pydantic `T \| None` + docstrings monolíticas de múltiplos kilobytes |

---

## Por que `homeassistant-ai/ha-mcp` Atinge 88.301 Tokens (Análise da Camada 1)

A inspeção de `src/ha_mcp/tools/*.py` revela três fatores estruturais compostos por trás da conta de `88.301` tokens na Rodada 1:

1. **Docstrings monolíticas multi-modo (`38.960` tokens de topo = 44,1%):** Em vez de separar ações pequenas em ferramentas enxutas, `ha-mcp` empacota matrizes extensas de ações dentro de docstrings de uma única ferramenta. `ha_manage_backup` sozinha atinge **`4.208` tokens brutos** por causa de uma **docstring de topo de 10.176 caracteres (`2.795` tokens)** explicando 3 escopos × 9 ações de backup. Da mesma forma, `ha_config_set_helper` embute uma docstring de topo de `4.136` caracteres, `ha_set_integration` embute `4.018` caracteres e `ha_search` embute `3.457` caracteres.
2. **403 wrappers `anyOf` anuláveis FastMCP/Pydantic `T | None` (`46.645` tokens de `inputSchema`):** Em `635` propriedades (`max depth 9`, `41` enums totalizando `154` valores, `167` valores `default`), a tipagem Python `Optional[...]` gera **`411` blocos `anyOf`—dos quais `403` são boilerplate prolixo `anyOf: [..., {"type": "null"}]`**! Combinado a docstrings gigantes de parâmetros (`ha_manage_app` carrega `8.670` caracteres de descrições de parâmetros; `ha_get_logs` carrega `7.367` caracteres; `ha_get_integration` carrega `5.811` caracteres), mesmo **o esquema minificado só reduz `ha-mcp` para `30.336` tokens**.
3. **Nativo `ENABLE_TOOL_SEARCH=true` vs. dobragem multi-servidor:** O próprio `ha-mcp` entrega uma flag opcional `ENABLE_TOOL_SEARCH=true` (`/catalog/search`) especificamente para mitigar esse catálogo de 80k+. Contudo, `ENABLE_TOOL_SEARCH=true` se aplica apenas dentro do `ha-mcp`—se seu agente de casa inteligente ou homelab também monta GitHub, PostgreSQL, [Obsidian MCP](./obsidian.md) ou Playwright, a dobragem externa (`mcp-diet`, `mcp-compressor`, `mcpproxy-go` ou `defer_loading`) unifica todo servidor por trás de uma única camada de descoberta (`387` tokens no total).

### Top 5 Ferramentas Mais Pesadas em `homeassistant-ai/ha-mcp`

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de inchaço do esquema |
| :--- | :---: | :---: | :--- |
| `ha_manage_backup` | `4.208` | `1.021` | Docstring de topo de `10.176` caracteres (`2.795` tok) cobrindo 3 escopos × 9 ações de backup |
| `ha_manage_app` | `3.585` | `1.175` | Profundidade `9`, `30` props, `23` uniões `anyOf`, `8.670` caracteres de descrições de parâmetros |
| `ha_get_logs` | `3.146` | `1.017` | `7.367` caracteres de prosa de parâmetros entre modos de log system/core/supervisor/addon |
| `ha_get_integration` | `3.054` | `1.133` | `5.811` caracteres de descrições de parâmetros + flags de truncamento/filtro de diagnósticos |
| `ha_set_integration` | `2.706` | `842` | Docstring de topo de `4.018` caracteres + argumentos aninhados de fluxo de configuração |

---

## Risco de Custo da Camada 2: Despejos de Estado de 500–2.000 Entidades e Ferramentas de Leitura sem Limite

Mesmo com `ENABLE_TOOL_SEARCH=true` ou `mcp-diet` encolhendo a Camada 1 de `88.301` para `387` tokens, **explosões de payload na Camada 2 (`tools/call`)** podem preencher uma janela de contexto em duas rodadas em uma instância real do Home Assistant:

- **Catálogos maciços de entidades (`ha_get_overview`, `ha_get_state`, `ha_get_history`, `ha_get_logs`, `ha_get_automation_traces`):** Residências Home Assistant em produção comumente gerenciam **500 a 2.000+ entidades** (sensores Zigbee, luzes, medidores de energia, entidades climáticas, players de mídia). Chamar `ha_get_overview`, um `ha_get_state` sem filtro ou um `ha_get_history` / `ha_get_logs` irrestrito injeta dezenas de kilobytes de atributos de entidades, timestamps ISO e árvores de rastro de automação—e `ha_get_camera_image` / `ha_get_dashboard_screenshot` podem anexar grandes payloads binários/imagem.
- **14 ferramentas de leitura sem parâmetros `limit`/`offset`:** Ferramentas incluindo `ha_get_app`, `ha_config_get_automation`, `ha_config_get_dashboard`, `ha_config_get_script`, `ha_get_entity`, `ha_list_files`, `ha_config_get_yaml` e `ha_get_zone` não expõem limites de paginação em seus esquemas, retornando configurações completas em YAML/JSON literalmente.

### Mitigações Práticas de Camada 2 Nativas do `ha-mcp` + Controles de Proxy

1. **Sempre passe as flags nativas de compactação/resumo do `ha-mcp`:** Use `ha_get_logs(source="system", compact=true, limit=20)`, `ha_get_history(summary=true, limit=50, fields=...)` e `ha_get_integration(diagnostics_truncate_at_bytes=..., diagnostics_data_limit=...)` em vez dos despejos completos padrão.
2. **Pesquise de forma restrita antes de ler entidades:** Use consultas direcionadas `ha_search` por domínio/área em vez de despejar `ha_get_overview` em cada rodada da sessão.
3. **Ative `ENABLE_TOOL_SEARCH=true` ou envolva com `mcp-diet`:** Nunca execute o padrão `ENABLE_TOOL_SEARCH=false` exposto diretamente ao seu LLM (`88.301` tok/rodada). Envolver `ha-mcp` com `hardfence mcp-diet` derruba a Rodada 1 para **387 tokens** (**-99,6%**) e impõe uma barreira rígida de truncamento `>16KB` contra despejos descontrolados de `ha_get_history` / `ha_get_logs` (empilhe **Terse** se precisar comprimir sem perdas tabelas completas de estado de entidades >16KB).

---

## Comparativo de 6 Ferramentas de Redução de Tokens MCP para Fluxos Home Assistant

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Claude API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local ao rodar Claude Code para edições YAML/automação do HA |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; CLI Python / TS / Rust + HTTP | Suporta tanto `stdio` local quanto instâncias HA remotas Streamable HTTP (`--shrinkfit` >20.000 caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Contorna o teto de 40 ferramentas do Cursor com limpeza + segurança TPA e controles de aprovação |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker Compose + Web GUI | Separa `"Smart Home Ops"` de workspaces de código via GUI (ainda consome `88k` dentro do workspace HA sem dobragem) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em JSON prolixo (59,1% GitHub API) | Proxy transparente Python `terse-mcp` | Comprime arrays JSON repetitivos de estado/histórico de 500 entidades; **não** corta a taxa de `88.301` na Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **99,6%** no HA (`88.301 → 387`); **99,6%** na base de 5 servidores (`193` ferramentas, `99.331 → 387`) | Pure Python 3.11+ stdlib, 0 deps externas | Colapsa 87 ferramentas (`88,3k`) para `387` tok + teto `>16KB` e `token-autopsy` offline |

### Limitações Arquiteturais Honestas do `hardfence` no Home Assistant

- **Apenas `stdio` local (sem proxy HTTP/OAuth remoto ou Web UI):** Muitas configurações do Home Assistant executam o `ha-mcp` dentro de um NAS remoto ou Add-on do Home Assistant sobre HTTP/SSE em vez de `stdio` local. O `hardfence mcp-diet` exige Python `3.11+` e envolve apenas comandos `stdio` locais; para pontes HTTP/OAuth remotas, use **Atlassian `mcp-compressor`**, **`mcpproxy-go`** ou o próprio **`ENABLE_TOOL_SEARCH=true`** do `ha-mcp`.
- **Truncamento rígido `>16KB` vs. arrays de entidades sem perdas:** `hardfence` trunca respostas acima de `16KB` com orientação de paginação em vez de executar deduplicação sem perdas ao estilo **Terse** em grandes tabelas de estado com centenas de entidades.

---

## Autoauditoria em 60 Segundos e Roteiro de Configuração

```bash
# 1. Verifique se o ha-mcp está rodando com ENABLE_TOOL_SEARCH=false (88.301 tok/rodada)
uvx hardfence mcp-audit

# 2. Inspecione transcrições de 7 dias para taxa de inicialização a frio de 88k ou despejos gigantes de histórico
uvx hardfence autopsy --days 7
```

- **Pilha Homelab / Casa Inteligente + Automação:** Combinar `homeassistant-ai/ha-mcp` (`88.301` tok) com [n8n MCP](./n8n.md) (`13.530` tok) ou [Obsidian MCP](./obsidian.md) (`2.714` tok) ultrapassa `104.545` tokens brutos—envolver todos eles no `mcp-diet` derruba a Rodada 1 para **387 tokens/rodada**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `homeassistant-ai/ha-mcp` consome 88.301 tokens por rodada?
Três fatores se acumulam em suas `87` ferramentas: docstrings maciças multi-modo (`38.960` tokens, lideradas por `ha_manage_backup` com `4.208` tokens e descrição de `10.176` caracteres), `635` propriedades distribuídas em `46.645` tokens de `inputSchema`, e **`403` wrappers anuláveis `anyOf` Pydantic `T | None`** injetados pelo FastMCP.

### 2. O `ha-mcp` já não possui `ENABLE_TOOL_SEARCH=true`?
Sim—quando você define `ENABLE_TOOL_SEARCH=true`, `ha-mcp` alterna para o modo `/catalog/search` para evitar despejar todos os `87` esquemas na abertura (pois o padrão `ENABLE_TOOL_SEARCH=false` custa `88.301` tokens). Porém, a busca nativa cobre apenas o `ha-mcp`; se você executa múltiplos servidores MCP juntos, `hardfence mcp-diet`, `mcp-compressor` ou `mcpproxy-go` unifica todos os catálogos sob um único orçamento de descoberta (`387` tokens no `mcp-diet`).

### 3. Apenas o esquema minificado resolve o `homeassistant-ai/ha-mcp`?
Não o suficiente. O esquema minificado derruba `ha-mcp` em `65,6%` (`88.301 → 30.336` tokens), mas `30.336` tokens em `87` ferramentas ainda estoura o teto de 40 ferramentas do Cursor e desperdiça 30k tokens em toda inicialização a frio. A dobragem sob demanda (`387` tokens, **-99,6%**) é necessária.

### 4. Como impedir que `ha_get_state` e `ha_get_logs` estourem o contexto da Camada 2?
Passe `compact=true` e `limit=20` em `ha_get_logs`, `summary=true` e `fields` em `ha_get_history`, use filtros estreitos em `ha_search` antes de ler entidades individuais, e imponha um teto de truncamento `>16KB` (`hardfence mcp-diet`) ou compressão JSON sem perdas (**Terse**).

---

## Benchmarks Relacionados e Navegação

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Ferramentas Pares: [n8n MCP](./n8n.md) | [Obsidian MCP](./obsidian.md) | [WordPress MCP](./wordpress.md) | [Notion MCP](./notion.md)
