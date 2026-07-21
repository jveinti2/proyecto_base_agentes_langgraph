# Arquitectura

## Visión general

Plantilla base para construir agentes con **LangGraph**, servida por **FastAPI**, con
persistencia de estado en **DynamoDB** y observabilidad con **Langfuse**.

La arquitectura sigue **puertos y adaptadores**: separación estricta entre **dominio** (la
lógica del agente) e **infra** (adaptadores hacia servicios externos). Regla de
dependencias: **dominio → infra**, nunca al revés. `config` es transversal y lo consumen
ambas capas.

## Dirección técnica

- Usar Python 3.11–3.13; entorno y dependencias con **uv**.
- Mantener todo el código de aplicación bajo `src/my_app/`.
- Entrypoint de servicio: **FastAPI** en `src/my_app/server.py`.
- Grafo base **ReAct** (LLM + `ToolNode` + `tools_condition`).
- LLM por **puertos y adaptadores**; arranca con Azure OpenAI, intercambiable.
- Prompts **como archivos**, nunca hardcodeados.
- Configuración por `.env` + **pydantic-settings** (sin YAML).
- Checkpointer **DynamoDB** (community, sync-only, requiere 2 tablas).

## Estructura del proyecto

```text
src/my_app/
  __init__.py         # vacío
  config.py           # Settings (pydantic-settings) — transversal
  server.py           # entrypoint FastAPI (/health, /chat)
  run.py              # runner CLI interactivo
  graphs/             # workflows con estado (un archivo por agente)
  nodes/              # nodos reutilizables entre grafos
  tools/              # herramientas que el LLM invoca
  state/              # schemas de estado del grafo
  prompts/            # prompts como archivos .md + loader
  infra/              # adaptadores hacia servicios externos
    llm/              #   proveedor LLM (puertos y adaptadores)
      base.py         #     puerto: ChatModelProvider (Protocol)
      factory.py      #     compuerta: get_chat_model + _PROVIDERS
      adapters/       #     un adaptador por proveedor (azure_openai.py)
    checkpoint/       #   DynamoDBSaver
    observability/    #   Langfuse (handler + helpers)
  utils/              # helpers puros, sin acoplar a dominio ni infra
```

### Responsabilidades de carpetas

- `graphs/`: un archivo por agente/grafo. Cada uno define `build_graph(...)` y exporta
  `graph` para `langgraph.json`. `__init__.py` vacío para no construir el LLM al importar el
  paquete.
- `nodes/`: nodos reutilizables entre grafos. Un nodo es una función del estado; si depende
  del LLM, se expone como factory `make_<x>_node(llm)`.
- `tools/`: cada tool con `@tool` en su módulo; se registran en la lista `TOOLS` de
  `tools/__init__.py`.
- `state/`: schemas del estado del grafo (subclases de `MessagesState`, `TypedDict` o
  Pydantic).
- `prompts/`: texto de los prompts en `.md`; se cargan con `load_prompt("<nombre>")`.
- `infra/llm/`: puerto (`base.py`), compuerta (`factory.py`) y adaptadores (`adapters/`).
- `infra/checkpoint/`: construcción del saver de persistencia.
- `infra/observability/`: `CallbackHandler` y helpers de Langfuse.
- `utils/`: funciones puras sin dependencia de LangGraph ni de `config`.
- `config.py`: settings de toda la app. Va en la raíz por ser *shared kernel*, no en `infra/`.

### Convenciones de nombres

- Módulos y carpetas: `snake_case` (`datetime_tool.py`, `azure_openai.py`).
- Clases: `PascalCase` (`AgentState`, `AzureOpenAIProvider`, `ChatModelProvider`).
- Funciones y variables: `snake_case` (`build_graph`, `get_chat_model`, `load_prompt`).
- Constantes: `UPPER_SNAKE` (`TOOLS`, `SYSTEM_PROMPT`, `FEATURE_TAG`).
- Colecciones privadas de módulo: prefijo `_` (`_PROVIDERS`).
- `__init__.py`: re-exporta la API pública del paquete; se deja **vacío** cuando importarlo
  tendría efectos colaterales (p. ej. `graphs/`).

### Cómo añadir un agente nuevo

Un agente = un grafo. Mantén su código repartido por responsabilidad, reutilizando las
carpetas del paquete:

1. Crear `src/my_app/graphs/<nombre>.py` con `build_graph(...)` y el export `graph`.
2. Reutilizar nodos de `nodes/`, o añadir nuevos ahí si sirven a varios grafos.
3. Definir su estado en `state/` si difiere del base.
4. Escribir sus prompts en `prompts/<nombre>.md`.
5. Registrarlo en `langgraph.json` si se depurará en Studio.
6. Exponerlo en `server.py` si necesita endpoint propio.

No muevas código específico de un agente a `nodes/`, `tools/` o `state/` a menos que se
reutilice desde más de un grafo.

## Diseño de grafos y nodos

