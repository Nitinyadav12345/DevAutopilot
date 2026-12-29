# DevAutopilot
From Ticket to Tested Pull Request.

Public open-source project planned for the GeeksforGeeks Build with Codex Challenge. Phase 1 design only; no application implementation or remote repository yet.

## Documentation
- [SRS](docs/SRS.md)
- [High-level design](docs/HLD.md)
- [Low-level design](docs/LLD.md)
- [Database and ER diagram](docs/DATABASE.md)
- [API contracts](docs/API_CONTRACT.md)
- [Roadmap](docs/ROADMAP.md)
- [Codex instructions](AGENTS.md)

## Decisions pending
Confirm license (MIT proposed), contest rules/deadline, OpenAI model and API budget, GitHub App credentials, dependency versions and local runner threat model. Use trusted demo repositories only until stronger sandbox isolation is implemented and reviewed. The session-cookie authentication choice replaces the earlier JWT proposal and should be reviewed before implementation. No performance or test claims have been measured.
