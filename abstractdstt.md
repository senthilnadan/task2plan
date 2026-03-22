## Structure
   =========
{
  "segments":[
    {
      "transitions":[
        {
          "id":"t1",
          "tool":"task_specific_abstract_tool",
          "inputs":["meaningful_input_name"],
          "outputs":["meaningful_output_name"],
          "output_type": {"meaningful_output_name": "type_spec"},
          "complexityTime":"O(n)",
          "complexitySpace":"O(n)",
          "skill_required":["programmer","software_engineer","system_administrator"],
          "resource_required":[],
        }
      ],
      "milestone":["result"]
    }
  ]
}

Definitions
===========

Definitions
Segment
A boundary of execution. Transitions inside a segment execute sequentially.

Transition
A tool invocation.

Milestone
The set of artifact names that must exist in state at segment completion.
Only milestone artifacts are carried forward.

Special Planning Tools
======================

The planner may use the following abstract tools when the task cannot proceed without more information:

`getOrAskContextAndConstraints`
- obtains or requests missing context and constraints required to continue planning

`task2Plan`
- recursively invokes the planning service with the original task plus any newly obtained context and constraints


## Examples

Example 1
=======
User Task:
Count the number of PDF files and image files in a directory.

Expected Output:
===============

{
  "segments":[
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "count_files_by_extension",
          "inputs": ["root_path"],
          "outputs": ["extension_counts"],
          "output_type": {
            "extension_counts": "map<string,int>"
          },
          "complexityTime": "O(n)",
          "complexitySpace": "O(k)",
          "skill_required": [
            "programmer",
            "software_engineer",
            "system_administrator",
            "data_engineer"
          ],
          "resource_required":["filesystem"]
        }
      ],
      "milestone": ["extension_counts"]
    }
  ]
}

Example 2
=========
User Task:
Create Python code that prints hello world.

Expected Output:
===============

{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "generate_python_script",
          "inputs": ["program_spec"],
          "outputs": ["python_code"],
          "output_type": {
            "python_code": "python_source_code"
          },
          "complexityTime": "O(n)",
          "complexitySpace": "O(n)",
          "skill_required": [
            "programmer",
            "software_engineer",
            "python_developer"
          ],
          "resource_required":[]
        }
      ],
      "milestone": ["python_code"]
    }
  ]
}

Example 3
=========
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
          "inputs": ["task"],
          "outputs": ["context", "constraints"],
          "output_type": {
            "context": "task_execution_context",
            "constraints": "task_execution_constraints"
          },
          "complexityTime": "O(1)",
          "complexitySpace": "O(1)",
          "skill_required": [
            "programmer",
            "software_engineer"
          ],
          "resource_required": []
        }
      ],
      "milestone": ["context", "constraints"]
    },
    {
      "transitions": [
        {
          "id": "t2",
          "tool": "task2Plan",
          "inputs": ["task", "context", "constraints"],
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

#Architects Reference prompt 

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
    {
      "id": "a1",
      "description": "<single action>"
    }
  ]
}





