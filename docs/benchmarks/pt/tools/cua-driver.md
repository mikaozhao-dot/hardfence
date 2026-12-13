**Idiomas:** [English](../../en/tools/cua-driver.md) | [简体中文](../../zh-CN/tools/cua-driver.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do CUA Driver MCP (`cua-driver`): 63 Ferramentas, 63.122 Tokens/Turno e Por Que Caches de Cliente Escondem 33,7% do Esquema

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa abaixo — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse — é avaliada de forma justa com sua arquitetura real, pontos fortes e contrapartidas, junto às próprias restrições do `hardfence` (hoje somente `stdio`, exige Python `>=3.11`, sem Web GUI/HTTP/OAuth e truncamento rígido de respostas em `16KB` / `16.384 B`). Todos os números de esquema podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Medição local em estação (`local_measured`):** Todas as métricas abaixo vêm de uma **Medição local em estação** executando `cua-driver mcp` diretamente via `stdio` (`63` ferramentas ao vivo = `63.122` tokens brutos; comparadas com transparência ao snapshot de cache normalizado na estação Antigravity = `41.836` tokens) e medidas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

O `cua-driver` é um servidor nativo de automação de uso computacional em desktop que expõe **63 ferramentas** para árvores de acessibilidade do macOS, entrada por coordenadas de pixel, ciclo de vida de janelas/apps, tela virtual (`agent_display`), badges de cursor, gravação de trajetórias e uma ponte de navegador embarcada. Essa amplitude traz um preço extraordinário na Camada 1: uma sonda `stdio` ao vivo de `cua-driver mcp` emite **`63.122` tokens brutos de esquema no Turno 1** (média de **`1.002` tokens por ferramenta**) — superando o `Firecrawl MCP` (`52.954` tokens), o [Playwright MCP](../tools/playwright.md) (`6.049` tokens), o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`9.165` tokens) e o [Filesystem MCP](../tools/filesystem.md) (`16` ferramentas = `5.769` tokens) somados.

Uma única ferramenta no `cua-driver` — `get_window_state`, com **`3.995` tokens** — custa mais no Turno 1 do que todas as 9 ferramentas do `gbrain` (`3.471` tokens) em nossa linha de base de 5 servidores na estação de trabalho (`davinci-resolve`: `37`/`39.780`; `libtv`: `70`/`38.413`; `chrome-devtools`: `33`/`9.165`; `editroom`: `44`/`8.502`; `gbrain`: `9`/`3.471` — **`193` ferramentas = `99.331` tokens/turno → `387` tokens/turno dobrados, `-99,6%`**). Ainda assim, como o `cua-driver` concentra **mais de 55%** do seu esquema em `outputSchema`, docstrings operacionais e metadados customizados, dobrá-lo atrás do `hardfence mcp-diet` reduz todos os `63.122` tokens para **`387` tokens/turno (`-99,4%`)**.

| Métrica | Valor Medido | Contexto Técnico |
|---|---:|---|
| **Fonte de dados** | `Medição local em estação` | Sonda `stdio` ao vivo de `cua-driver mcp` (`63` ferramentas) |
| **Ferramentas expostas (`tools/list`)** | `63` | Apps/janelas nativos do SO, entrada GUI, área de transferência, cursor, navegador embarcado, gravação e macros |
| **Imposto bruto inicial (`stdio` ao vivo)** | `63.122` tok/turno | Carga completa de protocolo incluindo `outputSchema`, `annotations`, `risk` e `capabilities` |
| **Snapshot de cache normalizado no Antigravity** | `41.836` tok/turno | Cliente remove `outputSchema`, `annotations`, `risk` e `capabilities` (`-33,7%`) |
| **Média por ferramenta** | `1.002` tok | Atrás apenas de `firecrawl` (`1.358`) e `sentry` (`1.149`) na Categoria 2 |
| **Esquema minificado (`minified_tokens`)** | `19.211` tok | **`-69,6%`** via `minify_tool_schema()` removendo prosa e blocos de saída/metadados |
| **Tokens dobrados (`hardfence mcp-diet`)** | `387` tok/turno | **`-99,4%`** (`mcp_discover` + `mcp_invoke` no microkernel) |
| **Tags de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `16.089` tok em `outputSchema` + `15.323` tok de prosa em `description` |

---

## Sonda ao Vivo vs. Delta do Cache do Cliente e Detalhamento de `top_heavy_tools`

