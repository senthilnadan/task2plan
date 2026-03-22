# Issues

Track open problems, gaps, and deferred decisions.
Updated after each test run.

---

## Open — executor (this repo)

| # | Priority | Area     | Issue                                                                                                                          |
|---|----------|----------|--------------------------------------------------------------------------------------------------------------------------------|
| 1 | HIGH     | models   | `ExecutionResult` is a working contract defined in the absence of the DSTT runtime. Must be realigned when runtime publishes its official interface. |
| 2 | LOW      | subtask  | Subtask tool not implemented. test_16 skipped. Deferred.                                                                      |
| 3 | LOW      | asserter | `src/asserter.py` and training seeds exist as repair service artifacts. Not wired into executor — by design.                  |

---

## Open — transition2exec (log there)

| # | Priority | Status | Issue                                                                                                                      |
|---|----------|--------|-----------------------------------------------------------------------------------------------------------------------------|
| 1 | HIGH     | NOT DEPLOYED | Stage 2 malformed JSON for `run_shell_command` — `outputs` missing, spurious second transition. Pydantic validation rejects, returns `not_mappable`. Their ISS-008/009 report fixes applied internally but not yet visible in running service. Tests 06, 07, 15 still failing. |
| 2 | HIGH     | NOT DEPLOYED | ISS-003: Inputs absent from context — synthesize from task text. Prompt fix defined and seeded. Not yet reflected in running service. |
| 3 | HIGH     | CONTRACT CHANGE | Must emit `output_binding: {grounded_key: abstract_key}` on every `ExecutableTransition`. Binding maps grounded tool output keys → abstract transition output keys. Executor applies binding after dispatch so abstract output keys land in state and milestones resolve. If grounded key equals abstract key, binding may be omitted (identity). See `src/models.py ExecutableTransition.output_binding`. |

---

## Open — task2plan (log there)

| # | Priority | Tests     | Issue                                                                                                                      |
|---|----------|-----------|----------------------------------------------------------------------------------------------------------------------------|
| 1 | HIGH     | 09, 11, 12 | Multi-step tasks collapsed to single-step or first-step-only plans. Test 09: two `create_file` calls, no `read_file`. Test 11: `make_directory` ran, `create_file` silently dropped. Test 12: shell command ran, write to file never planned. |
| 2 | HIGH     | 04        | Adds unintended repeat step — `delete_file` ran twice. First call: `deleted=True`. Second call (file already gone): `deleted=False`. Final state shows `deleted=False`. Two separate segments generated for a single-step task. |
| 3 | MEDIUM   | 13        | Substitutes wrong tool — used `exists` instead of `read_file` for a read task. `exists` on a nonexistent file returns `{is_present: False}` with `status=completed`. Test expects `status=failed`. |

---

## Open — patch service (in training — log for sharing)

| # | Priority | Seed | Verdict   | Issue                                                                                                                                                 |
|---|----------|------|-----------|-------------------------------------------------------------------------------------------------------------------------------------------------------|
| 1 | HIGH     | P04  | not_mappable | `get_first` not selected for `derive_first_py_file_from_entries`. Model does not recognise "first" as a retrieval signal from a list. Training gap — add `get_first` labelled seed. |
| 2 | HIGH     | P09  | MISMATCH  | Multi-step step 1: asked for `filter_suffix` (to produce `py_files`) but model selected `count_list` instead. Model sees the output key name `py_files` and jumps to the counting tool. Stage 1 is using output key name rather than abstract tool name as primary signal. Fix: prompt clarification + labelled seed for filter→count chain. |
| 3 | HIGH     | P10  | not_mappable | `split_lines` not selected for `derive_entry_lines_from_stdout`. Model does not match "lines" in the output key to the split-lines tool. Training gap — add `split_lines` labelled seed. |

**Passing (9/12):** P01 `count_list`, P02 `cast_int`, P03 `cast_float`, P05 `split_lines` (direct), P06 `join_list`, P07 `cast_str`, P08 `filter_suffix`, P14 `run_shell_command` (size fallback), P15 `run_shell_command` (grep fallback).
**Skipped (3/12):** P11, P12, P13 — `not_resolvable` by design, no grounding to verify.

---

## Open — as_task2plan (design phase)

| ID | Priority | Area | Issue |
|----|----------|------|-------|
| C1 | HIGH | splitter / training | Splitting granularity ambiguous at boundary — Rules 5 and 6 (no over/under-split) conflict on cases like "find and delete" or "create a script that reads and prints". Signal words alone insufficient. Needs labelled boundary examples. |
| C2 | HIGH | splitter / context | Splitter blind to context and constraints — prompt receives only `{task}`. User-supplied context/constraints arrive at task2plan per-action too late if they affect which actions should be generated. |
| C3 | HIGH | context propagation | Context carries names not values — LLM must parse abstract variable names from a context string and use them verbatim as DSTT inputs. Name drift (`filepath` vs `file_path`) breaks executor binding silently. |
| C4 | HIGH | context propagation | Namespace collision policy undefined — two actions producing the same output variable name has no defined resolution (prefix by step id, fail, last-write-wins). Needs decision before implementation. |
| C5 | MEDIUM | chain integrity | `low_confidence` degrades silently — unreliable output names from a low_confidence step become context for the next step. Cascading risk not surfaced to caller. Proposal: promote composed plan status to `low_confidence` if any step returns it. |
| C6 | MEDIUM | resumability | Resumability undefined — on failure at a_k, no way to re-enter mid-chain. Re-submitting full task re-splits from scratch, risking a different split. Critical for `ambiguous` status where user provides clarification. |
| C7 | MEDIUM | splitter | No policy for tasks needing 6+ actions — hard cap is 5 but no defined error. Silent truncation or merge both corrupt the plan. Should return explicit `task_too_complex` error. |
| C8 | LOW | determinism | Determinism is soft — LLMs at temperature=0 not guaranteed to produce the same split across model versions. Rule 15 is aspirational, not a hard guarantee. |
| C9 | LOW | architecture | Duplicate feasibility judgement — splitter and task2plan feasibility checker both assess task clarity independently with no coordination. |
| C10 | LOW | training | Labelling is subjective at boundaries — batch_007 requires a labelling guide with boundary examples and two-annotator agreement before authoring. |

