# task2plan — Architecture

## Overview

**task2plan** is a stateless FastAPI microservice that converts user tasks into abstract, non-executable plans compatible with the DSTT (Deterministic State Transition Tree) framework. It acts as a planning preprocessing layer: it decomposes user intent into a structured abstract plan that downstream systems can interpret and validate.

**Status**: Early PoC (v0.1.0)
**Design Philosophy**: Spec-first. No code written without a documented contract.

---

## System Architecture (Current)

```
User Request
    │
    ▼
POST /task2plan
    │
    ▼
┌─────────────────────────────────────────┐
│              API Layer                  │
│  TaskRequest → PlannerService           │
└──────────────────┬──────────────────────┘
                   │
                   ▼
┌─────────────────────────────────────────┐
│           PlannerService                │
│  1. Detect ambiguity (short task, no    │
│     context/constraints)                │
│  2. If ambiguous → return ambiguity     │
│     DSTT (deterministic, no LLM)        │
│  3. Otherwise → delegate to backend    │
└──────────────────┬──────────────────────┘
                   │
          ┌────────┴────────┐
          ▼                 ▼
  StubPlannerBackend   OllamaPlannerBackend
  (deterministic)      (DSPy ChainOfThought)
          │                 │
          └────────┬────────┘
                   ▼
          AbstractDSTT (JSON)
                   │
                   ▼
          TaskResponse → User
```

---

## Component Breakdown

### 1. API Layer (`src/task2plan/api/`)

**Endpoints**:
| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Returns `{"status": "ok"}` |
| GET | `/version` | Service name, version, model info |
| POST | `/task2plan` | Core planning endpoint |

**Data Models** (`models.py`):
- `TaskRequest` — task (str, required), context (str, optional), constraints (dict, optional)
- `TaskResponse` — abstract_dstt + meta
- `AbstractDSTT` — segments list
- `AbstractSegment` — transitions list + milestone
- `AbstractTransition` — tool, inputs, outputs, output_type, complexityTime, complexitySpace, skill_required, resource_required
- `Meta` — status (ok | ambiguous | low_confidence | error), model, version, detail

### 2. Configuration (`src/task2plan/config.py`)

Pydantic BaseSettings, env prefix `TASK2PLAN_`:
- `backend`: `stub` (default) | `ollama` | `openai_compatible`
- Ollama: model (`qwen2.5:7b`), reasoning model (`deepseek-r1:7b`), base URL
- Temperature, timeouts

### 3. Planning Service (`src/task2plan/planning/`)

**PlannerService** (`service.py`):
1. Pre-check ambiguity (task too short, missing context/constraints)
2. Ambiguous → return deterministic 2-segment DSTT: `getOrAskContextAndConstraints` → `task2Plan`
3. Feasible → delegate to backend
4. Post-process to detect ambiguity patterns
5. Return response with status

**Backends** (`providers.py`):

| Backend | Mechanism | LLM? |
|---------|-----------|------|
| `StubPlannerBackend` | Deterministic slug-based DSTT generation | No |
| `OllamaPlannerBackend` | DSPy ChainOfThought → local Ollama | Yes |
| `OpenAICompatiblePlannerBackend` | DSPy ChainOfThought → OpenAI API | Yes |

**DSPy Module** (`dspy_module.py`) — two paths:

```
Feasibility Check (ChainOfThought)
         │
    feasible?
    /        \
  Yes         No
   │           │
Direct Path   Ambiguity Path
(LLM formats  (deterministic DSTT,
 DSTT JSON)    no LLM)
```

DSPy Signatures:
- `TaskFeasibilitySignature`: outputs feasibility, ambiguities, clarification_questions, rationale
- Formatting pass: materializes `task2Plan_prompt_spec.md` + feasibility summary → LLM → JSON

### 4. Prompts

| File | Role |
|------|------|
| `task2Plan_prompt_spec.md` | Primary instruction for direct DSTT generation |
| `task2Plan_ambiguity_prompt_spec.md` | Reference for ambiguous task template |
| `prompts/feasibility_check.md` | System prompt for feasibility checker |
| `prompt_chain_spec.md` | Wiring architecture (direct vs ambiguity paths) |

