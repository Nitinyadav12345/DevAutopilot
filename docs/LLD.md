# Low-Level Design
Version 0.1

## Modules
| Module | Responsibility |
|---|---|
| accounts | OAuth, sessions, memberships |
| repositories | GitHub installations, metadata, pinned snapshots |
| issues | Issue import and immutable snapshots |
| runs | State machine, events, budgets, cancellation |
| ai_engine | Graph nodes, structured model output, retrieval |
| sandbox | Runner client, job validation, artifact collection |
| approvals | Exact-diff approval and invalidation |
| publication | Branch/commit/PR creation and reconciliation |
| audit | Append-only audit events |

## Run lifecycle
QUEUED → INDEXING → INVESTIGATING → PLANNING → REPRODUCING → PATCHING → VERIFYING → REVIEWING → AWAITING_APPROVAL → PUBLISHING → COMPLETED. VERIFYING may return to PATCHING at most twice. Any active stage may fail or enter CANCELLING then CANCELLED; cancellation during publication cannot undo an already-created PR, so reconcile and report actual outcome. Rejection ends in REJECTED. Base changes invalidate approval and require a fresh run. UNVERIFIED reproduction is recorded separately and blocks normal publication.

## Graph state
```python
class RunState(TypedDict):
    run_id: str
    base_sha: str
    issue_snapshot_id: str
    evidence: list[dict]
    plan: dict
    regression_test_artifact_id: str | None
    patch_artifact_id: str | None
    patch_sha256: str | None
    verification: dict
    repair_attempts: int
    remaining_tokens: int
    deadline_iso: str
```
Persist graph checkpoint references in DB; never serialize credentials. Each node checks cancellation and budget, validates typed output, persists event and returns a state delta. Model output schema includes evidence path, start/end line, hypothesis, confidence explanation and proposed action. Validate evidence against indexed snapshot.

## Tool interfaces
- search_code(query, limit) -> bounded evidence spans; filter by repository and base SHA.
- read_file(path, start, end) -> bounded text; reject absolute paths, traversal and symlink escape.
- propose_patch(diff) -> validated unified diff; limit 10 files/500 changed lines initially; reject binary, secrets, CI workflows and dependency changes by default.
- run_tests(profile, test_artifact_id) -> exit status, parsed report, truncated logs; fixed command profiles only, no model-generated shell.
- publish(run_id, approval_id) -> PR metadata; server-side only, never an LLM tool.

## Bug Replay algorithm
1. Run existing suite on pinned baseline; fail closed on infrastructure failure or unexplained baseline failure.
2. Generate a regression test separately; validate test paths and run against baseline. Require assertion failure matching issue, not import/setup error.
3. Freeze regression test hash; apply candidate patch in fresh workspace.
4. Run same regression test and existing suite. Reject deleted/skipped/weakened tests and unexpected changes; reviewer inspects semantic correctness.
5. On failure, provide bounded logs to repair node; retry twice, then fail.
6. Store baseline and candidate reports, source evidence and diff hash. Approval binds base SHA, patch hash and verification artifact IDs.

## Concurrency and persistence
Use transaction.atomic and row locks for transitions, approval and publication claim. Unique idempotency keys scoped by actor and endpoint. Allocate event sequence under run lock. Outbox dispatcher retries enqueue; workers claim stage with lease and attempt ID; stale worker cannot commit result. Publication uses deterministic branch devautopilot/run-UUID; reconcile remote commit/PR before retry. Check base branch head before publish; if moved, invalidate approval. GitHub race after check remains possible; disclose base SHA in PR and rely on branch protection/CI.

## Angular design
Routes: /login, /repositories, /repositories/:id/issues, /runs/:id, /runs/:id/review. Components: repository selector, issue list, run timeline, evidence viewer, diff viewer, test comparison, approval dialog. Services: AuthService, RepositoryService, RunService, EventService. Render code as escaped text; no raw HTML from model. WebSocket reconnect uses REST event cursor.

## Testing strategy
Unit: state transitions, schema validation, path handling, patch constraints, approval hash. Integration: PostgreSQL, Celery, OAuth/webhook mocks, runner timeout and cancellation, duplicate publish. End-to-end: seeded bug → PR in disposable repo. Security: cross-tenant access, malicious issue prompts, symlink traversal, secret leakage, replayed approval, network denial, resource exhaustion. CI runs lint, type checks, unit/integration tests; live API tests opt-in.
