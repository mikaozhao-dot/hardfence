[English](../../en/tools/blender.md) | [简体中文](../../zh-CN/tools/blender.md) | [Benchmark de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Índice](../index.md)

# Benchmark de Tokens do Blender MCP (`blender-mcp`): 26 Ferramentas Oficiais, Inchaço de Docs RST e Dobramento de 93,0%

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo são avaliadas de forma justa com seus pontos fortes reais, compromissos e links de repositório; as limitações do próprio `hardfence` (apenas `stdio`, exigência de Python `>=3.11`, ausência de Web UI ou proxy HTTP/OAuth e truncamento rígido em `16KB` em vez de recodificação JSON sem perdas) são declaradas explicitamente, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

Quando engenheiros criativos ouvem "Blender MCP", muitos pensam em plugins comunitários de marketplace para texturas Polyhaven ou modelos Sketchfab. Sondar a **extensão oficial `blender-mcp` do Blender Lab** (`ant.dir.gh.blender.blender-mcp`) revela uma arquitetura completamente diferente e voltada à engenharia, com **26 ferramentas consumindo 5.551 tokens brutos por rodada** (**214 tokens por ferramenta**).

Surpreendentemente, o maior devorador inicial de tokens do Blender não são parâmetros de geometria 3D: **31,8% (`1.767` tokens)** vêm de apenas **três ferramentas empacotadas de documentação RST** (`get_python_api_docs`, `search_manual_docs`, `search_api_docs`), agravadas por ruído de metadados Pydantic (`title`/`outputSchema`/`annotations`) e pares duplos interativo-vs-CLI. Dobrar essas 26 ferramentas via `hardfence mcp-diet` derruba a carga da Rodada 1 para **387 tokens/rodada (-93,0%)**.

---