### C1 — Splitting granularity ambiguous at boundary

Rules 5/6 conflict on: `"find and delete all .tmp files"`, `"create a script that reads and prints"`, `"make directory and move files into it"`. Single-deliverable tie-breaking rule needed.
**Resolution**: Author boundary examples in batch_007 labelling guide. Tie-break: if both verbs produce a single deliverable, treat as one action.
**Status**: Open

### C2 — Splitter blind to context and constraints

Options: (1) pass context/constraints to splitter prompt, (2) post-filter splitter output before chain entry, (3) rely on task2plan to handle violations per-action.
**Status**: Open

### C3 — Context carries names not values

Structured context format (JSON list of `{name, type}`) instead of prose reduces name drift risk. Gives LLM a machine-readable binding list.
**Status**: Open

### C4 — Namespace collision policy undefined

Recommend: prefix output variable names with action id at propagation time (`a1_file_path`, `a3_file_path`), surface both in context with distinct keys.
**Status**: Open

### C5 — `low_confidence` degrades silently

Promote composed plan top-level status to `low_confidence` if any step returns it. Include which action triggered it in response meta.
**Status**: Open

### C6 — Resumability undefined

Options: (1) return `resume_token` encoding split + committed outputs, (2) accept re-split from scratch, (3) `POST /resume_as_task2plan` accepting partial plan + action index + clarification.
**Status**: Open

### C7 — No policy for 6+ action tasks

Return explicit error `status: task_too_complex` with message. Do not produce a partial or merged split silently.
**Status**: Open

### C8 — Determinism is soft

Pin splitter model version in config. Log model id and version in response meta. Accept determinism is version-scoped.
**Status**: Open

### C9 — Duplicate feasibility judgement

Accept as defence-in-depth. Ambiguous tasks that escape the splitter are caught by the feasibility checker. Monitor for inconsistencies in testing.
**Status**: Open (monitor)

### C10 — Labelling is subjective at boundaries

Require labelling guide with 10+ boundary examples and rationale before batch_007 is authored. Two-annotator agreement on boundary cases.
**Status**: Open — blocked on labelling guide

---

## Closed — executor

| # | Area    | Issue                                                                                  | Fixed in         |
|---|---------|----------------------------------------------------------------------------------------|------------------|
| 1 | tools   | `delete_file` raised on missing file instead of returning `deleted=false`              | `src/tools.py`   |
| 2 | tools   | `run_shell_command` crashed if `WORKING_DIRECTORY` in `.env` did not exist             | `src/tools.py`   |
| 3 | catalog | transition2exec rejected catalog entries — `signature` field missing or wrong type     | `src/catalog.py` |
| 4 | cli     | CLI aborted on `low_confidence` from task2plan — should only abort on `ambiguous`      | `src/cli.py`     |

---

## Test run history

| Date       | Passed | Failed | Skipped | Notes                                                                                        |
|------------|--------|--------|---------|----------------------------------------------------------------------------------------------|
| 2026-03-22 | 8      | 8      | 1       | First real integration run. 13 min. All failures traced to task2plan/transition2exec.        |
| 2026-03-22 | 8      | 8      | 1       | Second run (6 min 24 sec). No change in score. transition2exec fixes not yet deployed. Failure breakdown below. |
| 2026-03-22 | —      | —      | —       | Patch contract test: 9/12 pass (3 skip by design). P04 `get_first`, P09 multi-step order, P10 `split_lines` are training gaps. Logged for patch service team. |

### Second run failure breakdown

| Test | Root cause | Service   | Detail                                                                 |
|------|------------|-----------|------------------------------------------------------------------------|
| 04   | task2plan  | task2plan | Delete ran twice — two segments generated. State ends with `deleted=False`. |
| 06   | t2e deploy | transition2exec | `run_shell_command` not_mappable — ISS-008/009 fix not in running service. |
| 07   | t2e deploy | transition2exec | Same as 06.                                                           |
| 09   | task2plan  | task2plan | Multi-step collapsed — two `create_file` calls, no `read_file`. One segment. |
| 11   | task2plan  | task2plan | Second transition dropped — `make_directory` ran, `create_file` missing. |
| 12   | task2plan  | task2plan | Multi-step incomplete — shell command ran, write to file never planned. |
| 13   | task2plan  | task2plan | Wrong tool — `exists` used instead of `read_file`. Nonexistent file returns `completed` not `failed`. |
| 15   | t2e deploy | transition2exec | `exit 1` → not_mappable. Same root cause as 06/07.                   |
