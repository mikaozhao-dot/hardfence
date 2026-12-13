# Benchmark de Tokens do GBrain MCP: 3.471 Tokens Brutos, Mecânica do Esquema `parameters` e a Linha de Base de 5 Servidores

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/gbrain.md) | [简体中文](../../zh-CN/tools/gbrain.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com pontos fortes verificados, limitações reais e links oficiais. As restrições do próprio `hardfence` (suporte apenas a transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via `uvx hardfence mcp-audit`.

O GBrain MCP atua como a camada persistente de conhecimento de projeto e memória episódica em uma estação de trabalho de IA com múltiplos servidores. Comparado a adaptadores OpenAPI corporativos gigantes, sua superfície parece modesta no papel: apenas **9 ferramentas** totalizando **3.471 tokens/turno**. Ainda assim, em pilhas de produção reais, o GBrain raramente roda isolado—ele permanece montado ao lado de editores de vídeo, inspetores de navegador e utilitários de linha do tempo, integrando uma linha de base residente de 5 servidores com **193 ferramentas e 99.331 tokens/turno**, que o `hardfence mcp-diet` dobra para **387 tokens/turno (-99,6%)**.

---

## Proveniência da Medição e Métricas da Linha de Base

| Métrica | Valor Medido | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Cache local MCP da estação Antigravity (9 definições JSON em cache) |
| **Ferramentas Expostas** | **9** | `context_pack`, `correct`, `delta`, `entity`, `forget`, `recall`, `remember`, `request_tools`, `synthesize` |
| **Pegada Bruta do Esquema (Camada 1)** | **3.471 tokens / turno** | Média de **386 tokens / ferramenta** |
| **Esquema Minificado (`minify_tool_schema()`)** | **3.095 tokens / turno** | Apenas **-10,8%** de redução frente aos **3.471** tokens brutos |
| **Pegada Dobrada (`mcp-diet`)** | **387 tokens / turno** | Redução de **88,9%** na Camada 1 (e **-99,6%** nos 5 servidores da estação) |
| **Tag Principal de Inchaço** | `Esquemas profundos (Deep schemas)` | `85,4%` (`2.963` de `3.471` tok) residem dentro dos esquemas estruturados `parameters` |

### Posição na Linha de Base Imutável de 5 Servidores em Estação de Trabalho

Como servidores de base de conhecimento ficam montados em todas as sessões de código, roteiro e edição, o esquema de `3.471` tokens do GBrain permanece fixo no prefixo do Turno 1 ao lado de pontes de estação muito mais pesadas:

| Servidor MCP | Papel na Pilha da Estação | Ferramentas | Tokens Brutos de Esquema / Turno | Média de Tokens / Ferramenta |
| :--- | :--- | ---: | ---: | ---: |
| `davinci-resolve` | Linha do tempo NLE, Cor, Media Pool, Deliver | 37 | 39.780 | 1.075 |
| `libtv` | Canvas generativo de vídeo/imagem e storyboards | 70 | 38.413 | 549 |
| `chrome-devtools` | Inspeção de navegador e verificação de publicação | 33 | 9.165 | 278 |
| `editroom` | Montagem de cortes na timeline e auxiliares de áudio/legenda | 44 | 8.502 | 193 |
| `gbrain` | Base de conhecimento do projeto e memória de roteiro | 9 | 3.471 | 386 |
| **Subtotal (5 servidores ativos)** | **Linha de base residente imutável da estação** | **193** | **99.331** | **515** |

Dobrar todos os 5 servidores ativos por trás do `hardfence mcp-diet` reduz o catálogo combinado de **193** ferramentas de **99.331** para **387 tokens/turno (-99,6%)**.

---

## Diagnóstico do Esquema da Camada 1: Por Que o Esquema Minificado Quase Não Reduz o GBrain

Inspecionar as definições JSON brutas das 9 ferramentas do GBrain revela duas peculiaridades estruturais que o diferenciam de servidores de prosa verbosa como o [Obsidian MCP](./obsidian.md):

1. **Prosa ultraenxuta, chave `parameters` densa (`85,4%` da carga):** Ao contrário dos servidores MCP padrão que colocam os esquemas de entrada em `inputSchema`, o cache de estação do GBrain usa a chave `parameters` (`2.963` tokens dos `3.471` totais, ou **85,4%**), enquanto as strings `description` de nível superior somam apenas **369 tokens** nas 9 ferramentas (~41 tokens por ferramenta). No catálogo inteiro, os esquemas atingem **profundidade de aninhamento 7** com **12 blocos enum (45 valores)**. Como quase não há texto supérfluo para remover, o esquema minificado via `minify_tool_schema()` corta apenas **-10,8%** (`3.471 → 3.095` tokens)—tornando a dobragem preguiçosa via proxy (`3.471 → 387`, **88,9%**) a única alavanca relevante na Camada 1.
2. **Divulgação progressiva nativa com `request_tools`:** O próprio GBrain expõe uma ferramenta dedicada `request_tools` (`142` tokens) aceitando `{tools: [...]}` ou `{surface}` para expandir sob demanda além de seus 9 verbos centrais de memória. Mesmo um motor de conhecimento com 9 ferramentas reconhece que expor toda superfície especializada de saída prejudica a eficiência de contexto e a precisão de seleção.

### As 5 Ferramentas Mais Pesadas no GBrain MCP

| Nome da Ferramenta | Tokens Brutos | Tokens Minificados (Normalizados) | Principal Fator de Esquema |
| :--- | ---: | ---: | :--- |
| `remember` | **736** | 621 | Parâmetros aninhados de escrita de entidade/afirmação e enums de tipo/escopo |
| `context_pack` | **632** | 576 | Controles de recuperação multislot (orçamento de entidades, frentes abertas, fatos quentes) |
| `recall` | **613** | 587 | Modo de busca, filtros temporais/de entidade e seletores enum estruturados |
| `correct` | **474** | 435 | Referências de alvo de revisão, afirmações substitutas e campos de confiança |
| `delta` | **337** | 310 | Limites de diff por cursor/timestamp e parâmetros de tipo de alteração |

*(As quatro ferramentas restantes—`entity` com `258`, `forget` com `155`, `request_tools` com `142` e `synthesize` com `124`—completam a pegada de `3.471` tokens.)*

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

Para um servidor de memória com 9 ferramentas, as respostas em tempo de execução da Camada 2 superam rapidamente o esquema de `3.471` tokens durante sessões de pesquisa ou edição em múltiplos turnos:

- **Explosões de entidades em `context_pack`:** Chamar `context_pack` no início de uma sessão pode empacotar dezenas de cartões de entidades, frentes abertas e fatos quentes em uma única carga densa JSON/Markdown que é reproduzida em todos os turnos seguintes.
- **Varreduras amplas de `recall`:** Consultas genéricas em `recall` sem IDs de entidade ou filtros de tópico restritos retornam trechos históricos redundantes de dezenas de sessões antigas.
- **Saídas multipágina de `synthesize`:** O `synthesize` agrega resumos de conhecimento citados entre páginas que ultrapassam facilmente `8KB–20KB` ao puxar históricos extensos de projeto.

**Mitigações práticas para a Camada 2:** Consulte `entity` ou `delta` limitado por cursor antes de invocar varreduras amplas de `context_pack` ou `synthesize`, mantenha ativa a trava determinística de `>16KB` do `mcp-diet` como teto rígido de segurança e evite repetir chamadas `recall` quando cartões de entidade anteriores já estão fixados na transcrição ativa.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial de esquema | Nativo (`defer_loading: true`), 0 processos extras | Zero middleware; alinhamento nativo de cache de prompt |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | 70%–97% inicial | Núcleo Rust; pacotes Python / TS / Rust + CLI | Modos configuráveis + Streamable HTTP/OAuth + `--shrinkfit` |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e varredura SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Gateway Docker / Node.js + DB de apoio + Web GUI | Fronteiras visuais de workspace (ex.: Vídeo vs. Código) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON verbosas | Proxy transparente `stdio` em Python `terse-mcp` | Serialização sem perdas `__terse_dict__` / `__terse_table__` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **88,9%** no GBrain (`3.471 → 387`); **99,6%** nos 5 servidores (`99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Dobragem BM25 `<0.2ms` zero-dep + perícia `token-autopsy` |

### Avaliando Contrapartidas para o GBrain e Pilhas Multi-Servidor

- **Anthropic Tool Search (`defer_loading`):** Ideal se você executa o GBrain exclusivamente dentro do Claude Code ou da Anthropic Messages API e quer zero processos locais. Porém, `defer_loading` não migra para Cursor, Codex CLI ou Antigravity e não oferece proteção de resposta na Camada 2.
- **Atlassian Labs `mcp-compressor`:** Ótima opção multi-cliente quando você mistura servidores `stdio` locais como o GBrain com gateways remotos Streamable HTTP/OAuth (como o [Confluence MCP](./confluence.md)). Sua flag opcional `--shrinkfit` também trunca respostas acima de 20.000 caracteres, embora não possua perícia offline de faturamento de sessão.
- **`mcpproxy-go`:** Compensa o ciclo de vida do daemon Go se a sua pilha com o GBrain coexiste com servidores MCP comunitários não confiáveis, onde quarentena TPA e portões de aprovação de execução importam.
- **MetaMCP:** Útil para separar o workspace de conhecimento do GBrain de servidores pesados de código ou infraestrutura via Web GUI, embora dentro de um workspace ativo não realize dobragem automática BM25 por turno.
- **Terse:** Complementar e não substitutivo para o GBrain—o Terse mantém intactos todos os `3.471` tokens do GBrain (ou os `99.331` tokens da pilha de 5 servidores) na Camada 1, portanto empilhe-o atrás de um dobrador de Camada 1 apenas se `recall` ou `context_pack` produzirem grandes matrizes JSON repetitivas.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Colapsa o GBrain (`9` ferramentas, `3.471` tokens) e os servidores montados na estação (5 servidores = `193` ferramentas, `99.331` tokens) para **387 tokens/turno (-99,6%)** com zero dependências externas. **Limitações honestas:** o `mcp-diet` suporta apenas `stdio` hoje (sem Web GUI, sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e aplica uma trava rígida de truncamento `>16KB` em vez da serialização estrutural sem perdas do Terse.

---

## Autoauditoria CLI em 60 Segundos e Guia de Decisão

Meça quanto do orçamento do Turno 1 o GBrain e seus servidores vizinhos realmente consomem no seu ambiente (somente leitura, zero chamadas de rede):

```bash
uvx hardfence mcp-audit
```

Em seguida, inspecione sessões históricas para verificar se os prefixos de esquema do Turno 1 ou respostas multipágina de `synthesize` / `context_pack` dominam seu gasto de tokens:

```bash
uvx hardfence autopsy --days 7
```

- **Se o GBrain roda isolado (`9` ferramentas, `3.471` tok/turno):** A dobragem isolada economiza `3.084` tokens/turno (**88,9%**), útil em pipelines longos ou com muitos subagentes, embora secundária frente ao controle de cargas `synthesize`.
- **Se a pilha completa de 5 servidores roda em conjunto (`193` ferramentas = `99.331` tok/turno):** Dobre toda a pilha `.mcp.json` com `mcp-diet` (`387` tok/turno, **-99,6%**), `mcp-compressor` ou `defer_loading` imediatamente—eliminando quase 100 mil tokens de partida a frio por turno.

---

## Perguntas Frequentes (FAQ)

### 1. Vale a pena dobrar o GBrain MCP quando ele tem apenas 9 ferramentas (`3.471` tokens)?
Isoladamente, `3.471` tokens é moderado—ainda assim, entre suas 9 ferramentas, ele apresenta média de **386 tokens por ferramenta**, mais que o dobro do [Obsidian MCP](./obsidian.md) (181 tokens por ferramenta). Como foi projetado como companheiro de memória sempre ativo ao lado de servidores maiores (a linha de base de 5 servidores em estação totaliza **193 ferramentas = 99.331 tokens/turno**), dobrá-lo no microkernel compartilhado de **387 tokens** do `mcp-diet` (`-99,6%` nos 5 servidores) elimina 100% do seu custo marginal no Turno 1 sem sobrecarga adicional.

### 2. Por que o esquema minificado reduz o GBrain em apenas 10,8% (`3.471 → 3.095`)?
Nas suas 9 ferramentas (`3.471` tokens no total), as descrições já são enxutas (`369` tokens no total), enquanto **85,4% (`2.963` de `3.471` tokens)** residem em árvores estruturadas `parameters` e 12 definições enum entre `remember`, `context_pack` e `recall`. O esquema minificado via `minify_tool_schema()` (`3.471 → 3.095`) não pode apagar parâmetros obrigatórios—somente a descoberta preguiçosa (`mcp-diet`, `mcp-compressor` ou `defer_loading`) reduz o custo ocioso para `387` tokens/turno.

### 3. O `request_tools` nativo do GBrain substitui um proxy dobrador?
O `request_tools` resolve a divulgação progressiva *dentro* do GBrain ao expandir além das 9 ferramentas centrais, mas todos os 9 esquemas principais (`3.471` tokens) continuam carregando no Turno 1, e o `request_tools` não dobra servidores montados em paralelo como o [Notion MCP](./notion.md) (`23.921` tok) ou o DaVinci Resolve (`39.780` tok). Um proxy externo realiza a dobragem entre servidores de maneira uniforme.

### 4. Como evitar que `context_pack` e `synthesize` estourem o contexto no meio da sessão?
Filtre consultas com `delta` ou buscas pontuais por `entity` antes de solicitar pacotes completos de `context_pack`, e mantenha o teto de resposta de `16KB` do `hardfence mcp-diet` ativado para que saídas extensas de `synthesize` sejam truncadas com segurança em vez de envenenar todos os turnos seguintes.

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Conhecimento:** [Obsidian MCP](./obsidian.md) · [Notion MCP](./notion.md) · [Confluence MCP](./confluence.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
