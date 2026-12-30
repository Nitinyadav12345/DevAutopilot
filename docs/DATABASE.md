# Database design
PostgreSQL with pgvector; UUID primary keys unless noted. UTC timestamps; foreign keys indexed. All tenant-owned queries scoped through workspace membership.

| Table | Fields (in addition to id, created_at) | Constraints |
|---|---|---|
| users | github_user_id bigint, username, email nullable | github_user_id unique |
| workspaces | name, owner_id FK users | owner required |
| memberships | workspace_id, user_id, role | unique workspace/user; role owner/developer/reviewer |
| installations | workspace_id, github_installation_id bigint, status | unique installation ID; no persistent installation token |
| repositories | installation_id, github_repo_id bigint, full_name, default_branch, status | unique installation/repo |
| issues | repository_id, github_number int, title, body, url, updated_at | unique repository/number |
| issue_snapshots | issue_id, title, body, source_updated_at | immutable |
| snapshots | repository_id, commit_sha, index_status | unique repository/commit |
| code_chunks | snapshot_id, path, start_line, end_line, content, content_hash, embedding nullable | unique snapshot/path/start/end; embedding dimension matches configured model |
| runs | snapshot_id, issue_snapshot_id, actor_id, status, repair_attempts, token_budget, tokens_used, deadline, cancel_requested, version, error_code | nonnegative budgets; one active run per repository enforced via repository lock |
| run_events | run_id, seq bigint, stage, type, payload jsonb | unique run/seq |
| artifacts | run_id, kind, storage_key, sha256, size_bytes, expires_at | storage_key unique; immutable |
| test_results | run_id, artifact_id, phase, outcome, passed, failed, skipped, exit_code, regression_hash | phase baseline/candidate; nonnegative counts |
| approvals | run_id, reviewer_id, base_sha, patch_sha256, verification_manifest_hash, decision, revoked_at | immutable decision; at most one active approval per run |
| pull_requests | run_id, github_number, branch, head_sha, url, status | run unique |
| idempotency_keys | actor_id, endpoint, key, request_hash, response jsonb, expires_at | unique actor/endpoint/key |
| outbox | run_id, event_type, payload, dispatched_at, attempts | indexed pending rows |
| audit_events | workspace_id, actor_id nullable, action, target_type, target_id, outcome, metadata jsonb | append-only |

```mermaid
erDiagram
 USERS ||--o{ MEMBERSHIPS : joins
 WORKSPACES ||--o{ MEMBERSHIPS : contains
 WORKSPACES ||--o{ INSTALLATIONS : authorizes
 INSTALLATIONS ||--o{ REPOSITORIES : grants
 REPOSITORIES ||--o{ ISSUES : contains
 ISSUES ||--o{ ISSUE_SNAPSHOTS : freezes
 REPOSITORIES ||--o{ SNAPSHOTS : pins
 SNAPSHOTS ||--o{ CODE_CHUNKS : indexes
 SNAPSHOTS ||--o{ RUNS : uses
 ISSUE_SNAPSHOTS ||--o{ RUNS : describes
 USERS ||--o{ RUNS : starts
 RUNS ||--o{ RUN_EVENTS : emits
 RUNS ||--o{ ARTIFACTS : produces
 RUNS ||--o{ TEST_RESULTS : verifies
 RUNS ||--o{ APPROVALS : receives
 RUNS ||--o| PULL_REQUESTS : publishes
 RUNS ||--o{ OUTBOX : dispatches
 WORKSPACES ||--o{ AUDIT_EVENTS : records
```

## Indexing and retention
B-tree indexes on repository/status, run/status, event run/seq, issue repository/number; full-text GIN on code chunks; optional HNSW cosine index after measuring retrieval quality. Configure embedding dimension at migration time (e.g. 1536 if selected model returns that size). Never mix dimensions/models in one index. Use protected FKs for audit-critical records, explicit deletion service for tenant purge, cascade ephemeral chunks/artifacts only after retention checks. Encrypt OAuth credentials if persistence is necessary; prefer server sessions and short-lived tokens. Store artifact paths, not large logs, in DB. Default retention 30 days for source and run artifacts; retain minimal audit metadata according to configured policy.

## DA-003 ownership invariants
The initial workspaces migration enforces one membership per workspace and user,
a role check and a partial unique index allowing at most one owner membership.
Creation atomically inserts the workspace and owner membership. The service checks
both owner references before writing and locks the workspace during changes.
These database constraints do not enforce a match between both references or
require an owner membership to exist. Use the service for writes. User references are protected.
