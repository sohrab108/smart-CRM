# Smart CRM

## Required project context and maintenance

- At the start of every task in this repository, read both `PROJECT_GRAPH.md` and `PROJECT_GUIDE.md` before inspecting implementation files or larger documentation. Use their module pointers and focused searches to limit context without sacrificing correctness. Read only the relevant portions of `docs/MASTER_SPEC.md`, `docs/FEATURE_MATRIX.md`, `docs/PROGRESS.md` and other references when needed. Source code and actual test results remain authoritative.
- After each change, review both references for affected files, relationships, behavior, runtime, integration, or verification facts. Update any affected sections in the same change; leave accurate material alone. Keep the references concise and free of private credentials or customer data. Every agent working in this repo follows this workflow.

## Token-efficient work (always apply)

- Treat the guide and graph as the maintained summary of previous CRM work. Reuse verified facts; do not reconstruct the chat history or repeatedly scan the entire repository. Re-read a source section only when the current request requires it, evidence has changed, or accuracy requires confirmation.
- Match investigation to scope. For a simple question or operational action, use the smallest read-only check that establishes the answer. For code changes, inspect affected functions, call sites, and relevant tests first; widen only when dependencies, uncertainty, security, or regressions justify it.
- Use `rg` with specific paths/patterns, bounded line ranges, and narrowly scoped output. Batch independent short checks; avoid dumping complete files, large logs, generated files, caches, virtual environments, databases, or raw provider payloads. Never print secrets.
- Prefer focused tests for small isolated changes, using existing tests when adequate. Run the full suite for cross-cutting changes, high-risk behavior, migrations, or release verification; do not trade correctness, security, or coverage of affected paths for token savings. Avoid rerunning successful checks unless relevant code or state changed.
- Keep progress and final responses concise in Persian by default; give precise results, relevant limitations, and next actions. Expand when the user requests detail or complexity warrants it. Do not duplicate long source excerpts or previous explanations.

## Core safeguards

The project is a modular FastAPI and PostgreSQL application with a same-origin browser client and a separate durable-job worker. SQL migrations are append-only. Every tenant operation uses a transaction-scoped tenant setting and a restricted PostgreSQL role. Verify membership before applying a merchant tenant scope. Keep public chat operations separate and bind them to a per-visitor capability. Never put secrets, provider payloads, or customer messages in application logs.

For code changes, run relevant `pytest` tests, compile changed Python modules, and syntax-check changed JavaScript. For broader or high-risk changes run `python -m pytest -q`, `python -m compileall crm`, and `node --check crm/static/app.js`. Run database integration tests against a disposable migrated PostgreSQL database. Update the feature matrix and test report with actual results when affected. Only use synthetic data in isolated tests.
