from langchain_core.messages import SystemMessage

from my_app.prompts import load_prompt
from my_app.state import AgentState

SYSTEM_PROMPT = load_prompt("system")


def make_agent_node(llm_with_tools):
    def agent(state: AgentState) -> dict:
        messages = [SystemMessage(SYSTEM_PROMPT), *state["messages"]]
        return {"messages": [llm_with_tools.invoke(messages)]}

    return agent
