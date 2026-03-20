# TODO

## High-Risk Deviation

The current planner implementation does **not** use DSPy `ProgramOfThought`, even though [Readme.md](/Users/senthilnadanjothi/works/fship/task2plan/Readme.md) defines that as part of the service behavior and setup contract.

Current state:
- `stub`, `ollama`, and `openai_compatible` backends call direct planner logic or chat-completion APIs
- no DSPy `Signature`
- no DSPy `Module`
- no `ProgramOfThought` orchestration layer

Why this is high risk:
- implementation deviates from the documented architecture
- reasoning flow is not enforced through the intended DSPy abstraction
- future tuning, optimization, and trainset integration will not match the current code path
- backend behavior may drift because reasoning is prompt-driven without the planned DSPy structure

## Ordered Checklist

### DSPy Alignment
- [ ] Introduce a DSPy `Signature` for `task, context, constraints -> abstract_dstt`.
- [ ] Keep the current DSPy `ChainOfThought` experiment stable while building the seed set.
- [ ] Revisit `ProgramOfThought` after the seed set is established and runtime/tooling support is clear.
- [ ] Route both `ollama` and `openai_compatible` backends through the DSPy planner module.
- [ ] Keep the API contract unchanged: only `abstract_dstt` and `meta`.
- [ ] Add focused tests to verify the DSPy-backed path remains schema-valid and provider-agnostic.

### Training Set Preparation
- [ ] Create a `training/` layout for curated examples and review notes.
- [ ] Add the first batch of 10 manually reviewable examples.
- [ ] Treat `task` as the only guaranteed input for the first planning pass.
- [ ] Define whether missing `context` and `constraints` should trigger a later follow-up call instead of being inferred.
- [ ] Define an approval flow so only curated examples enter the training set.
- [ ] Keep training examples separate from API and integration tests.
- [ ] Use the API to generate draft placeholder `expected_abstract_dstt` values for review.
- [ ] Treat API-based draft generation as bootstrap mode for building or extending the curated `ProgramOfThought` seed set.
- [ ] Externalize and tune the bootstrap prompt in `training/prompts/bootstrap_expected_abstract_dstt.md`.
- [ ] Standardize batch draft generation through `training/scripts/generate_batch_placeholders.py`.
- [ ] Replace placeholder `expected_abstract_dstt` values in `training/batches/batch_001_tasks.jsonl` with manually curated targets.
- [ ] Encode ambiguous training examples as non-empty DSTT plans using `getOrAskContextAndConstraints` and recursive `task2Plan`.

### Model Validation
- [ ] Keep `qwen2.5:7b` as the default Ollama integration target.
- [ ] Treat `qwen2.5:3b` as experimental until it satisfies the strict abstract DSTT contract.
- [ ] Add model evaluation notes for pass/fail behavior as more Ollama models are tested.
- [ ] Add a post-generation repair/validation step to enforce `milestone ⊆ transition.outputs` before returning API output.
- [ ] Re-test and fix known milestone/output drift cases from random E2E sampling:
  `batch_003_task_04`, `batch_003_task_09`, `batch_002_task_09`.

### Documentation
- [ ] Update [Readme.md](/Users/senthilnadanjothi/works/fship/task2plan/Readme.md) with local backend setup and integration-test commands.
- [ ] Document the intended DSPy architecture once the implementation is in place.

### Repository Hygiene
- [ ] Commit the recent backend abstraction, prompt fix, integration tests, and TODO updates.
