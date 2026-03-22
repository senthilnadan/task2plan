# as_task2plan Issues

Track open challenges, design gaps, and deferred decisions for the as_task2plan wrapper.
Updated as issues are resolved.

---

## Constraints

**task2plan is frozen.**
- No changes to task2plan source, prompts, models, or tests without raising an issue and obtaining explicit approval.
- as_task2plan must be implemented as an independent wrapper that calls task2plan's existing API only.
- If a change to task2plan appears necessary, raise it as a separate issue first.

---

## Open

| ID | Priority | Area | Issue |
|----|----------|------|-------|
| C1 | HIGH | splitter / training | Splitting granularity ambiguous at boundary — Rules 5 and 6 conflict on cases like "find and delete" or "create a script that reads and prints". Signal words alone insufficient. Needs labelled boundary examples. |

---

## Closed

| ID | Priority | Area | Issue | Decision |
|----|----------|------|-------|----------|
| C2 | HIGH | splitter / context | Splitter blind to context and constraints | Accepted. Task provider is equally blind. Outcome is determined by the tool at execution time — this is fine by design. |
| C3 | HIGH | context propagation | Context carries names not values — name drift risk | Closed. Inputs/outputs are transition boundary markers only. All milestone outputs land in the executor state dictionary keyed by their generated names. Executor resolves inputs from state by name lookup at runtime. |
| C4 | HIGH | context propagation | Namespace collision policy undefined | Closed. **Last-write-wins**: only milestone outputs are preserved and propagated. Latest milestone overwrites previous milestones with the same name. |
| C5 | MEDIUM | chain integrity | `low_confidence` degrades silently through the chain | Deferred. Not a concern of task2plan at this point. |
| C6 | MEDIUM | resumability | Resumability undefined on mid-chain failure | Deferred. Not a concern of task2plan at this point. |
| C7 | MEDIUM | splitter | No policy for tasks needing 6+ actions | Deferred. Not a concern of task2plan at this point. |
| C8 | LOW | determinism | Determinism is a soft invariant | Closed. Best effort. Failure handling kicks in when non-determinism causes a bad split. |
| C9 | LOW | architecture | Duplicate feasibility judgement between splitter and task2plan | Closed. Best effort. Not a concern of task2plan. |
| C10 | LOW | training | Labelling is subjective at boundaries | Closed. Proceed with the semantics used in task2plan for now. Not a concern at this point. |

---

## Issue Detail — Open

### C1 — Splitting granularity ambiguous at boundary

**Priority**: HIGH
**Area**: splitter / training

Rules 5 (no over-splitting) and 6 (no under-splitting) conflict on boundary cases:
- `"find and delete all .tmp files"` — user likely means one operation; splitter may produce two
- `"create a script that reads a file and prints it"` — the script is the deliverable; read+print are internal, not separate actions
- `"make directory and move files into it"` — two verbs, but arguably one setup operation

The signal-word heuristic in the prompt is not sufficient to resolve these. The model will make inconsistent decisions without labelled examples at the boundary.

**Resolution**: Author boundary examples in batch_007 labelling guide before training. Define a tie-breaking rule: if the result of both verbs is a single deliverable, treat as one action.

**Status**: Open

---

## Issue Detail — Closed

### C2 — Splitter blind to context and constraints

**Architect's decision**: The task provider is also blind in that case. Outcome is unpredictable and is determined by the tool — this is fine.

The splitter stays focused on structural decomposition of the task text only. Context and constraints are passed per-action to task2plan, which handles them at planning time. Any action that is invalid given the context will be caught there.

**Status**: Closed — accepted by design

---

### C3 — Context carries names not values

**Architect's decision**: Inputs and outputs are just the transition boundary. Every input is mapped to state. During execution, state holds the inputs in its dictionary and the executor resolves them from state.

The name drift concern (e.g., `filepath` vs `file_path`) does not require structured JSON context propagation. All milestone outputs land in the executor's state dictionary keyed by their generated names. When the next transition executes, the executor looks up its inputs from state by name. The binding is resolved at execution time against state, not at planning time against a string.

**Architectural implication**: Only **milestone outputs** are propagated into state at segment boundaries (see C4). The context passed to the next task2plan call informs planning — the actual runtime binding is state-driven.

**Status**: Closed — state-based binding is the resolution mechanism

---

### C4 — Namespace collision policy undefined

**Architect's decision**: The latest one survives. Only milestone outputs are preserved and propagated. The latest milestone overwrites previous milestones with the same name.

This is the defined policy: **last-write-wins on milestone outputs**. If a1 and a3 both produce `file_path` as a milestone, a3's `file_path` is what the executor sees after a3 completes.

**Implication**: Action descriptions must be written such that later steps which reuse a variable name intentionally supersede earlier values. The composed plan is sequential — the ordering is the tie-break.

**Status**: Closed — last-write-wins on milestone outputs

---

### C5 — `low_confidence` degrades silently through the chain

**Architect's decision**: Not a concern of task2plan at this point.

**Status**: Closed — deferred

---

### C6 — Resumability undefined

**Architect's decision**: Not a concern of task2plan at this point.

**Status**: Closed — deferred

---

### C7 — No policy for tasks needing 6+ actions

**Architect's decision**: Not a concern of task2plan at this point.

**Status**: Closed — deferred

---

### C8 — Determinism is a soft invariant

**Architect's decision**: This is always best effort. Failure handling kicks in when non-determinism causes a bad split.

**Status**: Closed — best effort, covered by failure handling

---

### C9 — Duplicate feasibility judgement

**Architect's decision**: This is always best effort. Not a concern of task2plan.

**Status**: Closed — defence-in-depth accepted, no action needed

---

### C10 — Labelling is subjective at boundaries

**Architect's decision**: Proceed with the semantics used in task2plan for now. Not a concern at this point.

**Status**: Closed — use existing task2plan labelling semantics
