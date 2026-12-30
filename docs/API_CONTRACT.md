# API contracts v1
Base path /api/v1. JSON, UTC ISO-8601 timestamps, UUID IDs. Same-origin secure HttpOnly session cookie and CSRF header for mutations; OAuth login redirects. This deliberately replaces browser-stored JWT for MVP simplicity. All resource endpoints enforce workspace membership; reviewer/owner required for approval and publication.

| Method | Path | Request | Success |
|---|---|---|---|
| GET | /auth/github/start | none | 302 OAuth redirect |
| GET | /auth/github/callback | code,state | 302 UI redirect |
| GET | /auth/me | none | 200 user, workspaces |
| POST | /auth/logout | none | 204 |
| GET | /workspaces | cursor | 200 workspace page |
| POST | /workspaces | name | 201 workspace summary |
| GET | /workspaces/{workspace_id} | none | 200 workspace summary |
| GET | /workspaces/{workspace_id}/members | cursor | 200 member page |
| POST | /workspaces/{workspace_id}/members | user_id, role | 201 membership |
| PATCH | /workspaces/{workspace_id}/members/{member_id} | role | 200 membership |
| DELETE | /workspaces/{workspace_id}/members/{member_id} | none | 204 |
| GET | /repositories | cursor | 200 paginated repositories |
| POST | /repositories/connect | installation_id, github_repo_id | 201 repository |
| DELETE | /repositories/{id} | none | 202 disconnect/purge scheduled |
| GET | /repositories/{id}/issues | cursor | 200 issues |
| POST | /repositories/{id}/issues/import | github_number | 200 issue |
| POST | /runs | repository_id, issue_id | 202 run |
| GET | /runs | repository_id, cursor | 200 paginated runs |
| GET | /runs/{id} | none | 200 run details |
| GET | /runs/{id}/events | after_seq, limit | 200 ordered events |
| GET | /runs/{id}/artifacts/{artifact_id} | none | 200 authorized artifact stream |
| GET | /runs/{id}/review | none | 200 evidence, diff, tests, hashes |
| POST | /runs/{id}/cancel | none | 202 cancellation requested |
| POST | /runs/{id}/approval | decision, patch_sha256, verification_manifest_hash, base_sha | 201 approval |
| POST | /runs/{id}/publish | approval_id | 202 publication job |
| GET | /runs/{id}/pull-request | none | 200 PR metadata or 404 |
| POST | /webhooks/github | signed GitHub event | 202 accepted |

## Start run example
```http
POST /api/v1/runs
Idempotency-Key: 76d72e70-854a-44e5-94f5-7b2b77cc43da
Content-Type: application/json
X-CSRFToken: <token>
```
```json
{"repository_id":"11111111-1111-4111-8111-111111111111","issue_id":"22222222-2222-4222-8222-222222222222"}
```
Response 202:
```json
{"id":"33333333-3333-4333-8333-333333333333","status":"QUEUED","base_sha":"0123456789012345678901234567890123456789","repair_attempts":0}
```
Run details additionally include issue snapshot ID, stage, timestamps, token usage, error code, latest event sequence and available actions. Review response includes evidence spans, unified diff or artifact reference, baseline/candidate test summaries, patch hash, verification manifest hash and base SHA. Approval requires all three hashes to match current immutable review. Publish is a separate explicit action.

## Event contract
WebSocket /ws/runs/{id}/ uses authenticated same-origin session; validate Origin and membership. Events are notifications, not authoritative commands. Example:
```json
{"seq":12,"stage":"VERIFYING","type":"tests.completed","payload":{"passed":30,"failed":0},"timestamp":"2026-12-30T00:00:00Z"}
```
REST replay returns {items,next_cursor}; events ordered by seq. Reconnect requests after_seq of last processed event and deduplicates.

