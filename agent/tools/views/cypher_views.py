from langchain_core.tools import tool

# 1️⃣ RCA CONTEXT
@tool
def get_rca_context( job_id: str):
    query = """
    MATCH (j:Job {job_id:$job_id})
    -[:EXECUTES]->(p:Pipeline)
    -[:USES_SCRIPT]->(s:Script)

    OPTIONAL MATCH (s)-[:READS]->(input:Table)
    OPTIONAL MATCH (s)-[:WRITES]->(output:Table)

    OPTIONAL MATCH (rule:Rule)-[:GENERATES]->(v:Violation)
    OPTIONAL MATCH (v)-[:CREATES]->(i:Incident)

    OPTIONAL MATCH (i)-[:TRIGGERS]->(e:Escalation)
    OPTIONAL MATCH (e)-[:ASSIGNED_TO]->(o:Owner)

    OPTIONAL MATCH (i)-[:RESOLVED_BY]->(r:Remediation)

    RETURN j,p,s,
           collect(DISTINCT input) as inputs,
           collect(DISTINCT output) as outputs,
           collect(DISTINCT rule) as rules,
           collect(DISTINCT v) as violations,
           collect(DISTINCT i) as incidents,
           collect(DISTINCT o) as owners,
           collect(DISTINCT r) as remediations
    """

    with self.driver.session() as session:
        result = session.run(query, job_id=job_id)
        return [record.data() for record in result]

# 2️⃣ PIPELINE IMPACT
@tool
def get_pipeline_impact(self, table_id: str):
    query = """
    MATCH (t:Table {table_id:$table_id})
    <-[:READS]-(s:Script)
    <-[:USES_SCRIPT]-(p:Pipeline)
    <-[:EXECUTES]-(j:Job)
    RETURN t,
           collect(DISTINCT s) as scripts,
           collect(DISTINCT p) as pipelines,
           collect(DISTINCT j) as jobs
    """

    with self.driver.session() as session:
        result = session.run(query, table_id=table_id)
        return [record.data() for record in result]

# 3️⃣ INCIDENT HISTORY
@tool
def get_incident_history(rule_id: str):
    query = """
    MATCH (r:Rule {rule_id:$rule_id})
    -[:GENERATES]->(v:Violation)
    -[:CREATES]->(i:Incident)

    OPTIONAL MATCH (i)-[:RESOLVED_BY]->(rem:Remediation)
    OPTIONAL MATCH (i)-[:TRIGGERS]->(e:Escalation)
    OPTIONAL MATCH (e)-[:ASSIGNED_TO]->(o:Owner)

    RETURN r,
           collect(DISTINCT v) as violations,
           collect(DISTINCT i) as incidents,
           collect(DISTINCT rem) as remediations,
           collect(DISTINCT o) as owners
    """

    with self.driver.session() as session:
        result = session.run(query, rule_id=rule_id)
        return [record.data() for record in result]

# 4️⃣ REMEDIATION SUGGESTIONS
@tool
def get_remediation_suggestions( incident_id: str):
    query = """
    MATCH (i:Incident {incident_id:$incident_id})
    OPTIONAL MATCH (i)-[:RESOLVED_BY]->(r:Remediation)

    // find similar incidents via same rule
    OPTIONAL MATCH (i)<-[:CREATES]-(v:Violation)
    <-[:GENERATES]-(rule:Rule)
    -[:GENERATES]->(v2:Violation)
    -[:CREATES]->(i2:Incident)
    -[:RESOLVED_BY]->(r2:Remediation)

    RETURN i,
           collect(DISTINCT r) as direct_fix,
           collect(DISTINCT r2) as historical_fixes
    """

    with self.driver.session() as session:
        result = session.run(query, incident_id=incident_id)
        return [record.data() for record in result]