---

## Abstract DSTT Output Schema

```json
{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "abstract_tool_name",
          "inputs": ["input_var"],
          "outputs": ["output_var"],
          "output_type": { "output_var": "type_spec" },
          "complexityTime": "O(n)",
          "complexitySpace": "O(1)",
          "skill_required": ["programmer"],
          "resource_required": ["filesystem"]
        }
      ],
      "milestone": ["output_var"]
    }
  ]
}
```

**Constraint**: `milestone` entries must be a subset of transition `outputs`.

**Special Transitions** (ambiguity path):
- `getOrAskContextAndConstraints` — human/system input to gather missing info
- `task2Plan` — recursive re-planning with obtained context

---

## Training Data

Location: `training/batches/` (JSONL format)

| Batch | Domain | Records |
|-------|--------|---------|
| batch_001 | Coding agent API tasks | 10 |
| batch_002 | File handling | ~805 |
| batch_003 | Shell tasks | ~716 |
| batch_004 | Ambiguous tasks | 10 |
| batch_005 | Resource resolution | 10 |
| batch_006 | Simple tasks | 15 |

Record schema:
```json
{
  "id": "batch_001_task_01",
  "domain": "coding_agent",
  "task": "...",
  "context": null,
  "constraints": {},
  "expected_abstract_dstt": { "segments": [] },
  "review_status": "pending|approved|rejected"
}
```

Only **manually approved** records used for training.

---

## Testing

| Test File | Coverage |
|-----------|---------|
| `tests/test_api.py` | API contract, structure validation, ambiguity detection, milestone subset rule |
| `tests/test_ambiguous_prompt_tuning_set.py` | Batch 004/005/006 validation |
| `tests/helpers.py` | `assert_valid_abstract_dstt()` utility |

```bash
make test     # Run all tests
make lint     # Ruff linter
make run      # Start local server (http://127.0.0.1:8000)
```

---

## Known Deviations (to_do.md)

- **High risk**: Backends use `ChainOfThought`, spec calls for `ProgramOfThought` — deferred until seed set established
- Milestone/output drift cases in batches 002, 003
- Post-generation repair/validation step missing
- Qwen 2.5:3b experimental only

---

---

## Enhanced Architecture: as_task2plan (Action Splitter Wrapper)

### Why This Was Proposed — Downstream Failures

The as_task2plan wrapper is a direct response to failures reported by two downstream teams against the current task2plan service. The root cause across all failures is the same: **task2plan receives multi-step tasks and handles them unreliably at the planning stage**.

#### Issues reported in `reference/issues1.md` — executor / task2plan

| Issue | Priority | Tests | Failure |
|-------|----------|-------|---------|
| Multi-step tasks collapsed to single-step | HIGH | 09, 11, 12 | task2plan drops subsequent steps silently |
| Unintended repeat step | HIGH | 04 | task2plan generates two segments for a single-step task |
| Wrong tool substitution | MEDIUM | 13 | `exists` used instead of `read_file` |

**Test 09**: Task required two `create_file` calls then a `read_file` — task2plan produced one segment only, no `read_file` planned.
**Test 11**: `make_directory` was planned and ran; `create_file` (the second step) was silently dropped from the plan.
**Test 12**: Shell command was planned; write-to-file (the next step) was never generated.
**Test 04**: A single `delete_file` task produced two segments — `delete_file` ran twice. First call: `deleted=True`. Second (file already gone): `deleted=False`. Final state wrong.

Integration test score as of 2026-03-22: **8 passed / 8 failed / 1 skipped**. Of the 8 failures, **5 are directly attributable to task2plan multi-step handling**.

#### Issue reported in `reference/issues.md` — transition2exec (OS2I team)

**ISS-015 (Open — genuine wrong-tool failure)**:
> "When prior step outputs remain in state (e.g. `content: "hello"` from a create step), stage 1 may pick the tool that consumes those inputs rather than the tool that produces the required outputs."

When task2plan generates a multi-step DSTT, the outputs of transition T1 pollute the context seen by transition T2's grounding. The grounding stage picks a tool based on available state rather than the required output — causing `read_temp_file` to resolve to `create_file` instead of `read_file`. The grounded tool cannot produce `file_contents`. This is a **runtime dispatch failure**, not recoverable at grounding.

