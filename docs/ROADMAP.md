# 30-day proposed roadmap
Assumes a solo developer, local Docker and a focused Python/pytest MVP. Contest deadline and eligibility are not verified. Dates are relative to kickoff.

| Days | Deliverable | Exit gate |
|---|---|---|
| 1–3 | Scaffold monorepo, Compose, Django, Angular, CI | Health endpoint, migrations, tests, frontend build |
| 4–6 | GitHub OAuth/App, repository and issue import | Authorized disposable repo imported; access tests pass |
| 7–9 | Snapshot, lexical search, AST chunks | Evidence spans resolve to pinned source |
| 10–13 | LangGraph investigation, planning, structured outputs | Seeded issue yields evidence and plan |
| 14–17 | Runner, regression reproduction, patch validation | Baseline failure and candidate pass demonstrated |
| 18–20 | Existing suite, bounded repair, cancellation | Failed patch retries and timeout tested |
| 21–23 | Angular timeline, diff and Bug Replay views | End-to-end review screen works |
| 24–26 | Approval, publication, reconciliation | Actual PR created once; no unapproved write |
| 27–28 | Security and evaluation | Three seeded bugs evaluated; limitations recorded |
| 29–30 | README, demo, submission | Reproducible local setup, video and evidence |

## Priorities
P0: GitHub import, pinned source, investigation, Bug Replay, patch, test, approval, PR. P1: embeddings, live WebSocket events, usage analytics. P2: Jira, multi-language support, hosted execution, advanced organization features. If behind schedule, drop P1 before weakening verification or security.

## Evaluation
Track each seeded issue: reproduction success, verified fix, regression outcome, elapsed time, token usage, API cost, human review result. Include unsuccessful cases. Record Codex-assisted commits and development decisions without publishing secrets or private code.

## Definition of done
Acceptance criteria met; tests and lint pass; migrations reviewed; security boundaries respected; documentation updated; no secrets committed; changes reviewed before merge.

## DA-001 implementation record
Days 1–3 foundation implemented on feature/project-foundation. Compose starts five
services. The user migration, health and readiness probes, schema validation, backend
and Angular tests and production UI build were exercised locally. CI and pre-commit
checks are configured. Dashboard feature pages are placeholders. Merge review remains
open. Next bounded task is GitHub OAuth state validation and session establishment
with mocked provider tests before repository access.

## DA-002 implementation record
GitHub OAuth sign-in, session identity and CSRF-protected logout are implemented.
Provider responses are mocked in tests. Live consent with a registered OAuth App
remains unverified. Next implement workspace membership and authorization tests
before granting access to installed repositories. Issue import remains pending.

## DA-003 implementation record
Workspace creation, session workspace summaries, member lists and owner-managed
role changes and removal are implemented in the API and Settings. The database
uses one role per membership. The owner administers access and can fulfill the
solo-user responsibilities in future workflows. Next, scope GitHub App installation
and repository selection to authorized workspaces before importing issues.
