# Django REST CI/CD Pipeline

![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-4.2-092E20?logo=django&logoColor=white)
![DRF](https://img.shields.io/badge/Django%20REST%20Framework-3.15-A30000?logo=django&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-multi--stage-2496ED?logo=docker&logoColor=white)
![GitHub Actions](https://img.shields.io/badge/GitHub%20Actions-CI%2FCD-2088FF?logo=githubactions&logoColor=white)
![AWS](https://img.shields.io/badge/AWS-ECR%20%7C%20EC2-FF9900?logo=amazonaws&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-yellow.svg)

> **Status:** This is a portfolio project demonstrating production-grade CI/CD and
> containerization patterns for a Django REST API. All application code, tests, Docker
> configuration, and the GitHub Actions pipeline are real and run for real. The AWS
> infrastructure (ECR repository, EC2 host, IAM role) is **not provisioned** — the
> pipeline's `build-and-push` and `deploy` jobs will execute exactly as written the
> moment the five repo secrets/variables listed below are configured against a real
> AWS account. No data in this project is real production data.

## What this demonstrates

This repo is the implementation behind the CV line:

> *"Built a GitHub Actions pipeline that lints, runs unit tests, builds a Docker
> image, pushes it to AWS ECR and deploys to EC2 automatically on every merge to
> main. Containerized a Django REST Framework API with JWT authentication and
> PostgreSQL using a multi-stage Dockerfile and Docker Compose for local
> development."*

Specifically, it shows:

- **A real, tested REST API** — not boilerplate. A small Task Manager API with JWT
  auth and full CRUD, backed by PostgreSQL, with unit tests covering the auth flow
  and every endpoint.
- **A multi-stage Dockerfile** that keeps build tooling (compilers, headers) out of
  the final image, runs as a non-root user, and serves via Gunicorn.
- **Docker Compose** for one-command local development (API + Postgres).
- **A GitHub Actions pipeline** with independent lint/test/build/deploy jobs, correct
  job dependencies, and PR vs. main branch gating.
- **GitHub OIDC** for AWS authentication instead of long-lived access key secrets —
  see [*Why OIDC?*](#why-oidc-instead-of-access-keys) below.

## Architecture

```mermaid
flowchart LR
    Dev[Developer] -->|git push| GH[GitHub Repository]

    subgraph CI["GitHub Actions"]
        direction TB
        Lint[Lint<br/>flake8 · black · isort] --> Test[Test<br/>pytest + Postgres service]
        Test --> Build[Build & Push<br/>docker build]
    end

    GH -->|PR: lint + test only| CI
    GH -->|push to main| CI

    Build -->|OIDC role assumption| ECR[(AWS ECR<br/>image repository)]
    Build --> Deploy[Deploy job]
    ECR --> Deploy
    Deploy -->|SSH: docker pull + compose up| EC2[AWS EC2<br/>Docker host]
    EC2 --> PG[(PostgreSQL)]

    Client[API Client] -->|HTTPS| EC2
```

On a pull request, only **Lint** and **Test** run — no AWS credentials are ever
requested and nothing is deployed. On a push to `main`, all four stages run in order,
and the EC2 host ends up running the exact image that just passed CI.

## Tech stack

| Layer | Choice |
|---|---|
| API framework | Django 4.2 + Django REST Framework 3.15 |
| Auth | JWT via `djangorestframework-simplejwt` |
| Database | PostgreSQL 16 |
| Config | Environment variables via `django-environ` (`.env` for local dev) |
| WSGI server | Gunicorn |
| Static files | WhiteNoise |
| Containerization | Multi-stage Dockerfile, Docker Compose |
| CI/CD | GitHub Actions |
| Cloud | AWS ECR (image registry) + EC2 (compute), auth via GitHub OIDC |
| Testing | pytest + pytest-django, `APITestCase`, coverage |
| Linting | flake8, black, isort |

## The API: Task Manager

A small but genuinely useful "Task Manager" API: users register, log in, and manage
their own tasks (to-dos with a status, priority, and due date). Every task is scoped
to its owner — one user can never see or modify another user's tasks.

### Endpoints

| Method | Endpoint | Auth required | Description |
|---|---|---|---|
| `GET`  | `/healthz` | No | Health check (verifies DB connectivity) — used by the deploy/ALB-style check |
| `POST` | `/api/auth/register/` | No | Create a new user account |
| `POST` | `/api/auth/login/` | No | Obtain a JWT access/refresh token pair |
| `POST` | `/api/auth/refresh/` | No | Exchange a refresh token for a new access token |
| `GET`  | `/api/auth/me/` | Yes | Return the authenticated user's profile |
| `GET`  | `/api/tasks/` | Yes | List the authenticated user's tasks (supports `?status=` and `?priority=` filters, paginated) |
| `POST` | `/api/tasks/` | Yes | Create a task |
| `GET`  | `/api/tasks/{id}/` | Yes | Retrieve a single task (must be owned by the caller) |
| `PUT`/`PATCH` | `/api/tasks/{id}/` | Yes | Update a task |
| `DELETE` | `/api/tasks/{id}/` | Yes | Delete a task |
| `GET` | `/admin/` | Django superuser | Django admin site |

Authenticated requests send `Authorization: Bearer <access_token>`.

## Local development

Requirements: Docker and Docker Compose.

```bash
# 1. Clone and configure
git clone <this-repo-url>
cd django-rest-cicd-pipeline
cp .env.example .env    # defaults work out of the box for local dev

# 2. Build and start the API + Postgres
docker compose up --build

# 3. The API is now running at http://localhost:8000
curl http://localhost:8000/healthz
```

On every container start, the entrypoint (`docker-entrypoint.sh`) runs
`manage.py migrate` and `collectstatic` automatically — there's no separate setup
step. To create a Django admin superuser:

```bash
docker compose exec web python manage.py createsuperuser
```

### Running without Docker

```bash
python -m venv .venv && source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # then point POSTGRES_HOST at a Postgres you have running locally
python manage.py migrate
python manage.py runserver
```

## Running the tests

```bash
# via Docker (uses the Postgres service already in docker-compose.yml)
docker compose exec web pytest

# locally, against any reachable Postgres
pip install -r requirements-dev.txt
pytest
```

The suite (`accounts/tests.py`, `tasks/tests.py`, `core/tests.py`) covers
registration (including validation failures), login/refresh, the `/me` endpoint,
and the full Task CRUD surface — including that one user cannot read, modify, or
delete another user's tasks. CI enforces a minimum 80% coverage threshold
(`pytest --cov-fail-under=80`).

## CI/CD pipeline

Defined in [`.github/workflows/ci-cd.yml`](.github/workflows/ci-cd.yml). Four jobs:

1. **`lint`** — `flake8`, `black --check`, `isort --check`. Runs on every PR and
   push.
2. **`test`** — spins up a real `postgres:16-alpine` service container, runs
   migrations, then `pytest` with coverage. Runs on every PR and push.
3. **`build-and-push`** *(main only, after lint + test pass)* — builds the Docker
   image, authenticates to AWS via OIDC, and pushes it to ECR tagged with both the
   git SHA and `latest`.
4. **`deploy`** *(main only, after build-and-push)* — authenticates to AWS again,
   SSHes into the EC2 host (`appleboy/ssh-action`), pulls the new image, and runs
   `docker compose up -d` using [`docker-compose.prod.override.yml`](docker-compose.prod.override.yml)
   (which swaps the local `build:` for the freshly-pushed `image:`). This is a
   **simple rolling restart** — the old container stops before the new one is
   healthy, so there's a brief gap in availability. That's a deliberate scope
   decision for a single-instance deployment; a production system at scale would
   put this behind a load balancer / ASG and do a true blue-green or rolling
   deployment across multiple instances instead.

Pull requests never reach the `build-and-push` or `deploy` jobs (gated by
`github.event_name == 'push'` and `github.ref == 'refs/heads/main'`), so a PR from
an external contributor never has access to any AWS credential.

### Making it live: required repo configuration

The pipeline **runs for real** the moment these are set on the repository (Settings
→ Secrets and variables → Actions). Until then, `lint` and `test` run on every PR/push
as normal, and `build-and-push`/`deploy` are skipped (not failed) via an `if` guard on
`vars.AWS_ROLE_ARN`, so the Actions badge stays green on a freshly cloned repo.

| Name | Type | Used for |
|---|---|---|
| `AWS_ROLE_ARN` | Variable | The IAM role ARN the workflow assumes via OIDC to push to ECR and read ECR credentials during deploy. Configured as a repo Variable rather than a Secret — role ARNs aren't sensitive material, and access is actually enforced by the role's own trust policy (scoped to this repo via OIDC), not by hiding the ARN. |
| `AWS_REGION` | Variable | AWS region, e.g. `eu-west-2` (defaults to `eu-west-2` if unset) |
| `ECR_REPOSITORY` | Variable | Name of the target ECR repository |
| `EC2_HOST` | Secret | Public DNS/IP of the EC2 instance to deploy to |
| `EC2_SSH_KEY` | Secret | Private SSH key (PEM) for the deploy user on that instance |

The EC2 host itself needs Docker + Docker Compose installed, an IAM instance
profile or SSH-side AWS credentials capable of `ecr:GetAuthorizationToken` /
`ecr:BatchGetImage`, and this repo's `docker-compose.yml` +
`docker-compose.prod.override.yml` checked out at `/opt/django-rest-cicd-pipeline`
(the path the deploy step `cd`s into).

### Why OIDC instead of access keys?

The workflow uses `aws-actions/configure-aws-credentials@v4` with
`role-to-assume: ${{ vars.AWS_ROLE_ARN }}` and GitHub's OIDC provider, rather than
storing a long-lived `AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY` pair as a secret.
With OIDC, GitHub mints a short-lived, workflow-scoped token that AWS exchanges for
temporary credentials — there is no standing secret to leak, rotate, or accidentally
log. This is the current AWS- and GitHub-recommended practice for any pipeline that
needs to talk to AWS, and is what a senior-level setup is expected to use instead of
static keys.

## Design notes

- **Settings are entirely environment-driven** (`config/settings.py`, via
  `django-environ`) with no secrets hardcoded — `.env` is used only for local dev and
  is git-ignored; CI and EC2 inject real environment variables directly.
- **PostgreSQL only** — there is no SQLite fallback in `config/settings.py`, so local
  dev, CI, and production all exercise the same database engine.
- **Object-level ownership checks** (`tasks/permissions.py`) sit alongside queryset
  filtering (`tasks/views.py`) as a deliberate belt-and-braces measure — a bug in one
  doesn't expose another user's data.
- **A single DRF exception handler** (`core/exceptions.py`) normalizes all API error
  responses to one shape, rather than scattering `try`/`except` blocks through views.
- **The multi-stage Dockerfile** builds wheels in a `builder` stage (with
  `build-essential`/`libpq-dev`) and installs only the compiled wheels plus the
  runtime `libpq5` in the final `runtime` stage — no compiler ends up in the image
  that runs in production.

## Repository layout

```
.
├── .github/workflows/ci-cd.yml   # lint → test → build-and-push → deploy
├── config/                       # Django project (settings, urls, wsgi)
├── core/                         # health check endpoint + shared exception handler
├── accounts/                     # registration, JWT login/refresh, /me
├── tasks/                        # Task model, serializer, viewset, permissions
├── Dockerfile                    # multi-stage build
├── docker-compose.yml            # local dev: web + postgres
├── docker-compose.prod.override.yml  # swaps build: for the ECR image: on EC2
├── requirements.txt / requirements-dev.txt
└── .env.example
```

## License

MIT — see [LICENSE](LICENSE).
