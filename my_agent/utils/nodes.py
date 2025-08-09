from typing import Any, Dict, List

from langgraph.types import RunnableConfig


def call_model(state: Dict[str, Any], config: RunnableConfig) -> Dict[str, Any]:
    """Stub node that simulates an LLM call.

    For demonstration, we append a canned assistant message. Replace this with
    a real model invocation (e.g., via `langchain_openai` or `langchain_anthropic`).
    """

    messages: List[Dict[str, Any]] = list(state.get("messages", []))
    messages.append({"role": "assistant", "content": "Hello from call_model stub."})
    return {"messages": messages}


def should_continue(state: Dict[str, Any]) -> str:
    """Routing function for conditional edges.

    This simple stub always ends. Return "continue" to route to the tool node.
    """

    return "end"


def tool_node(state: Dict[str, Any], config: RunnableConfig) -> Dict[str, Any]:
    """Stub tool node. Replace with actual tool execution logic."""

    return state

