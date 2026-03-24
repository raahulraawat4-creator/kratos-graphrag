from agent.core.builder import part_2_graph
import uuid
from agent.handler import _print_event

thread_id = str(uuid.uuid4())


def get_runnable():

    config = {
        "configurable": {
            "thread_id": thread_id
        }
    }
    return config


_printed = set()
while True:
    final_response = {}
    question = input("User: ")
    if question == "quit":
        break
    events = part_2_graph.stream(
        {"messages": ("user", question)}, get_runnable()
        , stream_mode="values"
    )
    for event in events:
        print(event)
        _print_event(event, _printed)