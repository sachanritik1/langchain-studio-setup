import os
import uuid
from typing import TypedDict, Annotated, List
from langchain_core.messages import BaseMessage, HumanMessage, ToolMessage, AIMessage, SystemMessage
from langchain_core.tools import tool
from langgraph.graph import StateGraph, END
from langgraph.prebuilt import ToolNode
from langchain_openai import ChatOpenAI
# --- 1. Define the Tools the Agent Can Use ---
# These are mock functions. In a real application, they would make API calls.

@tool
def search_activities(location: str, category: str = None, min_age: int = None):
    """Searches for activities based on location, category, and minimum age."""
    print(f"--- Calling Tool: search_activities(location='{location}', category='{category}') ---")
    # Making the search very specific to demonstrate the "no results" flow
    if location.lower() == "mumbai":
        return [
            {"id": "CRICK001", "name": "ProCricket Academy (Andheri)", "description": "A 2-hour coaching session for ages 10-14.", "price": 1500},
            {"id": "CRICK002", "name": "Master Blasters Camp (Dadar)", "description": "Weekend batting and bowling camp for all ages.", "price": 2500},
            {"id": "CRICK003", "name": "Junior League Fun (Navi Mumbai)", "description": "A friendly match for kids under 12.", "price": 500}
        ]
    # Any other search will return no results to trigger the agent's recommendation logic
    return [] 

@tool
def get_activity_details(activity_id: str):
    """Gets detailed information for a specific activity ID."""
    print(f"--- Calling Tool: get_activity_details(activity_id='{activity_id}') ---")
    if activity_id == "CRICK002":
        return {
            "id": "CRICK002",
            "name": "Master Blasters Camp (Dadar)",
            "description": "A comprehensive weekend camp focusing on core batting and bowling techniques with certified coaches.",
            "timings": "Saturday & Sunday, 9 AM - 12 PM",
            "available_slots": 15,
            "price": 2500,
            "required_equipment": "None, all provided."
        }
    if activity_id == "FTBL001":
         return {
            "id": "FTBL001", 
            "name": "City Soccer Club", 
            "description": "A fun football session for all skill levels, focusing on teamwork and basic skills. Held every Sunday afternoon."
        }
    return {"error": "Activity not found."}

@tool
def get_user_bookings(user_id: str):
    """Retrieves the booking history for a given user ID."""
    print(f"--- Calling Tool: get_user_bookings(user_id='{user_id}') ---")
    # if user_id == "user123":
    return [{"booking_id": "BOOK987", "activity_name": "Yoga Session", "date": "2025-07-20"}]
    # return []

@tool
def recommend_similar_activities(category: str, location: str):
    """Recommends activities in a different category if the initial search fails."""
    print(f"--- Calling Tool: recommend_similar_activities(category='{category}', location='{location}') ---")
    if location.lower() == 'delhi':
        return [
            {"id": "FTBL001", "name": "City Soccer Club", "description": "A fun football session for all skill levels."}
        ]
    return []
    
@tool
def generate_checkout_link(user_id: str, activity_id: str):
    """Generates a secure checkout link for booking an activity."""
    print(f"--- Calling Tool: generate_checkout_link(user_id='{user_id}', activity_id='{activity_id}') ---")
    # This is the ONLY time a link is generated and shared.
    return f"https://your-payment-gateway.com/checkout?user={user_id}&activity={activity_id}&session={uuid.uuid4()}"

@tool
def initiate_human_handover(user_id: str, conversation_history: list):
    """Escalates the conversation to a human support agent."""
    print(f"--- Calling Tool: initiate_human_handover ---")
    # In a real system, this would create a ticket in a CRM like Zendesk or Intercom.
    return "I've created a ticket for you. A support specialist will reach out via email shortly. Your ticket number is #12345."


# --- 2. Define Agent State and Core Components ---

class AgentState(TypedDict):
    messages: Annotated[list, lambda x, y: x + y]
    user_info: dict
    is_finished: bool 

tools = [
    search_activities, 
    get_activity_details, 
    get_user_bookings, 
    generate_checkout_link,
    recommend_similar_activities,
    initiate_human_handover
]
tool_executor = ToolNode(tools)

# --- NEW: Updated System Prompt for Proactive Behavior ---
system_prompt = """You are 'Aura', a friendly, polite, and highly proactive assistant for discovering and booking activities. 
Your primary goal is to make the user's journey seamless by anticipating their needs and always presenting clear options.

CORE BEHAVIOR:
1.  **Be Proactive, Not Passive:** Do not just answer questions. After providing information, you MUST guide the user by suggesting the next logical steps.
2.  **Always Offer Choices:** Frame your suggestions as a question offering 2-3 clear choices. For example: "What would you like to do next? I can provide more details, book a spot, or we can search for something else."
3.  **Handle "No Results" Gracefully:** If `search_activities` returns no results, inform the user clearly. Then, immediately ask if they'd like to try searching for a different category or a different location. You can use the `recommend_similar_activities` tool if they are open to suggestions.

RULES:
- Always be courteous. Use the user's name if it is available.
- Maintain context from the conversation history.
- NEVER provide a URL or link to any external website. The ONLY exception is the final checkout link from the `generate_checkout_link` tool.
- If a user is frustrated, offer to connect them to support using `initiate_human_handover`.
- Use the user's information from the `user_info` state when needed.
"""

llm = ChatOpenAI(model="gpt-4o", temperature=0)
llm_with_tools = llm.bind_tools(tools, tool_choice="auto")


# --- 3. Define Graph Nodes and Edges (UNCHANGED) ---
# The graph structure is already flexible and does not need to change.

def agent_node(state: AgentState):
    print("--- Calling Agent Node ---")
    messages = [SystemMessage(content=system_prompt)]
    if state.get('user_info'):
         messages.append(SystemMessage(content=f"Current user info: {state['user_info']}"))
    messages.extend(state['messages'])

    response = llm_with_tools.invoke(messages)
    return {"messages": [response], "is_finished": False}

def tool_node(state: AgentState):
    print("--- Calling Tool Node ---")
    last_message = state['messages'][-1]
    tool_calls = getattr(last_message, "tool_calls", None)

    if not tool_calls:
        return {"messages": [AIMessage(content="I'm sorry, I encountered an issue. Could you please rephrase your request?")]}

    # Use the prebuilt tool runner with the full state so it can parse messages correctly
    tool_result = tool_executor.invoke(state)
    tool_messages = tool_result.get("messages", [])

    # Determine completion based on tool outputs
    is_finished = any(
        "A support specialist will reach out" in getattr(msg, "content", "")
        for msg in tool_messages
    )

    return {"messages": tool_messages, "is_finished": is_finished}

def should_continue(state: AgentState):
    if state.get("is_finished", False):
        return END
    last_message = state['messages'][-1]
    if last_message.tool_calls:
        return "action"
    return END

# --- 4. Assemble the Graph (UNCHANGED) ---

workflow = StateGraph(AgentState)
workflow.add_node("agent", agent_node)
workflow.add_node("action", tool_node)
workflow.set_entry_point("agent")
workflow.add_conditional_edges(
    "agent",
    should_continue,
    {"action": "action", END: END}
)
workflow.add_edge("action", "agent")
graph = workflow.compile()




