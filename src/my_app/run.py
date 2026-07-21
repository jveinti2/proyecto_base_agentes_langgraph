import uuid

from dotenv import load_dotenv

from my_app.config import get_settings
from my_app.graphs.react import build_graph
from my_app.infra.checkpoint import build_dynamodb_saver
from my_app.infra.observability import langfuse_config


def main() -> None:
    load_dotenv()
    settings = get_settings()

    saver = build_dynamodb_saver(settings)
    graph = build_graph(checkpointer=saver, settings=settings)

    thread_id = str(uuid.uuid4())
    tracing = langfuse_config(settings, session_id=thread_id)
    config = {"configurable": {"thread_id": thread_id}, **tracing}
    print(f"thread_id={thread_id}  (escribe 'salir' para terminar)\n")

    while True:
        try:
            user_input = input("tú> ").strip()
        except (EOFError, KeyboardInterrupt):
            break
        if user_input.lower() in {"salir", "exit", "quit"}:
            break
        if not user_input:
            continue

        state = graph.invoke({"messages": [("user", user_input)]}, config)
        print(f"bot> {state['messages'][-1].content}\n")

    if tracing:
        from langfuse import get_client

        get_client().flush()


if __name__ == "__main__":
    main()
