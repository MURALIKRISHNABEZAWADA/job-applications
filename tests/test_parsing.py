from datetime import UTC, datetime, timedelta

from app.scrapers.parsing import is_remote, parse_posted_at, title_allowed


def test_title_filter_accepts_required_roles() -> None:
    allowed = ("Data Analyst", "Data Scientist", "Business Analyst", "Analytics Engineer")
    assert title_allowed("Senior Data Analyst, Product", allowed)
    assert title_allowed("Analytics Engineer - Remote", allowed)
    assert not title_allowed("Backend Engineer", allowed)


def test_remote_filter_matches_common_terms() -> None:
    assert is_remote("Data Scientist", "Remote - United States")
    assert is_remote("Business Analyst", "Work from home")
    assert not is_remote("Data Analyst", "New York, NY")


def test_parse_posted_at_relative_days() -> None:
    now = datetime(2026, 6, 24, 18, 0, tzinfo=UTC)
    parsed = parse_posted_at("2 days ago", now=now)
    assert parsed == now - timedelta(days=2)
