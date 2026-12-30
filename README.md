# DevAutopilot
From Ticket to Tested Pull Request.

DevAutopilot is an open-source project for the GeeksforGeeks Build with Codex Challenge.
The goal is to turn authorized GitHub issues into tested Python or Django patches and
publish a pull request only after explicit approval of the base SHA, patch hash and
verification manifest.

## DA-003 status
The foundation includes a working dashboard, API probes, generated schema, UUID users,
PostgreSQL, Redis and a Celery worker. Feature pages describe planned capabilities.
Signed-in users can create workspaces and manage team access in Settings.
Repository access, indexing, model invocation, sandbox execution and publication
remain planned. The dashboard reports API liveness only.

## Local quick start
Use Git, Docker Engine or Desktop and Docker Compose v2.24+ with ports 4200 and 8000 free.
From a new checkout on the implementation branch run

```sh
git clone -b feature/workspace-membership git@github.com:Nitinyadav12345/DevAutopilot.git
cd DevAutopilot
cp -n .env.example .env
docker compose up --build
```

Compose also works without a local .env. For detached startup use
`docker compose up --build --wait`. Check `docker compose ps`, follow logs with
`docker compose logs -f api worker frontend` and stop with `docker compose down`.
PostgreSQL data persists in a named volume. The vector extension initializes on
first database creation. Changing initialization credentials later requires updating
the existing database roles as well.

