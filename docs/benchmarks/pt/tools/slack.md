# Benchmark de Tokens do Slack MCP (`korotovsky/slack-mcp-server`): Auditoria de Esquema de 5.744 Tokens/Turno e Comparativo de 6 Ferramentas de Otimização

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/slack.md) | [简体中文](../../zh-CN/tools/slack.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

Conectar um agente de código ou operações diretamente ao Slack via `korotovsky/slack-mcp-server` transforma o histórico de chat em contexto de engenharia consultável: triar threads de incidentes, checar menções não lidas entre canais, resolver IDs de usuários e publicar atualizações de status sem sair do Claude Code, Cursor, Codex CLI ou Antigravity.

Com **5.744 tokens brutos por turno** distribuídos por **22 ferramentas**, o Slack MCP parece modesto perto de servidores de IDE ou casa inteligente de 40k tokens. Ainda assim, quando pareado com conectores de Jira, GitHub, Chrome DevTools ou CRM, esses 5.744 tokens iniciais de esquema continuam se acumulando em cada partida a frio e falha de cache—e suas cargas de **Camada 2 (`tools/call`)** de busca de mensagens e anexos podem estourar uma janela de contexto em três chamadas.

---

## Proveniência da Auditoria e Métricas-Chave

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Extração de esquema de repositório público** | Extraído das definições de código-fonte sem tokens ao vivo de workspace do Slack |
| **Alvo Upstream** | `korotovsky/slack-mcp-server` | Commit `b88c0de3f706f4f07337c9eda7133c736d1c9524` (`pkg/server/server.go`) |
| **Ferramentas Expostas** | **22** | Canais, conversas, reações, grupos de usuários, itens salvos, anexos |
| **Custo Bruto de Esquema (Turno 1)** | **5.744 tok/turno** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Média de Tokens / Ferramenta** | **261 tok/ferramenta** | Impulsionado por prosa em nível de parâmetro em vez de aninhamento JSON profundo |
| **Custo com Esquema Minificado** | **3.693 tok/turno** | `-35,7%` via corte hierárquico de descrições por profundidade |
| **Custo Dobrado (`hardfence mcp-diet`)** | **387 tok/turno** | **Redução de 93,3%** (microkernel `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Texto prolixo (Verbose prose)` | `inputSchema` consome `4.224` tok (`73,5%` do total) |

---

## Anatomia da Camada 1: Por Que `korotovsky/slack-mcp-server` Custa 5.744 Tokens

Ao contrário de servidores MCP gerados por OpenAPI corporativos que explodem com aninhamento JSON de 15 níveis ou dezenas de listas enum, o `korotovsky/slack-mcp-server` possui **zero enums**, **zero uniões `anyOf`**, **zero `annotations` MCP** e uma profundidade máxima de `inputSchema` de apenas **3** entre **78 propriedades totais** (com 24 valores `default`).

Em vez disso, o custo da Camada 1 do Slack MCP vem quase inteiramente de **prosa instrucional por parâmetro dentro de `inputSchema`**:

- Campos `description` de nível superior somam **1.110 tokens** (~50 tokens por ferramenta), o que é razoavelmente conciso.
- Descrições de parâmetros dentro de `inputSchema` empurram o bloco de esquema para **4.224 tokens (73,5% de todo o servidor)**.
- Uma única ferramenta, `conversations_search_messages`, embute **1.920 caracteres de texto descritivo de esquema** ao longo de 12 propriedades de filtro (`search_query`, `filter_in_channel`, `filter_in_im_or_mpim`, `filter_users_with`, `filter_users_from`, `filter_date_before`, `filter_date_after`, `filter_date_on`, `filter_date_during`, `filter_threads_only`, `cursor` e `limit`), ensinando ao modelo inline prefixos de canal (`#general`), resolução de DM e sintaxe de data `YYYY-MM-DD`.

### As 5 Ferramentas Mais Pesadas em `korotovsky/slack-mcp-server`

| Posição | Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Principal Fator de Esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `conversations_search_messages` | **821** | 464 | 12 propriedades de busca/filtro com 1.920 caracteres de exemplos de sintaxe |
| 2 | `conversations_unreads` | **414** | 257 | Filtros de agregação multicanal (`include_messages`, `max_channels`, `max_messages_per_channel`) |
| 3 | `conversations_add_message` | **402** | 234 | Direcionamento de canal/thread, `payload` e regras de markdown/texto em `content_type` |
| 4 | `conversations_replies` | **390** | 246 | Timestamp da thread `thread_ts`, `cursor` e semântica de paginação por intervalo |
| 5 | `channels_list` | **371** | 198 | Formato de string separada por vírgula `channel_types` e regras de ordenação/cursor |

Note como a minificação de esquema sozinha reduz de `5.744 → 3.693` tokens (`-35,7%`) ao compactar descrições de parâmetros, enquanto a dobragem preguiçosa atrás do `hardfence mcp-diet` derruba a pegada persistente do Turno 1 para **387 tokens (`-93,3%`)**.

---

## Riscos da Camada 2: Onde o Slack Realmente Queima Contexto no Meio da Sessão

Mesmo que 5.744 tokens seja gerenciável isoladamente, conversas no Slack geram grave **inchaço de resposta na Camada 2 (`tools/call`)** porque logs de chat são verbosos, repetitivos e muitas vezes sem limite:

1. **Varreduras de não lidas em múltiplos canais (`conversations_unreads`):** Quando `include_messages` está ativo com valores altos de `max_channels` e `max_messages_per_channel` em um workspace movimentado, uma única chamada devolve arrays aninhados de objetos de mensagem com `user_id`, `username`, `channel`, `ts`, `thread_ts` e metadados Block Kit repetidos.
2. **Despejos de threads e histórico (`conversations_search_messages`, `conversations_history`, `conversations_replies`):** Canais de incidentes e bots de alerta de CI emitem anexos JSON longos, stack traces e respostas multiparágrafo. Toda saída `tools/call` permanece na transcrição e é reproduzida em cada turno subsequente até a compactação.
3. **Leituras de anexos sem limite (`attachment_get_data`):** A inspeção do esquema extraído mostra que `attachment_get_data` não expõe **nenhum parâmetro de paginação ou limite de bytes/tamanho** em seu `inputSchema`—significando que um arquivo de log grande enviado ou trecho CSV recuperado por ID de anexo pode despejar dezenas de kilobytes direto no contexto do modelo.

### Regras Práticas de Higiene para o Slack

- **Restrinja as buscas com rigor:** Sempre combine `filter_in_channel`, `filter_date_after` e um `limit` pequeno (ex.: `10`–`20`) em `conversations_search_messages` e `conversations_history`, paginando com `cursor` somente quando necessário.
- **Limite `conversations_unreads`:** Mantenha `include_messages=false` para a triagem inicial, ou passe limites estritos em `max_channels` e `max_messages_per_channel`.
- **Proteja leituras de anexos:** Evite chamadas às cegas de `attachment_get_data` sem conhecer o tamanho do arquivo, e imponha um teto de resposta de `16KB` por meio de uma trava de proxy ou serializador de Camada 2.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

Quer o Slack MCP esteja montado ao lado de servidores pesados de engenharia (em uma linha de base de 5 servidores em estação com **193 ferramentas = 99.331 tok/turno**, a dobragem corta esquemas iniciais para **387 tok/turno**, redução de **99,6%**) ou pareado com pontes de CRM/workspace, seis ferramentas reais resolvem camadas distintas do problema:

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo no servidor (`defer_loading: true`), 0 proxies | Zero processos locais extras e estabilidade nativa de prefixo de cache |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional | Claude Code, Cursor, Codex, Antigravity | 70%–97% de redução inicial | Núcleo Rust + CLI Python / TS / Rust | Suporta `stdio`, Streamable HTTP, SSE, OAuth e `--shrinkfit` (>20k caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon local Go compilado + Web UI | Quarentena contra Tool Poisoning Attack (TPA) e varredura SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker + DB + Web GUI | Separação visual de workspaces (ex.: Comunicação vs. DB de Produção) |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ (59,1% em JSON da API do GitHub) | Proxy transparente Python `terse-mcp` | Compressão sem perdas `__terse_dict__`/`__terse_table__` para arrays de mensagens |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Camada 1 + Teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **93,3%** no Slack (`5.744 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Dobragem BM25 `<0.2ms`, trava de `16KB` e perícia offline de sessão |

### Detalhamento das Soluções e Contrapartidas Honestas

1. **Anthropic Tool Search (`defer_loading`):** Marca ferramentas MCP não essenciais com `defer_loading: true` para que o Claude carregue esquemas de busca ou grupos de usuários do Slack sob demanda. *Contrapartida:* Preso à Anthropic API e ao Claude Code; não migra para Cursor, Codex CLI ou Antigravity e não comprime arrays de mensagens do Slack na Camada 2.
2. **Atlassian Labs `mcp-compressor`:** Envolve o `korotovsky/slack-mcp-server` atrás de `get_tool_schema` + `invoke_tool` com compressão ajustável e recuperação opcional via `--shrinkfit` quando `conversations_search_messages` excede 20.000 caracteres. *Contrapartida:* Dependência nativa compilada Rust/PyO3/napi-rs e nenhuma perícia offline de faturamento de sessão.
3. **`mcpproxy-go`:** Executa um daemon Go com descoberta BM25 e **quarentena TPA**—útil ao parear o Slack com servidores MCP comunitários não confiáveis onde injeção em mensagens ou docstrings é uma preocupação. *Contrapartida:* Ciclo de vida de daemon mais pesado para desenvolvedores solo e nenhuma compactação JSON sem perdas na Camada 2.
4. **MetaMCP:** Permite isolar `"Comms & Support"` (Slack, Gmail, HubSpot) de `"Code & Infra"` por meio de namespaces na Web GUI. *Contrapartida:* Exige Docker/Node.js + contêineres de banco de dados e **não** executa dobragem BM25 automática por turno dentro de um workspace ativo.
5. **Terse:** Ataca diretamente a dor da **Camada 2** do Slack—deduplicando chaves repetidas `channel`, `user`, `ts` e `text` em cargas JSON de `conversations_search_messages` e `conversations_replies` via `__terse_table__` sem perder um único caractere. *Contrapartida:* Deixa intocados todos os 5.744 tokens de esquema da Camada 1 se não for empilhado atrás de um dobrador de Camada 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Comprime as 22 ferramentas do Slack de **5.744 → 387 tokens/turno (-93,3%)** usando BM25 em stdlib Python puro (`<0.2ms`), limita despejos descontrolados de `attachment_get_data` ou não lidas em `16KB` (`16.384` bytes) com dicas de paginação e diagnostica colapsos históricos de cache via `token-autopsy`. *Limitações honestas:* apenas `stdio` hoje (sem Web GUI e sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e impõe um teto rígido de truncamento `>16KB` em vez de serialização estrutural sem perdas ao estilo do Terse.

---

## Autoauditoria em 60 Segundos e Manual de Mitigação para Slack

Meça sua pegada real de MCP antes de adicionar middleware:

```bash
# 1. Inspecionar o peso inicial de esquema tools/list entre todos os servidores stdio locais (offline)
uvx hardfence mcp-audit

# 2. Verificar os últimos 7 dias de transcrições para detectar colapsos de cache vs. respostas gigantes
uvx hardfence autopsy --days 7
```

- **Se o Slack for seu único servidor MCP** (`5.744` tok/turno) e seu gasto principal vier de despejos repetidos de threads multicanal, comece com o **Terse** mais parâmetros estritos de `limit`/`filter_date_after`.
- **Se o Slack estiver ao lado do Notion, HubSpot, Salesforce ou Chrome DevTools**, dobre toda a pilha por trás do **`hardfence mcp-diet`** (ou **Atlassian `mcp-compressor`** / **Anthropic `defer_loading`**) e mantenha o truncamento de `16KB` ativo para que uma única chamada `attachment_get_data` nunca exploda sua sessão.

---

## Perguntas Frequentes (FAQ)

### 1. Vale a pena dobrar 5.744 tokens só para o Slack MCP?
Se o Slack for o único servidor montado em um chat curto de 5 turnos, 5.744 tokens é modesto. Em pilhas multi-servidor—por exemplo junto ao [Feishu / Lark](./feishu-lark.md) (`14.153` tok), [Gmail](./gmail.md) (`14.167` tok) ou [HubSpot](./hubspot.md) (`11.753` tok)—dobrar o Slack no microkernel compartilhado de `387` tokens do `mcp-diet` remove 5.357 tokens de sobrecarga permanente de prefixo por turno com latência de busca BM25 `<0.2ms`.

### 2. Por que `conversations_search_messages` chegou a 821 tokens sem nenhum enum?
Porque o `korotovsky/slack-mcp-server` embute 1.920 caracteres de exemplos de sintaxe inline dentro de suas 12 propriedades de filtro (`filter_in_channel`, `filter_date_during`, `filter_users_with`, etc.). A minificação em profundidade reduz de `821` para `464` tokens, enquanto a dobragem preguiçosa o oculta até o agente realmente consultar o Slack.

### 3. Por que `attachment_get_data` representa um risco de explosão de contexto?
O esquema extraído de `attachment_get_data` não contém parâmetros `limit`, `offset` ou `max_bytes`. Chamá-lo em um grande log de depuração ou exportação despeja a carga bruta direto na transcrição da mensagem, onde é reproduzida em todos os turnos futuros.

### 4. Posso combinar `hardfence mcp-diet` com `Terse` para o Slack?
Sim. Envolver o `korotovsky/slack-mcp-server` com o `Terse` por baixo do `mcp-diet` (ou `mcp-compressor`) corta esquemas da Camada 1 para `387` tokens/turno enquanto comprime sem perdas arrays JSON repetitivos de `conversations_history` e `conversations_replies` abaixo de `16KB`.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks Pares de Comunicação e CRM: [Feishu / Lark MCP](./feishu-lark.md) | [Gmail MCP](./gmail.md) | [Salesforce MCP](./salesforce.md) | [HubSpot MCP](./hubspot.md) | [Notion MCP](./notion.md)