#### How as_task2plan Fixes These

| Downstream failure | Root cause | as_task2plan fix |
|-------------------|-----------|-----------------|
| Multi-step collapsed (tests 09, 11, 12) | task2plan sees compound task, LLM drops later steps | Splitter enforces N atomic tasks; task2plan only ever sees one step at a time |
| Duplicate segment (test 04) | task2plan over-segments a single-step task | Splitter returns N=1 for already-atomic tasks; wrapper validates and rejects spurious extra segments |
| ISS-015 context pollution | Prior transition outputs bleed into next grounding | Each atomic task gets its own isolated task2plan call; prior outputs are propagated explicitly as context, not as implicit state pollution |
| Wrong tool (test 13 / ISS-015 pattern) | Context from prior steps confuses tool selection | Isolated call + explicit context propagation removes ambiguity about what the current step needs to produce |

---

### Concept

**as_task2plan** is a new **wrapper** around the existing task2plan service. It is not a separate upstream service — it is an orchestration layer that lives inside the same system. A tiny agent with a small splitting prompt decomposes a multi-step user task into atomic sub-tasks, then calls task2plan once per sub-task. The key insight is that the **segment outputs of each task2plan call become the preconditions / assumptions / inputs passed into the next call**, chaining the plan forward. Each output is validated before being appended to the final composed plan.

---

### Splitting Agent

A **small, minimal prompt** drives the splitting step — no heavy LLM reasoning required. The actual prompt lives in `abstractdstt.md` (Architects Reference prompt section):

```
You are a task decomposition engine.

Split the given user task into a sequence of independent, ordered actions.

INPUT:
- user_task: {task}

GOAL:
Convert the task into a minimal list of atomic actions that must be executed in order.

RULES:
1. Each action must represent ONE operation.
2. Preserve execution order.
3. DO NOT merge multiple actions into one.
4. DO NOT invent actions not implied by the task.
5. Each action must be executable independently.
6. Use simple, clear language.
7. Max 5 actions.
8. If the task is already atomic → return one action.

IMPORTANT:
- Split on words like: "then", "and then", "after", "before", "finally"
- Also split when multiple verbs imply sequential work

OUTPUT FORMAT (JSON ONLY):
{
  "actions": [
    { "id": "a1", "description": "<single action>" }
  ]
}
```

This prompt is the complete specification for the splitting agent. It is deliberately minimal — no tool awareness, no planning, no context resolution. Structural decomposition only.

**On "independently executable" (Rule 5):** Each action is self-contained and executable in sequence, once the prior action has completed and its outputs are available. When `a_k` begins, all outputs produced by `a_1..a_{k-1}` are present as inputs. Given those inputs, `a_k` needs nothing else to execute fully. The wrapper enforces this: `a_k` never starts unless `a_{k-1}` has committed its outputs successfully.

---

### Chained Execution Model

```
User Task (multi-step)
    │
    ▼
┌─────────────────────────────────────────┐
│         Splitting Agent (tiny prompt)   │
│  user_task → [a1, a2, ..., aN]  (N≤5)  │
└──────────────────┬──────────────────────┘
                   │
                   ▼
          ┌── a1 ──────────────────────────┐
          │  task2plan(task=a1.description, │
          │            context=∅)           │
          │  → DSTT_1 (segments, outputs)  │
          │  validate(DSTT_1)              │
          │  append → composed_plan        │
          └────────────┬───────────────────┘
                       │
          segments / milestone outputs of DSTT_1
          become preconditions / assumptions / inputs
                       │
                       ▼
          ┌── a2 ──────────────────────────┐
          │  task2plan(task=a2.description, │
          │            context=DSTT_1       │
          │              .segment_outputs)  │
          │  → DSTT_2 (segments, outputs)  │
          │  validate(DSTT_2)              │
          │  append → composed_plan        │
          └────────────┬───────────────────┘
                       │
                      ...
                       │
          ┌── aN ──────────────────────────┐
          │  task2plan(task=aN.description, │
          │            context=DSTT_(N-1)   │
          │              .segment_outputs)  │
          │  → DSTT_N                      │
          │  validate(DSTT_N)              │
          │  append → composed_plan        │
          └────────────┬───────────────────┘
                       │
                       ▼
          Final composed_plan
          (ordered DSTT segments across all actions)
```

