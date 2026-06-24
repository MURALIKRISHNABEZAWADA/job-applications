CREATE TYPE job_status AS ENUM (
  'NEW',
  'REVIEWED',
  'APPROVED_TO_APPLY',
  'APPLIED',
  'REJECTED'
);

CREATE TABLE IF NOT EXISTS jobs (
  id SERIAL PRIMARY KEY,
  source VARCHAR(50) NOT NULL,
  source_job_id VARCHAR(255),
  company VARCHAR(255) NOT NULL,
  title VARCHAR(255) NOT NULL,
  location VARCHAR(255),
  remote BOOLEAN NOT NULL DEFAULT TRUE,
  job_url TEXT NOT NULL,
  posted_at TIMESTAMPTZ,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  full_description TEXT NOT NULL DEFAULT '',
  description_hash VARCHAR(64),
  recruiter_name VARCHAR(255),
  recruiter_email VARCHAR(320),
  status job_status NOT NULL DEFAULT 'NEW',
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE UNIQUE INDEX IF NOT EXISTS uq_jobs_source_source_job_id
  ON jobs (source, source_job_id)
  WHERE source_job_id IS NOT NULL;

CREATE UNIQUE INDEX IF NOT EXISTS uq_jobs_job_url ON jobs (job_url);
CREATE INDEX IF NOT EXISTS ix_jobs_source ON jobs (source);
CREATE INDEX IF NOT EXISTS ix_jobs_company ON jobs (company);
CREATE INDEX IF NOT EXISTS ix_jobs_title ON jobs (title);
CREATE INDEX IF NOT EXISTS ix_jobs_remote ON jobs (remote);
CREATE INDEX IF NOT EXISTS ix_jobs_posted_at ON jobs (posted_at);
CREATE INDEX IF NOT EXISTS ix_jobs_discovered_at ON jobs (discovered_at);
CREATE INDEX IF NOT EXISTS ix_jobs_description_hash ON jobs (description_hash);
CREATE INDEX IF NOT EXISTS ix_jobs_recruiter_email ON jobs (recruiter_email);
CREATE INDEX IF NOT EXISTS ix_jobs_status ON jobs (status);

CREATE TABLE IF NOT EXISTS job_analyses (
  id SERIAL PRIMARY KEY,
  job_id INTEGER NOT NULL UNIQUE REFERENCES jobs(id) ON DELETE CASCADE,
  match_score INTEGER NOT NULL CHECK (match_score >= 0 AND match_score <= 100),
  missing_skills JSONB NOT NULL DEFAULT '[]'::jsonb,
  ats_suggestions JSONB NOT NULL DEFAULT '[]'::jsonb,
  tailored_resume TEXT NOT NULL,
  recruiter_email_draft TEXT,
  model VARCHAR(100) NOT NULL,
  raw_response JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_job_analyses_match_score ON job_analyses (match_score);