## Origem da Medição e Métricas Principais

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** (`local_measured`) | Sonda `stdio` ao vivo de `tools/list` via `mcp_probe.probe_server` |
| **Referência de evidência** | Extensão Claude Desktop `ant.dir.gh.blender.blender-mcp` (Blender Lab [`blender_mcp`](https://projects.blender.org/lab/blender_mcp), ext `v1.0.1` / pkg `v1.0.0`, `GPL-3.0-or-later`) | Fórmula: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Ferramentas expostas** | **26** | `bpy` interativo + CLI `--background`, docs RST, diagnósticos `.blend`, cena/viewport |
| **Custo bruto de esquema (Camada 1)** | **5.551 tokens/rodada** | `1.767` tokens (`31,8%`) apenas de 3 ferramentas de documentação RST |
| **Média por ferramenta** | **214 tokens** | Elevada por `get_python_api_docs` (806) e metadados FastMCP |
| **Esquema estático minificado** | **1.982 tokens/rodada** (`-64,3%`) | Remove `title`, `outputSchema`, `annotations` e longa prosa RST |
| **Custo dobrado (`hardfence mcp-diet`)** | **387 tokens/rodada** (`-93,0%`) | Micronúcleo fixo `mcp_discover` + `mcp_invoke` |
| **Rótulos de diagnóstico de inchaço** | `Verbose prose`, `Redundant enums`, `Metadata noise` | `56` campos `title`; `24/26` `outputSchema`; `26/26` `annotations`; enum `area_ui_type` de 22 itens |

> **Nota de Escopo do Ecossistema:** Este benchmark mede o **`blender-mcp` oficial do Blender Lab** (`https://projects.blender.org/lab/blender_mcp`), cujas 26 ferramentas verificadas contêm **zero** integrações com Polyhaven, Sketchfab, Hyper3D Rodin ou Hunyuan3D. O fork comunitário separado `ahujasid/blender-mcp` expõe ferramentas de ativos de marketplace em outra superfície de esquema e não é misturado a esta medição oficial de 26 ferramentas.

---

## Análise da Arquitetura: 26 Ferramentas, Pares CLI Duplos e Inchaço de Metadados

O `blender-mcp` do Blender Lab organiza 26 ferramentas em seis grupos:

1. **Execução Python (2):** `execute_blender_code` (addon interativo `bpy` no Blender com dicionário `result`) e `execute_blender_code_for_cli` (`blender --background <blend_file>`).
2. **Documentação RST Empacotada (3):** `get_python_api_docs`, `search_manual_docs`, `search_api_docs`.
3. **Diagnósticos de Arquivo `.blend` — Pares Duplos Interativo + `*_for_cli` (10):** `get_blendfile_summary_{datablocks,missing_files,of_linked_libraries,path_info,usage_guess}` + 5 espelhos `*_for_cli`.
4. **Inspeção do Grafo de Cena (2):** `get_objects_summary`, `get_object_detail_summary`.
5. **Capturas de Viewport, Layout e Renderizações (5):** `get_screenshot_of_area_as_image`, `get_screenshot_of_window_as_image`, `get_screenshot_of_window_as_json`, `render_thumbnail_to_path`, `render_viewport_to_path`.
6. **Navegação de Workspace (4):** `jump_to_tab_by_name`, `jump_to_tab_by_space_type`, `jump_to_view3d_object_by_name`, `jump_to_view3d_object_data_by_name`.

### As 5 Ferramentas Mais Pesadas em Tokens no `blender-mcp` do Blender Lab

| Posição | Nome da Ferramenta | Bruto | Minificado | Queda | Motivo do Inchaço |
| :---: | :--- | ---: | ---: | ---: | :--- |
| 1 | `get_python_api_docs` | **806** | **80** | -90,1% | Docstring de `2.459` chars cobrindo busca `*` / `X.*` e 6 variantes de resposta `kind` (`exact` corte de `32 KB`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) + `outputSchema` e `annotations` |
| 2 | `search_manual_docs` | **481** | **113** | -76,5% | Docstring de `1.065` chars cobrindo tokenização por espaços, remoção de stopwords, `context` e ampliação `index` sobre RSTs do manual + `outputSchema` e `annotations` |
| 3 | `search_api_docs` | **480** | **114** | -76,3% | Docstring de `1.074` chars espelhando `search_manual_docs` sobre RSTs da API Python + `outputSchema` e `annotations` |
| 4 | `get_screenshot_of_area_as_image` | **280** | **185** | -33,9% | **Enum `area_ui_type` de 22 itens** (`VIEW_3D` até `PREFERENCES`) + `size_limit_in_bytes` + `annotations` |
| 5 | `execute_blender_code` | **210** | **61** | -71,0% | Docstring de `345` chars para `bpy`, dicionário `result` e rejeição em background + `outputSchema` + `annotations` (`destructiveHint: true`) |

Juntos, três fatores estruturais explicam a queda de `5.551 → 1.982` (`-64,3%`) no formato minificado: guias de busca RST (`1.767` tokens = `31,8%`), metadados FastMCP (`56` chaves `title`, `24/26` `outputSchema`, `26/26` `annotations`) e seis pares duplos interativo/`*_for_cli`.

---

## Análise de Custo em Duas Camadas: Empilhamento Multi-Servidor e Despejos de Cena/Imagem

### Camada 1: Pressão de Contexto Multi-Servidor e Colapsos de Cache em Renderizações
Combinar o Blender (`5.551`) com o [`comfy-mcp`](../tools/comfy-mcp.md) (`39` ferramentas ≈ `19.341` tokens/rodada na linha de base bloqueada; `17.510` na sonda ao vivo v0.10.0) já supera `24.800` tokens/rodada; ao lado da linha de base residente de 5 servidores (**193 ferramentas = `99.331` → `387` tokens/rodada, `-99,6%`**: `davinci-resolve` 37/39.780; `libtv` 70/38.413; `chrome-devtools` 33/9.165; `editroom` 44/8.502; `gbrain` 9/3.471), os esquemas iniciais ultrapassam `104.000` tokens. Renderizações de viewport Cycles/EEVEE (`render_viewport_to_path`) e execuções `.blend` em segundo plano excedem rotineiramente o **TTL de 5 minutos do Prompt Cache**, disparando recargas completas de gravação de cache.

### Camada 2: Efeito Bola de Neve de `tools/call` no `blender-mcp`
- **`get_objects_summary` e `get_object_detail_summary`:** Cenas grandes despejam árvores completas de coleções, transformações, modificadores, restrições e referências de materiais/blocos de dados.
- **`get_screenshot_of_area_as_image` e `get_screenshot_of_window_as_image`:** Ambos usam `size_limit_in_bytes=0` por padrão, injetando payloads PNG em base64 completos no histórico. Prefira `render_thumbnail_to_path` ou `get_screenshot_of_window_as_json` entre iterações de lookdev.
- **`get_python_api_docs` e `search_*_docs`:** Retornam até **32 KB** de texto RST + `examples` (`{path, content}`), ou `max_results=20` ampliado via `index`.
- **`execute_blender_code`:** Dicionários `result` sem limite vindos de consultas `bpy` são reenviados em múltiplas rodadas subsequentes.

---

## Comparação Justa: 6 Soluções para Redução de Tokens MCP

| Solução | Camada e Transporte | Economia Verificada / Relatada | Pontos Fortes | Compromissos Honestos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`managed-api`, `mcp_toolset`) | **~85%** de redução inicial (Anthropic Engineering) | Zero proxies locais; preserva fronteiras de prompt cache; melhora precisão de seleção | Preso à Anthropic API e Claude Code (não disponível em Cursor/Codex/Antigravity); transmite payload completo para indexação; sem teto na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`) | Camada 1 (`stdio`, `streamable-http`, `sse` + OAuth) | **70%–97%** iniciais; `--shrinkfit` opcional (>20k chars) | Núcleo Rust (`Apache-2.0`) + bindings Python/TS; suporta HTTP/SSE/OAuth; `--shrinkfit` recuperável | Requer binários nativos Rust/PyO3/napi-rs; sem auditoria offline de faturamento nem perícia de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1 + Segurança (`stdio`, `streamable-http`, `sse`) | Alta redução top-K via BM25 (contorna tetos de 40/128) | Binário Go + Web UI; quarentena TPA e varredura SARIF | Ciclo de vida de daemon e aprovações adicionam peso para scripts solo no Blender; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Isolamento Camada 1 (`stdio`, `streamable-http`, `sse`) | Depende da granularidade dos workspaces | Web GUI Docker/Node.js com Workspaces isolados e controles por ferramenta | Requer Docker + BD; sem dobramento automático BM25 por rodada dentro de workspace ativo; atrasos de manutenção upstream |
| **[Terse](https://github.com/inth3shadows/terse)** (`v0.52.2`) | Camada 2 (`stdio`, Python) | **59,1%** payloads GitHub; **40%–80%+** JSON; **22,6%** custo de resultado MCP | Serialização estrutural sem perdas (`__terse_dict__`, `__terse_table__`); empilha sob dobradores da Camada 1 | **Sem dobramento `tools/list` na Camada 1**; sobrecarga única de formato; requer dobrador da Camada 1 para economia na Rodada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`v1.1.3`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria (`stdio`, Python `>=3.11`) | **93,0%** Blender (`5.551 → 387`); **99,6%** 5 servidores (`99.331 → 387`) | Python puro stdlib (0 deps, 0 rede auditado por AST); dobramento BM25 `<0.2ms`; trava de `16KB` (`16.384 B`) contém despejos RST/cena de 32 KB; perícia offline | **Apenas `stdio`** (sem Web UI, HTTP ou OAuth); Python `>=3.11`; truncamento rígido em `16KB` em vez de compactação sem perdas estilo Terse |

---

## Matriz de Decisão por Cenário e Auditoria CLI em 60 Segundos

| Cenário | Melhor Escolha | Justificativa |
| :--- | :--- | :--- |
| **Apenas Claude Desktop / Claude Code** | **Anthropic Tool Search (`defer_loading`)** | Economia nativa de ~85% com zero proxies locais |
| **Multicliente 3D + AIGC (Cursor + Claude + Codex)** | **`hardfence` (`mcp-diet` + `token-autopsy`)** | Reduz `blender-mcp` `5.551 → 387` (`-93,0%`), combina com `comfy-mcp` (`39` ferramentas, `19.341 → 387`) e limita despejos RST/cena em `16KB` |
| **Blender híbrido + APIs HTTP/OAuth remotas** | **Atlassian Labs `mcp-compressor`** | Suporta Streamable HTTP, SSE, OAuth e `--shrinkfit` |
| **MCPs comunitários 3D/motor de jogo não confiáveis** | **`mcpproxy-go`** | Carregamento preguiçoso BM25 com quarentena TPA e checagens SARIF |
| **Inspecionar JSON extenso de `get_objects_summary` sem perdas** | **Dobrador Camada 1 + `Terse`** | Dobra esquemas enquanto comprime JSON de coleções/objetos em 40–80%+ |

Execute estes três comandos offline (zero chamadas de rede) para auditar sua pilha do Blender e ativar o dobramento:

```bash
# 1. Audita o custo inicial de tools/list por servidor
uvx hardfence mcp-audit

# 2. Analisa os últimos 7 dias de sessões 3D
uvx hardfence autopsy --days 7

# 3. Dobra servidores stdio locais no .mcp.json para 387 tokens/rodada
uvx hardfence mcp-diet enable --config .mcp.json
```

---

## Perguntas Frequentes (FAQ)

### 1. Por que este benchmark não mediu ferramentas Polyhaven, Sketchfab ou Hyper3D Rodin no Blender MCP?
Porque a extensão oficial sondada localmente **Blender Lab `blender-mcp`** (`ant.dir.gh.blender.blender-mcp`, `https://projects.blender.org/lab/blender_mcp`) expõe **26 ferramentas** para execução `bpy`, docs RST empacotados, diagnósticos `.blend`, resumos de cena, capturas/renders e navegação de workspace — com **zero** ferramentas de marketplace. Essas integrações pertencem ao fork comunitário separado `ahujasid/blender-mcp`.

### 2. Por que três ferramentas de documentação consomem 31,8% dos tokens iniciais do Blender MCP?
`get_python_api_docs` (`806`), `search_manual_docs` (`481`) e `search_api_docs` (`480`) embutem guias de sintaxe de busca, listas de stopwords e esquemas de resposta em seis variantes (`exact`, `namespace`, `definition`, `partial`, `suggestions`, `missing`) dentro das docstrings ao lado de `outputSchema` e `annotations` (`1.767 / 5.551 = 31,8%`).

### 3. Por que o `blender-mcp` possui duplicatas `*_for_cli` para seis ferramentas?
Ferramentas interativas (`execute_blender_code` e cinco ferramentas `get_blendfile_summary_*`) falam com um addon em execução no Blender, enquanto espelhos `*_for_cli` recebem `blend_file` e rodam `blender --background`. Duplicá-las eleva o catálogo para 26 ferramentas e repete metadados Pydantic em cada par.

### 4. Quais chamadas do Blender MCP causam o maior inchaço de tokens na Camada 2 em tempo de execução?
`get_objects_summary` (árvore de coleções), `get_object_detail_summary` (modificadores/restrições/materiais), `get_python_api_docs` (até `32 KB` de RST + exemplos), `search_*_docs` (`max_results=20`, ampliação por `index`) e `get_screenshot_of_area_as_image` / `get_screenshot_of_window_as_image` com `size_limit_in_bytes=0`.

### 5. O `hardfence mcp-diet` preserva o enum `area_ui_type` de 22 itens do Blender?
Sim. Em repouso, o `mcp-diet` dobra todas as 26 ferramentas de `5.551` para `387` tokens/rodada (`-93,0%`). Consultar `mcp_discover("screenshot area")` devolve `get_screenshot_of_area_as_image` com todos os 22 valores do enum `area_ui_type` (`VIEW_3D` até `PREFERENCES`) sob demanda.

---

## Benchmarks Relacionados e Navegação
- [Benchmark Mestre de Consumo de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Resumo de Benchmarks MCP de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do ComfyUI MCP (`comfy-mcp`)](../tools/comfy-mcp.md)
- [Benchmark de Tokens do Unity MCP](../tools/unity.md)
- [Benchmark de Tokens do Unreal Engine MCP](../tools/unreal-engine.md)
- [Índice de Benchmarks em Português](../index.md)
