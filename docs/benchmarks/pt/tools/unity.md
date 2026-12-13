**Idiomas:** [English](../../en/tools/unity.md) | [简体中文](../../zh-CN/tools/unity.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Tokens do Unity MCP (`CoplayDev/unity-mcp`): 50 Megaferramentas, 446 Invólucros `anyOf` e Armadilhas de Cena na Camada 2

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Todas as seis soluções de redução de tokens abaixo são avaliadas de forma justa com suas limitações reais, sem omitir as restrições do próprio `hardfence` (somente `stdio`, Python `>=3.11`, sem Web UI/HTTP/OAuth e truncamento rígido de `16KB`), e todos os números podem ser auditados offline via `uvx hardfence mcp-audit`.

Conectar um agente de codificação por IA ao Unity Editor via MCP permite que o Claude Code, Cursor, Codex CLI ou Antigravity inspecionem cenas, ajustem volumes URP/HDRP, configurem física, montem layouts do UI Toolkit e integrem ativos do Blender. No entanto, equipes que adotam o [`CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) logo descobrem que seu esquema resiste a cortes ingênuos: **50 megaferramentas despachadas por ação** consomem **32.856 tokens brutos por turno** (**média de 657 tokens por ferramenta**), e o esquema minificado preservando o contrato ainda mantém **22.309 tokens (`67,9%`)**. Entender o porquê exige inspecionar como Pydantic/FastMCP serializam parâmetros anuláveis — além de analisar como `batch_execute`, URIs `mcpforunity://` e capturas em tempo de execução afetam o consumo da sessão.

---

## Escopo de Medição e Selo de Proveniência

| Campo | Valor Verificado |
| :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** (`public_repo_extracted`) |
| **Referência de evidência** | [`https://github.com/CoplayDev/unity-mcp`](https://github.com/CoplayDev/unity-mcp) (branch `beta`, commit `19b66ecef4ac3a9be22a7a62ea21accb975c39e7`, `Server/src/services/tools/*.py`) |
| **Ferramentas expostas (`tool_count`)** | **50 ferramentas** |
| **Tokens de esquema bruto / turno** | **32.856 tokens** (**média de 657 tokens por ferramenta**) |
| **Esquema minificado (`minified_tokens`)** | **22.309 tokens** (`67,9%` do bruto; `-32,1%`) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-98,8%`** frente ao bruto) |
| **Tags de diagnóstico de inchaço** | `Verbose prose`, `Deep schemas`, `Redundant enums` |
| **Fórmula determinística de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Fronteira de proveniência:** Diferentemente de sondas locais via `stdio` em aplicativos de desktop instalados, as métricas de `unity` acima vêm da **Extração de esquema de repositório público**, calculada diretamente a partir do commit fixado na branch `beta` de `CoplayDev/unity-mcp` (`Server/src/services/tools/*.py`) usando o estimador determinístico do `hardfence`.

Em estações de trabalho criativas com múltiplos servidores, o Unity raramente roda sozinho. Em nossa linha de base residente de 5 servidores (`davinci-resolve`: 37 ferramentas / `39.780` tokens; `libtv`: 70 ferramentas / `38.413` tokens; `chrome-devtools`: 33 ferramentas / `9.165` tokens; `editroom`: 44 ferramentas / `8.502` tokens; `gbrain`: 9 ferramentas / `3.471` tokens), **193 ferramentas residentes consomem 99.331 tokens/turno** antes mesmo de adicionar o `comfy-mcp` (`39` ferramentas ≈ `19.341` tokens/turno; `17.510` na telemetria ao vivo v0.10.0) ou os `32.856` tokens do Unity. Dobrar tudo por trás de recuperação BM25 sob demanda reduz o `tools/list` inicial para **387 tokens/turno** (`-99,6%` na pilha de 5 servidores; `-98,8%` para o Unity).

---

## Anatomia da Camada 1: Por Que Megaferramentas Ainda Consomem 32.856 Tokens (e Resistem ao Esquema Minificado)

À primeira vista, o `CoplayDev/unity-mcp` evita a proliferação de mais de 200 ferramentas vista em outros servidores ao agrupar operações sob um enum `action` dentro de 50 megaferramentas de domínio específico (`manage_physics`, `manage_ui`, `manage_graphics`, `manage_camera`, `manage_gameobject`, `manage_prefabs`, `manage_probuilder`, `manage_sprite`, `blender_bridge`). Contudo, inspecionar os esquemas extraídos revela que consolidar tudo em 50 megaferramentas apenas desloca o inchaço da **contagem de ferramentas** para a **densidade de uniões de parâmetros**:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | % Retida | Fator Estrutural de Inchaço |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `manage_physics` | **2.332** | **2.162** | `92,7%` | 53 propriedades, **52 invólucros `anyOf[..., null]`**, enum `action` com 21 itens, descrição inicial compacta de 501 chars |
| 2 | `manage_ui` | **2.081** | **1.246** | `59,9%` | 30 propriedades, **29 invólucros `anyOf`**, 14 enums `action`, docstring de 1.469 chars do UI Toolkit |
| 3 | `manage_graphics` | **1.928** | **1.549** | `80,3%` | 42 propriedades, **41 invólucros `anyOf`** cobrindo volumes URP/HDRP, skybox, baking e estatísticas |
| 4 | `manage_camera` | **1.721** | **903** | `52,5%` | 19 propriedades, **18 invólucros `anyOf`**, guia de 2.200 chars para Cinemachine e capturas multivisão |
| 5 | `blender_bridge` | **1.592** | **880** | `55,3%` | 20 propriedades, **19 invólucros `anyOf`**, 10 enums `action`, fluxo de socket do Blender em 2.145 chars |

Observe a `manage_physics`: com o esquema minificado por `minify_tool_schema()`, o texto cai de `2.332` para `2.162` tokens — redução de apenas **7,3%**. Entre todas as 50 ferramentas, `unity.json` contém **446 invólucros `anyOf`** (`52` em `manage_physics`, `41` em `manage_graphics`, `29` em `manage_ui`, `28` em `manage_gameobject`, `19` em `blender_bridge`, `18` em `manage_camera`). Como FastMCP/Pydantic serializam `Optional[T]` como `{"anyOf": [{"type": "..."}, {"type": "null"}], "description": "..."}`, um compressor que preserva o contrato mantém chaves de propriedades, uniões, enums e dicas de profundidade 2, deixando **22.309 tokens (`67,9%`)** fixos em todo turno. Somente o **dobramento sob demanda (`387` tokens, `-98,8%`)** mantém as megaferramentas ociosas fora do Turno 1. Além disso, `blender_bridge` (`1.592` tokens brutos) conecta via socket (`127.0.0.1:9876`) ao BlenderMCP para exportar GLB/FBX e gerar capturas comparativas — formando par direto com nosso [benchmark do Blender MCP](../tools/blender.md).

---

## Mecânica de Custos da Camada 2: Mitigações Nativas vs. Armadilhas Restantes

O `CoplayDev/unity-mcp` traz três mitigações inteligentes na Camada 2:
1. **`batch_execute` (`324` tokens brutos):** Empacota `commands[]` (`parallel`, `fail_fast`, `max_parallelism`) em uma única chamada MCP, reduzindo viagens de ida e volta e custo de repetição de histórico em 10–100x.
2. **`find_gameobjects` (`353` tokens brutos):** Retorna apenas IDs paginados (`page_size` 50, `cursor`) em vez de árvores inteiras de componentes.
3. **URIs `mcpforunity://` e limites de profundidade:** Delega a inspeção para `mcpforunity://editor/state`, `mcpforunity://path/Assets/...`, `mcpforunity://scene/gameobject/{id}`, `.../components` e `.../component/{name}`, enquanto `manage_scene` expõe `max_nodes`, `max_depth`, `max_children_per_node` e `page_size`.

Mesmo assim, quatro **armadilhas de resposta na Camada 2 (`tools/call`)** ainda disparam o gasto da sessão: capturas multivisão de `manage_camera` (`include_image=true`, grades de 6 ângulos `batch='surround'` ou `'orbit'`), `manage_ui` (`render_ui` com PNGs em base64 / `get_visual_tree`), `manage_scene(action='get_hierarchy')` sem limite de profundidade e snapshots de memória/contadores de `manage_profiler`.

---

## Comparação Justa: 6 Soluções de Redução de Tokens MCP para Fluxos Unity

Nenhuma ferramenta isolada elimina tanto o peso do esquema no Turno 1 quanto o inchaço de cargas na Camada 2 em todos os clientes. Veja como seis soluções reais e verificáveis se comparam:

| Solução | Camada Principal | Suporte a Clientes e Transporte | Economia / Mecanismo | Limitações Reais e Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | Apenas Anthropic API e Claude Code | **~85%** de redução inicial via `defer_loading: true` com regex/BM25 no servidor | Preso ao provedor Anthropic; não funciona em Cursor/Codex/Antigravity; zero compressão de respostas na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Camada 1 + corte opcional | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | **70%–97%** iniciais via `get_tool_schema` + `invoke_tool`; `--shrinkfit` (>20k chars) | Depende de binários nativos compilados em Rust/PyO3/napi-rs; sem autópsia offline de colapso de cache |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Camada 1 + Segurança | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Descoberta preguiçosa BM25 + quarentena contra Tool Poisoning Attack (TPA) e SARIF | Daemon Go + Web UI embarcada + aprovação de quarentena adicionam peso operacional para devs Unity solo; sem compressão JSON sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Camada 1 (Isolamento de Workspace) | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Isola ferramentas do Unity em um Workspace dedicado via Web GUI | Requer Docker/Node.js + banco de dados; sem dobramento por turno *dentro* de um workspace ativo; repositório aponta atrasos de manutenção |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Camada 2 (`tools/call`)** | Qualquer cliente `stdio` (empilhável) | **40%–80%+** de compressão JSON sem perdas (`__terse_dict__` / `__terse_table__`; 59,1% na GitHub API) | **Não dobra esquemas da Camada 1** — os 32.856 tokens iniciais do Unity permanecem intactos salvo se empilhado com um proxy de Camada 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **`32.856 → 387` tok/turno (`-98,8%`)** via BM25 `<0,2ms` + teto `16KB` + autópsia offline | **Somente `stdio`** (sem Web UI, sem Streamable HTTP remoto ou OAuth); exige **Python >=3.11**; truncamento rígido em `16KB` em vez da serialização sem perdas do Terse |

### Conclusões Práticas de Arquitetura para Equipes Unity

- **`stdio` local entre Cursor, Claude Code, Codex CLI ou Antigravity:** Tanto o `mcp-compressor` quanto o `hardfence` (`mcp-diet`) reduzem os `32.856` tokens do Unity a um microkernel compacto de descoberta e invocação (`387` tokens/turno no `hardfence`, zero dependências externas em Python `>=3.11`).
- **HTTP/SSE remoto, OAuth ou quarentena de segurança TPA:** Escolha **Atlassian `mcp-compressor`** (Streamable HTTP + OAuth) ou **`mcpproxy-go`** (daemon Go + quarentena TPA).
- **Hierarquias de cena profundas ou JSON do profiler:** Empilhe o **Terse** abaixo do seu proxy de Camada 1 para compressão sem perdas de `40%–80%+`, enquanto o `hardfence` aplica um teto de truncamento de `16KB` (`16.384 B`) com dicas de paginação.

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Medir o imposto de esquema no Turno 1 entre o Unity e todos os servidores stdio conectados
uvx hardfence mcp-audit

# 2. Verificar se sessões anteriores queimaram orçamento com colapsos de cache ou saídas gigantes
uvx hardfence autopsy --days 7
```

| Seu Cenário de Fluxo no Unity | Configuração Recomendada |
| :--- | :--- |
| Dev solo de Unity + Blender apenas no Claude Code | **Anthropic `defer_loading: true`** (zero proxy) ou **`hardfence mcp-diet`** ao misturar Cursor/Codex |
| Estúdio multi-cliente (`Cursor` + `Claude Code` + `Antigravity`) em `stdio` local | **`hardfence`** (`387` tok/turno + teto `16KB` + `token-autopsy`) ou **`mcp-compressor`** |
| Unity local misturado a servidores HTTP/OAuth remotos da equipe | **`Atlassian mcp-compressor`** ou **`mcpproxy-go`** (se conectar MCPs comunitários não auditados) |
| Sessões pesadas de inspeção JSON com `manage_scene` / `manage_profiler` | **Proxy de Camada 1 + `Terse`** (compressão sem perdas na Camada 2) + `batch_execute` + URIs `mcpforunity://` |

---

## Perguntas Frequentes (FAQ)

### 1. Por que a consolidação em 50 ferramentas do `CoplayDev/unity-mcp` não eliminou o inchaço da Camada 1?
Consolidar ações em 50 megaferramentas manteve a contagem de ferramentas baixa, mas empacotou de 19 a 53 argumentos opcionais por ferramenta sob **446 uniões `anyOf[..., null]`**. O esquema minificado ainda retém **22.309 tokens (`67,9%`)**, tornando o dobramento preguiçoso via BM25 (`387` tokens, `-98,8%`) muito mais eficaz do que apenas aparar textos descritivos.

### 2. Dobrar o Unity MCP quebra o `batch_execute` ou as URIs `mcpforunity://`?
Não. Assim que `mcp_discover` recupera `batch_execute` ou `find_gameobjects`, `mcp_invoke` repassa parâmetros JSON idênticos, e os recursos `mcpforunity://scene/gameobject/{id}` permanecem acessíveis sem carregar todos os 50 esquemas no Turno 1.

### 3. Quando devo usar `Terse` versus `hardfence` no Unity MCP?
Use `hardfence mcp-diet` (ou `mcp-compressor` / `defer_loading`) para cortar os **32.856 tokens da Camada 1** para **387 tokens/turno**. Empilhe o **Terse** quando precisar puxar árvores JSON extensas de `manage_profiler` ou `manage_scene` onde a compressão sem perdas supera o teto rígido de `16KB` do `hardfence`.

### 4. Como o Unity MCP se compara ao Unreal Engine MCP em peso de tokens?
O `CoplayDev/unity-mcp` é quase **3x mais pesado** na entrada do que o `flopperam/unreal-engine-mcp` (**32.856** tokens / 50 ferramentas vs. **11.588** tokens / 43 ferramentas) devido às densas uniões `anyOf` do Unity. Veja nosso [benchmark do Unreal Engine MCP](../tools/unreal-engine.md).

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCPs de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do Unreal Engine MCP](../tools/unreal-engine.md)
- [Benchmark de Tokens do Blender MCP](../tools/blender.md)
- [Benchmark de Tokens do Figma MCP](../tools/figma.md)
- [Índice de Benchmarks em Português](../index.md)