## Errors and policies
Error shape: {"error":{"code":"INVALID_STATE","message":"Run is not awaiting approval","request_id":"..."}}. 400 validation; 401 unauthenticated; 403 forbidden; 404 missing or inaccessible resource; 409 state conflict/idempotency mismatch/stale base; 429 quota; 503 external dependency unavailable. Never expose stack traces or secrets. Require Idempotency-Key for run creation and publication; same key + different body returns 409. Limit page size to 100; artifact access requires parent run authorization. Webhooks verify HMAC on raw body, deduplicate delivery ID, reject invalid signature. API rate limits configurable; default 60 reads/minute and 10 mutations/minute per user. OpenAPI generated via drf-spectacular and checked in CI; the generated schema covers implemented routes only.

## DA-001 public operational endpoints
GET /api/v1/health/ returns 200 `{"status":"ok"}` without dependency checks.
GET /api/v1/readiness/ checks PostgreSQL and Redis (including broker and result URLs)
and returns 200 `{"status":"ready"}` or 503 with the error envelope above.
Worker execution is monitored separately. GET /api/v1/schema/ and /api/v1/docs/
serve the implemented OpenAPI schema and Swagger UI. Repository and run routes remain planned.

## DA-002 session endpoints
Auth paths use the exact spelling in the table above, without trailing slashes.
Use the same frontend origin for the entire flow. Responses disable caching.

- GET `/auth/github/start` binds a fresh random state to the current Django session.
  A new attempt supersedes the last one. The PKCE verifier expires in Redis after
  ten minutes. The redirect requests no repository scopes.
- GET `/auth/github/callback` consumes the matching state once, exchanges the code
  server-side and redirects to the configured frontend's `/dashboard`. Local
  accounts are matched only by numeric GitHub ID. The initial local username is
  derived from the GitHub login, with a generated fallback on collision. It stays
  stable through GitHub renames. Disabled users cannot sign in.
- Bad state, expired or denied grants and disabled accounts return 400. Missing
  configuration and provider failures return 503. For browser navigation
  (`Sec-Fetch-Mode: navigate`) these errors instead redirect to `/login` with
  `error=rejected` or `error=unavailable`. No supplied return URL is honored.
- GET `/auth/me` returns the session user (UUID id, username and github_user_id)
  and up to 100 workspace summaries. It also sets the csrftoken cookie. Use
  GET `/workspaces` for full pagination. The sessionid cookie is HttpOnly and SameSite=Lax.
- POST `/auth/logout` requires X-CSRFToken and returns 204. A missing or invalid
  CSRF token returns 403 for signed-in callers. Both session endpoints return
  401 without an authenticated session.

## DA-003 workspace access
All workspace routes require an authenticated session. Use the paths in the
table without trailing slashes. Supply X-CSRFToken for writes.

- Any signed-in user can create a workspace. The server derives the owner from
  the session and creates the owner membership in the same transaction. Only
  `name` is accepted (trimmed, 1–100 characters). Names may repeat.
- Workspace summaries contain `id`, `name`, `owner_id` and the caller's `role`.
  Lists contain only workspaces where the caller has a current membership.
- Members can read their workspace and roster. Roster entries contain `id`
  (membership UUID), `user_id` (account UUID), `username` and `role`.
  List endpoints return `{items, next_cursor}` with at most 100 items. Pass the
  non-null cursor as `?cursor=...` on the same endpoint to continue.
- Only the owner can add active local accounts, change roles or remove members.
  POST takes a DevAutopilot account UUID. PATCH and DELETE use the membership
  UUID under its own workspace. Assignable roles are `developer` and `reviewer`.
  Ownership cannot be transferred or revoked through these endpoints.
- Invalid fields or roles return 400. Missing authentication returns 401.
  Member writes without ownership or invalid CSRF return 403. Inaccessible
  workspaces, unknown or inactive target accounts and missing or mismatched
  membership IDs return 404. Duplicate membership and attempted changes to
  the owner's membership return 409. All failures use the v1 error envelope.
