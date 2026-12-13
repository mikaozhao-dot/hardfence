**Idiomas:** [English](../../en/tools/figma.md) | [简体中文](../../zh-CN/tools/figma.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Vídeo e Criação](../roundups/video-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Tokens do Figma MCP (`GLips/Figma-Context-MCP`): Por Que um Esquema de 1.141 Tokens Ainda Estoura o Contexto na Camada 2

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`; GitHub: [`https://github.com/mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)). Cada solução abaixo é avaliada com transparência, incluindo onde o `hardfence` entrega baixo retorno isolado (além de suas restrições reais: somente `stdio`, Python `>=3.11`, sem Web UI/HTTP/OAuth e teto de `16KB`) — e todos os números locais podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

Se você olhar apenas para o peso do esquema no Turno 1, o [`GLips/Figma-Context-MCP`](https://github.com/GLips/Figma-Context-MCP) (`figma-developer-mcp`) parece o servidor MCP criativo mais enxuto de todo o nosso benchmark de 50 ferramentas. Sondado ao vivo via `stdio` local, ele expõe apenas **2 ferramentas** totalizando **1.141 tokens brutos por turno** (**média de 570 tokens por ferramenta**).

Isso leva diretamente a uma conclusão de engenharia honesta: **se você rodar o Figma MCP de forma isolada, dobrar o esquema da Camada 1 traz ROI modesto** — reduzir `1.141 → 387` tokens economiza apenas **754 tokens por turno (`-66,1%`)**, o que mal compensa uma ida e volta extra de `mcp_discover`. O verdadeiro assassino de contexto do Figma mora quase inteiramente na **Camada 2 (`tools/call`)**: travessias irrestritas da árvore de nós em `get_figma_data` e cadeias de sobrescrita de instâncias que inundam sessões de código com dezenas de milhares de tokens de JSON repetitivo de layout.

---

## Escopo de Medição e Selo de Proveniência

| Campo | Valor Verificado |
| :--- | :--- |
| **Fonte de dados** | **Medição local em estação** (`local_measured`) |
| **Referência de evidência** | Sonda `stdio` local (`mcp_probe.probe_server`): `npx -y figma-developer-mcp --figma-api-key=dummy --stdio` |
| **Ferramentas expostas (`tool_count`)** | **2 ferramentas** |
| **Tokens de esquema bruto / turno** | **1.141 tokens** (**média de 570 tokens por ferramenta**) |
| **Esquema minificado (`minified_tokens`)** | **541 tokens** (`47,4%` do bruto; `-52,6%`) |
| **Dobrado (`hardfence mcp-diet`)** | **387 tokens/turno** (**`-66,1%`** frente ao bruto) |
| **Tags de diagnóstico de inchaço** | `Deep schemas` |
| **Fórmula determinística de tokens** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` (`hardfence` `schema_minifier.py`) |

> **Fronteira de proveniência:** Diferentemente de estimativas extraídas de repositórios, as métricas de `figma` acima são provenientes de **Medição local em estação**, capturadas diretamente da resposta JSON-RPC `tools/list` ao vivo do `figma-developer-mcp` no macOS.

---

## Detalhamento da Camada 1: Modéstia Isolada vs. Economia em Pilhas Multi-Servidor

Veja o detalhamento completo de 2 ferramentas a partir do snapshot `figma.json` sondado:

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | % Retida | Estrutura do Esquema e Notas |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `download_figma_images` | **803** | **365** | `45,5%` | Objeto aninhado `nodes[]` com 8 propriedades (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matriz 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), padrões regex e `$schema: draft-07` |
| 2 | `get_figma_data` | **338** | **176** | `52,1%` | Apenas 3 parâmetros (`fileKey`, `nodeId`, `depth`); superfície minúscula na Camada 1, raio de explosão enorme na Camada 2 |

### Quando Dobrar a Camada 1 Compensa — e Quando Não Compensa — no Figma
- **Sessão isolada do Figma:** Dobrar `1.141` tokens para `387` remove apenas **754 tokens/turno**. Em um servidor de 2 ferramentas, adicionar uma etapa de indireção via `mcp_discover` só para economizar `754` tokens raramente vale a viagem extra, salvo em orçamentos de contexto local extremamente apertados.
- **Pilha multi-servidor em estação de trabalho:** O Figma raramente roda sozinho durante engenharia de UI ou handoffs de design para engine. Em nossa linha de base de 5 servidores (`davinci-resolve`: 37 / `39.780`, `libtv`: 70 / `38.413`, `chrome-devtools`: 33 / `9.165`, `editroom`: 44 / `8.502`, `gbrain`: 9 / `3.471`), **193 ferramentas consomem 99.331 tokens/turno** antes mesmo de somar o `comfy-mcp` (`39` ferramentas ≈ `19.341` tokens/turno; `17.510` na telemetria ao vivo v0.10.0) ou o [`unity`](../tools/unity.md) (`32.856` tokens). Dentro de um proxy multi-servidor `mcp-diet`, adicionar o Figma custa **0 tokens marginais na Camada 1**, pois todos os servidores compartilham o mesmo microkernel de **387 tokens** (`-99,6%` na linha de base de 5 servidores).

---

## Anatomia da Camada 2: O Verdadeiro Assassino de Contexto em `get_figma_data`

Embora `get_figma_data` custe apenas **338 tokens brutos** para ser declarado, seu esquema contém duas decisões de design que causam rotineiramente **explosões de contexto na Camada 2 (`tools/call`)** em fluxos de frontend, Unity UI Toolkit e After Effects:

1. **`depth` desencoraja seu próprio uso no prompt:**
   Em `figma.json`, `get_figma_data.inputSchema.properties.depth.description` traz literalmente:
   > `` `OPTIONAL. Do NOT use unless explicitly requested by the user. Controls how many levels deep to traverse the node tree.` ``
   Como o esquema instrui o modelo de IA a *não* passar `depth` a menos que seja ordenado, chamar `get_figma_data` em uma página Figma com várias telas ou um sistema de componentes denso dispara uma **travessia recursiva irrestrita da árvore**.
2. **Cadeias profundamente aninhadas de sobrescrita de instâncias (`nodeId`):**
   `nodeId` aceita IDs padrão (`1234:5678`) e também caminhos de sobrescrita de instância separados por ponto e vírgula (`I5666:180910;1:10515;1:10336`). Quadros de design system repletos de instâncias aninhadas, regras de auto-layout, preenchimentos, traços, estilos tipográficos e geometria vetorial retornam árvores JSON gigantescas em uma única resposta `tools/call` — e cada turno subsequente de edição em CSS, React ou Unity UXML reproduz toda essa carga no histórico da sessão.

### Mitigação em Três Passos para Fluxos Figma Design-to-Code
1. **Passe um `nodeId` específico da URL + `depth` raso:** Evite chamar `get_figma_data` apenas com `fileKey`. Extraia `node-id=...` da URL, comece com `depth: 2` e busque quadros-folha individualmente.
2. **Comprima árvores de nós sem perdas com o `Terse`:** Como o JSON do Figma repete chaves (`id`, `name`, `type`, `layout`, `fills`, `strokes`, `style`, `children`), o **Terse** (`__terse_dict__` / `__terse_table__`) reduz cargas em **40%–80%+** sem descartar cores hexadecimais ou espaçamentos.
3. **Use o teto de `16KB` (`16.384 B`) do `hardfence` como disjuntor:** Ele impede que despejos descontrolados de página inteira envenenem uma janela de 200k, com a contrapartida honesta de que nós finais cortados exigem chamadas de acompanhamento por `nodeId`, em vez de retenção sem perdas.

---

## Comparação Justa: 6 Soluções de Redução de Tokens MCP para Fluxos Figma

| Solução | Camada Principal | Suporte a Clientes e Transporte | Relevância para o Figma MCP | Limitações Reais e Requisitos |
| :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1 (`tools/list`) | Apenas Anthropic API e Claude Code | Útil apenas em catálogos Claude multi-servidor enormes; **não barra despejos de `get_figma_data` na Camada 2** | Exclusivo da Anthropic; zero compressão de resposta na Camada 2 |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`v0.40.3`, Apache-2.0) | Camada 1 + corte opcional | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`, OAuth) | Dobramento multi-servidor na Camada 1 (`70%–97%`) + **`--shrinkfit` opcional** (teto recuperável >20k chars) | Depende de binários compilados Rust/PyO3/napi-rs; sem diagnóstico offline de replay de sessão `token-autopsy` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** (MIT) | Camada 1 + Segurança | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Agregação BM25 + quarentena TPA para pilhas multi-servidor de design/dev | Daemon Go + Web UI é pesado para usuários solo de Figma; sem compressão sem perdas na Camada 2 |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** (MIT) | Camada 1 (Isolamento de Workspace) | Qualquer cliente MCP (`stdio`, `streamable-http`, `sse`) | Mantém o Figma fora de workspaces de backend; **não reduz o JSON de `get_figma_data`** | Exige Docker/Node.js + DB; sem dobramento por turno ou compressão na Camada 2; manutenção upstream desacelerada |
| **[Terse](https://github.com/inth3shadows/terse)** (`terse-mcp==0.52.2`, MIT) | **Camada 2 (`tools/call`)** | Qualquer cliente `stdio` (empilhável) | **Maior ROI isolado para Figma**: compressão sem perdas de **40%–80%+** em árvores JSON de `get_figma_data` | Não dobra esquemas da Camada 1 (impacto menor para o Figma isolado com 1.141 tok, relevante em pilhas multi-servidor sem empilhamento) |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`, MIT, `v1.1.3`) *(autor)* | Camada 1 + teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | Imposto marginal `0` na Camada 1 em pilhas multi-servidor (`387` tok/turno, `-66,1%` isolado) + **disjuntor `16KB`** + autópsia de sessão | **Somente `stdio`** (sem Web GUI/HTTP/OAuth); exige **Python >=3.11**; truncamento rígido em `16KB` corta nós finais do Figma em vez da compressão sem perdas do Terse |

---

## Autoauditoria em 60 Segundos e Matriz de Decisão

```bash
# 1. Medir se o Figma é um item pequeno na Camada 1 dentro de uma pilha MCP maior
uvx hardfence mcp-audit

# 2. Verificar se respostas de get_figma_data na Camada 2 estão puxando seu gasto de sessão
uvx hardfence autopsy --days 7
```

| Seu Fluxo com Figma MCP | Ferramental Recomendado |
| :--- | :--- |
| **Figma MCP isolado** (`1.141` tok) convertendo quadros multicamadas complexos em código de UI | **Terse** (compressão sem perdas na Camada 2) + escopo estrito de `nodeId` / `depth` |
| **Figma + pilha pesada de design/código** (`Chrome DevTools`, `Playwright`, `Unity`, `GitHub`) | **Proxy de Camada 1 (`hardfence mcp-diet` / `mcp-compressor`) + `Terse`** empilhados |
| **Trilho de segurança `stdio` isolado e sem dependências** contra despejos acidentais de arquivo inteiro | **`hardfence`** (teto `16KB` + perícia `token-autopsy`, Python `>=3.11` puro) |
| **Gateway de design HTTP/SSE remoto** exigindo truncamento recuperável | **`Atlassian mcp-compressor --shrinkfit`** |

---

## Perguntas Frequentes (FAQ)

### 1. Devo encapsular o `figma-developer-mcp` no `hardfence mcp-diet` se o Figma for meu único servidor MCP?
Normalmente não, considerando apenas economia na Camada 1. Dobrar `1.141 → 387` economiza só `754` tokens/turno enquanto adiciona uma busca extra via `mcp_discover` no primeiro uso. Encapsule o Figma no `mcp-diet` principalmente quando ele rodar junto de servidores pesados (como `unity` `32.856` ou `chrome-devtools` `9.165`) ou quando você quiser especificamente o teto rígido de segurança de `16KB`.

### 2. Por que `download_figma_images` (`803` tokens) pesa mais que o dobro na Camada 1 frente a `get_figma_data` (`338` tokens)?
`download_figma_images` declara um esquema de array aninhado `nodes[]` contendo 8 propriedades (`nodeId`, `imageRef`, `gifRef`, `fileName`, `needsCropping`, matriz 2D `cropTransform`, `requiresImageDimensions`, `filenameSuffix`), regras de validação regex e metadados `$schema` — enquanto `get_figma_data` precisa apenas de `fileKey`, `nodeId` e `depth`.

### 3. Por que `get_figma_data` ainda estoura minha janela de contexto se seu esquema tem só 338 tokens?
Como o esquema adverte o modelo a *não usar `depth` salvo se solicitado explicitamente*, agentes frequentemente buscam quadros inteiros ou cadeias profundas de sobrescrita de instância (`I5666:180910;1:10515;1:10336`) sem limitar a profundidade, injetando árvores JSON enormes no histórico de `tools/call` que são repetidas em cada turno seguinte de codificação.

### 4. Devo usar `Terse` ou `hardfence` para respostas da Camada 2 do Figma?
Se você precisa preservar **cada nó filho aninhado sem perdas** dentro de uma grande árvore de componentes, o **Terse** é o melhor encaixe na Camada 2 (`40%–80%+` de compressão estrutural sem perdas). Se quiser um **teto absoluto de segurança de `16KB` (`16.384 B`)** aliado ao rastreamento offline de `token-autopsy` em uma pilha `stdio` multi-servidor, use o **`hardfence`** (ou empilhe ambos).

---

## Benchmarks Relacionados
- [Benchmark de 50 Ferramentas MCP (Tabela Mestra)](../roundups/50-mcp-token-benchmark.md)
- [Benchmark de MCPs de Vídeo e Criação](../roundups/video-mcp-token-benchmark.md)
- [Benchmark de Tokens do Unity MCP](../tools/unity.md)
- [Benchmark de Tokens do After Effects MCP](../tools/after-effects.md)
- [Benchmark de Tokens do Blender MCP](../tools/blender.md)
- [Índice de Benchmarks em Português](../index.md)
