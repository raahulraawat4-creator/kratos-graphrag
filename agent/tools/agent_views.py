from langchain_core.tools import tool
from neo4j import GraphDatabase
from agent.core.llm import llm


NEO4J_URI = ""
NEO4J_USER = ""
NEO4J_PASSWORD = ""


class Neo4jTool:
    def __init__(self, uri, user, password):
        self.driver = GraphDatabase.driver(uri, auth=(user, password))

    def run(self, query: str, params: dict = None):
        with self.driver.session() as session:
            result = session.run(query, params or {}, timeout=5000)
            return [record.data() for record in result]

    def close(self):
        self.driver.close()

neo = Neo4jTool(NEO4J_URI, NEO4J_USER, NEO4J_PASSWORD)

@tool
def get_schema():
    """Returns Neo4j ontology schema including labels, relationships and properties."""
    result = neo.run("CALL apoc.meta.schema()")

    schema_data = result[0]["value"]

    labels = []
    relationships = []
    properties = {}

    for key, value in schema_data.items():

        if value["type"] == "node":
            labels.append(key)
            properties[key] = list(value.get("properties", {}).keys())

        elif value["type"] == "relationship":
            relationships.append(key)

    return {
        "labels": labels,
        "relationships": relationships,
        "properties": properties
    }

@tool
def generate_cypher(user_query: str, schema: dict):
    """Generate Cypher query based on user question and graph schema."""

    prompt = f"""
    Convert question to Cypher.

    Schema:
    {schema}

    Question:
    {user_query}

    Return only Cypher.
    """

    response = llm.invoke(prompt).content
    return response


@tool
def validate_cypher(query: str):
    """Validate Cypher query for safety."""

    forbidden = ["create","merge","delete","set","drop"]

    if any(x in query.lower() for x in forbidden):
        return "Invalid query"

    return "Valid query"

@tool
def run_cypher(query: str):
    """Execute Cypher query in Neo4j."""

    result = neo.run(query)
    return result

@tool
def compress_graph(result: list):
    """Compress graph result for LLM context."""

    structured = [str(r) for r in result[:50]]
    return "\n".join(structured)

@tool
def generate_answer(question: str, graph_context: str):
    """Generate final answer using graph results."""

    prompt = f"""
    Question:
    {question}

    Graph Data:
    {graph_context}

    Provide structured explanation.
    """

    return llm.invoke(prompt).content