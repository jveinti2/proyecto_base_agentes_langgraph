import os
from typing import Any

from my_app.config import Settings, get_settings

FEATURE_TAG = "react-agent"


def build_langfuse_handler(settings: Settings) -> Any | None:
    if not (
        settings.langfuse_public_key.get_secret_value()
        and settings.langfuse_secret_key.get_secret_value()
    ):
        return None
    os.environ.setdefault("LANGFUSE_TRACING_ENVIRONMENT", settings.app_env)
    from langfuse.langchain import CallbackHandler

    return CallbackHandler()


def langfuse_config(
    settings: Settings,
    *,
    session_id: str,
    user_id: str | None = None,
    run_name: str = "agent-chat-turn",
) -> dict[str, Any]:
    handler = build_langfuse_handler(settings)
    if handler is None:
        return {}

    metadata: dict[str, Any] = {
        "langfuse_session_id": session_id,
        "langfuse_tags": [FEATURE_TAG],
    }
    if user_id:
        metadata["langfuse_user_id"] = user_id

    return {"callbacks": [handler], "run_name": run_name, "metadata": metadata}


def attach_langfuse(graph: Any, settings: Settings | None = None) -> Any:
    settings = settings or get_settings()
    handler = build_langfuse_handler(settings)
    if handler is None:
        return graph
    return graph.with_config(
        {"callbacks": [handler], "metadata": {"langfuse_tags": [FEATURE_TAG]}}
    )
