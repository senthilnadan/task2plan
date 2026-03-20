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
          "input_type":{"meaningful_input_name" : "type_spec" },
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
          "input_type": {
            "root_path": "filesystem_path"
          },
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
          "input_type": {
            "program_spec": "natural_language_program_description"
          },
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







