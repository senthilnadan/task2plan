# System: task2plan Microservice

1. Purpose:
   Convert a user task into an abstract DSTT-compatible plan (non-executable).

2. Nature:
   Stateless, external reasoning service; pluggable model backend.

3. Input (POST /task2plan):
   { "task": string, "context"?: string, "constraints"?: object }

4. Output:
   {
     "abstract_dstt": { "segments": [...] },
     "meta": {
       "status": "ok|ambiguous|low_confidence|error",
       "model": string,
       "version": string,
       "detail"?: string
     }
   }

5. Output Definition:
   `abstract_dstt` is abstract only (NOT executable, NOT validated). `meta` indicates whether the abstraction is usable, ambiguous, low confidence, or failed. The service must always return a valid non-empty abstract DSTT unless an internal error prevents plan construction.

6. Behavior:
   Use DSPy ProgramOfThought to generate structured reasoning → abstract DSTT JSON.

7. Reasoning Steps (strict):
   intent → inputs/outputs → constraints → operations → transitions → finalize JSON.

8. Constraints:
   - no assumptions beyond input
   - minimal transitions
   - strict JSON schema
   - abstract transitions only
   - if missing context or constraints block planning, represent that need explicitly in the abstract DSTT

9. Failure Handling:
   For ambiguity, return a non-empty `abstract_dstt` that includes:
   - a `getOrAskContextAndConstraints` transition to obtain missing information
   - a recursive `task2Plan` transition that re-invokes planning with the original task plus acquired context and constraints
   - `meta.status="ambiguous"`

   For internal failures, return `meta.status="error"` with valid JSON.

10. Model Binding:
    Model selected via env/config (e.g., OPENAI_API_KEY, model name).

11. DSPy Setup:
    - define Signature(task → abstract_dstt)
    - implement Module using ProgramOfThought
    - optional optimizer (BootstrapFewShot)

12. Trainset:
    - format: dspy.Example(task, abstract_dstt)
    - source: validated + corrected abstract DSTT outputs only
    - no raw outputs allowed

13. API Endpoints:
    POST /task2plan
    GET /health
    GET /version

14. FastAPI Requirements:
    - async endpoint
    - request validation via Pydantic
    - JSON response only

15. Execution Rules:
    - no side effects
    - no persistence
    - no external tool calls

16. Determinism:
    Not guaranteed; output is heuristic.

17. Logging:
    Log task, model, latency, `meta.status` (no sensitive data).

18. Versioning:
    Include model + prompt strategy version in `meta`.

19. Integration Contract:
    Caller MUST validate `abstract_dstt` before use and interpret `meta` before acting on the output. If `meta.status="ambiguous"`, the caller should execute the clarification transitions, gather the required context and constraints, and call `task2plan` again recursively.

20. Non-Responsibilities:
    No validation, execution, or correctness guarantees.

21. Security:
    Reject empty/invalid input; sanitize strings.

22. Performance:
    Support async concurrency (thread pool / asyncify DSPy).

23. Extensibility:
    Allow multiple model backends via config.

24. Replaceability:
    Service must run independently of DSTT system.

25. Testing:
    Provide 5 sample tasks with expected abstract DSTT JSON structure.

26. Deployment:
    Run via uvicorn; container-ready.

27. Health Check:
    /health returns { status: "ok" }

28. Version Endpoint:
    /version returns service + model version.

29. Error Handling:
    Return HTTP 500 for internal errors; structured JSON error.

30. Output Guarantee:
    Always return valid JSON (even on failure). Ambiguous results should still return a valid non-empty abstract DSTT.
