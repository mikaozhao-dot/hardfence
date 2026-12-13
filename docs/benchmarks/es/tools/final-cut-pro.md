[English](../../en/tools/final-cut-pro.md) | [简体中文](../../zh-CN/tools/final-cut-pro.md) | [Resumen de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md) | [Benchmark de 50 MCP](../roundups/50-mcp-token-benchmark.md) | [Índice de benchmarks](../index.md)

# Benchmark de tokens de Final Cut Pro MCP (`fcp-mcp-server`): por qué 15 herramientas multiplexadas queman 9.171 tokens

> Alcance de la evidencia: los tokens de esquema son estimaciones del catálogo, no facturas medidas ni uso garantizado por turno. Caché, descubrimiento, respuestas, turnos adicionales y precios afectan el coste. Las guardas locales no requieren inferencia; los procesos MCP ascendentes pueden usar la red o generar cargos. Descubrimiento no es autorización. El límite de 16 KiB se aplica al JSON del resultado de invocación. [Methodology](https://mikaozhao-dot.github.io/hardfence/methodology.html) · [Data](https://mikaozhao-dot.github.io/hardfence/benchmark-data.json) · [Synthetic demo: `uvx hardfence demo all`](https://github.com/mikaozhao-dot/hardfence#10-second-zero-install-tryout)


> **Divulgación:** Soy el autor de `hardfence` (código abierto MIT, PyPI `hardfence v1.1.3`, Official MCP Registry `io.github.mikaozhao-dot/hardfence`, [GitHub](https://github.com/mikaozhao-dot/hardfence)). Todas las cifras siguientes proceden de sondas locales reproducibles de `tools/list`. `hardfence` tiene compromisos reales (`stdio` exclusivamente, requisito de Python `>=3.11`, sin Web UI ni proxy HTTP/OAuth, y truncamiento estricto de respuestas a `16KB` en lugar de serialización JSON sin pérdida), y las seis alternativas se evalúan con imparcialidad.

En macOS, **Final Cut Pro MCP (`fcp-mcp-server`)** evita puentes frágiles de paneles CEP editando directamente FCPXML y paquetes `.fcpxmld` en disco, y consolida decenas de operaciones en **15 herramientas enrutadas por acción**. A pesar de esa superficie compacta, una sonda local en vivo mide **9.171 tokens brutos por turno** (**611 tokens/herramienta**), más de la mitad dentro de una única herramienta.

**Fuente de datos:** **Medición local en estación** (`local_measured`) — capturada mediante sonda local `stdio` en vivo (`mcp_probe.probe_server` ejecutando `uvx fcp-mcp-server`) usando el estimador determinista de tokens de `hardfence` (`math.ceil(utf8_bytes / 3.7 + punct_count * 0.16)`).

---

## Métricas principales y contexto de estación de trabajo

| Métrica | Valor | Notas |
| :--- | :---: | :--- |
| **Fuente de datos** | **Medición local en estación** | Captura local en vivo `stdio` de `tools/list` |
| **Referencia de evidencia** | `uvx fcp-mcp-server` | Servidor stdio `fcp-mcp-server` en PyPI |
| **Herramientas expuestas** | **15** | Multiplexor enrutado por acción de grano grueso |
| **Tokens brutos de esquema / turno** | **9.171** | Impulsado de forma abrumadora por `edit` (`4.798` tokens) |
| **Promedio de tokens / herramienta** | **611** | Media por herramienta superior a `libtv` (`549`) o `after-effects` (`390`) |
| **Tokens de esquema minificado (`minify_tool_schema()`)** | **6.762** (−26,3 %) | `edit` apenas baja de `4.798 → 4.596` (−4,2 %) |
| **Tokens plegados (`hardfence mcp-diet`)** | **387** | Esquema inactivo en turno 1 plegado en `mcp_discover` + `mcp_invoke` |
| **Reducción inicial de esquema** | **95,8 %** | `9.171 → 387` tokens/turno |
| **Etiquetas de inflado** | `Verbose prose`, `Redundant enums` | Duplicación condicional de esquemas `allOf` / `if-then` dentro de `edit` |

En solitario, `9.171` tokens parece modesto frente a [Premiere Pro MCP](../tools/premiere-pro.md) (`38.042`) o [DaVinci Resolve MCP](../tools/davinci-resolve.md) (`39.780`). En nuestra estación de producción de referencia de **5 servidores** —`davinci-resolve` (`37` / `39.780`), `libtv` (`70` / `38.413`), `chrome-devtools` (`33` / `9.165`), `editroom` (`44` / `8.502`) y `gbrain` (`9` / `3.471`)— **193 herramientas consumen 99.331 tok/turno**, plegadas por `hardfence mcp-diet` a **387 tok/turno (-99,6 %)**. Añadir `comfy-mcp` (**39 herramientas ≈ 19.341 tok/turno**, o `17.510` en sonda local `v0.10.0`) y `fcp-mcp-server` (`+9.171` tok/turno) eleva la sobrecarga del turno 1 por encima de **127.800 tokens**.

---

## Arquitectura: seguridad orientada a archivos FCPXML y por qué falló el multiplexado en `edit`

Leer la instantánea de esquema de 1.609 líneas de `fcp-mcp-server` revela dos lecciones arquitectónicas clave:

1. **Motor FCPXML / `.fcpxmld` orientado a archivos + bloqueo `expected_sha256`:** A diferencia de [Premiere Pro MCP](../tools/premiere-pro.md) y [After Effects MCP](../tools/after-effects.md), `fcp-mcp-server` no inyecta ExtendScript en una interfaz de escritorio activa. Cada escritura genera un **nuevo archivo hermano numerado** (sin mutar nunca en el sitio), respaldado por `organize.undo` (diario `undone/`) y una caché local SQLite de análisis (`index.db`, desactivable con `FCP_MCP_INDEX=off`). Casi toda operación `filepath` acepta **`expected_sha256`**, cotejando el hash reportado por las escrituras e `inspect.analyze_timeline` para rechazar ediciones sobre archivos obsoletos. La entrega de ida y vuelta usa `deliver.push_to_fcp` (exige revisión previa salvo `confirm_unreviewed=true`) y `watch` (`watch_start`/`watch_pull` para exportaciones XML con `Cmd-E`).
2. **Por qué 15 enrutadores siguen quemando `9.171` tokens (`edit` = 52,3 %):** `fcp-mcp-server` agrupa todo en 15 enrutadores (`inspect`, `diagnose`, `edit`, `mark`, `generate`, `transcript`, `deliver`, `preview`, `watch`, `index`, `scenes`, `organize`, `find`, `view`, `gen`), pero **solo `edit` quema `4.798` tokens brutos (`4.596` minificados): el 52,3 % del servidor**, encogiendo apenas **4,2 %** al minificar. `edit` multiplexa **27 acciones** en `action.enum` e incrusta un árbol Draft-07/2020-12 **`allOf` / `if-then`** para 6 acciones de fotogramas clave y velocidad (`set_animation_curve`, `set_keyframes`, `delete_keyframes`, `batch_keyframes`, `set_speed_curve`, `reset_speed`). Peor aún, dentro tanto de `set_keyframes` como de `batch_keyframes`, un `allOf` anidado repite 5 ramas separadas `if property == "position" | "scale" | "rotation" | "opacity" | "volume"` con reglas idénticas `interp`/`curve` (`["linear"]`) y `not`, junto a curvas Bezier `control_in`/`control_out`, regex de tiempo racional (`^\d+(?:/[1-9]\d*)?s$`) y `tolerance`. Los minificadores de descripciones no pueden eliminar palabras clave estructurales `allOf`/`if`/`then`/`not`.
3. **Vistas multimodales, transcripción y relleno generativo:** `view` expone MCP Apps UI `_meta.ui.resourceUri: "ui://fcp/timeline"`; `preview` renderiza proxies 720p `burn_in`, hojas de contacto `phone` y fotogramas de corte `look`; `transcript` ejecuta voz a texto local para edición basada en texto; `scenes` usa `PySceneDetect` o `ffmpeg`; y `gen` implementa relleno generativo con presupuesto previo y confirmación (`fal`: `kling-2.5`/`wan-2.5`; `gemini`: `veo-3.1`) protegido por `quote_id + confirm=true`, `FCP_MCP_GEN_MAX_USD` (`$5` por defecto) y `ffprobe`.

### Las 5 herramientas más pesadas (`fcp-mcp-server`)

| Puesto | Herramienta | Tokens brutos | Minificados | Cuota | Factor principal del esquema |
| :---: | :--- | :---: | :---: | :---: | :--- |
| 1 | `edit` | **4.798** | **4.596** | **52,3 %** | Enum de 27 acciones + árboles anidados `allOf`/`if-then` de keyframes y velocidad |
| 2 | `inspect` | **587** | **442** | 6,4 % | 15 acciones de lectura + ramas `allOf` en `list_keyframes` y `list_speed_points` |
| 3 | `gen` | **386** | **114** | 4,2 % | Opciones de presupuesto-confirmación y descripciones de modelos `fal`/`gemini` |
| 4 | `organize` | **363** | **124** | 4,0 % | Gestión de paquetes, `undo` y limpieza de archivos hermanos |
| 5 | `find` | **331** | **113** | 3,6 % | Parámetros de búsqueda transversal entre clips y transcripciones |

---

## Análisis de costes Capa 1 (`tools/list`) frente a Capa 2 (`tools/call`)

- **Capa 1 (`9.171 → 387` plegado, −95,8 %):** `fcp-mcp-server` demuestra que menos herramientas por sí solas no evitan el inflado de Capa 1 si un multiplexor incrusta árboles condicionales `allOf`/`if-then`. `hardfence mcp-diet` rebaja el coste inactivo del turno 1 de `9.171 → 387` tokens. **Matiz honesto en ejecución:** una vez que el agente llama a `mcp_discover("edit")`, ese turno recibe bajo demanda el **esquema minificado de `4.596` tokens** de `edit`, porque su esquema condicional no puede comprimirse más.
- **Capa 2 (`tools/call`):** `view.view_timeline` (carriles, marcadores, palabras cacheadas, tiras de película), `inspect` (`list_clips`, `list_keyframes`), imágenes en línea de `preview` y arreglos de `transcript` hacen crecer rápido el historial. Apilar **Terse** comprime sin pérdida JSON repetitivo de `list_clips`, complementando el carril de seguridad de `16KB` de `hardfence`.

---

## Comparativa de 6 soluciones de reducción de tokens MCP

| Solución | Capa principal | Transportes / Clientes | Mecanismo y ahorro | Fortalezas | Compromisos honestos |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **[Anthropic Tool Search](https://platform.claude.com/docs/en/build-with-claude/tool-use/tool-search-tool)** (`defer_loading`) | Capa 1 | Solo Claude API y Claude Code | Regex/BM25 en servidor; **~85 %** de ahorro inicial | Cero proxy local; preserva prefijo de caché en Claude | Acoplado a Anthropic; no disponible en Cursor/Codex/Antigravity; sin compresión en Capa 2 |
| **[Atlassian `mcp-compressor`](https://github.com/atlassian-labs/mcp-compressor)** (`0.40.3`) | Capa 1 | Cualquier MCP (`stdio`, Streamable HTTP, SSE, OAuth) | Núcleo Rust (`get_tool_schema` + `invoke_tool`) + `--shrinkfit`; **70 %–97 %** ahorro | HTTP/SSE/OAuth remoto + `stdio`; compresión ajustable | Binarios compilados Rust/PyO3/napi-rs; sin autopsia de facturación sin conexión |
| **[`mcpproxy-go`](https://github.com/smart-mcp-proxy/mcpproxy-go)** | Capa 1 + Seguridad | Cualquier MCP (`stdio`, HTTP, SSE) | Demonio Go + BM25 (`retrieve_tools`, `describe_tool`, `call_tool_*`) + TPA | Cuarentena TPA y escaneos SARIF; supera límites 40/128 herramientas | Configuración pesada de demonio/Web UI para editores FCP individuales en macOS; sin compresión JSON sin pérdida |
| **[MetaMCP](https://github.com/metatool-ai/metamcp)** | Aislamiento Capa 1 | Cualquier MCP (`stdio`, HTTP, SSE) | Docker/Node.js + BD + Web GUI división por namespace/workspace | Separación visual entre pilas `"FCP Editing"` y `"Coding"` | Sin plegado automático por turno dentro de un workspace activo; retrasos de mantenimiento |
| **[Terse](https://github.com/inth3shadows/terse)** (`0.52.2`) | **Capa 2** | Cualquier cliente `stdio` | JSON estructural sin pérdida (`__terse_dict__` + `__terse_table__`); **59,1 %** GitHub / **40 %–80 %+** JSON verboso | Encoge sin pérdida arreglos de `inspect.list_clips` y `transcript` | **0 %** de reducción en Capa 1 (no encoge el esquema de `4.798` de `edit`); necesita plegador de Capa 1 |
| **[`hardfence`](https://github.com/mikaozhao-dot/hardfence)** (`1.1.3`, *autor*) | Capa 1 + Tope `16KB` + Auditoría | Cualquier cliente `stdio` | Python puro >=3.11 stdlib BM25 `<0,2ms` (`387` tok/turno) + carril `16KB` (`16.384 B`) + `token-autopsy`; **95,8 %** en FCP (**99,6 %** 5 servidores) | Cero dependencias externas; AST verificado 0 llamadas de red; combina plegado con forense de caché | **Solo `stdio`** (sin Web GUI, HTTP ni OAuth); requiere **Python >=3.11**; truncamiento estricto a `16KB` en lugar de serialización JSON sin pérdida |

---

## Autoauditoría en 60 segundos y matriz de decisión

```bash
# 1. Medir el peso activo de esquemas MCP sin conexión (cero llamadas de red)
uvx hardfence mcp-audit

# 2. Revisar 7 días de registros de agente buscando colapsos de caché y volcados gigantes
uvx hardfence autopsy --days 7
```

| Flujo en Final Cut Pro | Configuración recomendada | Por qué |
| :--- | :--- | :--- |
| **Solo Claude Code + FCP en solitario** | Anthropic `defer_loading: true` | Difiere `edit` hasta los turnos de edición con cero proxy local |
| **Estación macOS multiservidor (`FCP` + `Resolve` + `AE` + `ComfyUI`)** | `hardfence mcp-diet` (`387` tok/turno) | Elimina la línea base de `100k+` en el turno 1 en todos los servidores locales `stdio` |
| **Líneas de tiempo documentales largas (`list_clips` + `transcript`)** | Plegador de Capa 1 + **Terse** apilado | Recorta esquemas del turno 1 y comprime sin pérdida JSON repetitivo de clips |
| **Equipos con MCPs remotos HTTP/OAuth o reglas de seguridad TPA** | `mcp-compressor` o `mcpproxy-go` | Transporte nativo Streamable HTTP/OAuth o cuarentena TPA |

---

## Preguntas frecuentes (FAQ)

### 1. ¿Por qué quema `fcp-mcp-server` 9.171 tokens con solo 15 herramientas?
Porque **solo `edit` consume 4.798 tokens brutos (52,3 % del servidor)**, multiplexando 27 acciones bajo bloques condicionales anidados Draft-07/2020-12 `allOf` / `if-then`.

### 2. ¿Por qué la minificación de esquemas solo redujo `edit` en un 4,2 % (4.798 → 4.596)?
Los minificadores eliminan la prosa `description`, mientras que el volumen de `edit` procede de palabras clave estructurales `allOf`/`if`/`then`/`not`, expresiones regulares de tiempo racional y 5 ramas duplicadas de propiedades dentro tanto de `set_keyframes` como de `batch_keyframes`.

### 3. ¿Tiene que estar abierto Final Cut Pro para ejecutar `uvx hardfence mcp-audit`?
No. `fcp-mcp-server` es un servidor orientado a archivos FCPXML / `.fcpxmld`, de modo que responde de inmediato a las sondas `tools/list` incluso con la interfaz gráfica de FCP cerrada.

### 4. ¿Qué ocurre cuando `mcp-diet` descubre `edit` durante un turno de edición?
Los turnos sin edición se mantienen en `387` tokens en total. Cuando un agente llama a `mcp_discover("edit")`, `mcp-diet` entrega el esquema minificado de `4.596` tokens de `edit` bajo demanda para ese turno.

---

## Benchmarks relacionados y navegación

- **Benchmark insignia:** [Benchmark real de tokens de 50 herramientas MCP](../roundups/50-mcp-token-benchmark.md)
- **Resumen de categoría:** [Benchmark MCP de Vídeo y Creatividad](../roundups/video-mcp-token-benchmark.md)
- **Herramientas hermanas de posproducción:** [DaVinci Resolve MCP](../tools/davinci-resolve.md) · [Adobe Premiere Pro MCP](../tools/premiere-pro.md) · [Adobe After Effects MCP](../tools/after-effects.md)
- **Directorio completo:** [Índice de benchmarks en español](../index.md)
