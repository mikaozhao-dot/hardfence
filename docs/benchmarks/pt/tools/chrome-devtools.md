**Idiomas:** [English](../../en/tools/chrome-devtools.md) | [简体中文](../../zh-CN/tools/chrome-devtools.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Chrome DevTools MCP: 33 Ferramentas, 9.165 Tokens/Turno e Como o Custo se Multiplica em Pilhas Multi-Servidor

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa abaixo — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse — é avaliada de forma justa com sua arquitetura real, pontos fortes e contrapartidas, junto às próprias restrições do `hardfence` (hoje somente `stdio`, exige Python `>=3.11`, sem Web GUI/HTTP/OAuth e truncamento rígido de respostas em `16KB` / `16.384 B`). Todos os números de esquema podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Medição local em estação (`local_measured`):** Todas as métricas deste benchmark vêm de uma **Medição local em estação** sobre o cache MCP da estação de trabalho Antigravity (`33` esquemas de ferramentas normalizados capturados do servidor Chrome DevTools MCP ativo) e foram medidas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

Visto isoladamente, o Chrome DevTools MCP parece enganosamente moderado: **33 ferramentas** consomem **`9.165` tokens brutos por turno** (média de **`278` tokens por ferramenta**), ficando bem abaixo de pesos-pesados como o [CUA Driver MCP](../tools/cua-driver.md) (`63` ferramentas = `63.122` tokens) ou o [Sentry MCP](../tools/sentry.md) (`79` ferramentas = `90.743` tokens), embora seja cerca de `51,5%` mais pesado que o [Playwright MCP](../tools/playwright.md) (`25` ferramentas = `6.049` tokens).

Em fluxos reais de engenharia e criação, porém, o Chrome DevTools MCP raramente roda sozinho. Em nossa linha de base residente de 5 servidores na estação de trabalho, o `chrome-devtools` permanece montado permanentemente ao lado de quatro servidores criativos e de conhecimento (`davinci-resolve`: `37` ferramentas / `39.780` tokens; `libtv`: `70` ferramentas / `38.413` tokens; `chrome-devtools`: `33` ferramentas / `9.165` tokens; `editroom`: `44` ferramentas / `8.502` tokens; `gbrain`: `9` ferramentas / `3.471` tokens), somando **`193` ferramentas = `99.331` tokens/turno**. Dobrar o catálogo com o `hardfence mcp-diet` reduz toda a pilha de 5 servidores — e o próprio `chrome-devtools` (`9.165` tokens) — para **`387` tokens/turno** (`-99,6%` na linha de base de 5 servidores; **`-95,8%`** no `chrome-devtools` isolado).

| Métrica | Valor Medido | Contexto Técnico |
|---|---:|---|
| **Fonte de dados** | `Medição local em estação` | Cache MCP da estação Antigravity (`33` esquemas normalizados) |
| **Ferramentas expostas (`tools/list`)** | `33` | Ferramentas de interação, DOM/CSS, console, rede, Lighthouse, heap e trace |
| **Imposto bruto inicial (`raw_tokens`)** | `9.165` tok/turno | `parameters` normalizados para `inputSchema`; injetados a cada partida fria |
| **Média por ferramenta** | `278` tok | Maior que `playwright` (`242` tokens por ferramenta) devido a esquemas CSS/emulação/logpoint |
| **Esquema minificado (`minified_tokens`)** | `6.073` tok | **`-33,7%`** sobre `9.165` via `minify_tool_schema()` (remoção de prosa e `$schema`) |
| **Tokens dobrados (`hardfence mcp-diet`)** | `387` tok/turno | **`-95,8%`** sobre `9.165` (`mcp_discover` + `mcp_invoke` no microkernel) |
| **Tags de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Redundant enums` | `1.555` tokens de descrição + repetição de `$schema` e `pageId` |

---

## Anatomia do Esquema e Detalhamento de `top_heavy_tools`

Inspecionar todas as 33 definições de ferramentas no esquema capturado do Chrome DevTools MCP revela três características estruturais:

1. **Parâmetros normalizados com zero sobrecarga de `outputSchema` ou `annotations`:** Ao contrário do `Firecrawl MCP` (`22.865` tokens de `outputSchema`) ou do [Playwright MCP](../tools/playwright.md) (`716` tokens de `annotations` MCP), o `chrome-devtools` traz `0` blocos `outputSchema` e `0` blocos `annotations`. Todos os `9.165` tokens vivem nos nomes das ferramentas, em `1.555` tokens de prosa em `description` e nas definições de parâmetros JSON Schema.
2. **Repetição de JSON Schema 2020-12 e boilerplate de `pageId`:** Todas as `33` ferramentas repetem `` `"$schema": "https://json-schema.org/draft/2020-12/schema"` `` e `` `"additionalProperties": false` ``, enquanto `31` das `33` ferramentas repetem exatamente o mesmo objeto de propriedade `` `"pageId": {"description": "Targets a specific page by ID.", "type": "number"}` ``.
3. **Matrizes densas de múltiplos enums e manuais operacionais em ferramentas de depuração:** Apenas cinco ferramentas respondem por **`2.905` tokens brutos (`31,7%` de todo o servidor)**:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Redução | Fator Principal de Peso do Esquema |
|---:|---|---:|---:|---:|---|
| 1 | `emulate` | `712` | `434` | `-39,0%` | 11 propriedades (`viewport`, `geolocation`, `userAgent`, `cpuThrottlingRate`, `extraHttpHeaders`, etc.) + 5 conjuntos de enum |
| 2 | `get_css_styles` | `602` | `266` | `-55,8%` | `description` de `307` tokens explicando ordem de cascata, `[overloaded]`, resolução de `var()` e paginação |
| 3 | `set_logpoints` | `587` | `147` | `-75,0%` | `description` de `248` tokens + exemplos inline de sintaxe entre `logpoints` e `pageId` |
| 4 | `evaluate_script` | `581` | `316` | `-45,6%` | 8 propriedades (`function`, `args`, `format` enum `["function","script"]`, `filePath`, `sourcePath`, `dialogAction`, `waitForStableDom`, `pageId`) |
| 5 | `list_console_messages` | `423` | `355` | `-16,1%` | 6 propriedades incluindo enum `types` de 20 itens (`"log"`, `"debug"`, `"info"`, ..., `"issue"`), `includeStackTraces`, `pageIdx`, `pageSize` |

Em toda a superfície de 33 ferramentas (`click`, `close_page`, `drag`, `emulate`, `evaluate_script`, `fill`, `fill_form`, `get_console_message`, `get_css_styles`, `get_network_request`, `handle_dialog`, `hover`, `lighthouse_audit`, `list_console_messages`, `list_network_requests`, `list_pages`, `navigate_page`, `new_page`, `performance_analyze_insight`, `performance_start_trace`, `performance_stop_trace`, `press_key`, `resize_page`, `screencast_start`, `screencast_stop`, `select_page`, `set_logpoints`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`, `type_text`, `upload_file`, `wait_for`), o esquema minificado via `minify_tool_schema()` reduz `9.165 → 6.073` tokens (`-33,7%`), principalmente cortando prosa de `get_css_styles` e `set_logpoints`, mas mantendo enums obrigatórios (`emulate`, `list_console_messages`) que ainda deixam mais de 6k tokens expostos.