### Por Que `cua-driver mcp` ao Vivo (`63.122`) Difere do Cache do Antigravity (`41.836`)
Auditar tanto a resposta ao vivo de `tools/list` de `cua-driver mcp` quanto o cache MCP da estação Antigravity explica uma discrepância frequentemente ignorada ao estimar sobrecarga MCP por arquivos locais de cliente:

- **`tools/list` em `stdio` ao vivo (`63.122` tokens):** Emite os campos completos da especificação MCP nas `63` ferramentas:
  - **`outputSchema` (`34/63` ferramentas):** `16.089` tokens (`25,5%` do esquema total)
  - **Prosa em `description` (`63/63` ferramentas):** `15.323` tokens (`24,3%`)
  - **`annotations` (`63/63` ferramentas):** `1.728` tokens (`2,7%`)
  - **`risk` (`63/63` ferramentas):** `1.629` tokens (`2,6%`)
  - **Metadados `capabilities` (`63/63` ferramentas):** `817` tokens (`1,3%`)
  - **Flags `deprecated` (`3/63` ferramentas) + chaves/enquadramento JSON e normalização `inputSchema`→`parameters`:** `142` tokens (`0,2%`) + `881` tokens (`1,4%`, ou seja, `1.023` tokens somados fora dos quatro blocos principais de metadados)
- **Cache normalizado do Antigravity (`41.836` tokens):** A inspeção de todos os `63` JSONs de ferramentas em cache (como `get_window_state.json`) confirma que o Antigravity normaliza definições para `['name', 'description', 'parameters']`, removendo `outputSchema`, `annotations`, `risk`, `capabilities` e `deprecated` antes de armazenar/encaminhar (`16.089 + 1.728 + 1.629 + 817 + 142 + 881 = 21.286` tokens removidos, batendo exatamente com `63.122 - 41.836 = 21.286`). Clientes que encaminham cargas brutas de `tools/list` — ou harnesses de API customizados — absorvem todos os **`63.122` tokens**, enquanto o Antigravity ainda absorve **`41.836` tokens** por partida fria antes de qualquer dobramento.

### As 5 Ferramentas Mais Pesadas (`top_heavy_tools`)

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Redução | Fator Principal de Peso do Esquema |
|---:|---|---:|---:|---:|---|
| 1 | `get_window_state` | `3.995` | `685` | `-82,9%` | `20` props de entrada (`since`, `query`, `tree_format`, `include_screenshot`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.); `description` = `996` tok; `outputSchema` = `1.120` tok |
| 2 | `start_session` | `2.428` | `809` | `-66,7%` | `5` props de entrada (`capture_scope`, `cursor_badge`, `cursor_motion`, `cursor_theme`, `session`); prosa extensa + `outputSchema` = `593` tok |
| 3 | `drag` | `2.263` | `761` | `-66,4%` | `17` props de entrada (`delivery_mode`, `ui_tree_revision`, `from_x/y`, `to_x/y`, `from_zoom`, `scope`, `post_action_wait`); `description` = `542` tok; `outputSchema` = `606` tok |
| 4 | `click` | `2.218` | `704` | `-68,3%` | `18` props de entrada (`element_token`, `capture_id`, `debug_image_out`, `delivery_mode`, `x`, `y`, `ui_tree_revision`); `description` = `451` tok; `outputSchema` = `606` tok |
| 5 | `hotkey` | `2.179` | `579` | `-73,4%` | `12` props de entrada; `description` = `656` tok; `outputSchema` = `606` tok |

Mesmo ferramentas fora do Top 5 carregam manuais de vários parágrafos: `start_recording` embute `1.175` tokens de descrição e `run_steps` embute `1.145` tokens explicando sintaxe DSL de macro, escala de coordenadas e heurísticas de fallback. Entre todas as 63 ferramentas (`list_apps`, `list_windows`, `get_window_state`, `verify_state`, `launch_app`, `kill_app`, `agent_display`, `bring_to_front`, `set_window_frame`, `invoke_menu`, `click`, `double_click`, `right_click`, `drag`, `type_text`, `press_key`, `hotkey`, `set_value`, `scroll`, `clipboard_read/write`, `get_screen_size`, `get_desktop_state`, 5 ferramentas `agent_cursor`, 11 ferramentas ponte `browser_*`, gravação/replay e auxiliares de sessão/macro), `minify_tool_schema()` sozinho reduz `63.122 → 19.211` tokens (`-69,6%`) — ainda deixando quase `20k` tokens expostos salvo se dobrados para `387` tokens/turno (`-99,4%`).

---

## Mecânica de Custos em Duas Camadas: Imposto Inicial de 63k vs. Bola de Neve de Acessibilidade + Capturas

