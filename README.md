# AI Job Application Agent

Production-oriented FastAPI application that finds recent remote analytics jobs, stores them in PostgreSQL, analyzes each role against a master resume with OpenAI, generates truthful tailored resumes and recruiter outreach drafts, and exposes a dashboard for human review.

The system never submits applications automatically. A human must approve a job before the dashboard opens the external application link.

## Features

- Searches every 6 hours by default.
- Configurable Playwright scrapers for:
  - LinkedIn
  - JobRight AI
  - Indeed
  - Glassdoor
  - Company career pages
- Filters to:
  - Remote jobs only
  - Data Analyst
  - Data Scientist
  - Business Analyst
  - Analytics Engineer
  - Jobs posted within the last 72 hours
- Stores jobs, full descriptions, recruiter contacts, OpenAI analysis, tailored resumes, and approval state in PostgreSQL.
- Generates:
  - Match score
  - Missing skills
  - ATS optimization suggestions
  - Truthful tailored resume
  - Recruiter outreach email draft when recruiter contact information exists
- FastAPI JSON API and web dashboard.
- Docker Compose stack for local or AWS Lightsail deployment.

## Project structure

```text
app/
  main.py                     FastAPI application entrypoint
  config.py                   Environment-driven settings
  database.py                 SQLAlchemy engine/session setup
  models.py                   PostgreSQL ORM models
  repository.py               Job persistence and approval helpers
  scheduler.py                6-hour APScheduler job
  routers/
    api.py                    JSON API routes
    dashboard.py              Dashboard and approval routes
  scrapers/
    base.py                   Scraper interfaces and data classes
    browser.py                Playwright browser lifecycle
    generic.py                Configurable selector-based scraper
    parsing.py                Remote/title/date parsing helpers
    registry.py               Source registry and YAML loader
  services/
    job_pipeline.py           Search, store, description fetch, analyze pipeline
    openai_service.py         OpenAI prompt and JSON response contract
    resume_store.py           Master resume loader
  templates/                  Jinja dashboard templates
  static/                     Dashboard CSS
data/
  master_resume.example.md    Copy to data/master_resume.md
migrations/
  schema.sql                  PostgreSQL schema reference
tests/
  test_parsing.py
Dockerfile
docker-compose.yml
scraper_sources.yml
.env.example
requirements.txt
```

## Local setup

1. Copy environment variables:

   ```bash
   cp .env.example .env
   ```

2. Edit `.env`:

   - Set `OPENAI_API_KEY`.
   - Replace `POSTGRES_PASSWORD`.
   - Set `DASHBOARD_USERNAME` and `DASHBOARD_PASSWORD`.

3. Add your master resume:

   ```bash
   cp data/master_resume.example.md data/master_resume.md
   ```

   Keep this file factual and comprehensive. The OpenAI prompt is designed to tailor without inventing experience.

4. Start the stack:

   ```bash
   docker compose up --build
   ```

5. Open the dashboard:

   ```text
   http://localhost:8000
   ```

6. Run a search manually from the dashboard, or wait for the scheduled run.

## Environment variables

| Variable | Required | Default | Description |
| --- | --- | --- | --- |
| `DATABASE_URL` | Yes | `postgresql+psycopg://job_agent:job_agent@postgres:5432/job_agent` | SQLAlchemy PostgreSQL URL. |
| `POSTGRES_DB` | Local Docker | `job_agent` | Compose PostgreSQL database. |
| `POSTGRES_USER` | Local Docker | `job_agent` | Compose PostgreSQL user. |
| `POSTGRES_PASSWORD` | Local Docker | `job_agent` | Compose PostgreSQL password. Change in production. |
| `OPENAI_API_KEY` | Yes | none | OpenAI API key for analysis and generation. |
| `OPENAI_MODEL` | No | `gpt-4o-mini` | Model used for match scoring and generation. |
| `MASTER_RESUME_PATH` | Yes | `data/master_resume.md` | Path to your master resume inside the container. |
| `SCRAPER_CONFIG_PATH` | No | `scraper_sources.yml` | YAML source and selector config. |
| `SEARCH_INTERVAL_HOURS` | No | `6` | Scheduler interval. |
| `JOB_POSTED_WINDOW_HOURS` | No | `72` | Freshness filter window. |
| `MAX_JOBS_PER_SOURCE` | No | `25` | Per-source cap for each run. |
| `PLAYWRIGHT_HEADLESS` | No | `true` | Run Chromium headlessly. |
| `SCHEDULER_ENABLED` | No | `true` | Enable background scheduled searches. |
| `ALLOWED_JOB_TITLES` | No | `Data Analyst,Data Scientist,Business Analyst,Analytics Engineer` | Comma-separated title filters. |
| `DASHBOARD_USERNAME` | Production | none | Enables Basic Auth when set. |
| `DASHBOARD_PASSWORD` | Production | none | Enables Basic Auth when set. |
| `APP_PORT` | No | `8000` | Host port for Compose. |

