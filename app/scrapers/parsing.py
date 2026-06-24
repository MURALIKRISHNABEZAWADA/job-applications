import re
from datetime import UTC, datetime, timedelta
from urllib.parse import urljoin


REMOTE_PATTERN = re.compile(r"\b(remote|work from home|wfh|anywhere)\b", re.IGNORECASE)
EMAIL_PATTERN = re.compile(r"\b[A-Z0-9._%+-]+@[A-Z0-9.-]+\.[A-Z]{2,}\b", re.IGNORECASE)


def is_remote(*values: str | None) -> bool:
    return any(value and REMOTE_PATTERN.search(value) for value in values)


def title_allowed(title: str, allowed_titles: tuple[str, ...]) -> bool:
    normalized = title.lower()
    return any(allowed.lower() in normalized for allowed in allowed_titles)


def make_absolute_url(base_url: str, href: str | None) -> str | None:
    if not href:
        return None
    return urljoin(base_url, href)


def extract_email(text: str | None) -> str | None:
    if not text:
        return None
    match = EMAIL_PATTERN.search(text)
    return match.group(0) if match else None


def parse_posted_at(raw: str | None, now: datetime | None = None) -> datetime | None:
    if not raw:
        return None

    now = now or datetime.now(UTC)
    text = raw.strip().lower()

    for fmt in ("%Y-%m-%d", "%m/%d/%Y", "%b %d, %Y", "%B %d, %Y"):
        try:
            parsed = datetime.strptime(text.title(), fmt)
            return parsed.replace(tzinfo=UTC)
        except ValueError:
            continue

    if "today" in text or "just posted" in text or "moments ago" in text:
        return now
    if "yesterday" in text:
        return now - timedelta(days=1)

    match = re.search(r"(\d+)\s*(minute|minutes|min|hour|hours|hr|hrs|day|days|d)\b", text)
    if not match:
        return None

    amount = int(match.group(1))
    unit = match.group(2)
    if unit.startswith(("minute", "min")):
        return now - timedelta(minutes=amount)
    if unit.startswith(("hour", "hr")):
        return now - timedelta(hours=amount)
    return now - timedelta(days=amount)
