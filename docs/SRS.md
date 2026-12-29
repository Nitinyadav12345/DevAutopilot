# Software Requirements Specification
Version 0.1 | Proposed MVP baseline

## Purpose and scope
DevAutopilot converts an authorized GitHub issue into a tested, reviewable Python patch and, after explicit approval, a pull request. Public source code does not imply public access to connected repositories or run data. Django and general Python projects using pytest are supported initially; arbitrary build systems, Jira, automatic merging and production deployment are excluded.

## Actors
Repository owner installs the GitHub App; developer imports issues and starts runs; reviewer approves an exact patch; operator manages quotas and service health. A solo user may hold all roles. Repository membership is checked on every operation.

## Functional requirements
| ID | Requirement | Acceptance criterion |
|---|---|---|
| FR-01 | Authenticate via GitHub OAuth | Valid session established; invalid state rejected |
| FR-02 | Connect installed repository | Only authorized installations and repositories selectable |
| FR-03 | Import issue | Issue number, title, body and source URL stored; repeated import does not duplicate |
| FR-04 | Start run | Immutable base commit and issue snapshot recorded; duplicate request returns same run |
| FR-05 | Index code | Search returns relevant file paths and line spans at pinned commit |
| FR-06 | Investigate | Root-cause hypothesis includes source evidence and uncertainty |
| FR-07 | Plan | Structured plan and expected tests recorded |
| FR-08 | Reproduce | New regression test fails for expected reason on baseline; otherwise mark unverified |
| FR-09 | Patch | Valid bounded diff applied only inside isolated workspace |
| FR-10 | Verify | Same regression test passes and existing suite does not regress; failures visible |
| FR-11 | Review | Diff, evidence, test logs and warnings visible |
| FR-12 | Approve | Reviewer explicitly approves immutable patch hash; edits invalidate approval |
| FR-13 | Publish | Create branch and PR only after valid approval; retries do not duplicate PR |
| FR-14 | Observe | Ordered run events available via API and live updates |
| FR-15 | Cancel | Pending work stops; running sandbox terminated; no later publication |
| FR-16 | Audit | Record actor, action, target, outcome and timestamp without secrets |

## Nonfunctional requirements
- Security: deny-by-default authorization; encrypted credentials; OAuth state and CSRF protection; webhook signature verification; no model or sandbox access to GitHub write tokens. Treat repository content, issues and tool outputs as untrusted data.
- Isolation: non-root sandbox, no host mounts or Docker socket, network disabled during tests, bounded CPU/memory/PIDs/time/output, ephemeral filesystem. Local Docker is for trusted demo repositories only; public untrusted execution requires hardened isolation such as a microVM or equivalent reviewed boundary.
- Reliability: durable run state, idempotent jobs, bounded retries, recovery of interrupted runs, explicit failure reasons.
- Performance targets (not measured): API p95 under 500 ms excluding external calls; run event visibility within 3 seconds; one run per repository by default; 15-minute run deadline configurable.
- Cost: per-run token and tool budgets, maximum two repair attempts, cancellation and usage reporting.
- Privacy: configurable retention (default 30 days for run artifacts); disconnect revokes access and schedules deletion; redact secrets from logs and model context.
- Accessibility: keyboard navigation, visible focus, status not conveyed by color alone.

## Success criteria
Demonstrate three seeded bugs across at least two Python repositories; report reproduction rate, verified fix rate, regression outcomes, latency and cost, including failures. No claim of general autonomous correctness. Mandatory demo: baseline failure, unchanged regression test passing after patch, existing tests, approval and actual PR link.
