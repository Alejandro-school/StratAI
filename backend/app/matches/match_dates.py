from datetime import datetime, timezone


def utc_match_date(value: object) -> str:
    """Normalize an absolute play time and keep unqualified or malformed dates unknown."""
    if not isinstance(value, str) or "T" not in value:
        return ""
    try:
        date = datetime.fromisoformat(value.replace("Z", "+00:00"))
        if date.tzinfo is not None:
            return date.astimezone(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")
    except (ValueError, OverflowError):
        pass
    return ""
