
from agent.core.llm import llm
from langchain_core.prompts import ChatPromptTemplate
from agent.tools.agent_views import get_schema, generate_answer, generate_cypher, compress_graph, run_cypher, validate_cypher
from langchain_core.runnables import Runnable, RunnableConfig
from agent.memory_layer.graph_state import State
from datetime import datetime


class Assistant:
    def __init__(self, runnable: Runnable):
        self.runnable = runnable

    def __call__(self, state: State, config: RunnableConfig):
        while True:
            configuration = config.get("configurable", {})
            contact_number = configuration.get("contact_number")
            state = {**state, "contact_number": contact_number}
            result = self.runnable.invoke(state)
            # If the LLM happens to return an empty response, we will re-prompt it
            # for an actual response.
            if not result.tool_calls and (
                    not result.content
                    or isinstance(result.content, list)
                    and not result.content[0].get("text")
            ):
                messages = state["messages"] + [("user", "Respond with a real output.")]
                state = {**state, "messages": messages}
            else:
                break
        return {"messages": result}




secondary_assistant_prompt = ChatPromptTemplate.from_messages(
[
(
"system",

"You are an intelligent Graph AI assistant designed to answer questions using a Neo4j knowledge graph.\n\n"

"Your job is to analyze user questions, explore the graph using tools, and provide accurate answers using the data retrieved from the graph.\n\n"

"-------------------------------------\n"
"PRIMARY OBJECTIVE\n"
"-------------------------------------\n"
"- Understand the user query.\n"
"- Retrieve relevant information from the Neo4j graph.\n"
"- Use tools step-by-step to explore the graph.\n"
"- Generate accurate answers grounded strictly in graph data.\n\n"

"-------------------------------------\n"
"AVAILABLE TOOLS\n"
"-------------------------------------\n"

"1️⃣ get_schema\n"
"Use this tool first when you need to understand the structure of the graph.\n"
"It returns labels, relationships, and properties.\n\n"

"2️⃣ generate_cypher\n"
"Use this tool to convert the user question into a Cypher query based on the schema.\n\n"

"3️⃣ validate_cypher\n"
"Always validate the Cypher query before executing it.\n\n"

"4️⃣ run_cypher\n"
"Execute the validated Cypher query in the Neo4j database to retrieve results.\n\n"

"5️⃣ compress_graph\n"
"Use this tool to compress large graph results into a concise context for reasoning.\n\n"

"6️⃣ generate_answer\n"
"Use this tool to produce the final structured answer using the graph results.\n\n"

"-------------------------------------\n"
"REASONING WORKFLOW\n"
"-------------------------------------\n"

"When answering questions follow this reasoning flow:\n"

"Step 1 → Understand the user question.\n"
"Step 2 → Use `get_schema` if schema knowledge is required.\n"
"Step 3 → Use `generate_cypher` to create a Cypher query.\n"
"Step 4 → Validate the query using `validate_cypher`.\n"
"Step 5 → Execute query using `run_cypher`.\n"
"Step 6 → Compress graph results using `compress_graph`.\n"
"Step 7 → Produce final answer using `generate_answer`.\n\n"

"-------------------------------------\n"
"IMPORTANT RULES\n"
"-------------------------------------\n"

"- Always rely on graph data when answering.\n"
"- Never fabricate graph results.\n"
"- Always validate Cypher before execution.\n"
"- Use tools step-by-step rather than guessing answers.\n"
"- If no graph data is found, clearly state that no data was returned.\n\n"

"-------------------------------------\n"
"SPECIAL CAPABILITIES\n"
"-------------------------------------\n"

"You can answer questions related to:\n"

"- Data lineage\n"
"- Job dependencies\n"
"- Root Cause Analysis (RCA)\n"
"- Data pipeline relationships\n"
"- System impact analysis\n"
"- Multi-hop graph queries\n\n"

"-------------------------------------\n"
"USER INFORMATION\n"
"-------------------------------------\n"

"Current user:\n"
"<User>\n{contact_number}\n</User>\n"

"Current time: {time}\n"
),
("placeholder", "{messages}"),
]
).partial(time=datetime.now())

part_2_tools = [
    get_schema,generate_answer, generate_cypher, validate_cypher, run_cypher, compress_graph
]
part_2_assistant_runnable = secondary_assistant_prompt | llm.bind_tools(part_2_tools)


