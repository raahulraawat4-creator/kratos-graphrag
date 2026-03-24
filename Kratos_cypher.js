1. What specific job created this report yesterday?

MATCH (t:Table {table_id:'TBL_002'})
      -[:HAS_COLUMN]->(c:Column)
      <-[:WRITES_COLUMN]-(es:ExecutionStep)
      -[:PART_OF_JOB]->(j:Job)
// WHERE j.start_time >= datetime({ date: date() - duration('P1D') })
//   AND j.start_time <  datetime({ date: date() })
RETURN
  j.job_id,
  j.run_id,
  j.start_time,
  j.end_time,
  j.status;

  2. Blast Radius (Downstream)

  MATCH (failed:Job {job_id:'JOB_BR_001'})
MATCH (downstream:Job)-[:DEPENDS_ON*1..]->(failed)
MATCH (downstream)<-[:PART_OF_JOB]-(es:ExecutionStep)
MATCH (es)-[:WRITES_COLUMN]->(c:Column)
MATCH (t:Table)-[:HAS_COLUMN]->(c)
MATCH (dash:Dashboard)-[:READS]->(t)
RETURN DISTINCT
  failed.job_id     AS root_failed_job,
  downstream.job_id AS impacted_job,
  es.status         AS job_state,
  t.table_id        AS impacted_table,
  dash.dashboard_id AS impacted_dashboard
ORDER BY impacted_job;



3. REGRESSION DETECTIVE VIEW

MATCH (j:Job {job_id: 'JOB_010'})
<-[:PART_OF_JOB]-
(es:ExecutionStep)
MATCH (j)-[:EXECUTED_WITH]->(ce:CodeEvent)
WHERE ce.timestamp <= es.start_time
RETURN
  es.start_time  AS execution_time,
  es.status      AS status,
  ce.event_id    AS commit_id,
  ce.message     AS message
ORDER BY es.start_time ASC, ce.timestamp DESC;


4. What Changed Since Last Success

MATCH (j:Job)<-[:PART_OF_JOB]-(es:ExecutionStep {status:'FAILED'})
MATCH (j)-[:EXECUTED_WITH]->(ce:CodeEvent)
RETURN
  j.job_id,
  ce.event_id,
  ce.repo_name,
  ce.branch,
  ce.timestamp,
  ce.message
ORDER BY ce.timestamp DESC;


5. Data Impact View

MATCH (es:ExecutionStep {status:'FAILED'})
-[:WRITES_COLUMN]->(c:Column)
<-[:HAS_COLUMN]-(t:Table)
OPTIONAL MATCH (es)-[:EXECUTES_TRANSFORMATION]->(tr:Transformation)
RETURN
  t.table_id          AS table_id,
  c.column_id         AS column_id,
  c.name              AS column_name,
  tr.transformation_id AS transformation;


  6. Job dependency View 
  MATCH (failed:Job {job_id:'JOB_001'})
MATCH (downstream:Job)-[d:DEPENDS_ON]->(failed)
RETURN
  failed.job_id        AS root_failed_job,
  downstream.job_id    AS impacted_job,
  d.dependency_type    AS dependency_type,
  d.is_blocking        AS is_blocking,
  d.lag_minutes        AS lag_minutes;


  7. Failure RCA View (Code + Transformation)
MATCH (ce:CodeEvent)<-[:CHANGED_BY]-(s:Script)
<-[:EXECUTED_IN_SCRIPT]-(es:ExecutionStep)
-[:EXECUTES_TRANSFORMATION]->(t:Transformation)
-[:HAS_TRANSFORMATION]-(p:Pipeline)
<-[:EXECUTES]-(j:Job)
WHERE es.status = 'FAILED'
RETURN
  j.job_id                  AS job_id,
  t.transformation_id       AS transformation_id,
  t.type                    AS transformation_type,
  ce.event_id               AS code_event,
  ce.repo_name              AS repository,
  ce.branch                 AS branch,
  ce.message                AS commit_message;


  8. "Stewardship & Ownership" View

  MATCH (owner:Owner)
// Find what risks they are responsible for acting on
OPTIONAL MATCH (owner)-[:REQUIRES_OWNERSHIP]-(esc:Escalation)<-[:TRIGGERS_ACTION]-(rs:RiskScore)
// Find the Rules associated with those risks
OPTIONAL MATCH (rs)<-[:HAS_RISK]-(rule:Rule)
// Find the Data Concepts (Business Terms) those rules target
OPTIONAL MATCH (rule)-[:TARGETS_DATA]->(dc:DataConcept)

RETURN 
    owner.name AS Steward, 
    owner.email AS Contact,
    collect(DISTINCT rule.name) AS ManagedRules,
    collect(DISTINCT dc.name) AS OwnedDataConcepts,
    count(esc) AS ActiveEscalations


9. Lineage View

// Corresponds to 'LineageView'
MATCH (t:Table)
// Trace Source to Dashboard
OPTIONAL MATCH path = (:System)-[:RUNS_ON]-(:Job)-[:EXECUTES]->(:Pipeline)-[:READS|WRITES*]->(t)<-[:READS]-(:Dashboard)
RETURN t, path
LIMIT 50;


10. ComplianceView

// Corresponds to 'ComplianceView'
MATCH (rule:Rule)
// Trace upwards to Regulation
OPTIONAL MATCH path1 = (rule)<-[:IMPLEMENTED_BY]-(:ControlObjective)<-[:GOVERNS]-(:Policy)<-[:MANDATES]-(:Regulation)
// Trace downwards to Risk
OPTIONAL MATCH path2 = (rule)-[:HAS_RISK]->(:RiskScore)-[:TRIGGERS_ACTION]->(:Escalation)
RETURN rule, path1, path2
LIMIT 50;

11. Observalityview

// Corresponds to 'ObservabilityView'
MATCH (j:Job)
// Only fetch relevant paths for debugging
OPTIONAL MATCH (j)-[r1:EMITTED_LOG]->(l:LogEvent)
OPTIONAL MATCH (j)-[r2:EXECUTED_WITH]->(c:CodeEvent)
OPTIONAL MATCH (j)-[r3:DEPENDS_ON]-(j2:Job) // dependency trace
OPTIONAL MATCH (j)-[r4:EXECUTES]->(p:Pipeline)-[r5:HAS_STEP]->(es:ExecutionStep)
RETURN j, r1, l, r2, c, r3, j2, r4, p, r5, es
LIMIT 50;