---

### Context Propagation (Milestone Outputs → State → Next Inputs)

After each task2plan call, the wrapper extracts **only the milestone outputs** from the returned DSTT. Milestones are the committed artifacts at segment boundaries — the only outputs guaranteed to survive into the next step.

**Two-layer binding model**:

1. **Planning time**: Milestone output names are passed as context to the next `TaskRequest`, informing task2plan what named variables are available as inputs. This shapes the DSTT the LLM generates.

2. **Execution time**: All milestone outputs land in the executor's **state dictionary**, keyed by their generated names. The executor resolves transition inputs from state by name lookup. The binding is state-driven at runtime — not string-matched at planning time.

Inputs and outputs in the DSTT are **transition boundary markers**, not runtime values. The state dictionary is the source of truth during execution.

**Namespace policy — last-write-wins**: Only milestone outputs are propagated. If two actions produce a milestone with the same name, the later action's value overwrites the earlier one in state. The sequential ordering of actions is the tie-break.

**Example**:
```
a1: "create file hello.txt"
  → DSTT_1 milestone: ["file_path"]
  → state after a1: { file_path: <runtime value> }

a2: "read file hello.txt"
  → TaskRequest(
      task    = "read file hello.txt",
      context = "file_path is available from prior step"
    )
  → DSTT_2 transition: read_file, inputs=["file_path"]
  → executor resolves file_path from state at runtime
```

---

### Validation and Append Step

After each task2plan call, the wrapper validates the returned DSTT before appending:
- Status must be `ok` or `low_confidence` (not `error`)
- Milestone entries must be a subset of transition outputs (existing invariant)

On validation failure: surface the error to the caller with the partial composed plan so far.

---

### Transaction Boundaries

as_task2plan introduces **two distinct transaction boundaries** — one at the planning level, one at execution time — that must be understood separately.

---

#### 1. Planning Transaction — Per Atomic Action

Each task2plan call for an atomic action is its own **planning transaction**:

```
BEGIN planning_tx(a_k)
  call task2plan(action=a_k, context=outputs_from_a_{k-1})
  validate DSTT_k
  if valid:
    COMMIT → append DSTT_k to composed_plan
             extract outputs → available for a_{k+1}
  if invalid:
    ROLLBACK → halt chain at a_k
               surface partial composed_plan (a_1..a_{k-1}) + error
END planning_tx(a_k)
```

**Unit of commit**: A single action's validated DSTT.
**On failure**: Chain halts. Prior committed DSTTs remain in composed_plan. Actions `a_{k+1}..a_N` are not attempted — they are not planned, not committed.

This means the **composed_plan returned on failure is a partial plan** — it is valid up to `a_{k-1}` and explicitly marks the failure boundary at `a_k`.

---

#### 2. Execution Transaction — Downstream (executor)

as_task2plan is a **planning-time construct only**. It does not execute anything. The executor owns execution transactions.

However, the planning boundary directly shapes the executor's transaction model:

| Planning outcome | Executor consequence |
|-----------------|---------------------|
| All N actions planned successfully | Executor can execute composed_plan as a whole, or action-by-action |
| Partial plan (failure at action k) | Executor must not attempt a_k or beyond — planning is incomplete |
| DSTT_k has `status: low_confidence` | Executor should treat this action as a risk point — may fail at dispatch |
| Context propagation encoded in inputs | Executor sees explicit input bindings, no implicit state bleed |

**The key boundary**: as_task2plan ends when the composed_plan is handed off. The executor's transaction model (retry, rollback, compensation) is its own concern. as_task2plan only guarantees the plan is structurally valid up to the failure point.

---

#### 3. Context Propagation is the Inter-Transaction Link

The outputs of `planning_tx(a_k)` — specifically the milestone outputs — are the **only channel** between planning transactions. This is an explicit handoff, not shared mutable state.

