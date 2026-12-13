# Benchmark de Tokens do Obsidian MCP (`mcp-obsidian`): 2.714 Tokens Brutos, Inchaço de Prosa JsonLogic e Barreiras para Vaults

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/obsidian.md) | [简体中文](../../zh-CN/tools/obsidian.md) | [Índice](../index.md) | [Tabela mestra de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Comparativo de dados e escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais de repositório. As restrições do próprio `hardfence`—suporte exclusivo ao transporte `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido acima de `16KB`—são documentadas com a mesma transparência, e todos os números de medição local podem ser reproduzidos offline via CLI (`uvx hardfence mcp-audit`).

`mcp-obsidian` é o servidor dedicado de base de conhecimento mais enxuto deste benchmark: **15 ferramentas** totalizando **2.714 tokens/rodada**, com média de apenas **181 tokens por ferramenta**. Ainda assim, sua decomposição interna revela um antipadrão clássico de MCP—quase **um terço (30,7%)** de seu esquema consiste em prosa instrutiva, incluindo uma única docstring tutorial de JsonLogic + `glob` que infla `obsidian_complex_search` para **575 tokens** antes de o esquema minificado colapsá-la para **73**. Enquanto isso, despejos de arquivos de todo o vault representam um risco de Camada 2 muito maior do que o próprio esquema da Rodada 1.

---

## Procedência da Medição e Métricas de Linha de Base

| Métrica | Valor medido | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | `mcp_probe.probe_server`: `OBSIDIAN_API_KEY=... uvx mcp-obsidian` |
| **Ferramentas expostas** | **15** | Conjunto completo de ferramentas `obsidian_*` da Local REST API |
| **Pegada bruta do esquema (Camada 1)** | **2.714 tokens / rodada** | Média de **181 tokens / ferramenta** (servidor KB mais enxuto testado) |
| **Pegada do esquema minificado** | **1.789 tokens / rodada** | Queda de **-34,1%** principalmente ao remover docstrings prolixas |
| **Pegada dobrada (`mcp-diet`)** | **387 tokens / rodada** | **Redução de 85,7%** na Camada 1 (economiza `2.327` tokens/rodada) |
| **Principal tag de inchaço** | `Texto prolixo (Verbose prose)` | `832` de `2.714` tokens (**30,7%**) ficam em texto de `description` |

---

## Diagnóstico do Esquema na Camada 1: Por que `obsidian_complex_search` Cai 87,3% ao Ser Minificado

Comparar `mcp-obsidian` com adaptadores pesados baseados em OpenAPI como o [Notion MCP](../tools/notion.md) (`23.921` tokens, 93,8% em `inputSchema`) mostra por que o inchaço de esquema varia radicalmente entre servidores de conhecimento:

- **A prosa domina as ferramentas mais pesadas:** Em todas as 15 ferramentas, `inputSchema` consome `1.552` tokens (profundidade máxima 4, apenas 5 blocos enum / 18 valores) com zero ruído de `outputSchema` ou wrapper `_meta`. Em vez disso, `832` tokens (**30,7%**) vivem dentro das strings `description`.
- **O ponto fora da curva `obsidian_complex_search`:** `obsidian_complex_search` responde por **575 tokens brutos** (21,2% de todo o servidor) unicamente porque sua descrição embute um manual de ~301 tokens explicando operadores e exemplos de JsonLogic `var`/`glob`. Quando o minificador de esquema do `hardfence` (`minify_tool_schema()`) remove prosa não essencial, `obsidian_complex_search` despenca de **575 → 73 tokens (-87,3%)**.

### Top 5 Ferramentas Mais Pesadas em `mcp-obsidian`

| Nome da ferramenta | Tokens brutos | Tokens minificados | Principal fator de esquema |
| :--- | ---: | ---: | :--- |
| `obsidian_complex_search` | **575** | 73 | Instruções longas de sintaxe JsonLogic + `glob` embutidas em `description` |
| `obsidian_patch_content` | **352** | 228 | Enums de alvo de inserção título/bloco/frontmatter e flags de operação |
| `obsidian_search_by_tag` | **215** | 111 | Explicação de sintaxe de consulta por tag mais dicas opcionais de limite/formato |
| `obsidian_put_content` | **200** | 118 | Semântica de sobrescrita de arquivo e regras de normalização de caminho na docstring |
| `obsidian_get_periodic_note` | **184** | 147 | Enum de período (`daily`, `weekly`, `monthly`, `quarterly`, `yearly`) e alternância de metadados |

*(Ferramentas leves de leitura como `obsidian_list_files_in_vault` com `59` tokens e `obsidian_get_file_contents` com `89` tokens permanecem limpas e pequenas.)*

---

## Riscos de Inchaço de Resposta na Camada 2 (`tools/call`)

Para usuários do Obsidian, **as respostas em tempo de execução da Camada 2 são o verdadeiro assassino de contexto**—frequentemente ordens de grandeza maiores do que o esquema de `2.714` tokens da Rodada 1:

1. **Listagens ilimitadas de vault (`obsidian_list_files_in_vault`):** Vaults pessoais ou de equipe rotineiramente abrigam **2.000–10.000+ notas Markdown**, quadros Excalidraw e anexos. Chamar `obsidian_list_files_in_vault` despeja todo o array de caminhos de arquivos no histórico da conversa na Rodada 2 e o reproduz a cada rodada seguinte.
2. **Concatenação de múltiplas notas (`obsidian_batch_get_file_contents`):** Buscar um lote de 10–20 notas concatena corpos Markdown completos mais YAML frontmatter, blocos embutidos base64/wikilink e tabelas dataview em um único payload de `30KB–100KB+`.

**Mitigações práticas de Camada 2:**
- Use `obsidian_list_files_in_dir` restrito a uma pasta específica (`dirpath`) em vez de `obsidian_list_files_in_vault`.
- Verifique `obsidian_get_frontmatter` ou trechos de `obsidian_simple_search` *antes* de chamar `obsidian_batch_get_file_contents`.
- Confie na **barreira determinística de truncamento `>16KB`** do `mcp-diet` para que uma listagem acidental do vault inteiro nunca derrube sua janela de contexto da sessão.

---

## Comparativo de 6 Soluções para Redução de Tokens MCP

| Ferramenta | Alvo principal | Suporte a clientes | Economia medida / relatada | Runtime e configuração | Ponto forte de destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** | Camada 1: Esquemas | Apenas Anthropic API e Claude Code | Redução inicial de ~85% | Integrado (`defer_loading: true`), 0 processos extras | Zero middleware local dentro do ecossistema Claude |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas | Qualquer cliente MCP | Redução inicial de 70%–97% | Núcleo Rust; pacotes e CLI Python / TS / Rust | Compressão multinível + `--shrinkfit` (>20.000 caracteres) + HTTP/OAuth |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon proxy local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e verificações SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de servidor | Qualquer cliente MCP | Depende da divisão por workspace | Gateway Docker / Node.js + BD de apoio + Web GUI | Separa visualmente servidores de PKM/escrita das pilhas de código |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ em saídas JSON prolixas | Proxy `stdio` transparente Python `terse-mcp` | Serialização estrutural sem perdas em arrays JSON/de busca |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** *(autor)* | Camada 1 + teto `>16KB` + Auditoria | Qualquer cliente MCP `stdio` | **85,7%** no Obsidian (`2.714 → 387` tok/rodada) | Pure Python 3.11+ stdlib, 0 deps externas | Dobragem BM25 `<0.2ms` sem deps + barreira `16KB` contra despejo de vault + `token-autopsy` |

### Limitações ao Implantar com `mcp-obsidian`

- **Anthropic Tool Search (`defer_loading`):** Funciona perfeitamente se você roda apenas o Claude Code em seu vault, embora perca portabilidade entre clientes com Cursor ou Codex CLI e não tenha teto de `16KB` para listagens gigantes de vault.
- **Atlassian `mcp-compressor`:** Ótima escolha multi-cliente, e sua flag `--shrinkfit` complementa bem o `mcp-obsidian` ao capturar despejos de notas >20.000 caracteres (especialmente se você também integrar servidores HTTP remotos).
- **`mcpproxy-go`:** Útil se `mcp-obsidian` estiver em um catálogo `.mcp.json` grande e não confiável onde você deseja quarentena TPA, embora um daemon Go possa parecer pesado para um fluxo leve de vault local.
- **MetaMCP:** Forma limpa de desativar um workspace `"Obsidian Writing"` enquanto programa—embora dentro desse workspace todos os `2.714` tokens permaneçam carregados sem descoberta lenta.
- **Terse:** Ajuda modesta em texto bruto de notas Markdown (`obsidian_get_file_contents`), mais forte em arrays JSON estruturados de `obsidian_simple_search` / `obsidian_list_files_in_vault`; deixa todos os `2.714` tokens de esquema da Camada 1 intactos a menos que empilhado sob um dobrador de Camada 1.
- **`hardfence` (`mcp-diet` + `token-autopsy`):** Dobra `mcp-obsidian` (`2.714 → 387`, **85,7%**) no microkernel compartilhado junto de servidores mais pesados e protege contra listagens descontroladas de vault via barreira de truncamento `>16KB`. **Limitações honestas:** Apenas `stdio` hoje (sem Web UI ou proxy HTTP/OAuth), exige **Python 3.11+**, e trunca respostas `>16KB` com dicas de paginação em vez de codificação sem perdas ao estilo Terse.

---

## Autoauditoria CLI em 60 Segundos e Roteiro

Meça offline o peso real do esquema da Rodada 1 do Obsidian + múltiplos servidores:

```bash
uvx hardfence mcp-audit
```

Verifique se sessões passadas gastaram mais tokens com esquemas iniciais ou com replays de notas completas em `obsidian_batch_get_file_contents`:

```bash
uvx hardfence autopsy --days 7
```

- **Rodando `mcp-obsidian` sozinho?** `2.714` tokens é relativamente leve; priorize disciplina de Camada 2 (escopo por `dirpath`, prévias com `obsidian_get_frontmatter` e tetos `>16KB`).
- **Rodando ao lado de servidores de código, navegador ou NLE?** Dobre toda a pilha `.mcp.json` com `mcp-diet` (`387` tok/rodada) ou `defer_loading` para que ferramentas ociosas do Obsidian custem zero tokens marginais na Rodada 1.

---

## Perguntas Frequentes (FAQ)

### 1. Com apenas 2.714 tokens, vale a pena dobrar `mcp-obsidian`?
Em isolamento completo, `2.714` tokens é gerenciável comparado ao [Notion MCP](../tools/notion.md) (`23.921` tokens) ou [Google Drive MCP](../tools/google-drive.md) (`42.764` tokens). Porém, a maioria dos usuários de PKM mantém o Obsidian montado junto de servidores de código, navegador e memória—dobrá-lo em um proxy compartilhado `mcp-diet` de **387 tokens** elimina 100% de seu custo marginal na Rodada 1 e adiciona uma barreira vital de `16KB` contra despejos gigantes de vault.

### 2. Por que `obsidian_complex_search` encolhe de 575 para 73 tokens quando minificado?
Quase toda a sua pegada vem de uma explicação em prosa de ~301 tokens sobre operadores JsonLogic e `glob` dentro de `description`. Assim que o `hardfence` remove exemplos prolixos e apara `description`, resta apenas a assinatura estrutural compacta de 73 tokens.

### 3. Qual ferramenta do Obsidian MCP causa os piores picos de contexto no meio da sessão?
`obsidian_list_files_in_vault` em vaults grandes (milhares de caminhos) e `obsidian_batch_get_file_contents` ao puxar dezenas de notas Markdown completas de uma vez. Sempre restrinja a subdiretórios (`obsidian_list_files_in_dir`) e inspecione o frontmatter primeiro.

### 4. Como `mcp-obsidian` se compara ao `gbrain` em eficiência de tokens?
`mcp-obsidian` usa menos tokens na Rodada 1 (`2.714` em 15 ferramentas vs. `3.471` em `9` ferramentas no [GBrain MCP](../tools/gbrain.md)), principalmente porque o Obsidian passa caminhos e textos Markdown simples em vez de árvores `parameters` profundamente aninhadas de entidades e afirmações (`85,4%` da pegada do GBrain).

---

## Benchmarks Relacionados e Navegação

- **Tabela Mestra Principal:** [Benchmark Real de Tokens de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- **Comparativo da Categoria:** [Benchmark de Tokens de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- **Benchmarks Pares de Conhecimento:** [GBrain MCP](../tools/gbrain.md) · [Notion MCP](../tools/notion.md) · [Google Drive MCP](../tools/google-drive.md)
- **Diretório:** [Índice de Benchmarks](../index.md)