---

## Mecânica de Custos em Duas Camadas: Imposto de Esquema vs. Bola de Neve em Execução

### Camada 1: Residência Permanente e Vulnerabilidade do TTL de Cache
Com `9.165` tokens, o `chrome-devtools` raramente causa pânico quando testado isoladamente. O problema é a **residência permanente**. A inspeção de navegador costuma ficar habilitada nas configurações globais de MCP enquanto engenheiros trabalham em código backend, DevOps ou — como documentado em nosso [Benchmark de MCPs de Vídeo](../roundups/video-mcp-token-benchmark.md) — pipelines de pós-produção (`193` ferramentas = `99.331` tokens/turno; `232` ferramentas > `118.000` quando as `39` ferramentas ≈ `19.341` tok/turno do `comfy-mcp` estão montadas).

Cada pausa de 5 minutos aguardando um build, uma auditoria do Lighthouse ou uma renderização local expira os caches de prompt do provedor, transformando aquele bloco de `9.165` tokens (mais quaisquer servidores co-montados) em uma nova gravação de prefixo sem cache. Pior: montar o `chrome-devtools` (`33` ferramentas, `9.165` tokens) ao lado de um único servidor grande como o `github` (`158` ferramentas) estoura imediatamente o teto de 40 ferramentas do Cursor se não estiver dobrado atrás de um proxy de descoberta.

### Camada 2: Bola de Neve de Cargas `tools/call` (Snapshots, Traces e Despejos de Console)
Mesmo após dobrar a Camada 1 para `387` tokens, o Chrome DevTools MCP pode explodir o contexto no meio da sessão via respostas da **Camada 2 (`tools/call`)** — que são reenviadas em cada turno subsequente no histórico da conversa:

- **Inflação completa da árvore de acessibilidade:** Chamar `take_snapshot` em uma SPA complexa (especialmente com `verbose: true`) retorna milhares de nós de acessibilidade marcados com UID. Pior ainda, **7 ferramentas de ação** (`click`, `drag`, `fill`, `fill_form`, `hover`, `press_key`, `upload_file`) expõem a flag booleana `includeSnapshot`; definir `includeSnapshot: true` reinjeta um snapshot de acessibilidade inteiro no histórico do chat após cada clique ou tecla digitada.
- **Enchentes não paginadas de rede e console:** Chamar `list_console_messages` com `includeStackTraces: true` ou `list_network_requests` sem paginação `pageIdx` / `pageSize` pode despejar megabytes de requisições de rastreadores de terceiros e stack frames minificados.
- **Diagnósticos e mídias pesadas:** `take_screenshot`, `lighthouse_audit`, `performance_start_trace` / `performance_stop_trace`, `screencast_start` e `take_heapsnapshot` geram cargas enormes salvo se gravados em disco.

**Mitigações nativas do esquema a aplicar:** O Chrome DevTools MCP já expõe os controles necessários para conter a Camada 2 — mantenha `includeSnapshot: false` (seu padrão) salvo quando uma mutação de UI alterar de fato o estado de navegação, passe sempre `pageIdx` e `pageSize` em `get_css_styles`, `list_console_messages` e `list_network_requests`, e passe `filePath` ou `outputDirPath` (suportado em **9 ferramentas**: `evaluate_script`, `get_network_request`, `lighthouse_audit`, `performance_start_trace`, `performance_stop_trace`, `screencast_start`, `take_heapsnapshot`, `take_screenshot`, `take_snapshot`) para que artefatos pesados fiquem no disco em vez de entrar na transcrição do LLM.

---