### Camada 1: Quebra do Limite de 63 Ferramentas e Colapso Multi-Servidor
Com `63` ferramentas e `63.122` tokens (`41.836` mesmo após a limpeza de cache do Antigravity), o `cua-driver` rompe o teto de 40 ferramentas do Cursor **sozinho** e consome quase um terço de uma janela de contexto de 200k no Turno 1. Quando montado junto a ferramentas de código ou criação — como o [Filesystem MCP](../tools/filesystem.md) (`16` ferramentas / `5.769` tok) ou a linha de base de 5 servidores na estação (`193` ferramentas = `99.331` tok/turno) — cada pausa de 5 minutos observando a GUI ou disparo de subagente gera uma gravação massiva de cache.

### Camada 2: Bola de Neve da Árvore de Acessibilidade e Capturas Base64 em `tools/call`
Na automação GUI, a **Camada 2 (`tools/call`)** repete a cada ciclo ação-verificação:
- **Despejos de árvore sem filtro:** Chamar `get_window_state` com `full_output: true` (até `2.000` nós de UI) ou `tree_format: "both"` (emitindo tanto markdown quanto elementos JSON estruturados) pode retornar dezenas de milhares de tokens por passo. Da mesma forma, `list_windows` ou `get_desktop_state` em dezenas de apps em segundo plano despejam janelas irrelevantes.
- **Capturas base64 inline:** Passar `include_screenshot: true` sem `screenshot_out_file` injeta cargas PNG em base64 de vários kilobytes direto no array de mensagens, multiplicando o faturamento de tokens de visão em todos os turnos seguintes.

**Controles nativos do `cua-driver` na Camada 2 (e por que importam):** Felizmente, os engenheiros do `cua-driver` embutiram padrões sólidos de higiene de tokens diretamente em `get_window_state`:
- Usa por padrão **`tree_format: "markdown"`**, `max_elements: 250`, `max_depth: 25` e **`include_screenshot: false`**.
- Suporta **`since: "latest"`** (ou `<snapshot_id>`) para diffs incrementais de UI em vez de reler toda a árvore da janela após cada clique.
- Suporta filtragem por substring **`query`** para isolar botões, campos de entrada ou menus específicos.
- Suporta **`screenshot_out_file`** + `max_dimension` / `max_image_dimension` para gravar imagens de verificação visual em disco sem encher a transcrição do chat com bytes base64.

---

