# Bootstrap Prompt For Placeholder `expected_abstract_dstt`

Use this prompt when generating an initial placeholder `expected_abstract_dstt` for a training example. The output is only a draft for manual curation.

## Goal
Generate a reasonable abstract DSTT from a task-first input so a reviewer can refine and approve it.

This prompt is a bootstrap mechanism for building the initial curated `ProgramOfThought` seed set. It is not the target production planning architecture.

## Instructions
You are generating a draft `expected_abstract_dstt` for a `task2plan` training example.

Return JSON only.

Requirements:
- output only the `abstract_dstt` object
- do not include `meta`
- follow the abstract DSTT structure defined in `abstractdstt.md`
- keep transitions abstract and non-executable
- do not invent context or constraints that were not provided
- if the task cannot proceed without more information, return a non-empty abstract DSTT using:
  - `getOrAskContextAndConstraints`
  - `task2Plan`
- keep the number of transitions minimal
- prefer meaningful artifact names

## Input Template
Task: {{task}}
Context: {{context}}
Constraints: {{constraints}}

## Output Shape
```json
{
  "segments": [
    {
      "transitions": [],
      "milestone": []
    }
  ]
}
```

## Example
Input:
- Task: Count the number of PDF files and image files in a directory.
- Context: The root directory is already known by the caller.
- Constraints: {"filesystem_scope":"single root path"}

Output:
```json
{
  "segments": [
    {
      "transitions": [
        {
          "id": "t1",
          "tool": "count_files_by_extension",
          "inputs": [
            "root_path"
          ],
          "input_type": {
            "root_path": "filesystem_path"
          },
          "outputs": [
            "extension_counts"
          ],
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
          "resource_required": [
            "filesystem"
          ]
        }
      ],
      "milestone": [
        "extension_counts"
      ]
    }
  ]
}
```

## Review Note
This prompt is for draft generation only. The resulting `expected_abstract_dstt` must be manually curated before it can be used in training.
