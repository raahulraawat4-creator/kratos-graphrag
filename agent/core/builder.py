
from agent.memory_layer.graph_state import State
from agent.core.assistant import Assistant
from agent.handler import create_tool_node_with_fallback
from agent.core.assistant import  part_2_tools, part_2_assistant_runnable

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import tools_condition

builder2 = StateGraph(State)



# Define nodes: these do the work
builder2.add_node("assistant", Assistant(part_2_assistant_runnable))
builder2.add_node("tools", create_tool_node_with_fallback(part_2_tools))
# Define edges: these determine how the control flow moves
builder2.add_edge(START, "assistant")
builder2.add_conditional_edges(
    "assistant",
    tools_condition,
)
builder2.add_edge("tools", "assistant")

# The checkpointer lets the graph persist its state
# this is a complete memory for the entire graph.
memory2 = MemorySaver()
part_2_graph = builder2.compile(checkpointer=memory2)

