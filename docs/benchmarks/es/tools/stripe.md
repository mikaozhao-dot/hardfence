# Benchmark de tokens de Stripe MCP (`@stripe/mcp@0.2.5`): por qué 22 herramientas de pago cuestan 6.357 tokens/turno y cómo reducirlo un 93,9 %

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


[English](../../en/tools/stripe.md) | [简体中文](../../zh-CN/tools/stripe.md) | [Índice de benchmarks](../index.md) | [Tabla maestra de 50 herramientas](../roundups/50-mcp-token-benchmark.md) | [Comparativa de datos y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)

> **Divulgación**: Soy el autor de `hardfence` (código abierto bajo licencia MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`). Cada alternativa incluida a continuación se evalúa de forma imparcial con sus fortalezas reales, compromisos técnicos y enlaces al repositorio, y todas las cifras locales del benchmark pueden reproducirse sin conexión mediante CLI (`uvx hardfence mcp-audit`).

Conectar un agente de programación u operaciones de facturación directamente a Stripe mediante el Model Context Protocol (MCP) agiliza consultas de clientes, revisión de facturas, cambios de suscripción y gestión de disputas —hasta que revisas el peso del prompt en el Turno 1—. En una **Medición local en estación** directa de `@stripe/mcp@0.2.5 --tools=all`, el servidor inyecta **6.357 tokens por turno** repartidos en **22 herramientas** (`289` tokens por herramienta de media) antes de enviar una sola indicación del usuario. Plegado detrás de `hardfence mcp-diet`, esa huella inicial baja a **387 tokens/turno** (**-93,9 %**).

Un punto crítico para la arquitectura es que `@stripe/mcp@0.2.5` es la **última versión local `stdio`** de la línea `@stripe/mcp`: a partir de `@stripe/mcp@0.3.x`, Stripe trasladó las definiciones de herramientas al lado del servidor en su endpoint remoto alojado (`https://mcp.stripe.com`), lo que cambia tanto el transporte como qué proxies de optimización pueden envolverlo.

---

## Fuente de datos y resumen cuantitativo

| Métrica | Valor medido | Notas de evidencia y metodología |
| :--- | :--- | :--- |
| **Fuente de datos** | **Medición local en estación** | Captura en vivo por `stdio` de `tools/list` vía `mcp_probe.probe_server` |
| **Comando de sonda** | `npx -y @stripe/mcp@0.2.5 --tools=all --api-key=sk_test_dummy` | Fórmula determinista: `math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)` |
| **Herramientas expuestas** | `22` | Catálogo completo `--tools=all` en la última compilación local `stdio` (`0.2.5`) |
| **Tokens de esquema sin procesar** | `6.357` tok/turno | `1.796` `description` superior + `2.970` `inputSchema` + `1.591` `annotations`/`execution` |
| **Promedio por herramienta** | `289` tok | Por encima de APIs ligeras debido a prosa duplicada por argumento y metadatos |
| **Tokens tras minificación (`minify_tool_schema()`)** | `3.031` tok/turno | `-52,3 %` solo por recortar esquema y metadatos |
| **Tokens plegados (`hardfence mcp-diet`)** | **`387`** tok/turno | **Reducción del 93,9 %** mediante micronúcleo `mcp_discover` + `mcp_invoke` |
| **Factores principales de sobrecarga** | `Verbose prose`, `Deep schemas`, `Redundant enums` | Duplicación de docstrings por argumento + claves universales `annotations` y `execution` |

---

## Por qué Stripe MCP consume 6.357 tokens iniciales (análisis de Capa 1)

A diferencia de envoltorios OpenAPI generados desde REST que vuelcan más de 100 endpoints, `@stripe/mcp@0.2.5` solo registra `22` herramientas curadas de facturación y documentación. Aun así su esquema sin procesar alcanza `6.357` tokens (`289` tok/herramienta) por tres mecanismos concretos en Capa 1:

1. **Duplicación argumento por argumento (`1.796` tokens en descripciones superiores):** Las definiciones TypeScript de Stripe enumeran manualmente los parámetros con viñetas en la `description` superior de cada herramienta y luego repiten exactamente las mismas explicaciones dentro de `inputSchema.properties[*].description`. En `create_coupon`, la prosa superior consume 665 chars junto a 643 chars en descripciones de propiedades; `update_subscription` incrusta 885 chars solo en su descripción superior.
2. **Sobrecarga de metadatos fuera de `description` e `inputSchema` (`1.591` tokens = 25,0 %):** Cada una de las `22` herramientas lleva tanto `annotations` MCP (`readOnlyHint`, `destructiveHint`, `idempotentHint`, `openWorldHint`) como un bloque `execution`. Juntas, esas dos claves añaden `1.591` tokens —una cuarta parte del impuesto del Turno 1—.
3. **Esquemas de suscripción anidados y enumeraciones de estado (`Deep schemas`, `Redundant enums`):** `update_subscription` alcanza profundidad JSON `6` (`items.items.properties.id.type`) e incluye un `enum` `proration_behavior` de 4 valores; `list_subscriptions` incrusta un `enum` `status` de 8 valores; y `search_stripe_documentation` incluye un `enum` de categoría de 8 valores.

### Las 5 herramientas más pesadas en `@stripe/mcp@0.2.5`

| Herramienta | Tokens sin procesar | Tokens minificados | Factor principal del esquema |
| :--- | :---: | :---: | :--- |
| `create_coupon` | `602` | `284` | Prosa de argumentos duplicada (`665` + `643` chars) + validación de descuento/divisa |
| `update_subscription` | `599` | `239` | Docstring superior de `885` chars + arreglo `items` prof. 6 + `enum` `proration_behavior` |
| `update_dispute` | `570` | `268` | Docstring superior de `683` chars + parámetros de evidencia + `annotations` |
| `list_subscriptions` | `366` | `201` | Enumeración `status` de 8 valores + descripciones de filtro `customer`/`price` |
| `list_disputes` | `323` | `159` | Prosa de cursor/límite de paginación + metadatos de filtro `charge`/`payment_intent` |

Dado que `2.970` tokens residen en `inputSchema` mientras `3.387` tokens están en docstrings duplicados y metadatos `annotations`/`execution`, el minificador sin pérdida de `hardfence` recorta `@stripe/mcp` un **52,3 %** (`6.357 → 3.031` tokens). Plegarlo detrás de `mcp-diet` baja la huella permanente del Turno 1 a **387 tokens/turno** (**-93,9 %**), manteniendo ese techo fijo de `387` tokens incluso cuando se co-monta con servidores pesados de CRM o automatización como [HubSpot MCP](../tools/hubspot.md) o [n8n MCP](../tools/n8n.md).

---

## Riesgo de coste en Capa 2: bola de nieve de objetos Stripe en `tools/call`

Aunque `6.357` tokens de esquema en Capa 1 son modestos frente a servidores monolíticos como [Home Assistant MCP](../tools/home-assistant.md) (`88.301` tokens), la **Capa 2 (sobrecarga de respuesta `tools/call`)** dispara rápidamente las sesiones de facturación:

- **Objetos JSON Stripe profundamente anidados (`list_invoices`, `list_payment_intents`, `list_subscriptions`, `list_customers`, `list_disputes`):** Las cargas útiles de la API de Stripe son anchas y profundas. Cada objeto factura incluye `lines.data[]`, `payment_settings`, `automatic_tax`, `status_transitions`, `customer_address` y bloques `metadata`. Pedir apenas `limit: 10` en `list_invoices` o `list_payment_intents` suele devolver **16KB–40KB+** de JSON repetitivo que se reenvía en cada turno posterior.
- **Búsqueda de documentación sin límites (`search_stripe_documentation`):** Esta herramienta no expone **ningún parámetro `limit`** en su `inputSchema`, por lo que consultas amplias pueden inyectar múltiples fragmentos extensos de documentación directamente en la transcripción.
- **Caducidad del TTL de caché de prompts:** Al depurar cobros o webhooks, los ingenieros suelen pausar más de 5 minutos para revisar el panel de Stripe, expirando la caché del proveedor y refacturando todo el prefijo `tools/list` más el JSON acumulado de `tools/call`.

### Mitigaciones prácticas de Capa 2 para Stripe MCP

1. **Ajusta `limit` y prefiltra por IDs:** Pasa siempre `limit: 5` a `limit: 10` en `list_invoices`, `list_payment_intents` y `list_subscriptions`, acotando por `customer`, `payment_intent` o `status`.
2. **Restringe las consultas de documentación:** Mantén las cadenas `question` en `search_stripe_documentation` centradas en un único objeto o código de error.
3. **Limita o comprime listas masivas de facturación:** Combina el plegado de Capa 1 con la barrera determinista de truncamiento `>16KB` de `hardfence` o apila **Terse** cuando audites listas tabulares donde importe conservar cada línea sin pérdida.
4. **Distingue transporte v0.2.5 frente a v0.3.x:** Si fijas `@stripe/mcp@0.2.5 --tools=all` sobre `stdio` local, funciona cualquier proxy `stdio` (`mcp-diet`, `mcp-compressor`, `mcpproxy-go`, `Terse`). Si migras a `https://mcp.stripe.com` (`@stripe/mcp@0.3.x`+), necesitarás un proxy compatible con HTTP/OAuth (`mcp-compressor`, `mcpproxy-go`, `MetaMCP`) o `defer_loading` nativo de Anthropic.

---

## Comparativa de 6 herramientas de reducción de tokens MCP para flujos de Stripe

| Herramienta | Objetivo principal | Soporte de clientes | Ahorro medido / reportado | Entorno y configuración | Fortaleza destacada |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1: Esquemas | Solo Claude API y Claude Code | ~85 % menos inicial | Integrado (`defer_loading: true`), 0 procesos extra | Cero middleware local; funciona con `https://mcp.stripe.com` en Claude |
| **[Atlassian Labs `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** | Capa 1: Esquemas | Cualquier cliente MCP | 70 %–97 % menos inicial | Núcleo Rust; CLI Python / TS / Rust + OAuth/HTTP | Conecta tanto `@stripe/mcp@0.2.5` (`stdio`) como `https://mcp.stripe.com` (`HTTP` + OAuth) |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1: Esquemas + Seguridad | Cualquier cliente MCP | Alta reducción inicial vía BM25 | Demonio local Go compilado + Web UI | Cuarentena TPA y controles SARIF al mezclar pagos con MCPs externos |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Capa 1: Aislamiento de servidores | Cualquier cliente MCP | Depende de la división por workspace | Node.js + Docker Compose + Web GUI | Aísla workspaces `"Billing Ops"` del desarrollo diario sin editar JSON |
| **[Terse](https://github.com/inth3shadows/terse)** | Capa 2: Respuestas | Cualquier cliente MCP `stdio` | 40 %–80 %+ en JSON verboso (59,1 % GitHub API) | Proxy transparente Python `terse-mcp` | Deduplicación sin pérdida `__terse_table__` / `__terse_dict__` en `list_invoices` |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`mcp-diet` + `token-autopsy`) | Capa 1 + tope `>16KB` + Auditoría | Cualquier cliente MCP `stdio` | **93,9 %** en Stripe (`6.357 → 387`); **99,6 %** en base 5 servidores (`193` herramientas, `99.331 → 387`) | Python 3.11+ stdlib puro, 0 deps externas | Proxy BM25 offline sin deps (`mcp-diet`) + análisis forense `token-autopsy` y tope `>16KB` |

### Compromisos arquitectónicos honestos de `hardfence` en Stripe

- **Solo `stdio` local (`@stripe/mcp@0.2.5` o puentes `stdio` locales):** `hardfence mcp-diet` no ofrece Web UI ni proxy remoto Streamable HTTP / OAuth para el endpoint alojado `https://mcp.stripe.com` (`0.3.x`). Si tu equipo requiere OAuth remoto sobre Streamable HTTP, usa **Atlassian `mcp-compressor`**, **`mcpproxy-go`** o **Anthropic `defer_loading`**.
- **Entorno Python `3.11+` y truncamiento duro `16KB`:** Exige Python `3.11+` en local y aplica un techo duro de respuesta `>16KB` con pistas de paginación en lugar de codificación estructural JSON sin pérdida al estilo de **Terse**. Para flujos que extraigan arreglos multipágina de `list_invoices` intactos, apila **Terse** o ajusta `limit`.

---

## Guía de autoauditoría en 60 segundos y manual de configuración

Verifica si el esquema de `6.357` tokens de Stripe o las cargas de facturas en Capa 2 dominan tu consumo antes de elegir middleware:

```bash
# 1. Mide el peso exacto del esquema en Turno 1 de tu config MCP local (sin red)
uvx hardfence mcp-audit

# 2. Inspecciona los últimos 7 días en busca de colapsos de caché y respuestas grandes
uvx hardfence autopsy --days 7
```

- **Cuando Stripe corre aislado en `@stripe/mcp@0.2.5`:** Reducir `--tools=all` (`22` herramientas, `6.357` tok) a alcances de solo lectura o plegarlo mediante `mcp-diet` baja el coste del Turno 1 a **387 tokens**.
- **Cuando Stripe se monta junto a comercio y CRM:** Combina `@stripe/mcp@0.2.5`, [Shopify Dev MCP](../tools/shopify.md) (`7.459` tok) y [HubSpot MCP](../tools/hubspot.md) (`11.753` tok) detrás de un único envoltorio `mcp-diet` para que el conjunto combinado de `25.569` tokens colapse a **387 tokens/turno**.

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué `@stripe/mcp@0.2.5` usa 6.357 tokens para solo 22 herramientas?
Dos patrones evitables inflan su carga `tools/list`: cada herramienta repite la documentación de parámetros tanto en la `description` superior como dentro de `inputSchema.properties[*].description` (`1.796` + `2.970` tokens), y las `22` herramientas adjuntan bloques `annotations` más `execution` (`1.591` tokens de metadatos puros).

### 2. ¿Qué cambió entre `@stripe/mcp@0.2.5` y `@stripe/mcp@0.3.x`?
`@stripe/mcp@0.2.5` es la última compilación local `stdio` con esquemas incrustados (`22` herramientas con `--tools=all`). En `@stripe/mcp@0.3.x`, Stripe movió las definiciones al endpoint remoto alojado `https://mcp.stripe.com`, por lo que proxies locales `stdio` como `hardfence mcp-diet` aplican a instalaciones fijadas en `@stripe/mcp@0.2.5`, mientras que conexiones OAuth remotas encajan con Atlassian `mcp-compressor`, `mcpproxy-go` o Anthropic `defer_loading`.

### 3. ¿Plegar `@stripe/mcp` detrás de `mcp-diet` ahorra dinero si solo uso Stripe?
Sí: en `@stripe/mcp@0.2.5 --tools=all`, el plegado reduce la sobrecarga de esquema del Turno 1 de `6.357` tokens a `387` tokens (**-93,9 %**). El ahorro crece aún más cuando Stripe comparte perfil `.mcp.json` con servidores como [Shopify Dev MCP](../tools/shopify.md) o [WordPress MCP](../tools/wordpress.md), amortizando el micronúcleo de `387` tokens entre todos ellos.

### 4. ¿Por qué `list_invoices` y `list_payment_intents` siguen disparando el contexto incluso tras plegar esquemas?
Porque el plegado de Capa 1 solo retira esquemas iniciales `tools/list`. Una sola llamada a `list_invoices` con 10–20 facturas completas inyecta JSON profundamente anidado (`lines.data`, impuestos, métodos de pago) en el historial, donde se reenvía en cada turno posterior. Pasa `limit: 5`, filtra por `customer` y combina con la barrera `16KB` de `hardfence` o compresión sin pérdida **Terse**.

---

## Benchmarks relacionados y navegación

- [Índice de benchmarks](../index.md)
- [Tabla maestra de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- [Comparativa de MCP de bases de datos, conocimiento y Office/SaaS](../roundups/data-office-mcp-token-benchmark.md)
- Herramientas pares: [Shopify Dev MCP](../tools/shopify.md) | [HubSpot MCP](../tools/hubspot.md) | [Salesforce MCP](../tools/salesforce.md) | [n8n MCP](../tools/n8n.md)
