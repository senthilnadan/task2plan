# Review Comments — issues_external.md
# Filed to: task2plan team (abstract_dstt owners)
# Date: 2026-03-23

These comments review the field operations issues report against the known
architecture before routing to the task2plan team. Several issues require
clarification or reassignment before action is taken.

---

## ISS-AT-001 — Wrong tool selected for read task

**Review verdict: MISATTRIBUTED — reassign to transition2exec**

`as_task2plan` produces abstract tool names. Abstract tool names are by design
not grounded — two programmers describing "read a file" may produce different
abstract names and both are correct. The responsibility for selecting the right
concrete tool (`read_file` vs `exists`) belongs entirely to `transition2exec`,
which holds the grounded tool catalog.

The field ops report attributes this to `as_task2plan` because the wrong
concrete tool was executed. That is a grounding decision — it happens in
`transition2exec`, not in the planner.

**Action for task2plan team:** None. This issue does not belong to you.

**Action for transition2exec team:** When an abstract tool signals a read
operation (by name, output key, or output type), ground it to `read_file`,
not `exists`. These are semantically distinct tools. `exists` never fails;
`read_file` fails on missing files. The distinction is critical for callers
who depend on `status=failed` as a signal.

---

## ISS-AT-002 — Wrong sequence for create-then-append task

**Review verdict: NEEDS INVESTIGATION — Action Splitter may be the root cause**

Before task2plan receives this task, the Action Splitter should decompose:

```
"Create log.txt, append 'line1', then append 'line2'"
```

into three atomic actions:

```
a1: Create log.txt
a2: Append 'line1' to log.txt
a3: Append 'line2' to log.txt
```

If the Action Splitter merged the two appends into one action, or failed to
include the create step, task2plan receives a malformed input and cannot be
held responsible for the wrong sequence.

**Action for task2plan team:** Provide the Action Splitter output for this
task before accepting this issue. If the splitter produced three correct atomic
actions and task2plan still collapsed or misordered them, then this is your
issue. If the splitter produced fewer or wrong actions, route to the splitter.

**What to look for:** Did task2plan receive three separate actions? Did it
produce three transitions — one per action? If yes to both and the sequence
is still wrong, the issue is yours.

---

## ISS-AT-003 — Multi-step task incomplete: shell output not written to file

**Review verdict: NEEDS INVESTIGATION — Action Splitter may be the root cause**

The task:
```
"Run the command 'echo hello_from_shell' and write its stdout to /tmp/.../out.txt"
```

should be split into two atomic actions by the Action Splitter:
```
a1: Run the command 'echo hello_from_shell'
a2: Write the command stdout to /tmp/.../out.txt
```

If the splitter did not split on "and write its stdout to", task2plan received
a single merged action and could not be expected to produce two transitions.

**Action for task2plan team:** Provide the Action Splitter output for this task.
If two actions arrived and only one transition was planned, this is your issue.
If one merged action arrived, route to the splitter.

**Additional note:** The Action Splitter spec (rule 8) lists "and" as a
splitting signal — but "and write" in this context is ambiguous. It could be
a data flow connector, not a sequential step marker. The splitter may need
a refinement to distinguish "and then do X" from "and put the result in X."

---

## ISS-AT-004 — Multi-step task incomplete: make_directory then create_file

**Review verdict: NEEDS INVESTIGATION — Action Splitter may be the root cause**

The task:
```
"Create the directory /tmp/.../newdir then create the file /tmp/.../newdir/file.txt with content 'hi'"
```

"then" is an explicit splitting signal (Action Splitter spec, rule 8). The
splitter should produce:
```
a1: Create the directory /tmp/.../newdir
a2: Create the file /tmp/.../newdir/file.txt with content 'hi'
```

If the splitter produced both actions correctly and task2plan still dropped
the second transition, this is a task2plan issue.

However — there is a possible data flow concern. The file creation in a2
depends on the directory created in a1. The abstract DSTT for a2 must reference
an output key from a1 as an input. If task2plan treats a1 and a2 as independent
(no data dependency between them), the milestone between them may not gate
correctly.

**Action for task2plan team:** Provide the Action Splitter output. If two
actions arrived, confirm that the abstract DSTT for a2 includes the directory
path as an input key that threads from a1's output. If the two transitions
are planned as independent with no shared state key, the milestone boundary
will not work correctly.

---

## ISS-AT-005 — Count python files: wrong tool selected

**Review verdict: VALID — task2plan issue, but abstract tool naming is the lever**

This is a single atomic task — no splitting concern. The task:
```
"Count all Python files in /tmp/.../test_dir"
```

The abstract DSTT produced should signal a shell execution operation, not a
directory listing. The abstract tool name and output type matter here.

If the abstract tool is named something like `list_directory_contents` or
`enumerate_files`, transition2exec may reasonably ground it to `list_directory`
— a non-shell tool. If the abstract tool is named something like
`count_files_by_shell` or `run_file_count_command`, transition2exec is guided
toward `run_shell_command`.

**Action for task2plan team:** For tasks that imply shell execution (counting,
filtering, searching by content), the abstract tool name and output type should
signal shell execution intent. The abstract DSTT does not reference concrete
tools — but it can carry semantic signal through naming and `resource_required`.

Specifically: ensure that `resource_required` includes `"shell"` or
`"run_shell_command"` for tasks that require shell execution. This gives
transition2exec the signal it needs to ground correctly without the planner
having to know about concrete tools.

---

## Summary for task2plan team

| Issue | Verdict | Action |
|-------|---------|--------|
| ISS-AT-001 | Misattributed — belongs to transition2exec | No action |
| ISS-AT-002 | Needs Action Splitter output first | Provide splitter output |
| ISS-AT-003 | Needs Action Splitter output first | Provide splitter output |
| ISS-AT-004 | Needs Action Splitter output first — data flow concern | Provide splitter output + check state threading |
| ISS-AT-005 | Valid — use `resource_required` to signal shell intent | Update abstract tool generation |

**Key ask:** For issues AT-002, AT-003, AT-004 — provide the Action Splitter
output for each failing task before accepting the issues. The boundary between
the splitter and the planner must be established to avoid misrouting fixes.