## Matriz Comparativa de 6 Soluções para Automação GUI de Desktop

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Reais no `cua-driver` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; Anthropic API / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 no servidor (`tool_search_tool_bm25_20251119`) | **~85%** de redução inicial | Somente Claude (não ajuda agentes desktop no Codex CLI, Cursor ou Antigravity); 0 controle de diff/truncamento na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige binários nativos; `--shrinkfit` ajuda em árvores AX >20k chars, mas sem perícia offline de cache `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário único Go compilado + Web UI embarcada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia inicial via BM25 (contorna tetos 40/128) | Útil para controlar ações destrutivas de GUI (`kill_app`, `run_script`), mas o daemon adiciona peso de configuração; sem compressão sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados com toggles por ferramenta e sobrescrita de metadados | Depende da granularidade da divisão de workspace | Isola o `cua-driver` fora de workspaces de codificação, mas dentro de um workspace GUI todas as 63 ferramentas ainda carregam por completo; exige Docker/DB; atrasos de manutenção no upstream |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas | MIT; Python (`terse-mcp==0.52.2`) proxy transparente | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em cargas GitHub; **40%–80%+** em JSON verboso | **0%** de redução na Camada 1 (deixa intacto o imposto inicial de `63.122` tok); melhor empilhado abaixo de um proxy de Camada 1 ao consultar arrays JSON de elementos AX |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT; stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0,2ms`, `minify_tool_schema()`, teto `16KB` + `token-autopsy` | **`99,4%`** no `cua-driver` (`63.122 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (sem Web GUI, HTTP ou OAuth); exige Python `>=3.11`; teto rígido de `16KB` trunca despejos AX gigantes salvo se `since: "latest"` / `query` forem usados |

---

## Autoauditoria CLI em 60 Segundos e Guia de Decisão por Cenário

Verifique se sua estação está pagando `63.122` ou `41.836` tokens no `cua-driver` e detecte vazamentos de despejo de árvore na Camada 2 offline:

```bash
# 1. Medir o peso do esquema stdio ao vivo (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Atribuir custos de 7 dias de sessões (esquemas no Turno 1 vs. replay da árvore AX)
uvx hardfence autopsy --days 7

# 3. Dobrar as 63 ferramentas do cua-driver para 387 tokens/turno (reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guia de Decisão
1. **Tarefa apenas de navegador (sem Finder nativo do macOS, DaVinci ou diálogos do sistema):** Prefira o [Playwright MCP](../tools/playwright.md) (`25` ferramentas / `6.049` tok) ou o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas / `9.165` tok) em vez de carregar a superfície de SO de `63` ferramentas do `cua-driver`.
2. **Automação GUI nativa no Cursor, Codex CLI, Antigravity ou Claude Code:** Sempre envolva o `cua-driver mcp` com **`hardfence mcp-diet`** (`63.122 → 387` tokens/turno, **`-99,4%`**) ou **`mcp-compressor`**, e imponha `since: "latest"`, `query`, `tree_format: "markdown"` e `screenshot_out_file`.
3. **Exclusivamente Claude Code:** Use **Anthropic Tool Search (`defer_loading: true`)** sem middleware extra.
4. **Hosts compartilhados de alta segurança exigindo aprovação em `kill_app` / `run_script`:** Use **`mcpproxy-go`** (portões `call_tool_destructive`) ou toggles por ferramenta do **MetaMCP**.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `cua-driver mcp` relata 63.122 tokens brutos em `tools/list` via `stdio` enquanto o snapshot de cache do Antigravity mostra 41.836 tokens?
O `cua-driver mcp` ao vivo emite metadados MCP completos em `63` ferramentas, incluindo `16.089` tokens de `outputSchema` (em `34/63` ferramentas), `1.728` tokens de `annotations`, `1.629` tokens de objetos `risk`, `817` tokens de `capabilities`, `142` tokens de `deprecated` (`3/63` ferramentas) e `881` tokens de enquadramento JSON e normalização `inputSchema`→`parameters` (`1.023` tokens combinados fora dos quatro blocos principais de metadados; `21.286` tokens no total). O Antigravity remove esses campos não essenciais ao normalizar seu cache (`name`, `description`, `parameters`), reduzindo a cópia em cache para `41.836` tokens — enquanto clientes `stdio` que repassam o catálogo bruto do servidor pagam todos os `63.122` tokens.

### 2. Por que apenas `get_window_state` consome 3.995 tokens — e quanto o `hardfence mcp-diet` economiza no `cua-driver`?
`get_window_state` empacota `20` parâmetros de entrada (`since`, `query`, `tree_format`, `screenshot_out_file`, `max_depth`, `max_elements`, etc.), `996` tokens de prosa instrucional em `description` e `1.120` tokens de `outputSchema` — tornando uma única ferramenta mais pesada que todas as `9` ferramentas do `gbrain` (`3.471` tokens). Dobrar o `cua-driver` atrás do `hardfence mcp-diet` substitui todas as 63 ferramentas pelo microkernel `mcp_discover` + `mcp_invoke` de `387` tokens (**`-99,4%`**).

### 3. Como `since: "latest"`, `query` e `screenshot_out_file` evitam a explosão de contexto na Camada 2 durante automação GUI nativa?
Passar `since: "latest"` retorna apenas elementos de UI que mudaram desde o snapshot anterior de `get_window_state` em vez de reenviar mais de 250 nós a cada turno; `query` filtra a árvore por substring antes da serialização; e `screenshot_out_file` (com `include_screenshot: false` quando inspeção visual não for necessária) evita injetar tokens de imagem base64 na transcrição da conversa.

### 4. Quando um agente deve usar `playwright` (`6.049` tok) ou `chrome-devtools` (`9.165` tok) em vez de `cua-driver` (`63.122` tok)?
Use o [Playwright MCP](../tools/playwright.md) para testes web headless determinísticos e automação de formulários, e o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tok) para inspeção ao vivo de DOM/CSS/console/rede no navegador — eles exigem 85%–90% menos tokens iniciais e fornecem seletores DOM confiáveis sem foco de janela do SO. Reserve o `cua-driver` para aplicativos desktop nativos do macOS, seletores de arquivo do sistema ou fluxos híbridos de GUI onde APIs restritas ao navegador não alcançam.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Resumo de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do Playwright MCP](../tools/playwright.md) (`25` ferramentas = `6.049` tok/turno)
- [Benchmark de Tokens do Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tok/turno)
- [Benchmark de Tokens do Filesystem MCP](../tools/filesystem.md) (`16` ferramentas = `5.769` tok/turno)
