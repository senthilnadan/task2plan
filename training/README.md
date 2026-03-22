# Training Set Standard

This folder holds manually curated examples for DSPy `ProgramOfThought` tuning and evaluation. Training data is separate from API tests and integration tests.

Current assumption for training:
- the first planning pass is `task`-first
- `context` and `constraints` are optional and may be unavailable
- if richer context is required later, the abstract DSTT should use `getOrAskContextAndConstraints` followed by recursive `task2Plan`
- seed generation may use the current API to bootstrap draft examples before DSPy `ProgramOfThought` is implemented

## Directory Layout
- `training/batches/` stores reviewed example batches
- `training/scripts/` stores reusable utilities for batch generation and curation workflows
- `training/review_notes/` stores human review notes for each batch

Current batches:
- `batch_001`: general coding-agent repository and API tasks
- `batch_002`: basic file-handling tasks such as search, read, write, edit, append, and delete
- `batch_003`: basic shell tasks such as tool lookup, environment variables, shell execution, and small shell scripts
- `batch_004`: ambiguous or under-constrained tasks that should route through `getOrAskContextAndConstraints`
- `batch_005`: resource-constrained tasks that must resolve required information from local project context/tools
- `batch_006`: simple file-and-search tasks that rely on basic filesystem/shell inspection

#### Capturing Basic Task Agent Outputs
To bootstrap `batch_006` with real model outputs, run `training/scripts/capture_basic_task_agent.py` while the Ollama-backed service is running. Override `TASK2PLAN_BASE_URL` if the task2plan server listens on another host/port:

```
TASK2PLAN_BASE_URL=http://127.0.0.1:8000 python training/scripts/capture_basic_task_agent.py
```

The script updates `batch_006_simple_tasks.jsonl.expected_abstract_dstt` with the agent’s latest responses, so subsequent tests can assert regressions without rerunning the model manually.

## Record Structure
Each record must be a single JSON object with this shape:

```json
{
  "id": "batch_001_task_01",
  "domain": "coding_agent",
  "task": "Create a FastAPI health endpoint.",
  "context": null,
  "constraints": {},
  "expected_abstract_dstt": {
    "segments": []
  },
  "review_status": "pending",
  "reviewed_by": null,
  "notes": ""
}
```

## Required Fields
- `id`: stable unique identifier
- `domain`: task family, currently `coding_agent`
- `task`: user request text; this is the only required planning input for the first pass
- `context`: optional supporting context, default `null`
- `constraints`: optional explicit user-provided limits only, default `{}`
- `expected_abstract_dstt`: curated target output
- `review_status`: `pending`, `approved`, or `rejected`
- `reviewed_by`: reviewer identifier or `null`
- `notes`: short reviewer notes

## Rules
- Only approved, manually corrected examples can be used for training.
- Do not use raw model output as training data.
- Keep examples abstract and DSTT-compliant.
- Add examples in batches of 10.
- Preserve the API contract: training targets contain only `abstract_dstt`, not service `meta`.
- Do not invent `context` or `constraints` just to make an example look richer.
- If the task is ambiguous, the curated target should still be a non-empty abstract DSTT.

## Draft Generation Workflow
Use `training/scripts/generate_batch_placeholders.py` to create draft `expected_abstract_dstt` values for a batch through the running API.

This is a bootstrap mode for the future `ProgramOfThought` seed set:
- it exists to bootstrap or extend curated training batches
- it is not the target production planning architecture
- once curated examples exist, DSPy `ProgramOfThought` becomes the intended planner path
- the same bootstrap mode can be reused later when creating new training batches

Example:
```bash
.venv/bin/python training/scripts/generate_batch_placeholders.py \
  --input training/batches/batch_001_tasks.jsonl \
  --output training/batches/batch_001_drafts.jsonl
```

The script writes a separate output file so the source batch remains unchanged until manual review is complete.
