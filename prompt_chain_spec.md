# Prompt Chain Spec

## Purpose
This file defines the intended prompt-chain wiring for `task2plan`. Use it as the source of truth before changing DSPy prompt flow.

## Direct Path
Use this path only when feasibility returns `feasible`.

Steps:
1. Run `feasibility_checker`.
2. If feasible, run the direct process step.
3. Pass the direct process output into the direct formatter.
4. The direct formatter must be anchored by [task2Plan_prompt_spec.md](/Users/senthilnadanjothi/works/fship/task2plan/task2Plan_prompt_spec.md) as the primary instruction source.

Direct formatter input fields:
- `task`
- `context`
- `constraints`
- `process_clue_for_generating_abstract_dstt`
- `DIRECT_FORMAT_INSTRUCTIONS`

Direct formatter output:
- `abstract_dstt_json`

Rules:
- The direct process step must produce an abstract planning clue, not code, routes, endpoint specs, or implementation tables.
- The direct formatter must output abstract DSTT only.

## Ambiguity Path
Use this path only when feasibility returns `needs_clarification`.

Steps:
1. Run `feasibility_checker`.
2. Read `ambiguities_to_resolve` and `clarification_questions`.
3. Materialize the React-loop DSTT directly from a deterministic template.
4. Return `meta.status = "ambiguous"`.

Ambiguity template rules:
- First transition: `getOrAskContextAndConstraints`
- Second transition: `task2Plan`
- Inputs in the first transition should be materialized from the ambiguity and question artifacts.
- The ambiguity path must not use an LLM formatter.
- The ambiguity path must not use an ambiguity process prompt.
- After `needs_clarification`, do not call any additional prompt stage for DSTT generation.
- Feasibility is the only LLM step in the ambiguity path.

## Anti-Patterns
Do not do the following:
- feed the feasible formatter a process clue that already solves the task directly
- let the ambiguity path depend on formatter creativity
- let the ambiguity path depend on any prompt call after feasibility
- change prompt wiring without updating this spec
- use prompt summaries when the prompt spec file should be passed directly

## Review Rule
If prompt wiring changes, update this file in the same change.
