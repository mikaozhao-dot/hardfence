**Idiomas:** [English](../../en/tools/unreal-engine.md) | [简体中文](../../zh-CN/tools/unreal-engine.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Tokens do Unreal Engine MCP (`flopperam/unreal-engine-mcp`): Prosa de QA em Blueprints, Proliferação Procedural e Armadilhas de Despejo de Grafo

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Todas as seis ferramentas de redução de tokens abaixo são avaliadas com transparência quanto a pontos fortes e limitações reais (incluindo as restrições do `hardfence`: apenas `stdio`, Python `>=3.11`, sem Web UI/HTTP/OAuth e teto de `16KB`), e todas as medições podem ser auditadas localmente via `uvx hardfence mcp-audit`.

Com **11.588 tokens brutos** distribuídos em **43 ferramentas** (**média de 269 tokens por ferramenta**), o [`flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) parece modesto perto das pontes de vídeo/NLE de 30k–40k tokens. Porém, inspecionar seu esquema extraído expõe dois antipadrões didáticos reunidos em um único servidor: **checklists internos de verificação de QA embutidos em docstrings de Blueprint** e **mais de 12 ferramentas procedurais de propósito único para construção de mundos**, agravados por **despejos completos de grafo de Blueprint** em tempo de execução.

Quando `minify_tool_schema()` remove prosa verbosa, o esquema minificado do Unreal cai para **6.193 tokens (`53,4%` retidos)** — melhor que os `67,9%` do Unity, mas ainda mais de seis mil tokens pagos em todo Turno 1, a menos que seja dobrado sob descoberta preguiçosa (**387 tokens/turno**, **`-96,7%`**).

---

## Escopo de Medição e Selo de Proveniência

| Campo | Valor Verificado |
| :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** (`public_repo_extracted`) |
| **Referência de evidência** | [`https://github.com/flopperam/unreal-engine-mcp`](https://github.com/flopperam/unreal-engine-mcp) (commit `b1b495b7c396002108ecf5fed7853e5799be834c`, `Python/unreal_mcp_server_advanced.py`) |
| **Ferramentas expostas (`tool_count`)** | **43 ferramentas** |
| **Tokens de esquema bruto / turno** | **11.588 tokens** (**média de 269 tokens por ferramenta**) |
| **Esquema minificado (`minified_tokens`)** | **6.193 tokens** (`53,4%` do bruto; `-46,6%`) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-96,7%`** frente ao bruto) |
| **Tags de diagnóstico de inchaço** | `Verbose prose`, `Tool sprawl` |
| **Fórmula determinística de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Fronteira de proveniência:** As métricas de `unreal-engine` vêm da **Extração de esquema de repositório público**, calculada deterministicamente a partir de `Python/unreal_mcp_server_advanced.py` no commit fixado acima, e não de uma sonda `stdio` com o Unreal Editor em execução local.

Em uma estação de trabalho multi-ferramentas — onde nossa linha de base de 5 servidores (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`) já consome **99.331 tokens/turno em 193 ferramentas** (`387` dobrado, `-99,6%`) e o `comfy-mcp` (`39` ferramentas ≈ `19.341` tokens/turno; `17.510` na sonda v0.10.0) ultrapassa 118k — os `11.588` tokens do Unreal pesam diretamente sobre um prefixo já congestionado.

---

## Anatomia da Camada 1: Dois Vícios Distintos de Esquema em Um Servidor de 43 Ferramentas

Examinar todas as 43 ferramentas em `unreal-engine.json` mostra uma distribuição fortemente concentrada, na qual **apenas três ferramentas de grafo Blueprint geram 4.374 dos 11.588 tokens brutos (`37,7%` de todo o servidor)**:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | % Retida | Fator Estrutural de Inchaço |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `set_blueprint_variable_properties` | **1.888** | **522** | `27,6%` | Docstring de 4.823 chars com status internos de QA (`✅ PASS` / `⚠️ NOT returned` / `❌ UNRESOLVED`) + 23 props (`20 anyOf`) |
| 2 | `add_node` | **1.277** | **201** | `15,7%` | Docstring de 3.771 chars catalogando 23 tipos `K2Node` em 6 categorias |
| 3 | `set_node_property` | **1.209** | **304** | `25,1%` | Docstring de 3.157 chars cobrindo ações semânticas Fase 1–3 + 4 exemplos de código + 14 props (`10 anyOf`) |
| 4 | `create_suspension_bridge` | **548** | **296** | `54,0%` | Docstring de 960 chars + 13 parâmetros estruturais (`span_length`, `cable_sag_ratio`, `dry_run`, etc.) |
| 5 | `create_aqueduct` | **529** | **277** | `52,4%` | Docstring de 963 chars + 13 parâmetros estruturais (`arches`, `tiers`, `pier_width`, `dry_run`, etc.) |

### Vício 1: Checklists de QA e Manuais de `K2Node` Dentro das Docstrings
Diferente de `manage_physics` no Unity, as três maiores ferramentas Blueprint do Unreal incham por excesso de prosa. `set_blueprint_variable_properties` injeta **4.823 chars** de logs de status de QA (`✅ PASS`, `⚠️ NOT returned by get_variable_details()`, `❌ UNRESOLVED`, enums `/Script/...`) em todo turno, enquanto `add_node` e `set_node_property` embutem catálogos completos de `K2Node` e exemplos inline. Com o esquema minificado, essas três ferramentas caem de **4.374 para 1.027 tokens (`-76,5%`)**, mas as 40 ferramentas restantes ainda mantêm **6.193 tokens (`53,4%`)** fixos no contexto.

### Vício 2: Proliferação Procedural de Construção de Mundos e Artefatos Legados
Mais de uma dúzia de ferramentas são construtores geométricos de uso único (`create_pyramid`, `create_wall`, `create_tower`, `create_staircase`, `construct_house`, `construct_mansion`, `create_arch`, `create_maze`, `create_town`, `create_castle_fortress`, `create_suspension_bridge` com `548`, `create_aqueduct` com `529`), além de artefatos legados como `random_string` em `get_actors_in_level`. O dobramento preguiçoso por BM25 colapsa todas as 43 ferramentas para **387 tokens/turno (`-96,7%`)** até serem requisitadas explicitamente.

---

## Mecânica de Custos da Camada 2: Armadilhas de Despejo de Grafo Blueprint

Em tempo de execução, o **inchaço de resposta da Camada 2 (`tools/call`)** supera a Camada 1:
- **`read_blueprint_content` (`322` tokens brutos):** Todas as cinco flags booleanas (`include_event_graph`, `include_functions`, `include_variables`, `include_components`, `include_interfaces`) têm valor padrão **`true`**, despejando o Blueprint inteiro a menos que sejam desativadas explicitamente.
- **`analyze_blueprint_graph` (`287` tokens brutos):** Define `include_node_details`, `include_pin_connections` e `trace_execution_flow` como **`default: true`**, inundando o contexto com arrays massivos de `K2Node` e conexões de pinos.
- **`get_blueprint_function_details` (`include_graph: true` por padrão) e `get_actors_in_level` sem paginação:** Despejam JSON repetitivo pesado que é reenviado a cada turno seguinte.

Combine escopo estrito de flags (`include_event_graph=false`) com compressão sem perdas **Terse** (`40%–80%+` em arrays repetitivos) ou o **teto de `16KB` (`16.384 B`) do `hardfence`**.

---

## Comparação Justa: 6 Soluções de Redução de Tokens MCP para Unreal Engine

| Solução | Camada Principal | Suporte a Clientes e Transporte | Economia / Mecanismo | Limitações Reais e Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | Apenas Anthropic API e Claude Code | **~85%** de redução inicial via `defer_loading: true` | Preso ao ecossistema Claude; não porta para Cursor/Codex/Antigravity; zero compressão de respostas na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Camada 1 + corte opcional | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** iniciais via `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Depende de binários nativos Rust/PyO3/napi-rs; sem autópsia offline de faturamento ou colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Camada 1 + Segurança | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Descoberta preguiçosa BM25 + quarentena contra Tool Poisoning Attack (TPA) e SARIF | Daemon Go + Web UI embarcada + portões de quarentena adicionam sobrecarga operacional; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Camada 1 (Isolamento de Workspace) | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Isola o MCP de UE5 em seu próprio Workspace via Web GUI | Exige Docker/Node.js + DB; sem dobramento automático por turno dentro de um workspace ativo; manutenção upstream desacelerada |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Camada 2 (`tools/call`)** | Qualquer cliente `stdio` (empilhável) | **40%–80%+** de compressão JSON sem perdas (`__terse_dict__` / `__terse_table__`; 59,1% na GitHub API) | **Não dobra esquemas da Camada 1**; a superfície inicial de 11.588 tokens do UE5 permanece intacta salvo quando pareada com um proxy de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **`11.588 → 387` tok/turno (`-96,7%`)** via BM25 `<0,2ms` + trilho `16KB` + autópsia offline | **Somente `stdio`** (sem Web UI, HTTP remoto ou OAuth); requer **Python >=3.11**; truncamento rígido em `16KB` em vez de serialização sem perdas do Terse |

### Onde Cada Ferramenta se Encaixa Melhor no Desenvolvimento UE5

- **Sessões intensas de depuração de Blueprints:** Como `read_blueprint_content` e `analyze_blueprint_graph` retornam arrays repetitivos de nós e pinos, **empilhar o `Terse` abaixo de um proxy de Camada 1 (`hardfence mcp-diet` ou `mcp-compressor`)** entrega dobramento inicial para `387` tokens e compressão sem perdas de `40%–80%+` no grafo de Blueprint.
- **Configuração `stdio` autônoma com zero dependências entre Cursor + Claude Code:** O **`hardfence`** elimina `96,7%` do inchaço da Camada 1 do Unreal usando apenas stdlib do Python `>=3.11` (`0` dependências externas), enquanto limita despejos descontrolados de atores/grafos a `16KB`.

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Verificar offline a pegada de partida fria na Camada 1 do Unreal Engine + múltiplos servidores
uvx hardfence mcp-audit

# 2. Inspecionar transcrições de 7 dias para separar colapsos de cache de despejos de Blueprint
uvx hardfence autopsy --days 7
```

| Cenário de Unreal Engine MCP | Configuração Recomendada |
| :--- | :--- |
| Fluxo UE5 exclusivo no Claude Code sem proxy local | **Anthropic `defer_loading: true`** (lembre de restringir flags de `read_blueprint_content`) |
| `stdio` local multi-cliente (`Cursor` + `Claude Code` + `Antigravity`) | **`hardfence`** (`387` tok/turno + teto `16KB` + `token-autopsy`) ou **`mcp-compressor`** |
| Inspeções de grafos de Blueprint e listas de atores UE5 extensos sem truncamento | **Proxy de Camada 1 (`mcp-diet` / `mcp-compressor`) + `Terse`** |
| Gateway HTTP/SSE compartilhado em equipe ou MCPs comunitários não confiáveis | **`Atlassian mcp-compressor`** (HTTP/OAuth) ou **`mcpproxy-go`** (quarentena TPA) |

---

## Perguntas Frequentes (FAQ)

### 1. Por que apenas três ferramentas de Blueprint respondem por 37,7% dos tokens brutos de `unreal-engine-mcp`?
`set_blueprint_variable_properties` (`1.888` brutos), `add_node` (`1.277` brutos) e `set_node_property` (`1.209` brutos) incorporam checklists de verificação de QA de milhares de chars (`✅ PASS`, `⚠️ NOT returned`), catálogos `K2Node` e exemplos de código diretamente nas descrições das ferramentas — somando `4.374` dos `11.588` tokens brutos.

### 2. Por que `read_blueprint_content` estoura o contexto no meio da sessão mesmo com a Camada 1 dobrada?
Porque `include_event_graph`, `include_functions`, `include_variables`, `include_components` e `include_interfaces` vêm todos ativados por padrão (`true`), assim como todas as flags de rastreamento em `analyze_blueprint_graph`. Desative sempre as flags ociosas ou combine com **Terse** / o bloqueio de truncamento de `16KB` do `hardfence`.

### 3. O Unreal Engine MCP é mais leve que o Unity MCP e o Blender MCP?
Em tokens brutos de esquema na Camada 1, `unreal-engine` (**11.588** tokens, 43 ferramentas) fica entre [`blender`](../tools/blender.md) (**5.551** tokens, 26 ferramentas) e [`unity`](../tools/unity.md) (**32.856** tokens, 50 ferramentas). Após o dobramento com `hardfence mcp-diet`, todos os três colapsam para os mesmos **387 tokens/turno**.

### 4. O `hardfence` exige que o Unreal Editor esteja aberto durante `uvx hardfence mcp-audit`?
Se o seu servidor MCP configurado encapsular o script Python autônomo (`unreal_mcp_server_advanced.py`) que registra as ferramentas antes de conectar ao socket do plugin C++ do Unreal, `mcp-audit` lê `tools/list` imediatamente. Se sua variante adiar o registro até o socket do editor responder, mantenha o Unreal Editor aberto ao auditar.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCPs de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do Unity MCP](../tools/unity.md)
- [Benchmark de Tokens do Blender MCP](../tools/blender.md)
- [Benchmark de Tokens do After Effects MCP](../tools/after-effects.md)
- [Índice de Benchmarks em Português](../index.md)
