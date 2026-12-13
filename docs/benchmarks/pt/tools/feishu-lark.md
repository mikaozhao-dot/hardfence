# Benchmark de Tokens do Feishu / Lark MCP (`@larksuiteoapi/lark-mcp`): Auditoria do Preset de 14.153 Tokens/Turno e Análise do Esquema OpenAPI de Profundidade 18

> Limite da evidência: tokens de esquema são estimativas do catálogo, não faturas medidas nem uso garantido por turno. Cache, descoberta, respostas, turnos adicionais e preços afetam o custo. As proteções locais não requerem inferência; processos MCP a montante podem acessar a rede ou gerar cobranças. Descoberta não é autorização. O limite de 16 KiB aplica-se ao JSON do resultado de invocação. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/feishu-lark.md) | [简体中文](../../zh-CN/tools/feishu-lark.md) | [Índice](../index.md) | [Tabela Mestra de 50 MCPs](../roundups/50-mcp-token-benchmark.md) | [Comparativo de Dados e Escritório](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgação:** Sou o autor do [`hardfence`](https://github.com/mikaozhao-dot/hardfence) (código aberto sob licença MIT; PyPI `hardfence v1.1.3`; Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Todas as alternativas abaixo—Anthropic Tool Search (`defer_loading`), Atlassian Labs `mcp-compressor`, `mcpproxy-go`, MetaMCP e Terse—são avaliadas de forma justa, com seus pontos fortes reais, limitações e links oficiais. As restrições do próprio `hardfence` (suporte apenas a `stdio`, ausência de Web UI ou proxy remoto HTTP/OAuth, exigência de Python `>=3.11` e truncamento rígido em `16KB`) são documentadas com igual transparência, e todas as medições locais podem ser reproduzidas offline via CLI (`uvx hardfence mcp-audit`).

O servidor oficial `@larksuiteoapi/lark-mcp` da ByteDance conecta agentes de código e operações em IA diretamente a chats em grupo do Feishu / Lark, Bitable (planilhas multidimensionais), Docs, nós de Wiki, Contatos e permissões do Drive. Ele é peça central em fluxos bilíngues de engenharia e operações no Claude Code, Cursor, Codex CLI e Antigravity.

Como o `@larksuiteoapi/lark-mcp` entrega um **preset padrão enxuto de 19 ferramentas**, equipes frequentemente presumem que seu custo de contexto seja leve. Sondar o servidor ao vivo via `stdio` local conta outra história: mesmo o **preset enxuto de 19 ferramentas** consome **14.153 tokens por turno** (média de **745 tokens/ferramenta**), puxado por árvores `inputSchema` derivadas de OpenAPI com **profundidade 18**. Habilitar o catálogo completo OpenAPI `-t preset.all` ultrapassa **100+ ferramentas** e mais de ~75.000 tokens por turno.

---

## Proveniência da Auditoria e Métricas-Chave

| Métrica | Valor | Observações |
| :--- | :--- | :--- |
| **Fonte de dados** | **Medição local em estação** | Sonda `tools/list` via `stdio` local ao vivo (`mcp_probe.probe_server`) |
| **Alvo Upstream** | `@larksuiteoapi/lark-mcp` | `npx -y @larksuiteoapi/lark-mcp mcp -a cli_dummy -s dummy` |
| **Ferramentas Expostas** | **19** *(preset padrão)* | Expande para **100+ ferramentas** sob `-t preset.all` / flags OpenAPI customizadas |
| **Custo Bruto de Esquema (Turno 1)** | **14.153 tok/turno** | `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Média de Tokens / Ferramenta** | **745 tok/ferramenta** | Maior densidade de esquema entre servidores de IM/workspace neste lote |
| **Custo com Esquema Minificado** | **6.190 tok/turno** | `-56,3%` após corte hierárquico de descrições e metadados |
| **Custo Dobrado (`hardfence mcp-diet`)** | **387 tok/turno** | **Redução de 97,3%** (microkernel `mcp_discover` + `mcp_invoke`) |
| **Classificação de Inchaço** | `Esquemas profundos (Deep schemas)`, `Enums redundantes (Redundant enums)`, `Ruído de metadados (Metadata noise)` | `inputSchema` sozinho = `12.830` tok (**90,7%** do total) |

---

## Anatomia da Camada 1: Árvores OpenAPI de Profundidade 18 e Matrizes de Enums

Inspecionar o esquema capturado de 19 ferramentas revela por que o `@larksuiteoapi/lark-mcp` tem média de 745 tokens por ferramenta enquanto os campos `description` de nível superior somam apenas **701 tokens**:

1. **Domínio extremo de `inputSchema` (`12.830` de `14.153` tokens = `90,7%`):** Quase todo endpoint espelha o envelope aninhado `path` + `params` + `data` da OpenAPI do Feishu. Ao longo das 19 ferramentas, `inputSchema` empacota **209 propriedades**, **31 enums (135 valores enum)** e uma chave adicional de metadados `execution` (`Ruído de metadados`).
2. **Profundidade de aninhamento JSON 18 (`bitable_v1_appTable_create`):** Alcançando **2.142 tokens brutos**, `bitable_v1_appTable_create` aninha 43 propriedades e 4.152 caracteres de descrições de esquema até a profundidade 18 (`properties.data.properties.table.properties.fields.items.properties.property.properties.auto_serial.properties.options.items.properties.type.enum[0]`).
3. **Explosão de enums e matriz de permissões:** `im_v1_chat_create` (**2.299 tokens brutos**) empacota 30 propriedades, 9 enums (19 valores) e 5.630 caracteres de descrição de esquema; `drive_v1_permissionMember_create` (**1.055 tokens**) codifica 5 enums totalizando 30 valores (`8` variantes `member_type`, `7` variantes `type` e enums de papéis de permissão).
4. **A armadilha do `-t preset.all`:** Enquanto o preset padrão de 19 ferramentas custa 14.153 tokens/turno, ativar `-t preset.all` expõe 100+ endpoints OpenAPI e estoura o teto de 40 ferramentas do Cursor e ~75k+ tokens por turno.

### As 5 Ferramentas Mais Pesadas no `@larksuiteoapi/lark-mcp` (Preset de 19 Ferramentas)

| Posição | Nome da Ferramenta | Tokens Brutos | Tokens Minificados | Principal Fator de Esquema |
| :---: | :--- | :---: | :---: | :--- |
| 1 | `im_v1_chat_create` | **2.299** | 853 | 30 propriedades, 9 enums (19 valores), 5.630 caracteres de docs de parâmetros aninhados |
| 2 | `bitable_v1_appTable_create` | **2.142** | 782 | Árvore de campos/auto-serial Bitable de **profundidade 18** (43 propriedades, 4.152 chars de desc) |
| 3 | `im_v1_message_create` | **1.262** | 271 | Longas diretrizes de payload de mensagem/cartão dentro de `inputSchema` |
| 4 | `bitable_v1_appTableRecord_search` | **1.087** | 561 | AST de filtro de **profundidade 11** com enum de 12 operadores e condições de ordenação |
| 5 | `drive_v1_permissionMember_create` | **1.055** | 494 | 5 enums de permissão/membro (30 valores enum no total) |

Mesmo após a minificação agressiva de esquema cortar `14.153 → 6.190` tokens (`-56,3%`), a AST OpenAPI residual ainda queima mais de 6.000 tokens por turno. Dobrar por trás do `hardfence mcp-diet` reduz tanto o preset de 19 ferramentas quanto configurações com 100+ ferramentas em `-t preset.all` para **387 tokens/turno (-97,3%)**.

---

## Riscos da Camada 2: Paginação Aninhada e Despejos de 500 Linhas do Bitable

O `@larksuiteoapi/lark-mcp` também cria armadilhas sutis de inchaço na **Camada 2 (`tools/call`)**:

1. **Parâmetros de paginação ocultos (`params.page_size` vs. `limit` de nível superior):** Nenhuma das 10 ferramentas de leitura/listagem expõe campos `limit` ou `page` no nível superior. Em vez disso, a paginação vive aninhada dentro de `params` ou `data` (`page_size`, `page_token`), e `bitable_v1_appTableRecord_search` permite até **500 linhas por consulta**. Chamá-la sem um `page_size` pequeno explícito e projeção `field_names` retorna arrays JSON gigantes de rich-text, objetos de pessoa e anexos.
2. **Despejos completos de documento e histórico de chat:** `docx_v1_document_rawContent` retorna o texto/estrutura bruto inteiro de um Feishu Doc em uma única carga, enquanto `im_v1_message_list` pode devolver cargas densas de cartões multiusuário e threads que se repetem em cada turno subsequente.

### Regras Práticas de Higiene para Feishu / Lark

- **Restrinja projeções no Bitable:** Sempre especifique `params.page_size` (ex.: `20`–`50`) e `data.field_names` em `bitable_v1_appTableRecord_search`, além de condições `filter` estreitas.
- **Pagine mensagens e buscas no Wiki:** Passe `page_size` explícito e janelas `start_time`/`end_time` para `im_v1_message_list` em vez de varrer históricos inteiros de grupos.
- **Limite leituras de documentos brutos:** Proteja `docx_v1_document_rawContent` atrás de uma trava de truncamento de resposta de `16KB` para que especificações de milhares de palavras não inundem o contexto ativo.

---

## Comparativo de 6 Soluções de Redução de Tokens MCP

Em estações de trabalho pesadas (onde uma pilha de 5 servidores com **193 ferramentas = 99.331 tok/turno** dobra para **387 tok/turno**, `-99,6%`) e configurações bilíngues de Lark/Feishu, seis soluções reais abordam as Camadas 1 e 2 de formas distintas:

| Ferramenta | Alvo Principal | Suporte a Clientes | Economia Medida / Reportada | Runtime e Configuração | Ponto Forte de Destaque |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Camada 1: Esquemas | Apenas Anthropic API & Claude Code | ~85% de redução inicial | Nativo (`defer_loading: true`), 0 proxies extras | Zero configuração de proxy local dentro do Claude Code |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Camada 1: Esquemas + teto opcional | Claude Code, Cursor, Codex, Antigravity | 70%–97% de redução inicial | Núcleo Rust + CLI Python / TS / Rust | Suporta `stdio`, Streamable HTTP, OAuth e `--shrinkfit` (>20k caracteres) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Camada 1: Esquemas + Segurança | Qualquer cliente MCP | Alta redução inicial via BM25 | Daemon Go compilado + Web UI | Contorna tetos de 40/128 ferramentas com quarentena TPA e checagens SARIF |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Camada 1: Isolamento de Servidores | Qualquer cliente MCP | Depende da divisão por workspace | Node.js + Docker + DB + Web GUI | Separação visual limpa entre workspaces de Operações Lark e Código |
| **[Terse](https://github.com/inth3shadows/terse)** | Camada 2: Respostas de Ferramentas | Qualquer cliente MCP `stdio` | 40%–80%+ (59,1% em JSON da API do GitHub) | Proxy transparente Python `terse-mcp` | Serialização sem perdas `__terse_table__` para JSON de 500 linhas do Bitable |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Camada 1 + Teto `16KB` + Auditoria | Qualquer cliente MCP `stdio` | **97,3%** no preset Lark (`14.153 → 387` tok/turno) | Python 3.11+ stdlib puro, 0 deps externas | Dobragem BM25 `<0.2ms` em 19 ou 100+ ferramentas OpenAPI + trava `16KB` |

### Detalhamento das Soluções e Contrapartidas Honestas

1. **Anthropic Tool Search (`defer_loading`):** Permite ao Claude Code adiar esquemas `bitable_*` e `drive_*` até serem necessários, cortando ~85% da sobrecarga inicial. *Contrapartida:* Preso apenas ao Claude/Anthropic API; não funciona no Cursor ou Codex CLI e deixa respostas de `docx_v1_document_rawContent` sem compressão.
2. **Atlassian Labs `mcp-compressor`:** Excelente encaixe se você expõe `@larksuiteoapi/lark-mcp` sobre Streamable HTTP ou precisa de recuperação `--shrinkfit` (>20k caracteres) para grandes consultas Bitable. *Contrapartida:* Depende de bindings nativos compilados e não oferece perícia offline de faturamento de sessão.
3. **`mcpproxy-go`:** Essencial se você quer um daemon Go central com **quarentena TPA** e recuperação BM25 ao longo de 100+ endpoints `-t preset.all`. *Contrapartida:* Ciclo de vida de daemon e aprovações de quarentena adicionam peso operacional para usuários solo, e não deduplica chaves JSON do Bitable na Camada 2.
4. **MetaMCP:** Separa `"Feishu Ops"` de `"Backend Dev"` via namespaces na Web GUI. *Contrapartida:* Exige Docker/Node.js + banco de dados de apoio e **não** realiza dobragem BM25 por turno dentro de um workspace Lark ativo (todos os 14.153 tokens do preset continuam carregando juntos).
5. **Terse:** Companheiro ideal da **Camada 2** quando `bitable_v1_appTableRecord_search` ou `im_v1_message_list` devolvem arrays repetitivos de objetos JSON—comprimindo chaves e formatos sem perdas via `__terse_table__`. *Contrapartida:* Deixa intocados todos os 14.153 tokens da Camada 1 salvo se pareado com um dobrador de Camada 1.
6. **`hardfence` (`mcp-diet` + `token-autopsy`):** Dobra o `@larksuiteoapi/lark-mcp` de **14.153 → 387 tokens/turno (-97,3%)**—e mantém exatamente o mesmo teto de **387 tokens** mesmo se você ligar `-t preset.all` (100+ ferramentas)—enquanto aplica uma trava de resposta de `16KB` (`16.384` B) e diagnósticos offline `token-autopsy`. *Limitações honestas:* apenas `stdio` hoje (sem Web GUI e sem proxy remoto Streamable HTTP ou OAuth), exige **Python 3.11+** e trunca respostas `>16KB` com dicas de paginação em vez de codificação sem perdas no estilo do Terse.

---

## Autoauditoria em 60 Segundos e Manual para Feishu / Lark

Audite sua configuração local offline antes de alterar presets:

```bash
# 1. Medir o peso real do esquema no Turno 1 para lark-mcp e servidores montados juntos
uvx hardfence mcp-audit

# 2. Atribuir o gasto dos últimos 7 dias (falhas de cache de esquema vs. despejos de Bitable/Doc)
uvx hardfence autopsy --days 7
```

- **Se você quer toda a capacidade de `-t preset.all` (100+ ferramentas) sem estourar o teto de 40 ferramentas do Cursor nem queimar ~75k+ tok/turno:** Envolva `@larksuiteoapi/lark-mcp` atrás do **`hardfence mcp-diet`** (ou **`mcp-compressor`** / **`mcpproxy-go`**) para que apenas **387 tokens** permaneçam residentes.
- **Se você consulta grandes tabelas Bitable repetidamente:** Empilhe o **Terse** por baixo do `mcp-diet` e passe `params.page_size` + `data.field_names` explícitos.

---

## Perguntas Frequentes (FAQ)

### 1. Por que o preset de 19 ferramentas do Feishu / Lark ainda custa 14.153 tokens por turno?
Porque `90,7%` (`12.830` tokens) residem dentro de árvores `inputSchema` geradas por OpenAPI—incluindo construtores de campos Bitable aninhados em profundidade 18 (`bitable_v1_appTable_create` com `2.142` tok), 31 enums (135 valores) e `im_v1_chat_create` (`2.299` tok). Mesmo a minificação deixa `6.190` tokens para trás, tornando a dobragem preguiçosa muito mais eficaz.

### 2. O que acontece se eu habilitar `-t preset.all` no `@larksuiteoapi/lark-mcp`?
Habilitar `-t preset.all` expõe 100+ endpoints OpenAPI do Feishu, estourando o limite de 40 ferramentas do Cursor e ~75.000+ tokens por turno, a menos que seja colocado atrás de um proxy dobrador BM25 (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`) ou `defer_loading` da Anthropic.

### 3. Por que filtros `limit` de nível superior não aparecem nas ferramentas de leitura do Feishu?
No `@larksuiteoapi/lark-mcp`, parâmetros de paginação (`page_size`, `page_token`) ficam aninhados dentro de objetos `params` ou `data` em vez de argumentos de nível superior. Agentes que perdem a paginação aninhada podem acidentalmente puxar até 500 registros Bitable em uma única chamada `bitable_v1_appTableRecord_search`.

### 4. Como o `hardfence` trata despejos de `docx_v1_document_rawContent`?
O `hardfence mcp-diet` impõe um teto determinístico de truncamento de resposta de `16KB` (`16.384` bytes) com orientação de paginação, impedindo que despejos de documentos ou chats multimêgabytes inflem permanentemente os turnos seguintes da conversa.

---

## Benchmarks Relacionados

- [Índice de Benchmarks](../index.md)
- [Tabela Mestra de Benchmark de 50 Ferramentas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativo de MCPs de Banco de Dados, Conhecimento e Escritório/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Benchmarks Pares de Comunicação e Workspace: [Slack MCP](./slack.md) | [Gmail MCP](./gmail.md) | [Notion MCP](./notion.md) | [Google Drive MCP](./google-drive.md) | [Confluence MCP](./confluence.md)
