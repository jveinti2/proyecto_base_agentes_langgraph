from langgraph.checkpoint.base import BaseCheckpointSaver
from langgraph.graph import START, StateGraph
from langgraph.graph.state import CompiledStateGraph
from langgraph.prebuilt import ToolNode, tools_condition

from my_app.config import Settings, get_settings
from my_app.infra.llm import get_chat_model
from my_app.infra.observability import attach_langfuse
from my_app.nodes import make_agent_node
from my_app.state import AgentState
from my_app.tools import TOOLS


def build_graph(
    checkpointer: BaseCheckpointSaver | None = None,
    settings: Settings | None = None,
) -> CompiledStateGraph:
    settings = settings or get_settings()
    llm_with_tools = get_chat_model(settings).bind_tools(TOOLS)

    builder = StateGraph(AgentState)
    builder.add_node("agent", make_agent_node(llm_with_tools))
    builder.add_node("tools", ToolNode(TOOLS))
    builder.add_edge(START, "agent")
    builder.add_conditional_edges("agent", tools_condition)
    builder.add_edge("tools", "agent")

    return builder.compile(checkpointer=checkpointer)


graph = attach_langfuse(build_graph())