- [Dashboard](http://localhost:4200/) proxies relative API calls to Django.
- [Liveness](http://localhost:8000/api/v1/health/) and [readiness](http://localhost:8000/api/v1/readiness/) are public probes.
- [Swagger UI](http://localhost:8000/api/v1/docs/) loads browser assets from a CDN.
- [OpenAPI JSON](http://localhost:8000/api/v1/schema/?format=json) describes implemented routes.

## GitHub sign-in

The dashboard works without credentials. To enable [sign-in](http://localhost:4200/login)
on a local checkout, use a dedicated [GitHub OAuth App](https://docs.github.com/en/apps/oauth-apps/building-oauth-apps/authorizing-oauth-apps).
This login client is separate from the planned GitHub App installation integration.

1. Set the homepage to `http://localhost:4200` and the authorization callback to
   `http://localhost:4200/api/v1/auth/github/callback` with no trailing slash.
2. In your ignored local `.env`, set `GITHUB_OAUTH_CLIENT_ID`,
   `GITHUB_OAUTH_CLIENT_SECRET` and a stable, randomly generated `DJANGO_SECRET_KEY`.
   Keep secrets out of the browser, Git and logs. Keep DEBUG off.
3. Run `docker compose up --build --wait` after changing the environment. Use
   `localhost` consistently so the callback sees the same session cookie.
4. Open the login page and choose **Continue with GitHub**. After consent, check
   the account name in the sidebar. **Sign out** ends only the local session.

For another origin, update FRONTEND_URL, ALLOWED_HOSTS and the registered callback
together. Use HTTPS outside local development and proxy /api/ on the same origin.
Omit query strings from proxy logs, especially on OAuth callbacks. Uvicorn access
logging is disabled in the supplied configuration. No repository scopes are
requested. The API uses the GitHub token once to read the public identity and
discards it. Tests use mocked HTTPS responses and real PostgreSQL and Redis.

## Workspaces and membership

1. Sign in and open [Settings](http://localhost:4200/settings). Create a named
   workspace. Your account becomes the sole owner.
2. Ask another signed-in user to share their DevAutopilot account ID from Settings.
   Paste that UUID into **Member account ID**, choose developer or reviewer and
   select **Add member**. Access starts immediately. No invitation is sent.
3. Select a workspace to view its roster. The owner can change a member's role or
   remove them after confirmation. Membership changes apply on the next server
   request. Use **Reload** to refresh an open page.

Developers and reviewers have read-only access to the membership list. Their
future issue, run and approval permissions remain separate from workspace
administration. Workspace ownership transfer, repository access and GitHub
installation permissions are outside this feature. There is no global user directory.

## Settings and architecture
See [.env.example](.env.example). Its database defaults are disposable local values.
Set a unique stable DJANGO_SECRET_KEY to keep sessions valid across reloads.
Use comma-separated ALLOWED_HOSTS and a single FRONTEND_URL including scheme and port.
Keep DEBUG off except for local troubleshooting. OpenAI and GitHub App installation settings can stay empty.
Never put credentials in the frontend, source control or a Docker build context.

- `backend/config` uses Python 3.12, Django 5.2, DRF, Uvicorn ASGI, Channels,
  cookie sessions, CSRF and authenticated-by-default API permissions. Settings modules
  are config.settings.development, config.settings.testing and config.settings.production.
  Production requires a strong secret and HTTPS. Compose runs development servers only.
- PostgreSQL 16 with pgvector stores durable data. Redis 7.4 provides separate logical
  databases for cache/Channels, Celery broker and results. Neither service publishes
  host ports. The API migrates before serving. The worker waits for API readiness.
- `frontend/src` uses Angular 21, strict TypeScript, Tailwind 4 and Vitest.
  Development uses the Compose hostname api in frontend/proxy.json. A production web
  server must route /api/ to Django on the same origin.
- DA-001 names the LLD accounts responsibilities users and workspaces, runs becomes
  executions, ai_engine becomes agents, and publication becomes pull_requests.
  Integrations owns the future external adapters. GitHub IDs may be null before
  account linking and are unique when present. The HLD runner and LangGraph stages
  are deferred. The extension is enabled early without creating embeddings or indexes.

## Migrations and validation
Run from the repository root with the services up. The API source mount is read-only,
so the migration generation command explicitly supplies a writable source mount.

```sh
docker compose config -q
docker compose exec api python manage.py check
docker compose exec api python manage.py migrate
docker compose exec api python manage.py makemigrations --check --dry-run
docker compose exec -e DJANGO_SETTINGS_MODULE=config.settings.testing api pytest -p no:cacheprovider
docker compose exec api ruff check --no-cache .
docker compose exec api mypy --cache-dir=/tmp/mypy .
docker compose exec api python manage.py spectacular --validate --fail-on-warn --file /tmp/schema.yml
docker compose exec worker celery -A config inspect ping
docker compose exec frontend npm run lint
docker compose exec frontend npm test -- --watch=false
docker compose exec frontend npm run build
```

For an intentional model change use
`docker compose run --rm -v "$PWD/backend:/app:rw" api python manage.py makemigrations`
and review the generated migration. Never edit an applied migration.
For host tools install Python 3.12 and Node 22, then run

```sh
python3.12 -m venv .venv
. .venv/bin/activate
python -m pip install -r backend/requirements.txt
npm --prefix frontend ci
pre-commit install
pre-commit run --all-files
```

Host backend tests require reachable PostgreSQL with test database creation rights
and Redis. Export matching POSTGRES_* and Redis settings before running pytest in
backend. Compose injects these values automatically. The frontend container mounts
src only. Rebuild after changing configuration or dependencies.

## Contributing
Branch from develop into feature/<ticket>, keep changes scoped and include tests,
migrations and contract updates. Open a reviewed PR into develop after validation.
Reserve main for stable releases. CI checks both stacks and Compose without deploying.
Follow AGENTS.md. Use only trusted demo repositories after a runner is available
and until stronger isolation is reviewed.

## Documentation
- [SRS](docs/SRS.md)
- [High-level design](docs/HLD.md)
- [Low-level design](docs/LLD.md)
- [Database and ER diagram](docs/DATABASE.md)
- [API contracts](docs/API_CONTRACT.md)
- [Roadmap](docs/ROADMAP.md)
- [Codex instructions](AGENTS.md)

## Decisions pending
Confirm contest rules and deadline, OpenAI model and API budget, GitHub App setup
and runner threat model. Review OAuth deployment and callback configuration before public use.
Performance and autonomous repair targets remain unmeasured. See [LICENSE](LICENSE).
