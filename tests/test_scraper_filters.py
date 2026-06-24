from datetime import datetime, timedelta, timezone

from app.scrapers.base import JobLead, keep_candidate, parse_relative_posted_at, title_matches


TARGETS = ["Data Analyst", "Data Scientist", "Business Analyst", "Analytics Engineer"]


def test_title_matches_target_roles():
    assert title_matches("Senior Data Analyst, Product", TARGETS)
    assert title_matches("Analytics Engineer - Remote", TARGETS)
    assert not title_matches("Backend Engineer", TARGETS)


def test_parse_relative_posted_at():
    posted_at = parse_relative_posted_at("2 days ago")
    assert posted_at is not None
    assert datetime.now(timezone.utc) - posted_at < timedelta(hours=49)


def test_keep_candidate_requires_remote_recent_target_role():
    lead = JobLead(
        source="test",
        company="Acme",
        title="Data Scientist",
        location="Remote",
        job_url="https://example.com/job",
        posted_at=datetime.now(timezone.utc) - timedelta(hours=10),
        full_description="Build truthful analytics products.",
    )
    assert keep_candidate(lead, TARGETS, posted_within_hours=72)


def test_keep_candidate_rejects_stale_or_non_remote_jobs():
    stale = JobLead(
        source="test",
        company="Acme",
        title="Data Analyst",
        location="Remote",
        job_url="https://example.com/stale",
        posted_at=datetime.now(timezone.utc) - timedelta(days=5),
    )
    onsite = JobLead(
        source="test",
        company="Acme",
        title="Data Analyst",
        location="New York, NY",
        job_url="https://example.com/onsite",
        posted_at=datetime.now(timezone.utc),
    )
    assert not keep_candidate(stale, TARGETS, posted_within_hours=72)
    assert not keep_candidate(onsite, TARGETS, posted_within_hours=72)