```
COMMIT planning_tx(a_1):  outputs = {file_path, file_handle}
                               ↓
BEGIN planning_tx(a_2):  context = {file_path, file_handle}  ← injected explicitly
```

This eliminates the ISS-015 failure mode: prior outputs cannot pollute tool selection for a later transition because each planning transaction starts with a clean task2plan call that only knows what was explicitly passed to it.

---

#### 4. Failure Modes and Boundary Behaviour

| Failure point | Who owns it | Boundary behaviour |
|--------------|-------------|-------------------|
| Splitting agent returns empty | as_task2plan | Never reaches planning — return error immediately, no partial plan |
| Splitting agent returns > 5 actions | as_task2plan | Clamp to 5 or reject — configurable |
| task2plan returns `status: error` for a_k | planning_tx(a_k) | Halt chain, return partial plan a_1..a_{k-1} + error at a_k |
| task2plan returns `status: ambiguous` for a_k | planning_tx(a_k) | Halt chain — caller must supply clarification before resuming |
| Validation fails (milestone ⊄ outputs) for a_k | planning_tx(a_k) | Halt chain — structural defect in DSTT_k |
| Namespace collision (output key already used) | planning_tx(a_k) | Rename with step prefix (e.g. `a2_file_path`) or halt — TBD |

**Resumability**: Because task2plan is stateless and context is explicit, a halted chain can be resumed from `a_k` by re-supplying the partial composed_plan's outputs as context. This is a caller responsibility, not implemented in the wrapper by default.

---

### Action Splitter Rules (from `action_splitter_task2Plan.md`)

| # | Rule |
|---|------|
| 1 | One task → N ordered actions, N ≥ 1 |
| 2 | Each action = ONE operation (atomicity) |
| 3 | Preserve execution order |
| 4 | Split on: "then", "and then", "after", "before", "finally", multiple sequential verbs |
| 5 | No over-splitting — single logical operations stay whole |
| 6 | No under-splitting — multiple operations never merged |
| 7 | Each action independently executable — in sequence, once prior action has completed and its outputs are available as inputs |
| 8 | Smallest required set of actions (minimality) |
| 9 | Hard cap: 5 actions per task |
| 10 | Already-atomic task → return single action |
| 11 | Simple, direct, imperative phrasing |
| 12 | No tool names or system internal references |
| 13 | Only actions implied by the task (no hallucination) |
| 14 | Dependent actions preserve implied data flow via description |
| 15 | Same input → same sequence (determinism) |
| 16 | Unclear task → best-effort minimal decomposition, never empty |

---

### as_task2plan Wrapper — Internal Design

**New module**: `src/task2plan/planning/as_task2plan.py`

```
AsSplitterSignature (DSPy — tiny, ChainOfThought)
  input:  user_task (str)
  output: actions (list[{id, description}])

AsSplitterAgent.run(user_task) → actions[]

ActionStepRunner:
  for action in actions:
    context = extract_segment_outputs(prev_dstt)   # propagate outputs
    dstt = task2plan_service.plan(action.description, context=context)
    validate(dstt)
    composed_plan.append(dstt)

  return composed_plan
```

---

### New Endpoint

```
POST /as_task2plan
```

**Request**:
```json
{
  "user_task": "Create file hello.txt, then read it",
  "context": null,
  "constraints": {}
}
```

**Response**:
```json
{
  "actions": [
    {
      "id": "a1",
      "description": "create file hello.txt",
      "abstract_dstt": { "segments": [...] },
      "meta": { "status": "ok" }
    },
    {
      "id": "a2",
      "description": "read file hello.txt",
      "abstract_dstt": { "segments": [...] },
      "meta": { "status": "ok" }
    }
  ],
  "composed_segments": [ ...all segments in order... ],
  "meta": {
    "action_count": 2,
    "status": "ok"
  }
}
```

`composed_segments` is the flattened, ordered list of all DSTT segments across all actions — the final composed plan.

---

### Worked Example — End to End

**Input**:
```json
{ "user_task": "Create file hello.txt, then read it" }
```

---

**Step 1 — Splitting agent**

