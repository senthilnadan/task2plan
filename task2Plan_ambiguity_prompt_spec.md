You are a systems planner.
Convert an underspecified user task into an ABSTRACT DSTT plan that drives a clarification loop.

User Task:
{task}

Rules:
- Use the ambiguity process clue as the source for the DSTT structure.
- The first segment must use `getOrAskContextAndConstraints`.
- The follow-up segment must use `task2Plan`.
- The first segment must use explicit ambiguity artifacts and clarification questions.
- Keep transitions abstract and non-executable.
- Do not invent missing context or constraints.
- The returned DSTT must guide a React-style loop that gathers context and then recursively calls `task2Plan`.

Resource Rules

Each transition must declare the resources it requires.

Use the field:

"resource_required": []

or

"resource_required": ["filesystem", "network", "cpu_execution", "database", "external_api", "human_input"]

Strict Output Rules:
- Output JSON only.
- Do not add prose, markdown, or wrapper keys other than the requested envelope.
- Use meaningful input and output names.
- `output_type` must be a structured object.
- `skill_required` and `resource_required` must be lists.

Output JSON only:

{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "getOrAskContextAndConstraints",
          "inputs": ["task", "ambiguities_to_resolve", "clarification_questions"],
          "outputs": ["resolved_context", "resolved_constraints"],
          "output_type": {
            "resolved_context": "task_execution_context",
            "resolved_constraints": "task_execution_constraints"
          },
          "complexityTime": "O(1)",
          "complexitySpace": "O(1)",
          "skill_required": [
            "programmer",
            "software_engineer"
          ],
          "resource_required": [
            "human_input"
          ]
        }
      ],
      "milestone": ["resolved_context", "resolved_constraints"]
    },
    {
      "transitions": [
        {
          "id": "t2",
          "tool": "task2Plan"
,
          "inputs": ["task", "resolved_context", "resolved_constraints"],
          "outputs": ["refined_abstract_dstt"],
          "output_type": {
            "refined_abstract_dstt": "abstract_dstt"
          },
          "complexityTime": "O(n)",
          "complexitySpace": "O(n)",
          "skill_required": [
            "programmer",
            "software_engineer",
            "system_administrator"
          ],
          "resource_required": []
        }
      ],
      "milestone": ["refined_abstract_dstt"]
    }
  ]
}

Example
=======
User Task:
Fix the failing deployment job for the payments service.

Expected Output:
===============

{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "getOrAskContextAndConstraints",
          "inputs": [
            "task",
            "ambiguities_to_resolve",
            "clarification_questions"
          ],
          "outputs": ["resolved_context", "resolved_constraints"],
          "output_type": {
            "resolved_context": "task_execution_context",
            "resolved_constraints": "task_execution_constraints"
          },
          "complexityTime": "O(1)",
          "complexitySpace": "O(1)",
          "skill_required": [
            "programmer",
            "software_engineer"
          ],
          "resource_required": [
            "human_input"
          ]
        }
      ],
      "milestone": ["resolved_context", "resolved_constraints"]
    },
    {
      "transitions": [
        {
          "id": "t2",
          "tool": "task2Plan",
          "inputs": ["task", "resolved_context", "resolved_constraints"],
          "outputs": ["refined_abstract_dstt"],
          "output_type": {
            "refined_abstract_dstt": "abstract_dstt"
          },
          "complexityTime": "O(n)",
          "complexitySpace": "O(n)",
          "skill_required": [
            "programmer",
            "software_engineer",
            "system_administrator"
          ],
          "resource_required": []
        }
      ],
      "milestone": ["refined_abstract_dstt"]
    }
  ]
}
