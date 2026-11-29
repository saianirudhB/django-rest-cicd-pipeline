# Django REST API with a CI/CD Pipeline

This is a small Task Manager API that I built in Django REST Framework to practise what I learned on my placement: building APIs, JWT login, Docker and automated testing and deployment with GitHub Actions.

Users can register, log in and manage their own tasks (each with a status, priority and due date). Each user only sees their own tasks.

The API, tests, Docker setup and pipeline all work. The deploy step to AWS (ECR and EC2) is written and ready, but I haven't connected it to a live AWS account, so that part is skipped until the AWS settings are added.

## Tools

Python, Django 4.2, Django REST Framework, JWT (simplejwt), PostgreSQL, Docker, Docker Compose, Gunicorn, GitHub Actions, pytest, AWS ECR and EC2

## Endpoints

| Method | Endpoint | Login needed | What it does |
|---|---|---|---|
| GET | `/healthz` | No | Health check |
| POST | `/api/auth/register/` | No | Create an account |
| POST | `/api/auth/login/` | No | Get access and refresh tokens |
| POST | `/api/auth/refresh/` | No | Get a new access token |
| GET | `/api/auth/me/` | Yes | Your profile |
| GET | `/api/tasks/` | Yes | List your tasks (filter by `status` or `priority`) |
| POST | `/api/tasks/` | Yes | Create a task |
| GET | `/api/tasks/{id}/` | Yes | Get one task |
| PUT / PATCH | `/api/tasks/{id}/` | Yes | Update a task |
| DELETE | `/api/tasks/{id}/` | Yes | Delete a task |

Logged in requests send `Authorization: Bearer <access_token>`.

## How to run it

You need Docker.

```bash
cp .env.example .env
docker compose up --build
curl http://localhost:8000/healthz
```

The container runs the database migrations automatically when it starts. To make an admin user:

```bash
docker compose exec web python manage.py createsuperuser
```

## Tests

```bash
docker compose exec web pytest
```

The tests cover registering (including invalid input), logging in, refreshing tokens, the profile endpoint and all the task endpoints, including checking that one user can't see or change another user's tasks. The pipeline fails if test coverage drops below 80%.

## The pipeline

The workflow is in `.github/workflows/ci-cd.yml` and has four steps:

1. **Lint** with flake8, black and isort.
2. **Test** with pytest against a PostgreSQL container.
3. **Build and push** the Docker image to AWS ECR (only on the main branch).
4. **Deploy** to an EC2 server by pulling the new image and restarting it (only on the main branch).

Pull requests only run lint and test. AWS login uses GitHub OIDC, so no AWS access keys are stored in the repo.

To turn the deploy steps on, these settings need adding in the repo (Settings, then Secrets and variables, then Actions): `AWS_ROLE_ARN`, `AWS_REGION`, `ECR_REPOSITORY`, `EC2_HOST` and `EC2_SSH_KEY`.

## Folders

```
config/     Django settings and URLs
accounts/   register, login and profile
tasks/      task model, API views and tests
core/       health check
.github/    GitHub Actions workflow
```

## Licence

MIT

Saianirudh Boorla
[LinkedIn](https://www.linkedin.com/in/sai-anirudh-boorla-17a110142/)