Small prompt detects two sequential verbs and the signal word "then":

```json
{
  "actions": [
    { "id": "a1", "description": "create file hello.txt" },
    { "id": "a2", "description": "read file hello.txt" }
  ]
}
```

---

**Step 2 — planning_tx(a1)**

```
BEGIN planning_tx(a1)
  TaskRequest(
    task        = "create file hello.txt",
    context     = null,
    constraints = {}
  )
```

task2plan returns DSTT_1:

```json
{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "create_file",
          "inputs": ["filename", "content"],
          "outputs": ["file_path", "file_handle"],
          "output_type": { "file_path": "str", "file_handle": "file" },
          "complexityTime": "O(1)",
          "complexitySpace": "O(1)",
          "skill_required": ["programmer"],
          "resource_required": ["filesystem"]
        }
      ],
      "milestone": ["file_path"]
    }
  ]
}
```

Validation: milestone `["file_path"]` ⊆ outputs `["file_path", "file_handle"]` ✓
COMMIT → append DSTT_1 to composed_plan

**Context extracted for next step**:
```
available_outputs = { file_path: str, file_handle: file }
milestone_satisfied = [ file_path ]
```

---

**Step 3 — planning_tx(a2)**

```
BEGIN planning_tx(a2)
  TaskRequest(
    task    = "read file hello.txt",
    context = "file_path (str) and file_handle (file) are available
               from the prior step (create file hello.txt).
               milestone satisfied: file_path."
  )
```

task2plan sees `file_path` already in context → knows the file exists, uses it as input directly.

task2plan returns DSTT_2:

```json
{
  "segments": [
    {
      "transitions": [
        {
          "id": "t2",
          "tool": "read_file",
          "inputs": ["file_path"],
          "outputs": ["file_contents"],
          "output_type": { "file_contents": "str" },
          "complexityTime": "O(n)",
          "complexitySpace": "O(n)",
          "skill_required": ["programmer"],
          "resource_required": ["filesystem"]
        }
      ],
      "milestone": ["file_contents"]
    }
  ]
}
```

Validation: milestone `["file_contents"]` ⊆ outputs `["file_contents"]` ✓
No namespace collision: `file_contents` not in prior outputs ✓
COMMIT → append DSTT_2 to composed_plan

---

**Step 4 — Composed plan returned**

```json
{
  "actions": [
    {
      "id": "a1",
      "description": "create file hello.txt",
      "abstract_dstt": {
        "segments": [
          {
            "transitions": [
              {
                "id": "t1",
                "tool": "create_file",
                "inputs": ["filename", "content"],
                "outputs": ["file_path", "file_handle"],
                "output_type": { "file_path": "str", "file_handle": "file" },
                "complexityTime": "O(1)",
                "complexitySpace": "O(1)",
                "skill_required": ["programmer"],
                "resource_required": ["filesystem"]
              }
            ],
            "milestone": ["file_path"]
          }
        ]
      },
      "meta": { "status": "ok" }
    },
    {
      "id": "a2",
      "description": "read file hello.txt",
      "abstract_dstt": {
        "segments": [
          {
            "transitions": [
              {
                "id": "t2",
                "tool": "read_file",
                "inputs": ["file_path"],
                "outputs": ["file_contents"],
                "output_type": { "file_contents": "str" },
                "complexityTime": "O(n)",
                "complexitySpace": "O(n)",
                "skill_required": ["programmer"],
                "resource_required": ["filesystem"]
              }
            ],
            "milestone": ["file_contents"]
          }
        ]
      },
      "meta": { "status": "ok" }
    }
  ],
  "composed_segments": [
    {
      "transitions": [
        {
          "id": "t1", "tool": "create_file",
          "inputs": ["filename", "content"],
          "outputs": ["file_path", "file_handle"],
          "output_type": { "file_path": "str", "file_handle": "file" },
          "complexityTime": "O(1)", "complexitySpace": "O(1)",
          "skill_required": ["programmer"], "resource_required": ["filesystem"]
        }
      ],
      "milestone": ["file_path"]
    },
    {
      "transitions": [
        {
          "id": "t2", "tool": "read_file",
          "inputs": ["file_path"],
          "outputs": ["file_contents"],
          "output_type": { "file_contents": "str" },
          "complexityTime": "O(n)", "complexitySpace": "O(n)",
          "skill_required": ["programmer"], "resource_required": ["filesystem"]
        }
      ],
      "milestone": ["file_contents"]
    }
  ],
  "meta": { "action_count": 2, "status": "ok" }
}
```

