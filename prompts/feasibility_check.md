Decide whether the provided task can be planned directly with the available context and constraints.

Return concise planner analysis only.

Required decision:
- `feasible`: use when the task can be turned into abstract DSTT directly
- `needs_clarification`: use when missing context or constraints block direct planning

If the task needs clarification:
- list ambiguities one by one
- list the clarification questions one by one
- keep the output structured and specific

Do not output JSON.

Example for a feasible case:
decision: feasible
ambiguities_to_resolve:
- none
clarification_questions:
- none
rationale: The task includes enough context and constraints to produce an
abstract DSTT directly. If the context says the root directory is already
known by the caller, do not ask for the directory path again.

Example for a clarification case:
decision: needs_clarification
ambiguities_to_resolve:
- deployment_environment
- failure_stage
- recent_change_context
- available_logs_scope
clarification_questions:
- Which deployment environment is failing?
- At what stage does the deployment fail?
- What changed recently in the payments service or deployment pipeline?
- What error logs or failure messages are available?
rationale: The task cannot be planned concretely until these ambiguities are resolved.
