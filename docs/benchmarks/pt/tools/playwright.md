**Idiomas:** [English](../../en/tools/playwright.md) | [简体中文](../../zh-CN/tools/playwright.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Playwright MCP (`@playwright/mcp`): Prosa Enxuta, Resistência a `anyOf` e Inchaço da Árvore de Acessibilidade

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, GitHub [`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada alternativa abaixo — Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse — é avaliada de forma justa com sua arquitetura real, pontos fortes e limitações, junto às próprias restrições do `hardfence` (hoje somente `stdio`, exige Python `>=3.11`, sem Web GUI/HTTP/OAuth e truncamento rígido de respostas em `16KB` / `16.384 B`). Todos os números podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

> **Fronteira de Fonte de dados — Medição local em estação (`local_measured`):** Todas as métricas abaixo vêm de uma **Medição local em estação** via `stdio` executando `npx -y @playwright/mcp --headless --isolated` (`25` ferramentas ao vivo capturadas via `tools/list`) e avaliadas com o estimador determinístico de tokens do `hardfence`: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`.

---

## Resumo Executivo e Retrato do Benchmark

O `@playwright/mcp` da Microsoft possui um dos esquemas de automação de navegador mais limpos do ecossistema MCP. Em **25 ferramentas expostas**, sua pegada bruta de `tools/list` é de **`6.049` tokens por turno** (média de **`242` tokens por ferramenta**), ficando `34,0%` menor que o [Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tokens), `90,4%` menor que o [CUA Driver MCP](../tools/cua-driver.md) de GUI nativa no macOS (`63` ferramentas = `63.122` tokens) e `88,6%` menor que o [Firecrawl MCP](../tools/firecrawl.md) (`39` ferramentas = `52.954` tokens).

Ainda assim, o `@playwright/mcp` revela uma peculiaridade contraintuitiva de otimização: **o esquema minificado de forma ingênua quase não encolhe.** Executar `minify_tool_schema()` reduz o Playwright de `6.049` para `3.782` tokens — queda de apenas **`37,5%`**, contra `-69,6%` no `cua-driver` ou `-69,5%` no `firecrawl`. Como as descrições do Playwright já são ultracurtas (`499` tokens no total entre 25 ferramentas), a maior parte do peso do esquema mora no JSON Schema estrutural (enums anuláveis `anyOf`, parâmetros uniformes `element` + `target`) e nas `annotations` MCP (`716` tokens). Dobrar o `@playwright/mcp` atrás do `hardfence mcp-diet` reduz toda a superfície de 25 ferramentas para **`387` tokens/turno (`-93,6%`)**.

| Métrica | Valor Medido | Contexto Técnico |
|---|---:|---|
| **Fonte de dados** | `Medição local em estação` | `npx -y @playwright/mcp --headless --isolated` (`stdio` `tools/list` ao vivo) |
| **Ferramentas expostas (`tools/list`)** | `25` | Navegação, snapshot ARIA, interação com elementos, emulação de mídia, rede/console, abas |
| **Imposto bruto inicial (`raw_tokens`)** | `6.049` tok/turno | Descrições enxutas de `499` tok compensadas por `annotations` de `716` tok e uniões `anyOf` |
| **Média por ferramenta** | `242` tok | Menor pegada inicial entre as ferramentas de navegador/web da Categoria 2A |
| **Esquema minificado (`minified_tokens`)** | `3.782` tok | Queda de apenas **`-37,5%`** porque estruturas `anyOf` não podem ser removidas com segurança |
| **Tokens dobrados (`hardfence mcp-diet`)** | `387` tok/turno | **`-93,6%`** (`mcp_discover` + `mcp_invoke` no microkernel) |
| **Tags de diagnóstico de inchaço** | `Deep schemas`, `Metadata noise`, `Tool sprawl` | `annotations` em `25/25`, `$schema` + `element`/`target` repetidos, uniões `anyOf` |

---

## Anatomia do Esquema e Detalhamento de `top_heavy_tools`

Sondar o `@playwright/mcp` ao vivo revela um contraste claro frente a servidores cheios de prosa:

1. **Descrições ultraenxutas vs. metadados uniformes de `annotations`:** O texto total de `description` em todas as `25` ferramentas soma apenas **`499` tokens** (~20 tokens por ferramenta). Em contrapartida, `annotations` MCP (`title`, `readOnlyHint`, `destructiveHint`, `openWorldHint`) aparecem em **`25/25` ferramentas** e consomem **`716` tokens (`11,8%` de todo o esquema bruto)** — ou seja, os metadados pesam mais que as próprias descrições das ferramentas.
2. **Repetição de JSON Schema 2020-12 e andaime de parâmetros de interação:** Todas as `25` ferramentas carregam `` `"$schema": "https://json-schema.org/draft/2020-12/schema"` `` e `` `"additionalProperties": false` ``, enquanto `7` ferramentas interativas repetem os blocos idênticos de parâmetros `"element"` (rótulo legível de permissão) e `"target"` (referência exata de snapshot ou seletor).
3. **Uniões anuláveis `anyOf` resistem ao esquema minificado estrutural:** Veja as 5 ferramentas mais pesadas no `@playwright/mcp`:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Redução | Fator Principal de Peso do Esquema |
|---:|---|---:|---:|---:|---|
| 1 | `browser_take_screenshot` | `476` | `250` | `-47,5%` | 6 propriedades (`element`, `target`, enum `type` `["png","jpeg","webp"]`, `filename`, `fullPage`, enum `scale` `["css","device"]`) |
| 2 | `browser_emulate_media` | `369` | `300` | **`-18,7%`** | 5 propriedades (`colorScheme`, `reducedMotion`, `forcedColors`, `contrast`, `media`), cada uma com `anyOf: [{"type": "string", "enum": [...]}, {"type": "null"}]` aninhado |
| 3 | `browser_fill_form` | `350` | `171` | `-51,1%` | Array aninhado `fields` de objetos (`element`, `target`, `name`, enum `type` `["textbox","checkbox","radio","combobox","slider"]`, `value`) |
| 4 | `browser_find` | `349` | `154` | `-55,9%` | `text`, `regex`, `filename`; documentada explicitamente como `` `"cheaper than capturing the whole snapshot"` `` |
| 5 | `browser_drop` | `325` | `223` | `-31,4%` | `element`, `target`, array `paths` e objeto `data` com restrições `propertyNames` + `additionalProperties` |

O catálogo completo de 25 ferramentas inclui `browser_close`, `browser_resize`, `browser_console_messages`, `browser_handle_dialog`, `browser_emulate_media`, `browser_evaluate`, `browser_file_upload`, `browser_drop`, `browser_find`, `browser_fill_form`, `browser_press_key`, `browser_type`, `browser_navigate`, `browser_navigate_back`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot`, `browser_snapshot`, `browser_click`, `browser_drag`, `browser_hover`, `browser_select_option`, `browser_tabs` e `browser_wait_for`. Note que `browser_emulate_media` cai apenas `18,7%` quando minificada (`369 → 300`) porque suas uniões `anyOf` anuláveis ficam em profundidade rasa e precisam ser preservadas para validade de tipo. Também merece atenção de segurança: `browser_run_code_unsafe` indica explicitamente semântica de execução `"RCE-equivalent"` em seu esquema, recomendando restrição em ambientes compartilhados.

---

## Mecânica de Custos em Duas Camadas: Por Que um Servidor de 6.049 Tokens Ainda Faz Bola de Neve

### Camada 1: Tolerância Isolada vs. Tetos Multi-Servidor
Se o `@playwright/mcp` for o único servidor MCP ligado a um agente dedicado de QA, `6.049` tokens/turno (ou `3.782` minificados) é administrável — ainda que dobrar via `hardfence mcp-diet` (`387` tokens/turno) recupere `5.662` tokens por turno (`-93,6%`).

Onde `6.049` tokens e **25 ferramentas** machucam imediatamente é em **pilhas mistas de desenvolvimento**:
- **Teto rígido de 40 ferramentas no Cursor:** Montar `@playwright/mcp` (`25` ferramentas) ao lado do `GitHub MCP` (`158` ferramentas), ou mesmo junto de `filesystem` (`16` ferramentas) + `docker` (`19` ferramentas), estoura o limite de 40 ferramentas do Cursor (`60` ferramentas no total, ou `41` já com `playwright` + `filesystem`).
- **Raio de explosão de prompt-cache na estação:** Em nossa linha de base de 5 servidores (`davinci-resolve` 37/39.780 + `libtv` 70/38.413 + `chrome-devtools` 33/9.165 + `editroom` 44/8.502 + `gbrain` 9/3.471 = **`193` ferramentas / `99.331` tokens/turno**), adicionar o Playwright sem dobramento empurra o Turno 1 para além de `105k` tokens. Dobrar tudo atrás do `mcp-diet` mantém o catálogo combinado fixo em `387` tokens/turno (`-99,6%` na linha de base de 5 servidores).

### Camada 2: Inchaço de Árvore de Acessibilidade e Capturas em `tools/call`
O verdadeiro multiplicador de custo do Playwright está na **Camada 2 (`tools/call`)** durante execuções E2E em várias etapas:

- **Despejos da árvore `browser_snapshot`:** O Playwright substitui raspagem frágil via CSS por snapshots ARIA estruturados de acessibilidade. Em painéis modernos, feeds ou lojas virtuais, uma única chamada irrestrita de `browser_snapshot` — sobretudo com `boxes: true` (caixas delimitadoras) ativado — injeta **10.000–35.000+ tokens** de nós de acessibilidade em YAML/markdown na transcrição, repetidos em cada turno seguinte.
- **Capturas inline e cascatas de rede:** Chamar `browser_take_screenshot` sem `filename` retorna cargas de imagem direto no contexto; chamar `browser_network_requests` com `static: true` ou `browser_console_messages` com `all: true` despeja ruído de cada requisição de ativo estático.

**Válvulas de escape nativas do Playwright na Camada 2:** O `@playwright/mcp` oferece três defesas nativas fortes se instruído ou configurado corretamente:
1. **`browser_find` em vez de `browser_snapshot`:** Consulte `text` ou `regex` contra a árvore de acessibilidade para validar asserções sem despejar a árvore inteira (documentado como mais barato que capturar o snapshot completo).
2. **Escopo com `depth` e `target` em `browser_snapshot`:** Restrinja snapshots a um contêiner `target` específico e profundidade `depth` limitada em vez do `document` inteiro.
3. **Descarregamento em disco com `filename` em 8 ferramentas:** `browser_console_messages`, `browser_evaluate`, `browser_find`, `browser_network_requests`, `browser_network_request`, `browser_run_code_unsafe`, `browser_take_screenshot` e `browser_snapshot` aceitam todas o parâmetro `filename` para salvar saídas em disco em vez de repeti-las no histórico do chat.

---

## Matriz Comparativa de 6 Soluções para Fluxos Playwright

| Solução | Alvo Principal | Licença / Runtime | Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Reais no `@playwright/mcp` |
|---|---|---|---|---|---|---|
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Proprietário; Anthropic API / Claude Code (`0` processos proxy) | `managed-api`, `mcp_toolset` | `defer_loading: true` + regex / BM25 no servidor (`tool_search_tool_bm25_20251119`) | **~85%** de redução inicial | Exclusivo para Claude (não porta para Cursor, Codex CLI ou Antigravity); 0 compressão de snapshots na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Apache-2.0; núcleo Rust + PyO3 / napi-rs / CLI | `stdio`, `streamable-http`, `sse` | `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` opcional (>20k chars) | **70%–97%** de redução inicial | Binários nativos compilados; sem autópsia offline de sessão para replay de snapshots da Camada 2 |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | MIT; binário único Go compilado + Web UI embarcada | `stdio`, `streamable-http`, `sse` | Daemon BM25 (`retrieve_tools`, `describe_tool`, `call_tool_read`, `call_tool_write`, `call_tool_destructive`) + quarentena TPA + SARIF | Alta economia inicial via BM25 (contorna tetos 40/128) | Útil para colocar `browser_run_code_unsafe` em quarentena via portões de aprovação, mas pesado para scripts E2E solo; sem compressão sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento | MIT; Node.js + Docker + DB + Web GUI | `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces isolados com toggles por ferramenta e sobrescrita de metadados | Depende da granularidade da divisão de workspace | Ótimo para desligar `browser_run_code_unsafe` por workspace, mas exige Docker/DB e não dobra ferramentas ativas por turno; upstream relata atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas | MIT; Python (`terse-mcp==0.52.2`) proxy transparente | `stdio` | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`) + deltas entre chamadas | **59,1%** em cargas GitHub; **40%–80%+** em JSON verboso | **0%** de dobramento na Camada 1; excelente em JSON estruturado (ex.: `browser_network_requests`), menor impacto em texto YAML ARIA bruto |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Teto `16KB` + Auditoria | MIT; stdlib Python `>=3.11` puro (`0` deps externas, `0` imports de rede) | `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno), BM25 `<0,2ms`, `minify_tool_schema()`, teto `16KB` + `token-autopsy` | **`93,6%`** no Playwright (`6.049 → 387`); **`99,6%`** na linha de base de 5 servidores (`99.331 → 387`) | **Somente `stdio`** (sem Web GUI, HTTP ou OAuth); exige Python `>=3.11`; truncamento rígido em `16KB` corta saídas grandes de `browser_snapshot` de forma limpa em vez de comprimi-las sem perdas |

---

## Autoauditoria CLI em 60 Segundos e Guia de Decisão por Cenário

Verifique se suas sessões Playwright estão pagando impostos multi-servidor na Camada 1 ou inchaço de replay de snapshots na Camada 2:

```bash
# 1. Auditar custos de esquema no Turno 1 entre seus servidores stdio MCP configurados (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Inspecionar 7 dias de transcrições históricas em busca de bola de neve de snapshots
uvx hardfence autopsy --days 7

# 3. Dobrar Playwright + servidores acompanhantes para 387 tok/turno (reversível)
uvx hardfence mcp-diet enable --config .mcp.json
uvx hardfence mcp-diet restore --config .mcp.json
```

### Guia de Decisão
1. **Sessões E2E isoladas do Playwright com `<30` ferramentas no total entre todos os servidores:** Mantenha o `@playwright/mcp` direto para evitar uma chamada extra de descoberta, mas instrua seu agente a preferir `browser_find`, restringir `browser_snapshot` com `depth`/`target` e passar `filename` em capturas e traces.
2. **Playwright montado junto de `chrome-devtools`, `cua-driver`, `github` ou `firecrawl`:** Dobre toda a pilha `stdio` atrás do **`hardfence mcp-diet`** (`387` tokens/turno, `-93,6%` apenas no Playwright e `-99,6%` na linha de base de 5 servidores) ou **`mcp-compressor`**.
3. **Equipes corporativas que precisam desativar ou aprovar `browser_run_code_unsafe`:** Use toggles por ferramenta do **MetaMCP** ou aprovações de execução do **`mcpproxy-go`**.
4. **Pipelines exclusivos do Claude Code:** Ative **Anthropic Tool Search (`defer_loading: true`)** sem dependências externas.

---

## Perguntas Frequentes (FAQ)

### 1. O `@playwright/mcp` (`6.049` tokens / 25 ferramentas) é pequeno o bastante para dispensar o dobramento de esquema?
Se o Playwright for seu **único** servidor MCP em uma sessão curta, `6.049` tokens/turno é relativamente acessível e evitar uma etapa de `mcp_discover` mantém a latência mínima. Assim que o Playwright é montado junto a outras ferramentas dev — por exemplo, `github` (`158` ferramentas / `48.589` tok) ou `firecrawl` (`39` ferramentas / `52.954` tok) — ou atinge o teto de 40 ferramentas do Cursor, dobrar atrás do `mcp-diet` (`387` tok/turno, `-93,6%`) elimina tanto o limite de ferramentas quanto o inchaço inicial no Turno 1.

### 2. Por que `minify_tool_schema` reduz o Playwright MCP em apenas `37,5%` (`6.049 → 3.782`) enquanto o `mcp-diet` corta `93,6%` (`→ 387`)?
Os campos `description` do Playwright somam apenas `499` tokens em todas as 25 ferramentas, logo remover prosa traz ganhos modestos. O peso restante está em contratos estruturais — `25/25` `annotations` (`716` tokens), arrays aninhados `fields` (`browser_fill_form`) e enums anuláveis `anyOf` (`browser_emulate_media` encolhe só `18,7%`, de `369` para `300`). Somente a descoberta preguiçosa (`mcp_discover` + `mcp_invoke`) desacopla o contexto do Turno 1 de toda a superfície de 25 ferramentas, baixando para `387` tokens.

### 3. `browser_find` vs. `browser_snapshot` vs. `browser_take_screenshot`: qual consome menos tokens na Camada 2?
`browser_find` consome menos tokens porque consulta a árvore ARIA ao vivo por `text` ou `regex` sem serializar toda a árvore DOM/acessibilidade. `browser_snapshot` vem em seguida quando limitado com `target` e `depth` (e `boxes: false`), enquanto um `browser_snapshot` sem escopo ou um `browser_take_screenshot` inline (sem descarga para disco via `filename`) consome de 10x a 50x mais tokens nos turnos subsequentes.

### 4. Devo combinar `hardfence mcp-diet` com `Terse` ou descarga via `filename` para sessões E2E do Playwright?
Usar o parâmetro nativo `filename` do `@playwright/mcp` em `browser_snapshot`, `browser_take_screenshot`, `browser_network_requests` e `browser_console_messages` é a primeira defesa mais limpa, pois arquivos em disco consomem zero tokens de conversa. Combinar `mcp-diet` (que limita respostas gigantes desgarradas a `16KB`) com descarga via `filename` cobre tanto a Camada 1 quanto a Camada 2; adicionar o `Terse` ajuda especificamente ao inspecionar grandes cargas JSON de rede retornadas inline.

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Resumo de MCPs de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- [Benchmark de Tokens do Chrome DevTools MCP](../tools/chrome-devtools.md) (`33` ferramentas = `9.165` tok/turno)
- [Benchmark de Tokens do CUA Driver MCP](../tools/cua-driver.md) (`63` ferramentas = `63.122` tok/turno)
- [Benchmark de Tokens do Firecrawl MCP](../tools/firecrawl.md) (`39` ferramentas = `52.954` tok/turno)