---

**Why the current system fails this — and this wrapper fixes it**

Without as_task2plan, task2plan receives `"Create file hello.txt, then read it"` as a single task. The LLM either:
- Collapses both operations into one segment (ISS-011 / test 09 pattern) — `read_file` silently dropped
- Or generates two transitions in one segment but with context pollution — prior `file_path`/`file_handle` outputs in state cause the grounding stage to pick `create_file` again for the read step (ISS-015)

With as_task2plan:
- Each planning transaction sees exactly one atomic task
- `read_file` cannot be dropped — it is a separate mandatory planning call
- Context is explicit — `file_path` is passed in as a named input, not ambient state pollution
- Each DSTT is independently validated before the chain advances

---

### Impact on Existing Components

| Component | Change |
|-----------|--------|
| `POST /task2plan` | **No change** — still handles single atomic tasks |
| `PlannerService` | **No change** |
| `src/task2plan/planning/as_task2plan.py` | **New** — splitting agent + chained runner + validator |
| `POST /as_task2plan` endpoint | **New** — thin route delegating to `as_task2plan` module |
| `models.py` | **Extend** — `AsSplitRequest`, `AsSplitResponse`, `ActionPlanItem` |
| `dspy_module.py` | **Extend** — `AsSplitterSignature` (tiny, minimal) |
| `config.py` | **Extend** — `max_actions` setting (default: 5) |
| Training data | **New batches** — multi-step tasks with expected split + chained DSTT pairs |

---

### Constraints

**task2plan is frozen.**
- No changes to task2plan source, prompts, models, or tests without raising an issue and obtaining explicit approval.
- as_task2plan calls task2plan's existing `POST /task2plan` API only — no internal imports, no direct calls into PlannerService or backends.
- If a change to task2plan appears necessary, raise it as a separate issue before touching any code.

---

### Key Invariants

1. `POST /task2plan` is always the planner — `as_task2plan` never bypasses it
2. Single-action output from splitter is valid — task was already atomic, one task2plan call
3. Splitter never returns empty — unclear tasks get best-effort single action
4. Action descriptions must work as standalone `task` values in `TaskRequest` (no tool names, no leaked context)
5. Context propagation is additive — each step's outputs extend, not replace, prior context
6. Validation failure halts the chain and surfaces a partial plan with error status
7. Max 5 actions keeps composed plan tractable

---

### Open Challenges

#### C1 — Splitting granularity is ambiguous at the boundary

The splitter relies on signal words and multiple verbs. But many tasks sit at the boundary:
- `"Create a script that reads a file and prints it"` — is `reads + prints` two actions or one? The script is a single deliverable.
- `"Find and delete all .tmp files"` — the user likely means one operation; the splitter may split it.

Rules 5 (no over-splitting) and 6 (no under-splitting) conflict on these cases. The prompt alone is not sufficient to resolve them deterministically. **Requires labelled training examples at the boundary to tune the model.**

---

#### C2 — Splitter receives no context or constraints

The splitting prompt takes only `{task}`. If the user supplies context (e.g., `"the file already exists"`) or constraints (e.g., `"do not delete"`), the splitter is blind to them.

Consequences:
- Splitter may generate an action the context makes unnecessary (e.g., `create file` when file already exists)
- Constraints that eliminate whole steps are not applied at split time — they arrive at task2plan too late if an action was already generated

**Open question**: Should context and constraints be passed to the splitter? If yes, the prompt needs a `context` and `constraints` input slot. Risk: increases the splitter's responsibility beyond structural decomposition.

---

#### C3 — Context propagation carries names, not values

At planning time, outputs are abstract variable names (`file_path`, `file_contents`). There are no runtime values yet. The wrapper passes these names forward as context strings.

