import uuid
from contextlib import asynccontextmanager

from dotenv import load_dotenv
from fastapi import FastAPI
from pydantic import BaseModel

from my_app.config import get_settings
from my_app.graphs.react import build_graph
from my_app.infra.checkpoint import build_dynamodb_saver
from my_app.infra.observability import langfuse_config


class ChatRequest(BaseModel):
    message: str
    thread_id: str | None = None
    user_id: str | None = None


class ChatResponse(BaseModel):
    thread_id: str
    reply: str


@asynccontextmanager
async def lifespan(app: FastAPI):
    load_dotenv()
    settings = get_settings()
    saver = build_dynamodb_saver(settings)
    app.state.settings = settings
    app.state.graph = build_graph(checkpointer=saver, settings=settings)
    yield
    if settings.langfuse_public_key.get_secret_value():
        from langfuse import get_client

        get_client().flush()


app = FastAPI(title="Agentes LangGraph", lifespan=lifespan)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest) -> ChatResponse:
    settings = app.state.settings
    thread_id = req.thread_id or str(uuid.uuid4())
    tracing = langfuse_config(settings, session_id=thread_id, user_id=req.user_id)
    config = {"configurable": {"thread_id": thread_id}, **tracing}
    state = app.state.graph.invoke({"messages": [("user", req.message)]}, config)
    return ChatResponse(thread_id=thread_id, reply=state["messages"][-1].content)
