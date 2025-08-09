from typing import Any, Dict, List
from typing_extensions import TypedDict


class AgentState(TypedDict, total=False):
    """State passed between nodes in the graph.

    Keep this minimal for the example; expand for real apps.
    """

    messages: List[Dict[str, Any]]

