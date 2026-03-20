# Repository Guidelines

## Project Structure & Module Organization
This repository is currently specification-first: [Readme.md](/Users/senthilnadanjothi/works/fship/task2plan/Readme.md) defines the `task2plan` microservice contract, behavior, and API requirements. Keep that file aligned with any implementation changes.

Read [to_do.md](/Users/senthilnadanjothi/works/fship/task2plan/to_do.md) during context initialization before making architectural changes. It tracks known high-risk deviations between the current implementation and the intended design.
Read [prompt_chain_spec.md](/Users/senthilnadanjothi/works/fship/task2plan/prompt_chain_spec.md) before changing DSPy prompt flow, formatter wiring, or ambiguity handling.

When adding code, use a small service-oriented layout:
- `src/task2plan/` for application code
- `src/task2plan/api/` for FastAPI routes and request/response models
- `src/task2plan/planning/` for DSPy signatures, modules, and model wiring
- `tests/` for API and plan-shape tests

Avoid mixing prompt logic, HTTP handlers, and config in one module.

## Development Method
Follow test-first development for all new behavior. Write the test before the implementation, keep the test focused on the contract being added, and do not start source changes until the proposed test has been reviewed and approved.

Prefer small, incremental changes: define the API shape or planner behavior, add or update the failing test, implement the minimum code to satisfy it, then refactor without weakening coverage.

## Build, Test, and Development Commands
- `make install` installs the project and dev dependencies into `.venv`
- `make run` runs the local FastAPI server
- `make test` runs the lean test suite
- `make lint` runs linting
- `make format` applies import and lint fixes

If you introduce a different toolchain, document it in [Readme.md](/Users/senthilnadanjothi/works/fship/task2plan/Readme.md) and keep commands scriptable.

## Coding Style & Naming Conventions
Use Python with 4-space indentation, type hints, and explicit Pydantic models for all API payloads. Prefer short, single-purpose modules. Use `snake_case` for files, functions, and variables; `PascalCase` for classes; and uppercase for environment variables such as `OPENAI_API_KEY`.

Keep plans abstract and schema-driven. Do not add executable actions, persistence, or side-effecting integrations.

## Testing Guidelines
Use `pytest` for all tests. Cover the required endpoints: `POST /task2plan`, `GET /health`, and `GET /version`. Add at least five sample task fixtures that verify JSON shape, `meta.status`, and failure handling for ambiguous input.

Name test files `test_<area>.py` and test cases `test_<behavior>`. Favor deterministic assertions on structure over brittle model-output exact matches. Tests should be reviewed before implementation begins, consistent with the development method above.

## Commit & Pull Request Guidelines
This workspace does not include Git history, so adopt a simple convention: use imperative commit subjects such as `Add health endpoint` or `Validate task payload schema`. Keep subjects under 72 characters.

Pull requests should include:
- a short problem/solution summary
- linked issue or task reference when available
- test evidence (`pytest`, lint output)
- sample request/response JSON for API changes

## Security & Configuration Tips
Never commit secrets. Read model credentials from environment variables only. Reject empty input, sanitize strings before logging, and avoid logging sensitive user context.