## Database schema

The application creates tables automatically on startup via SQLAlchemy. The reference schema is in `migrations/schema.sql`.

Core table: `jobs`

- Identity and dedupe: `id`, `job_hash`
- Source/job fields: `source`, `company`, `title`, `location`, `remote`, `job_url`, `apply_url`, `posted_at`, `discovered_at`
- Description: `description`, `description_fetched_at`
- Recruiter: `recruiter_name`, `recruiter_email`, `recruiter_profile_url`
- OpenAI outputs: `match_score`, `missing_skills`, `ats_suggestions`, `tailored_resume`, `recruiter_email_draft`, `analysis_model`, `analyzed_at`
- Human workflow: `application_status`, `approved_at`
- Auditing: `created_at`, `updated_at`

`missing_skills` and `ats_suggestions` use PostgreSQL `JSONB`. `application_status` is an enum with `pending_review`, `approved`, `ready_to_apply`, and `rejected`.

## Scraper configuration

Sources are configured in `scraper_sources.yml`. Each source defines:

- `search_url_template` with `${query}` placeholder
- list item selector
- title/company/location/posted selectors
- job link selector
- full description selector
- optional apply and recruiter selectors

Job boards frequently change markup and access rules. Update selectors in YAML after validating the rendered page in a browser. Use only pages and access patterns that you are authorized to use, and comply with each site's terms and robots policies.

Add company career pages under `company_career_pages` and set `enabled: true` once selectors are verified.

## API

- `GET /healthz` - health check.
- `GET /api/jobs` - list stored jobs.
- `POST /api/run` - run the search/analyze pipeline immediately.
- `POST /api/jobs/{job_id}/approve` - approve a job for manual application.
- `GET /jobs/{job_id}/apply` - opens the external application link only after approval.

## Human approval workflow

1. Agent discovers and analyzes a job.
2. Dashboard shows match score, tailored resume, recruiter draft, and job description.
3. Human reviews the role and generated artifacts.
4. Human clicks **Approve application**.
5. Only after approval does **Open apply link** redirect to the external application page.
6. The application form is never filled or submitted by this system.

## AWS Lightsail deployment with Docker Compose

1. Create an Ubuntu Lightsail instance with enough memory for Chromium and PostgreSQL.
2. Open firewall ports:
   - `22` for SSH from your IP
   - `80`/`443` if you put a reverse proxy in front
   - `8000` only if you intentionally expose the app directly
3. SSH to the instance and install Docker:

   ```bash
   sudo apt-get update
   sudo apt-get install -y ca-certificates curl gnupg
   curl -fsSL https://get.docker.com | sudo sh
   sudo usermod -aG docker "$USER"
   ```

   Log out and back in so the Docker group applies.

4. Copy the project to the instance:

   ```bash
   git clone <your-repo-url> job-agent
   cd job-agent
   cp .env.example .env
   cp data/master_resume.example.md data/master_resume.md
   ```

5. Edit `.env` with production values:

   - Strong `POSTGRES_PASSWORD`
   - Matching `DATABASE_URL`
   - `OPENAI_API_KEY`
   - Strong `DASHBOARD_USERNAME` and `DASHBOARD_PASSWORD`
   - `PLAYWRIGHT_HEADLESS=true`

6. Start:

   ```bash
   docker compose up -d --build
   ```

7. Check logs:

   ```bash
   docker compose logs -f web
   ```

8. Optional but recommended: put Caddy, Nginx, or Lightsail load balancer TLS in front of the app and expose only HTTPS publicly.

## Operational notes

- Keep `.env` and `data/master_resume.md` out of version control.
- Rotate OpenAI and dashboard credentials periodically.
- Monitor `docker compose logs web` for selector failures.
- Back up the `postgres_data` Docker volume before instance changes.
- Disable a source in `scraper_sources.yml` if it starts failing or presents access restrictions.
