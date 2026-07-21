# Stack

## Lenguajes
- Python (3.11–3.13)

## Frameworks
- LangGraph — orquestación del agente (grafo ReAct)
- FastAPI — API HTTP

## LLM
- Azure OpenAI (vía `langchain-openai`)
- Patrón puertos y adaptadores: cambiar de proveedor = un adaptador nuevo

## Persistencia
- DynamoDB — checkpointer de estado (`langgraph-checkpoint-dynamodb`)

## Observabilidad
- Langfuse — tracing vía `CallbackHandler`

## Configuración
- pydantic-settings — settings desde `.env`

## MCP
- langgraph-docs — documentación de LangGraph / LangChain
- langfuse-docs — documentación de Langfuse

## Tooling
- uv — entorno y dependencias
- ruff — lint
- pytest — tests