## Matriz Comparativa de 6 Soluções para Pilhas MCP de Navegador e Desenvolvimento

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Reais no `chrome-devtools` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; Anthropic API / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 no servidor (`tool_search_tool_bm25_20251119`) | **~85%** de redução inicial | Preso à Claude API / Claude Code; não porta para Cursor, Codex CLI ou Antigravity; 0 compressão na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Exige bindings nativos compilados; sem autópsia offline de faturamento ou perícia de colapso de prompt-cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário único Go compilado + Web UI embarcada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia inicial via BM25 (contorna tetos 40/128) | Ciclo de daemon + Web UI adicionam peso operacional para depuração local; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados com toggles por ferramenta e sobrescrita de metadados | Depende da granularidade da divisão de workspace | Pilha pesada com Docker/DB; sem dobramento BM25 automático por turno dentro de um workspace ativo; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas | MIT; Python (`terse-mcp==0.52.2`) proxy transparente | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em cargas GitHub; **40%–80%+** em JSON verboso | **0%** de redução na Camada 1 (`9.165` tok/turno permanecem intactos); sobrecarga única de formato; melhor empilhado sob um proxy de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT; stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0,2ms`, `minify_tool_schema()`, teto `16KB` + `token-autopsy` | **`95,8%`** isolado (`9.165 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (sem Web GUI, HTTP ou OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` descarta linhas excedentes de DOM/rede em vez de serialização sem perdas |

### Comparação Prática em Cargas de Navegador
- **Onde o `hardfence` vence:** Se o `chrome-devtools` (`33` ferramentas, `9.165` tokens) reside dentro de uma linha de base de 5 servidores (`193` ferramentas = `99.331` tokens), o `mcp-diet` reduz toda a superfície do Turno 1 para `387` tokens (`-99,6%`) sem dependências externas, enquanto seu trilho de truncamento de `16KB` impede que uma chamada sem paginação de `take_snapshot` ou `list_network_requests` estoure a sessão antes de você notar.
- **Onde o `Terse` ou `filePath` vencem o `hardfence`:** O truncamento rígido em `16KB` corta entradas finais de rede ou regras CSS com dicas de paginação, enquanto o `Terse` preserva 100% dos arrays JSON estruturados (como metadados de `list_network_requests`) com compressão de `40%–80%+`, e o parâmetro nativo `filePath` do Chrome DevTools preserva traces/snapshots completos em disco para inspeção seletiva via `grep`.
- **Onde `mcp-compressor` / `mcpproxy-go` vencem:** Se o seu Chrome DevTools MCP roda sobre Streamable HTTP remoto em um contêiner CI ou ao lado de MCPs comunitários não verificados que exigem quarentena TPA, o `mcp-compressor` ou o `mcpproxy-go` atendem transportes e portões de segurança que o `hardfence` (somente `stdio`) não suporta.

---

## Autoauditoria CLI em 60 Segundos e Guia de Decisão por Cenário

Execute uma auditoria local sem acesso à rede contra sua configuração MCP ativa em menos de 60 segundos:

```bash
# 1. Medir o peso do esquema no Turno 1 em todos os servidores stdio configurados
uvx hardfence mcp-audit

# 2. Verificar logs de sessão de 7 dias para separar colapsos de cache de bola de neve na Camada 2
uvx hardfence autopsy --days 7

# 3. Dobrar pilhas multi-servidor pesadas para 387 tokens/turno (totalmente reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guia de Decisão
1. **Usando Claude Code exclusivamente:** Ative **Anthropic Tool Search (`defer_loading: true`)** para ~85% de redução inicial sem proxy, e passe `filePath` em traces e capturas de tela.
2. **Montando `chrome-devtools` (`9.165` tokens) em uma estação `stdio` mista (Claude Code, Cursor, Codex CLI, Antigravity):** Envolva seu `.mcp.json` com **`hardfence mcp-diet`** (`99.331 → 387` tokens/turno na linha de base de 5 servidores) ou **`mcp-compressor`** (`70%–97%`).
3. **Executando apenas asserções headless de UI e preenchimento de formulários (sem cascata CSS, logpoints ou snapshots de heap):** Considere migrar para o [Playwright MCP](../tools/playwright.md) (`25` ferramentas = `6.049` tokens), pois economiza `3.116` tokens brutos iniciais em comparação ao `chrome-devtools` (`9.165` tokens), ou use workspaces do MetaMCP para manter o DevTools (`33` ferramentas = `9.165` tokens) desacoplado durante sessões puramente backend.
4. **Analisando repetidamente logs JSON extensos de rede:** Empilhe o **Terse** abaixo do seu proxy de dobramento na Camada 1 e aplique paginação `pageIdx`/`pageSize`.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o Chrome DevTools MCP custa 9.165 tokens para apenas 33 ferramentas — e por que isso importa em uma pilha de 5 servidores?
Mesmo sem `outputSchema` nem `annotations`, o Chrome DevTools MCP embute `1.555` tokens de instruções verbosas (apenas `get_css_styles` usa `307` tokens de prosa; `set_logpoints` usa `248`), matrizes densas com múltiplos enums (`emulate` com `712` tokens, o enum `types` de 20 itens em `list_console_messages`) e de 31 a 33 repetições de `$schema` e `pageId`. Em uma estação real de 5 servidores (`davinci-resolve` 37/39.780 + `libtv` 70/38.413 + `chrome-devtools` 33/9.165 + `editroom` 44/8.502 + `gbrain` 9/3.471 = `193` ferramentas / `99.331` tokens), mantê-lo permanentemente ativo impede a consolidação do cache e empurra o Cursor para perto do limite de 40 ferramentas.

### 2. Chrome DevTools MCP (`9.165` tokens) vs. Playwright MCP (`6.049` tokens): qual consome menos tokens?
Nos esquemas iniciais da Camada 1, o [Playwright MCP](../tools/playwright.md) é **34,0% mais leve** (`6.049` vs. `9.165` tokens, com `25` ferramentas vs. `33`). Contudo, o Playwright não oferece `get_css_styles`, `set_logpoints`, `performance_start_trace`, `take_heapsnapshot` e `lighthouse_audit` em nível CDP. Use o Playwright para fluxos E2E enxutos e o Chrome DevTools (`9.165` tokens) quando inspeção CDP ao vivo for necessária — ou dobre ambos atrás do `mcp-diet` (`387` tokens/turno).

### 3. Como `includeSnapshot: false`, `pageSize`/`pageIdx` e `filePath` detêm a bola de neve de contexto na Camada 2?
Manter `includeSnapshot: false` impede que `click`, `fill`, `drag` e `hover` despejem novamente toda a árvore de acessibilidade a cada interação. Definir `pageIdx` e `pageSize` limita fatias de saída em `get_css_styles`, `list_console_messages` e `list_network_requests`. Passar `filePath` ou `outputDirPath` nas 9 ferramentas com descarga para disco grava capturas, snapshots de heap, relatórios Lighthouse e traces de desempenho diretamente em arquivos locais para que nunca sejam repetidos nos turnos seguintes do LLM.

### 4. O `defer_loading`, o `mcp-compressor` ou o `hardfence mcp-diet` conseguem dobrar o `chrome-devtools` (`9.165` tokens) sem quebrar o rastreamento de `pageId` ou `uid`?
Sim. Proxies de dobramento de esquema apenas resumem ou recuperam definições de ferramentas sob demanda na descoberta (`mcp_discover` / `get_tool_schema`); quando o agente invoca `select_page`, `take_snapshot` ou `click` via `mcp_invoke`, os argumentos JSON exatos (`pageId`, `uid`) e a sessão stateful do navegador Chromium passam intactos ao processo subjacente do Chrome DevTools MCP.

---

## Benchmarks Relacionados
- [Tabela Mestra do Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumo de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de MCPs de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do Playwright MCP](../tools/playwright.md) (`25` ferramentas = `6.049` tok/turno)
- [Benchmark de Tokens do CUA Driver MCP](../tools/cua-driver.md) (`63` ferramentas = `63.122` tok/turno)
- [Benchmark de Tokens do Sentry MCP](../tools/sentry.md) (`79` ferramentas = `90.743` tok/turno)
