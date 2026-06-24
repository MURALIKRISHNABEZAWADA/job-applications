CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

CREATE TYPE application_status AS ENUM (
  'pending_review',
  'approved',
  'ready_to_apply',
  'rejected'
);

CREATE TABLE IF NOT EXISTS jobs (
  id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
  job_hash VARCHAR(64) NOT NULL UNIQUE,
  source VARCHAR(80) NOT NULL,
  company VARCHAR(255) NOT NULL,
  title VARCHAR(255) NOT NULL,
  location VARCHAR(255),
  remote BOOLEAN NOT NULL DEFAULT FALSE,
  job_url TEXT NOT NULL,
  apply_url TEXT,
  posted_at TIMESTAMPTZ NOT NULL,
  discovered_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  description TEXT,
  description_fetched_at TIMESTAMPTZ,
  recruiter_name VARCHAR(255),
  recruiter_email VARCHAR(255),
  recruiter_profile_url TEXT,
  match_score INTEGER CHECK (match_score BETWEEN 0 AND 100),
  missing_skills JSONB,
  ats_suggestions JSONB,
  tailored_resume TEXT,
  recruiter_email_draft TEXT,
  analysis_model VARCHAR(120),
  analyzed_at TIMESTAMPTZ,
  application_status application_status NOT NULL DEFAULT 'pending_review',
  approved_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS ix_jobs_source ON jobs (source);
CREATE INDEX IF NOT EXISTS ix_jobs_company ON jobs (company);
CREATE INDEX IF NOT EXISTS ix_jobs_title ON jobs (title);
CREATE INDEX IF NOT EXISTS ix_jobs_remote ON jobs (remote);
CREATE INDEX IF NOT EXISTS ix_jobs_posted_at ON jobs (posted_at);
CREATE INDEX IF NOT EXISTS ix_jobs_discovered_at ON jobs (discovered_at);
CREATE INDEX IF NOT EXISTS ix_jobs_recruiter_email ON jobs (recruiter_email);
CREATE INDEX IF NOT EXISTS ix_jobs_match_score ON jobs (match_score);
CREATE INDEX IF NOT EXISTS ix_jobs_analyzed_at ON jobs (analyzed_at);
CREATE INDEX IF NOT EXISTS ix_jobs_application_status ON jobs (application_status);