- Un grafo por archivo en `graphs/`. Firma `build_graph(checkpointer=None, settings=None)`
  para poder inyectar el saver y los settings en tests y en runtime.
- El export a nivel de módulo `graph` se compila **sin** checkpointer (para `langgraph dev`)
  y envuelto con `attach_langfuse(...)`.
- Los nodos reciben `state` y devuelven un `dict` parcial. Si dependen del LLM, capturarlo
  con una factory (`make_agent_node(llm)`), no con globals.
- No instanciar el LLM ni clientes externos a nivel de import de un paquete: solo dentro de
  `build_graph` o de las factories.

## LLM (puertos y adaptadores)

- **Puerto**: `ChatModelProvider` (`Protocol`) en `infra/llm/base.py`; contrato
  `build() -> BaseChatModel`.
- **Compuerta**: `get_chat_model(settings)` en `factory.py` selecciona el adaptador vía
  `_PROVIDERS[settings.llm_provider]`.
- **Adaptador**: clase en `infra/llm/adapters/<proveedor>.py` que implementa `build()`.
- **Añadir un proveedor**: nuevo adaptador + registro en `_PROVIDERS` + ajustar
  `LLM_PROVIDER` en `.env`. Ningún otro archivo cambia.

## Tools

- Definir con `@tool` en `tools/<tool>.py`; el docstring corto es la descripción que ve el
  modelo.
- Registrar en la lista `TOOLS` de `tools/__init__.py`.
- El grafo las conecta con `ToolNode(TOOLS)` y enruta con `tools_condition`.

## Prompts

- Un archivo `.md` por prompt en `prompts/`.
- Cargar con `load_prompt("<nombre>")`; no incrustar texto largo en el código.

## Estado

- `AgentState` hereda de `MessagesState` (canal `messages` con reducer `add_messages`).
- Extender el estado = añadir campos en `state/`, no variables globales.

## Configuración

- `Settings` (pydantic-settings) lee `.env` con `extra="ignore"`.
- `get_settings()` cacheado con `lru_cache` (singleton).
- Secretos como `SecretStr`; nunca hardcodear credenciales.
- Añadir una variable = un campo en `Settings` + entrada en `.env.example`.

## API (FastAPI)

- `server.py` define `app` y un `lifespan` que carga `.env`, construye el `DynamoDBSaver` y
  compila el grafo **una vez** al arrancar.
- Endpoints: `GET /health`, `POST /chat` (`{message, thread_id?, user_id?}`).
- Handlers **síncronos** (el saver y boto3 son sync). `thread_id` agrupa y reanuda la
  conversación.

## Observabilidad (Langfuse)

- FastAPI y `run.py`: `langfuse_config(...)` por request (`session_id`=`thread_id`,
  `user_id` opcional), con `flush()` al apagar/salir.
- `langgraph dev`: `attach_langfuse(graph)` ata el `CallbackHandler` vía
  `graph.with_config({"callbacks": [...]})`.
- El `CallbackHandler` toma las keys de variables de entorno, no del constructor.

## Persistencia (Checkpointer)

- `infra/checkpoint/dynamodb.py` construye el `DynamoDBSaver` (community, sync-only, **no
  autocrea** tablas).
- Requiere 2 tablas:

| Tabla | Partition key (S) | Sort key (S) |
|---|---|---|
| checkpoints | `thread_id` | `checkpoint_id` |
| writes | `thread_id_checkpoint_id_checkpoint_ns` | `task_id_idx` |

- Con FastAPI/`run.py` el saver **sí** se usa; en `langgraph dev` la plataforma gestiona su
  propia persistencia e ignora el saver del `.compile()`.

## Testing

- **pytest**; los tests viven en `tests/` (raíz), con `pythonpath=["src"]`.
- Nombrar `test_<módulo>.py`, reflejando la ruta del módulo bajo prueba.
- Para probar el grafo sin credenciales, inyectar un modelo fake y un `InMemorySaver` vía
  `build_graph(checkpointer=..., settings=...)`.

## Tipado

- Type hints en las firmas públicas; evitar over-typing interno.
- Puertos como `typing.Protocol`; modelos de datos con Pydantic.
- Sin comentarios ni docstrings redundantes (regla del proyecto).

## Decisiones actuales

- Arquitectura: plantilla base de agentes, puertos y adaptadores (dominio / infra).
- Grafo: ReAct (LLM + `ToolNode` + `tools_condition`).
- Lenguaje: Python; entorno con uv.
- Serving: FastAPI (entrypoint `server.py`); `langgraph dev` solo para Studio.
- LLM: Azure OpenAI vía adaptador, intercambiable.
- Persistencia: DynamoDB (community checkpointer, 2 tablas).
- Observabilidad: Langfuse (por request en API/CLI; vía `with_config` en dev).
- Configuración: pydantic-settings + `.env` (sin YAML).
- Prompts: archivos `.md` + `load_prompt`.
- Código de aplicación bajo `src/my_app/`.
