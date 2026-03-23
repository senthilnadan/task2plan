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
| ISS-AT-002 | HIGH | splitter | create-then-append-twice collapses — colon-list + `then` produces 2 actions instead of 3; `create` merged with first append, second append split correctly. task2plan receives conflated action and cannot produce the right sequence. |
| ISS-AT-003 | HIGH | splitter | "and write its stdout to" not recognised as a split signal — data-flow "and" treated same as sequential "and". Both LLM (qwen2.5:3b) and rule-based splitter return 1 action. Shell-then-write tasks collapse to a single transition. Related to C1 (boundary ambiguity). |
| ISS-AT-004 | HIGH | splitter / model | "then" signal ignored by qwen2.5:3b — LLM splitter returns 1 action for make_directory-then-create_file despite explicit "then". Rule-based splitter handles it correctly (2 actions). 3b model is too weak to reliably follow the splitting spec. |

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

### ISS-AT-002 — create-then-append-twice collapses to wrong sequence

**Priority**: HIGH
**Area**: splitter
**Source**: issues_external.md / test_10_create_and_append_twice

**Task**: `Create /tmp/log.txt, append "line1", then append "line2"`

**Expected split**:
```
a1: Create /tmp/log.txt
a2: Append "line1" to /tmp/log.txt
a3: Append "line2" to /tmp/log.txt
```

**Actual split (LLM — qwen2.5:3b)**: 1 action — entire task unsplit.
**Actual split (StubSplitter fallback)**: 2 actions — `create + append(line1)` merged as a1; `append(line2)` as a2.

**Root cause**: The colon-list path splits only on the `then` signal, not on the comma-separated list before it. The `create` step and the first `append` are merged into a single action. qwen2.5:3b does not split at all.

**Impact**: task2plan receives a conflated action; cannot produce a correct 3-transition sequence. Append runs multiple times producing corrupted output (`line2line2line2`).

**Resolution needed**: Splitter must treat comma-separated items after a colon as independent actions even when followed by a `then`-delimited tail. Alternatively, author labelled examples for this pattern in batch_007.

**Status**: Open

---

### ISS-AT-003 — data-flow "and" not recognised as a split signal

**Priority**: HIGH
**Area**: splitter
**Source**: issues_external.md / test_12_shell_stdout_to_file
**Related**: C1 (boundary ambiguity)

**Task**: `Run the command 'echo hello_from_shell' and write its stdout to /tmp/out.txt`

**Expected split**:
```
a1: Run the command 'echo hello_from_shell'
a2: Write the command stdout to /tmp/out.txt
```

**Actual split (LLM — qwen2.5:3b)**: 1 action — entire task unsplit.
**Actual split (StubSplitter fallback)**: 1 action — "and write its stdout to" is not in the signal-word list.

**Root cause**: "and" in this context is a data-flow connector ("run X and pipe its output to Y"), not a sequential step marker ("do X and then do Y"). The splitter has no rule for data-flow "and". Both the LLM and the rule-based path fail identically.

**Impact**: task2plan receives a single merged action; no write transition is planned; the file is never created; `status=failed`.

**Resolution needed**: Define a tie-breaking rule for data-flow "and": if the second verb operates on an output of the first verb (stdout, result, return value), treat as two sequential actions. Requires labelled boundary examples in batch_007.

**Status**: Open

---

### ISS-AT-004 — qwen2.5:3b ignores explicit "then" signal

**Priority**: HIGH
**Area**: splitter / model
**Source**: issues_external.md / test_11_make_dir_then_create_file

**Task**: `Create the directory /tmp/newdir then create the file /tmp/newdir/file.txt with content 'hi'`

**Expected split**:
```
a1: Create the directory /tmp/newdir
a2: Create the file /tmp/newdir/file.txt with content 'hi'
```

**Actual split (LLM — qwen2.5:3b)**: 1 action — "then" ignored.
**Actual split (StubSplitter fallback)**: 2 actions — correct.

**Root cause**: qwen2.5:3b does not reliably follow the splitting spec when the task contains a long path in the second verb. The rule-based splitter handles "then" correctly; the LLM does not.

**Additional concern (from review)**: Even when the split is correct, the a2 plan must reference `directory_path` from a1's milestone output as an input. If task2plan treats them as independent with no shared state key, the milestone boundary will not gate correctly. This needs verification once the split is fixed.

**Impact**: task2plan receives a single merged action; directory-then-file tasks fail.

**Resolution needed**: Short-term — fall back to StubSplitter when LLM returns a single action for a task containing an explicit "then". Long-term — fine-tune or replace 3b model for splitting.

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