task2plan must correctly interpret `"file_path (str) is available from prior step"` and use `file_path` as a named input in the generated DSTT. This relies on the LLM correctly parsing the context and mapping the name into an input variable. If the LLM ignores the context or uses a different name (`filepath`, `path`), the data flow link breaks silently — the DSTT is structurally valid but the variable binding is wrong.

**Risk**: Silent name mismatch. The composed plan looks correct but `t2.inputs` does not reference `t1.outputs` by the same name. The executor cannot resolve the binding.

---

#### C4 — Namespace collision across actions

If two actions independently produce a variable with the same name (e.g., both produce `file_path` for different files), the context accumulates conflicting entries.

The architecture notes a namespace check but the resolution strategy is undefined:
- Prefix with step id (`a1_file_path`, `a2_file_path`)? — changes the name the LLM used, breaks references
- Fail the chain? — too strict for common cases
- Last-write-wins? — silently discards earlier value

**Needs a defined policy before implementation.**

---

#### C5 — `low_confidence` in an intermediate step silently degrades the chain

If planning_tx(a_k) returns `status: low_confidence`, the wrapper appends it and continues. But:
- The output variable names in a low_confidence DSTT may be unreliable
- The next step is given those unreliable names as context inputs
- The chain continues without surfacing the risk

**Risk**: Confidence degradation propagates silently. By the time the final plan is returned, several steps may have been planned against unreliable prior outputs with no indication of cascading risk.

**Proposal**: If any step returns `low_confidence`, the composed plan's top-level status should be `low_confidence`, not `ok`. The caller must be informed.

---

#### C6 — Resumability is undefined

When the chain halts at `a_k` (error or ambiguity), the caller receives a partial plan. To resume:
- They need to know which action failed
- They need to supply clarification or corrected context for `a_k`
- They need to re-enter at `a_k` without re-running `a_1..a_{k-1}`

There is no `/resume_as_task2plan` endpoint. The current design requires re-submitting the full task, which re-splits and re-plans from scratch — wasting the already-committed `a_1..a_{k-1}` planning work and risking a different split.

**Particularly acute for `status: ambiguous`**: the user provides clarification, but the wrapper doesn't know where to re-enter.

---

#### C7 — Hard cap of 5 actions: what happens at 6+?

If a valid task genuinely requires 6+ atomic steps (e.g., a multi-file pipeline), the splitter must either:
- Merge steps (violates atomicity — Rule 2)
- Truncate (produces an incomplete plan — the executor will fail partway through)
- Return 5 and silently drop the rest (worst case — no error surfaced)

**No policy is defined for this case.** The failure mode should be explicit: return an error with `"task_too_complex"` status and ask the caller to split the task manually or increase the cap.

---

#### C8 — Determinism is a soft invariant

Rule 15 requires same input → same sequence. But the splitter is an LLM. Even at temperature=0, minor prompt formatting changes, model version updates, or token boundary effects can produce different splits. This is not a hard guarantee.

**Impact**: Training data built on one model version may not generalise if the splitting model is swapped. The composed plan becomes non-reproducible across runs in edge cases.

---

#### C9 — Overlap between splitter and task2plan feasibility checker

task2plan already has a feasibility checker that detects ambiguous tasks and routes them to the ambiguity DSTT path. The splitter also implicitly makes a feasibility judgement (Rule 16: unclear task → best-effort decomposition).

If a task is ambiguous (e.g., `"fix the bug"`), the splitter returns a single action `"fix the bug"`, which then hits task2plan's ambiguity path and returns a `getOrAskContextAndConstraints` DSTT. This works — but means **two agents are independently making judgements about the same task's clarity**, with no coordination. Inconsistencies are possible.

---

#### C10 — Training data labelling is subjective at boundaries

The splitter needs annotated examples. Unlike task2plan (where the expected DSTT has clear structural rules), the correct split is often a judgement call:
- Is `"read and summarise the file"` one action or two?
- Is `"create directory and move files into it"` one or two?

Human annotators will disagree. Without clear boundary rules in the labelling guide, the training set will be inconsistent, and the model will learn mixed signals.

**Requires a labelling guide with boundary examples before batch_007 is authored.**
