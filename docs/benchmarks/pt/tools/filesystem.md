**Idiomas:** [English](../../en/tools/filesystem.md) | [简体中文](../../zh-CN/tools/filesystem.md) | Português · **Navegação:** [Índice](../index.md) | [Resumo Dev e Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md) | [Resumo Geral (50 MCPs)](../roundups/50-mcp-token-benchmark.md)

# Benchmark de Consumo de Tokens do Filesystem MCP: 5.769 Tokens de Esquema (e Por Que o Replay de Arquivos na Camada 2 Ainda Explode Sessões)

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgação**: Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa abaixo é avaliada de forma justa com seus pontos fortes reais, contrapartidas e links de repositório; o `hardfence` atualmente é somente `stdio` (sem Web UI, Streamable HTTP ou OAuth), exige Python `>=3.11` e aplica truncamento rígido de respostas em `16KB` (`16.384 B`). Todos os números locais de benchmark podem ser reproduzidos offline via `uvx hardfence mcp-audit`.

À primeira vista, o servidor de referência oficial [`@modelcontextprotocol/server-filesystem`](https://github.com/modelcontextprotocol/servers) parece o exemplo perfeito de design MCP enxuto. Em uma sonda `stdio` ao vivo, suas **`16` ferramentas consomem `5.769` tokens por turno (`361` tokens por ferramenta)** — muito menos que `sentry` (`90.743` tok) ou `github` (`48.589` tok).

No entanto, o `@modelcontextprotocol/server-filesystem` expõe **duas lições críticas** que pegam equipes de engenharia de IA de surpresa. Primeiro, na **Camada 1 (`tools/list`)**, mais da metade desses `5.769` tokens não são parâmetros de entrada: blocos de prosa em `description` (`1.503` tok), `outputSchema` (`1.024` tok), `annotations` (`437` tok) e `title` (`71` tok) superam o `inputSchema` (`2.259` tok), permitindo que a minificação determinística (`minify_tool_schema()`) corte **-67,7%** até `1.863` tokens — e que o `hardfence mcp-diet` dobre todas as 16 ferramentas para **`387` tokens (`-93,3%`)**. Segundo, o `filesystem` é o servidor canônico de **"Camada 1 baixa, Camada 2 explosiva"**: uma única chamada descuidada de `read_text_file`, `read_media_file` ou `directory_tree` sem filtros pode injetar dezenas de kilobytes a megabytes de carga persistente que é retransmitida a cada turno subsequente.

---

## Fronteira de Fonte de dados e Resumo do Benchmark

- **Fonte de dados:** `Medição local em estação` (`local_measured`)
- **Referência de evidência:** `Sonda stdio local (mcp_probe.probe_server): npx -y @modelcontextprotocol/server-filesystem /tmp`
- **Fórmula determinística de tokens:** `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` em JSON UTF-8 compacto (idêntica para todas as 50 ferramentas desta matriz)
- **Nota sobre artefato de catálogo:** Embora o `@modelcontextprotocol/server-filesystem` registre apenas `16` ferramentas, ele ainda mantém uma duplicata obsoleta: `read_file` (`302` tokens brutos / `150` tokens minificados) carrega a descrição `` `"Read the complete contents of a file as text. DEPRECATED: Use read_text_file instead."` `` ao lado de `read_text_file` (`401` tokens brutos / `157` tokens minificados).

| Métrica | Valor | Impacto de Engenharia |
| :--- | ---: | :--- |
| **Ferramentas expostas (`tool_count`)** | **16** | Cabe com folga nos limites do Cursor (`40`) e OpenAI (`128`) isoladamente |
| **Peso bruto do esquema (`raw_tokens`)** | **5.769** tok/turno | `19.634` bytes JSON compactos enviados no Turno 1 antes de abrir qualquer arquivo |
| **Peso médio (`avg_tokens_per_tool`)** | **361** tok por ferramenta | Média por ferramenta maior que `github` (`308`) devido à prosa + `outputSchema` |
| **Peso minificado (`minified_tokens`)** | **1.863** tok/turno | **-67,7%** via `minify_tool_schema()` — uma das maiores quedas de esquema minificado do benchmark |
| **Peso do proxy dobrado (`folded_tokens`)** | **387** tok/turno | Microkernel `mcp_discover` + `mcp_invoke` (`hardfence mcp-diet`) |
| **Redução total no Turno 1 (`reduction_pct`)** | **-93,3%** | `5.769 -> 387` tokens/turno |
| **Tags de diagnóstico de inchaço (`bloat_tags`)** | `Verbose prose`, `Deep schemas`, `Metadata noise` | Metadados não-entrada (`3.035` tok) superam `inputSchema` (`2.259` tok) |

Em comparação com nossa linha de base de referência de 5 servidores na estação (`davinci-resolve` `37` / `39.780`, `libtv` `70` / `38.413`, `chrome-devtools` `33` / `9.165`, `editroom` `44` / `8.502`, `gbrain` `9` / `3.471` = **193 ferramentas, 99.331 tok/turno → 387 dobrado, `-99,6%`**), o `filesystem` representa apenas `5,8%` desse custo de Turno 1 (e menos de um terço das `39` ferramentas ≈ `19.341` tok/turno do `comfy-mcp`). Porém, quando combinado com servidores de código pesados como `github` ou `sentry`, eliminar os `5.769` tokens do `filesystem` ajuda a manter partidas frias multi-servidor enxutas — e sua proteção na Camada 2 importa ainda mais.

---

## Por Que o Filesystem MCP Consome Sessões: Peso de Metadados vs. Bola de Neve na Camada 2

### Camada 1: Por Que o Esquema Minificado Corta `-67,7%` (`5.769 -> 1.863` Tokens)

Inspecionar o payload bruto de `tools/list` do `@modelcontextprotocol/server-filesystem` explica por que sua média de `361` tok por ferramenta é enganosamente inflada:

- **`inputSchema`: `2.259` tokens (`39,2%`)** em `16` ferramentas — contratos de argumentos compactos (`path`, `head`, `tail`, `edits`, `pattern`, `excludePatterns`).
- **`description`: `1.503` tokens (`26,1%`)** — instruções comportamentais de múltiplas frases e avisos de descontinuação (`~94` tokens por ferramenta).
- **`outputSchema`: `1.024` tokens (`17,8%`)** — contratos estruturados de retorno que inflam ferramentas como `read_media_file` sem ajudar no preenchimento de parâmetros.
- **`annotations`: `437` tokens (`7,6%`)** + **`title`: `71` tokens (`1,2%`)** + **`name`: `68` tokens (`1,2%`)**.

Juntos, **`description` + `outputSchema` + `annotations` + `title` somam `3.035` tokens (`52,6%`)** — mais do que toda a superfície de `inputSchema` (`2.259` tokens). É por isso que `minify_tool_schema()` alcança uma **redução de -67,7%** (`5.769 -> 1.863` tokens) mesmo antes da dobragem BM25, e o `mcp-diet` corta `-93,3%` até `387` tokens/turno.

#### Top 5 Ferramentas Mais Pesadas em `@modelcontextprotocol/server-filesystem`

| Posição | Nome da Ferramenta | Tokens Brutos | Esquema Minificado | Principal Fator Estrutural de Inchaço |
| :---: | :--- | ---: | ---: | :--- |
| 1 | `edit_file` | **611** | **175** | Esquema de profundidade 3 (`path`, array `edits` de `{oldText, newText}`, `dryRun`) envolto em longas instruções comportamentais + `outputSchema` |
| 2 | `directory_tree` | **517** | **176** | Esquema de profundidade 2 (`path`, `excludePatterns`, `depth`) + contrato verboso de saída JSON |
| 3 | `search_files` | **499** | **170** | Parâmetros glob de profundidade 2 (`path`, `pattern`, `excludePatterns`) + `outputSchema` |
| 4 | `read_media_file` | **442** | **85** | `outputSchema` sozinho consome **`229` tokens (>51%)** contra apenas `88` tokens de `inputSchema`; retorna blocos base64 de imagem/áudio |
| 5 | `read_text_file` | **401** | **157** | Argumentos `path`, `head` e `tail` junto com `outputSchema` e instruções em prosa (coexiste com o obsoleto `read_file` de `302` / `150`) |

### Camada 2: A Bola de Neve de Replay de Contexto (`read_text_file`, `directory_tree`, `read_media_file`)

No `@modelcontextprotocol/server-filesystem`, **a Camada 2 (respostas de `tools/call`) é o principal destruidor de faturamento e janela de contexto**:

1. **Leituras de arquivo sem limite (`read_text_file`, `read_file`, `read_multiple_files`):** Chamar `read_text_file` sem `head`/`tail` em um `package-lock.json`, sourcemap `.map`, bundle `.min.js` ou módulo gerado de 4.000 linhas despeja dezenas de milhares de tokens na transcrição.
2. **Blobs de mídia Base64 (`read_media_file`):** Ler um ativo de imagem ou áudio retorna blocos binários codificados em base64 diretamente na saída da ferramenta MCP.
3. **Árvores de diretórios sem filtro (`directory_tree`, `search_files`):** Omitir `excludePatterns` (como `node_modules`, `.git`, `dist`) ou `depth` em um monorepo inunda o contexto com milhares de nós JSON.

Ao contrário do scrollback de terminal, toda saída de `tools/call` permanece no histórico da sessão e é **retransmitida em todas as múltiplas rodadas seguintes** — amplificando o custo total de entrada (replay em bola de neve) e empurrando sessões para compactação prematura ou colapso do Prompt Cache.

É aqui que **a defesa em duas partes do `hardfence` + `Terse`** se encaixam com precisão:
- **`mcp-diet` (trilho de resposta de `16KB`):** Toda resposta de ferramenta MCP retornada via `mcp_invoke` é limitada a **`16KB` (`16.384 B`)**, emitindo automaticamente metadados de truncamento e dicas de paginação/fatiamento (`limit`, `page`, `cursor`, `offset` / `head` e `tail` / `depth`).
- **`token-autopsy` (`autopsy --days 7`, `--fix` e Read-Guard de `32KB`):** Audita logs históricos de sessões do Claude Code / Cursor / Codex em busca de arquivos causadores de bola de neve (`lockfile`, `sourcemap`, `minified`, `large_file`), corrige `.claudeignore`/`.cursorignore` (`--fix`) e inclui um `read_guard_hook` determinístico PreToolUse (limiar de `32KB` / `32.768 B` retornando esqueletos de símbolos AST `<500` tokens de até `1.650` caracteres) para ferramentas nativas de leitura do cliente (`read`, `read_file`, `view_file`, `fileread`, `cat`). Observe a fronteira exata: leituras nativas do cliente e `read_file` acionam o hook AST Read-Guard de `32KB`, enquanto chamadas MCP via `mcp__filesystem__read_text_file` ou `mcp_invoke` dependem do limite de `16KB` do `mcp-diet` e fatiamento explícito por `head`/`tail`/`depth`.
- **`Terse`:** Comprime sem perdas saídas JSON estruturadas abaixo do teto — como arrays de `directory_tree` ou `list_directory_with_sizes` — em `40%–80%+`, embora não consiga encolher arquivos de texto/código brutos ou blobs base64.

---

## Comparação Justa: 6 Ferramentas de Redução de Tokens MCP no Filesystem MCP

| Solução | Alvo Principal | Licença e Referência | Runtime e Transportes | Mecanismo e Interface | Economia Verificada | Contrapartidas Honestas |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **Anthropic Tool Search** (`defer_loading`) | Camada 1: Esquemas | Proprietário ([Docs Anthropic](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)) | API Anthropic e Claude Code (`0` proxy local); `managed-api`, `mcp_toolset` | `defer_loading: true` + `tool_search_tool_regex_20251119` / `tool_search_tool_bm25_20251119` | **~85%** de redução inicial | Restrito à Anthropic/Claude Code; **não faz nada contra leituras gigantes de arquivos/árvores na Camada 2** |
| **Atlassian Labs `mcp-compressor`** | Camada 1: Esquemas | Apache-2.0 ([`atlassian-labs/mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)) | Núcleo Rust + PyO3 Python / napi-rs TS / CLI Rust; `stdio`, `streamable-http`, `sse` | Fachada `get_tool_schema` + `invoke_tool`; compressão ajustável + `--shrinkfit` (>20.000 chars) | **70%–97%** de redução inicial | Binários nativos compilados; não inclui autópsia offline de replay de sessão nem ajuste de `.claudeignore` |
| **`mcpproxy-go`** | Camada 1: Esquemas + Segurança | MIT ([`smart-mcp-proxy/mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)) | Binário único Go compilado (+ Web UI / bandeja macOS); `stdio`, `streamable-http`, `sse` | BM25 local (`retrieve_tools`, `describe_tool`, `call_tool_*`) + quarentena TPA e SARIF | Alta redução BM25 (contorna limites 40/128) | Daemon persistente é pesado se `filesystem` (`5.769` tok) for seu servidor principal; sem compressão JSON na Camada 2 |
| **MetaMCP** | Camada 1: Isolamento | MIT ([`metatool-ai/metamcp`](https://github.com/metatool-ai/metamcp)) | Node.js + Docker Compose + BD + Web GUI; `stdio`, `streamable-http`, `sse` | Namespaces/Workspaces com interruptores por ferramenta (ex.: desativar `read_file` obsoleto ou `read_media_file`) | Depende de divisões/interruptores manuais | Exige Docker/Node.js + BD; sem dobragem BM25 por turno nem truncamento de leitura de arquivo na Camada 2 |
| **Terse** | Camada 2: Respostas | MIT ([`inth3shadows/terse`](https://github.com/inth3shadows/terse)) | Proxy transparente `stdio` em Python (`terse-mcp==0.52.2`) | Serialização estrutural sem perdas (`__terse_dict__` + `__terse_table__`, verificada ida e volta) + deltas | **59,1%** em payloads da API do GitHub; **40%–80%+** em JSON verboso | Ajuda JSON estruturado de `directory_tree` / `list_directory_with_sizes`, **não** arquivos de texto brutos, mídia base64 ou esquemas da Camada 1 |
| **`hardfence`** (`mcp-diet` + `token-autopsy`) *(autor)* | Camada 1 + Limite `16KB` + Auditoria | MIT ([`mikaozhao-dot/hardfence`](https://github.com/mikaozhao-dot/hardfence)) | Stdlib puro de Python `>=3.11` (`0` deps externas, `0` imports de rede); `stdio` | `mcp_discover` + `mcp_invoke` (`387` tok/turno) + limite `16KB` + `token-autopsy` + Read-Guard `32KB` e patcher `.claudeignore` | **93,3%** no Filesystem (`5.769 -> 387`); **99,6%** na estação de 5 servidores (`99.331 -> 387`) | **Somente `stdio`** (sem Web GUI ou HTTP/OAuth); exige **Python >=3.11**; **truncamento rígido em `16KB` (`16.384 B`)** corta linhas finais salvo se paginado com `head`/`tail` |

### Quando Dobrar o `filesystem` Sozinho é Exagero vs. Essencial

Seja honesto com sua configuração: se `@modelcontextprotocol/server-filesystem` (`16` ferramentas, `5.769` tok) é o **único** servidor MCP no seu cliente — e seu cliente é o Claude Code ou Cursor, que já oferece ferramentas nativas de arquivo — dobrar `5.769` tokens para `387` tokens economiza `5.382` tokens/turno (`-93,3%`) ao custo de uma ida e volta de `mcp_discover`. Nesse caso de servidor único, o `token-autopsy` (`autopsy --days 7` + `.claudeignore` + Read-Guard de `32KB`) e `--shrinkfit` / limites de resposta de `16KB` entregam muito mais economia financeira do que a dobragem da Camada 1 sozinha. Assim que o `filesystem` convive com servidores pesados (`github`, `sentry`, `docker`, `linear`), agrupá-lo dentro do `mcp-diet` elimina tanto sua sobrecarga de esquema de `5.769` tokens quanto leituras descontroladas da Camada 2 de uma só vez.

---

## Autoauditoria via CLI em 60 Segundos e Matriz de Decisão

Antes de alterar configurações, verifique se o gasto de tokens relacionado a arquivos vem dos esquemas de `tools/list` ou do replay de leitura na Camada 2:

```bash
# 1. Medir esquemas MCP stdio ativos (0 chamadas de rede)
uvx hardfence mcp-audit

# 2. Varrer os últimos 7 dias de logs de sessão para bolas de neve de lockfile/sourcemap/arquivo grande
uvx hardfence autopsy --days 7
```

**Guia Prático de Decisão para Filesystem:**
1. **Usando Claude Code ou Cursor com ferramentas nativas Read/Edit integradas?** Verifique se realmente precisa do `@modelcontextprotocol/server-filesystem` montado; se precisar, execute `uvx hardfence autopsy --days 7` para detectar leituras excessivas de `lockfile`/`sourcemap`/`large_file` e corrigir `.claudeignore`/`.cursorignore`.
2. **Rodando `filesystem` dentro de uma pilha `stdio` multi-servidor (`github` + `sentry` + `filesystem`)?** Dobre todos os servidores `stdio` sob **`hardfence mcp-diet`** (`387` tok/turno no total, trilho de segurança de resposta de `16KB`).
3. **Puxando JSONs massivos de `directory_tree` ou `list_directory_with_sizes` de monorepos sem truncamento?** Combine **`Terse`** (compressão JSON sem perdas) com argumentos explícitos de `depth` e `excludePatterns`, ou use **`mcp-compressor --shrinkfit`** para saídas recuperáveis >20k chars.

---

## Perguntas Frequentes (FAQ)

### 1. Por que `@modelcontextprotocol/server-filesystem` tem apenas 5.769 tokens em 16 ferramentas (`387` dobrado, `-93,3%`) e ainda assim é um dos maiores culpados por queima de tokens?
Porque seu custo principal fica na **Camada 2 (bola de neve de resposta de `tools/call`)** em vez da Camada 1 (`tools/list`). Uma chamada `read_text_file` sem trava em um lockfile ou bundle gerado, uma chamada `read_media_file` retornando blobs base64 ou um `directory_tree` recursivo sem `excludePatterns` injeta dezenas de KB a MBs no histórico da conversa, onde é retransmitido em cada turno seguinte.

### 2. Por que apenas o esquema minificado corta o `filesystem` em `-67,7%` (`5.769 -> 1.863` tokens)?
No `@modelcontextprotocol/server-filesystem`, blocos de prosa `description` (`1.503` tok), `outputSchema` (`1.024` tok), `annotations` (`437` tok) e `title` (`71` tok) somam `3.035` tokens — superando `inputSchema` (`2.259` tok). `minify_tool_schema()` remove esses metadados não-entrada mantendo contratos de argumentos intactos, cortando `-67,7%`, enquanto o `mcp-diet` dobra todas as 16 ferramentas (incluindo o obsoleto `read_file` de `302` tok) para `387` tokens (`-93,3%`).

### 3. Como o limite de `16KB` do `mcp-diet`, o Read-Guard de `32KB` + patcher `.claudeignore` do `token-autopsy` e o `Terse` funcionam juntos?
Eles cobrem fronteiras complementares. O **`mcp-diet`** impõe um limite rígido de `16KB` (`16.384 B`) nos resultados de `mcp_invoke` com dicas de paginação (`head`/`tail`/`depth`). O **`token-autopsy`** diagnostica desperdício histórico de replay de sessão (`--days 7`), corrige `.claudeignore`/`.cursorignore` e aplica um hook Read-Guard de esqueleto AST de `32KB` em ferramentas nativas de leitura de arquivo (`read`, `read_file`, `view_file`, `fileread`, `cat`). O **`Terse`** comprime sem perdas payloads JSON estruturados (como `directory_tree` ou `list_directory_with_sizes`) em `40%–80%+` sem truncamento, embora não comprima arquivos de texto brutos nem blobs base64.

### 4. Quando dobrar um servidor de `5.769` tokens para `387` tokens (`-93,3%`) vale a pena vs. é exagero?
Se o `filesystem` for seu **único** servidor MCP em uma sessão curta, economizar `5.382` tokens/turno pode ser superado pelo passo extra de `mcp_discover` — priorize primeiro `token-autopsy` e higiene de `.claudeignore`. Assim que você combinar `filesystem` com servidores mais pesados (`github`, `sentry`, `docker`, `linear`) ou iniciar subagentes com frequência, dobrar tudo atrás do `mcp-diet` (`387` tok/turno) ou `defer_loading` compensa imediatamente e adiciona o trilho de segurança de `16KB` contra leituras descontroladas.

---

## Benchmarks Relacionados
- **Visão Geral Master:** [Tabela Master do Benchmark de Tokens de 50 MCPs](../roundups/50-mcp-token-benchmark.md)
- **Resumo da Categoria:** [Benchmark de Tokens MCP de Navegador, Dev e Infraestrutura em Nuvem](../roundups/dev-cloud-mcp-token-benchmark.md)
- **Benchmarks Pares:** [GitHub MCP (`48.589` tok)](../tools/github.md) · [Docker MCP (`3.232` tok)](../tools/docker.md) · [Chrome DevTools MCP (`9.165` tok)](../tools/chrome-devtools.md)
