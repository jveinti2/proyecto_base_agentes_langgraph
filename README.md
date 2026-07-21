# Proyecto base — Agentes LangGraph

Plantilla mínima y con buenas prácticas para construir agentes con **LangGraph**:

- **Agente ReAct** (LLM + tools) como grafo base, fácil de extender.
- **API con FastAPI** como entrypoint de servicio.
- **LLM por puertos y adaptadores**: arranca con **Azure OpenAI**, cambiar de proveedor = un adaptador nuevo.
- **Checkpointer en DynamoDB** para persistencia de estado (`langgraph-checkpoint-dynamodb`).
- **Observabilidad con Langfuse** vía callback handler.
- **`langgraph dev`** para depurar con LangGraph Studio.
- Gestión de entorno con **uv**.

## Requisitos

- Python 3.11–3.13
- [uv](https://docs.astral.sh/uv/)
- Cuenta Azure OpenAI, tabla(s) DynamoDB y (opcional) proyecto Langfuse

## Setup

```bash
uv sync
cp .env.example .env   # completa tus credenciales
```

## Estructura

Separación **dominio** (lógica del agente) vs **infra** (adaptadores externos):

```
src/my_app/
├── graphs/             # dominio: 1 grafo por agente (react.py exporta `graph`)
├── nodes/              # dominio: nodos reutilizables (agent.py)
├── tools/              # dominio: herramientas que el LLM invoca
├── state/              # dominio: schemas de estado (AgentState)
├── prompts/            # dominio: prompts como archivos (.md) + load_prompt()
├── infra/              # adaptadores hacia el exterior
│   ├── llm/            #   puertos y adaptadores del LLM
│   │   ├── base.py     #     puerto: ChatModelProvider
│   │   ├── factory.py  #     compuerta: get_chat_model(settings)
│   │   └── adapters/   #     adaptadores (azure_openai.py)
│   ├── checkpoint/     #   DynamoDBSaver
│   └── observability/  #   handler de Langfuse
├── config.py           # Settings (pydantic-settings, lee .env) — transversal
├── utils/
├── server.py           # entrypoint FastAPI (usa DynamoDB + Langfuse)
└── run.py              # runner CLI standalone
```

`config` vive en la raíz del paquete (no en `infra/`) porque lo consumen tanto el
dominio como la infra: es *shared kernel*, no un adaptador.

## Modos de ejecución

### 1. API FastAPI (producción)

```bash
uv run uvicorn my_app.server:app --reload
```

- `GET /health` · `POST /chat` (`{"message": "...", "thread_id?": "...", "user_id?": "..."}`).
- Aquí **tú eres dueño del runtime**: el grafo se compila con el `DynamoDBSaver` en el
  startup, así que **la persistencia en DynamoDB sí se usa**.
- Reusar `thread_id` en la petición reanuda la conversación desde DynamoDB.

El paquete community **no autocrea las tablas**; créalas antes (con tu IaC) con este esquema:

| Tabla | Partition key (S) | Sort key (S) |
|---|---|---|
| `DYNAMODB_CHECKPOINTS_TABLE` | `thread_id` | `checkpoint_id` |
| `DYNAMODB_WRITES_TABLE` | `thread_id_checkpoint_id_checkpoint_ns` | `task_id_idx` |

### 2. `langgraph dev` (depuración con Studio)

```bash
uv run langgraph dev
```

> ⚠️ **Importante:** en `langgraph dev` / LangGraph Platform, **el servidor gestiona el
> checkpointer** e ignora el que se pase a `.compile()`. Por eso el export `graph` se
> compila **sin** checkpointer. La persistencia la maneja la plataforma.

### 3. Runner CLI standalone

Mismo runtime que la API (compila con `DynamoDBSaver`), pero interactivo por terminal:

```bash
uv run python -m my_app.run
```

## Cambiar de proveedor LLM

1. Crea `src/my_app/infra/llm/adapters/<proveedor>.py` con una clase que implemente `build() -> BaseChatModel`.
2. Regístrala en `_PROVIDERS` de `infra/llm/factory.py`.
3. Ajusta `LLM_PROVIDER` en `.env`.

## Añadir una tool

Define la función con `@tool` en `src/my_app/tools/` y agrégala a `TOOLS` en `tools/__init__.py`.

## Editar prompts

Los prompts son archivos `.md` en `src/my_app/prompts/`. Cárgalos con
`load_prompt("<nombre>")`. No los hardcodees en el código.

## Observabilidad (Langfuse)

El tracing usa la integración por `CallbackHandler` (captura modelo, tokens, costo y
jerarquía de spans automáticamente) y se activa **solo si hay keys**. Funciona en todos los
modos de ejecución:

- **FastAPI (`server.py`) y runner (`my_app.run`)**: usan `langfuse_config(...)` por request,
  que agrupa por `session_id` (= `thread_id`) y admite `user_id`. La API hace `flush()` al
  apagarse; el runner al salir.
- **`langgraph dev`**: el `graph` exportado se envuelve con `attach_langfuse(...)`
  (`graph.with_config({"callbacks": [...]})`), el patrón recomendado por Langfuse para el
  server. Añade `callbacks` + `tags`; **no** propaga `session_id`/`user_id` (el server no
  expone metadata por request).

| Atributo | Valor | Para qué |
|---|---|---|
| `session_id` | `thread_id` | agrupa los turnos de una conversación (vista Sessions) |
| `run_name` | `agent-chat-turn` | nombre de traza descriptivo y filtrable |
| `tags` | `["react-agent"]` | analítica por feature |
| `environment` | `APP_ENV` | separa trazas por entorno (dev/prod) |
| `user_id` | opcional | atribución por usuario (`langfuse_config(..., user_id=...)`) |

## MCP

El proyecto incluye `.mcp.json` con servidores MCP de documentación:

- **langfuse-docs** (HTTP): `https://langfuse.com/api/mcp`
- **langgraph-docs** (stdio, `uvx mcpdoc`): docs de LangGraph y LangChain

Claude Code los detecta al abrir el repo y pedirá aprobarlos la primera vez.
`langgraph-docs` requiere `uv`/`uvx` instalado.

## Notas

- Credenciales AWS: se toman de la cadena estándar de boto3 (variables `AWS_*`, perfil o rol IAM).
- `langgraph-checkpoint-dynamodb` es **sync-only** y requiere 2 tablas. Si necesitas async
  o autocreación, evalúa `langgraph-checkpoint-aws`.
- Langfuse SDK v3+: el `CallbackHandler` toma las keys de las variables de entorno, no del constructor.

## Tests

```bash
uv run pytest
```
