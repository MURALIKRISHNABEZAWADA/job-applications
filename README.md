# AI Job Application Agent

A production-oriented Python/FastAPI job application assistant that searches remote analytics roles every six hours, stores jobs in PostgreSQL, analyzes each full job description with OpenAI against a master resume, and presents a human-approval dashboard.

Applications are never submitted automatically. The dashboard only exposes the original application link after the user approves a job.

## Features

- Searches LinkedIn, JobRight AI, Indeed, Glassdoor, and configured company career pages with Playwright.
- Keeps only remote roles matching:
  - Data Analyst
  - Data Scientist
  - Business Analyst
  - Analytics Engineer
- Filters to jobs posted within the last 72 hours.
- Extracts and stores full job descriptions in PostgreSQL.
- Uses OpenAI to generate:
  - Match score
  - Missing skills
  - ATS optimization suggestions
  - Truthful tailored resume based only on the master resume
  - Recruiter outreach email draft when recruiter contact information exists
- Provides a FastAPI/Jinja dashboard with company, title, source, score, tailored resume, recruiter draft, approval controls, and apply link.
- Runs scheduled ingestion every six hours with APScheduler.
- Ships with Docker Compose for local or AWS Lightsail deployment.

## Project structure

```text
.
├── app
│   ├── config.py                  # Environment settings
│   ├── database.py                # SQLAlchemy engine/session setup
│   ├── main.py                    # FastAPI app and scheduler lifecycle
│   ├── models.py                  # PostgreSQL-backed ORM models
│   ├── routers
│   │   ├── api.py                 # JSON API
│   │   └── dashboard.py           # Web dashboard routes
│   ├── schemas.py                 # Pydantic response models
│   ├── scrapers
│   │   ├── base.py                # Shared filtering/parsing logic
│   │   ├── playwright_client.py   # Browser context factory
│   │   └── sources.py             # LinkedIn, JobRight, Indeed, Glassdoor, company adapters
│   ├── services
│   │   ├── openai_service.py      # Resume/job analysis prompts
│   │   ├── orchestrator.py        # Scrape, dedupe, persist, analyze
│   │   └── scheduler.py           # Six-hour scheduled ingestion
│   ├── static/styles.css
│   └── templates
├── database/schema.sql            # PostgreSQL bootstrap schema
├── docs/aws-lightsail-deployment.md
├── docker-compose.yml
├── Dockerfile
├── master_resume.md               # Replace with your real master resume
└── requirements.txt
```

## Environment variables

Copy the sample file and edit it:

```bash
cp .env.example .env
```

| Variable | Required | Description |
| --- | --- | --- |
| `POSTGRES_DB` | yes | PostgreSQL database name. |
| `POSTGRES_USER` | yes | PostgreSQL username. |
| `POSTGRES_PASSWORD` | yes | PostgreSQL password. Use a strong value. |
| `DATABASE_URL` | yes | SQLAlchemy URL, usually set by Docker Compose. |
| `OPENAI_API_KEY` | yes for analysis | OpenAI API key. Scraping/dashboard can run without it, but analysis will be skipped. |
| `OPENAI_MODEL` | no | Chat model used for fit analysis. Defaults to `gpt-4o-mini`. |
| `MASTER_RESUME_PATH` | yes | Path to the master resume. Docker defaults to `/app/master_resume.md`. |
| `SCHEDULER_ENABLED` | no | Enables six-hour scheduled searches. |
| `RUN_INGESTION_ON_STARTUP` | no | Runs one ingestion when the app starts. |
| `SEARCH_INTERVAL_HOURS` | no | Defaults to `6`. |
| `JOB_POSTED_WITHIN_HOURS` | no | Defaults to `72`. |
| `MAX_JOBS_PER_SOURCE` | no | Limits source fetch volume per run. |
| `TARGET_TITLES` | no | Comma-separated target titles. |
| `ENABLED_SOURCES` | no | Comma-separated sources: `linkedin,jobright,indeed,glassdoor,company`. |
| `COMPANY_CAREER_URLS` | no | Comma-separated first-party career pages. |

## Run locally with Docker

```bash
cp .env.example .env
# Edit .env and replace OPENAI_API_KEY/POSTGRES_PASSWORD.
# Replace master_resume.md with your real resume.
docker compose up --build
```

Open:

```text
http://localhost:8000/dashboard
```

Trigger ingestion manually:

```bash
curl -X POST http://localhost:8000/api/ingest
```

Run ingestion synchronously for debugging:

```bash
curl -X POST http://localhost:8000/api/ingest/sync
```

## Database schema

The schema is defined in `database/schema.sql` and initialized automatically for new Docker Compose database volumes.

Main tables:

- `jobs`
  - Source metadata: `source`, `source_job_id`, `job_url`
  - Role data: `company`, `title`, `location`, `remote`, `posted_at`
  - Full description: `full_description`, `description_hash`
  - Recruiter fields: `recruiter_name`, `recruiter_email`
  - Human workflow: `status`
- `job_analyses`
  - `match_score`
  - `missing_skills`
  - `ats_suggestions`
  - `tailored_resume`
  - `recruiter_email_draft`
  - `model`
  - `raw_response`

## Human approval workflow

1. A scheduled or manual ingestion collects and analyzes jobs.
2. The dashboard lists matching jobs.
3. Review the generated resume and outreach draft.
4. Click **Approve to apply**.
5. The dashboard then shows **Open application page**, which opens the original job URL.
6. You submit the application manually outside the agent.
7. Click **Mark applied** when finished.

No code path submits applications automatically.

## Notes about job boards

LinkedIn, Indeed, Glassdoor, and JobRight may change markup, rate-limit traffic, or require authentication in some regions. The Playwright adapters use public search pages and conservative selectors. Monitor logs and update selectors in `app/scrapers/sources.py` as needed.

## AWS Lightsail deployment

See [docs/aws-lightsail-deployment.md](docs/aws-lightsail-deployment.md).
