# High-Level Design
Version 0.1

## Architecture
```mermaid
flowchart TD
 U[Angular SPA] --> A[Django REST API]
 U <-->|WebSocket| W[Django Channels]
 A --> P[(PostgreSQL + pgvector)]
 A --> R[(Redis)]
 R --> C[Celery workers]
 C --> O[LangGraph orchestrator]
 O --> L[OpenAI API]
 O --> I[Code retrieval]
 I --> P
 O --> S[Restricted sandbox runner]
 S --> F[Artifact storage]
 A --> F
 A --> G[GitHub integration service]
 C --> G
 C --> P
 C --> R
 R --> W
```
Angular owns presentation; Django owns identity, authorization, state and approval. Celery runs asynchronous tasks; LangGraph coordinates typed stages, not independent unrestricted agents. PostgreSQL is authoritative; Redis is transient transport. Local artifacts reside in a dedicated private volume; production storage is deferred.

## Trust boundaries
GitHub OAuth authenticates people; GitHub App installation tokens authorize repository access. Separate read and publication paths. Model receives selected source excerpts, not credentials. Sandbox receives a pinned source snapshot and approved dependencies, never tokens. The publication service alone receives short-lived write credentials after approval. API validates membership independently of model output. Treat prompt injection in code/issues as hostile.

## Main flow
```mermaid
sequenceDiagram
 participant U as Developer
 participant A as API
 participant C as Worker
 participant S as Sandbox
 participant G as GitHub
 U->>A: Start run
 A->>C: Enqueue after commit
 C->>G: Fetch pinned source (read)
 C->>S: Reproduce, patch, verify
 S-->>C: Diff and test artifacts
 C-->>A: Persist review-ready result
 U->>A: Approve exact patch hash
 A->>C: Enqueue publication
 C->>G: Create branch and PR
 G-->>U: PR URL
```

## Deployment
Docker Compose services: frontend, api, worker, redis, postgres, sandbox-runner. Runner must not expose Docker socket to API/worker; use a separately controlled local runner service with a narrow job interface. Install dependencies in a controlled preparation step using pinned lockfiles or prebuilt images; tests run offline. Separate networks for runner and application; no inbound public runner access. Local deployment binds UI/API to localhost. Public hosted multi-tenant execution is out of scope until isolation review.

## Architecture decisions
ADR-01 monorepo for coherent Codex context. ADR-02 PostgreSQL for durable state and vectors. ADR-03 explicit graph stages and bounded repair loops rather than free-form agents. ADR-04 approval before remote mutation. ADR-05 GitHub first; adapter interface for Jira later. ADR-06 use lexical search and AST first; embeddings optional enhancement. ADR-07 no automatic merge. ADR-08 use a transactional outbox for durable job dispatch and reconcile orphaned runs.

## Observability and failure handling
Structured logs with run ID, stage, duration, token usage and error code; no raw secrets. Persist events before broadcasting. Reconnect fetches missed events by sequence. External rate limits use bounded exponential backoff with jitter. Interrupted runs resume from persisted checkpoints only when safe; otherwise fail explicitly. Publication reconciles deterministic branch and existing PR before retrying.
