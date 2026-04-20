"""HTTP client for OpenProject API v3 with auth, rate-limit retry, and HAL helpers."""

from __future__ import annotations

import base64
import re
import sys
import time
from pathlib import Path
from typing import Any

import httpx

from openproject_skill.config import get_config


class OpenProjectError(Exception):
    def __init__(self, message: str, status_code: int | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code


# ---------------------------------------------------------------------------
# HTTP client
# ---------------------------------------------------------------------------

def _auth_header() -> str:
    cfg = get_config()
    token = base64.b64encode(f"apikey:{cfg.api_token}".encode()).decode()
    return f"Basic {token}"


def op_fetch(
    path: str,
    *,
    method: str = "GET",
    json_body: dict[str, Any] | None = None,
    data: bytes | None = None,
    extra_headers: dict[str, str] | None = None,
    retries: int = 3,
) -> Any:
    """Make an authenticated request to the OpenProject API.

    Returns parsed JSON (or None for 204).
    Raises OpenProjectError on non-2xx responses.
    """
    cfg = get_config()
    url = path if path.startswith("http") else f"{cfg.base_url}{path}"

    headers: dict[str, str] = {
        "Authorization": _auth_header(),
        "Accept": "application/json",
    }
    if extra_headers:
        headers.update(extra_headers)

    kwargs: dict[str, Any] = {"method": method, "url": url, "headers": headers}

    if json_body is not None:
        headers.setdefault("Content-Type", "application/json")
        kwargs["json"] = json_body
    elif data is not None:
        kwargs["content"] = data
    else:
        headers.setdefault("Content-Type", "application/json")

    for attempt in range(1, retries + 1):
        with httpx.Client(timeout=60) as client:
            resp = client.request(**kwargs)

        if resp.status_code == 429:
            retry_after = int(resp.headers.get("retry-after", "5"))
            backoff = retry_after * attempt
            if attempt < retries:
                print(f"Rate limited — retrying in {backoff}s (attempt {attempt}/{retries})", file=sys.stderr)
                time.sleep(backoff)
                continue

        if resp.status_code == 204:
            return None

        body = resp.text
        try:
            result = resp.json()
        except Exception:
            result = None

        if not resp.is_success:
            if result:
                msg = (
                    result.get("message")
                    or result.get("errorIdentifier")
                    or str(result.get("_embedded", {}).get("errors", body))
                )
            else:
                msg = body or resp.reason_phrase
            raise OpenProjectError(msg, status_code=resp.status_code)

        return result

    raise OpenProjectError("Max retries exceeded")


# ---------------------------------------------------------------------------
# HAL helpers
# ---------------------------------------------------------------------------

def hal_link(obj: dict[str, Any], rel: str) -> str:
    """Extract a human-readable label from a HAL _links entry."""
    link = (obj.get("_links") or {}).get(rel)
    if not link or not isinstance(link, dict):
        return "?"
    title = link.get("title")
    if title:
        return title
    href = link.get("href") or ""
    return href.rsplit("/", 1)[-1] if href else "?"


def hal_id(obj: dict[str, Any], rel: str) -> str | None:
    """Extract the numeric ID from a HAL _links href."""
    href = (obj.get("_links") or {}).get(rel, {}).get("href", "")
    if not href:
        return None
    m = re.search(r"/(\d+)$", href)
    return m.group(1) if m else None


# ---------------------------------------------------------------------------
# Duration parser — human-friendly to ISO 8601
# ---------------------------------------------------------------------------

_ISO_DURATION_RE = re.compile(r"^P(?:\d+[YMWD])*(?:T(?:\d+[HMS])+)?$", re.IGNORECASE)
_HUMAN_DURATION_RE = re.compile(
    r"(?:(\d+(?:\.\d+)?)\s*d)?\s*(?:(\d+(?:\.\d+)?)\s*h)?\s*(?:(\d+(?:\.\d+)?)\s*m)?",
    re.IGNORECASE,
)


def parse_duration(value: str) -> str:
    """Convert human-friendly duration to ISO 8601.

    Accepts:
      - Already ISO 8601: "PT8H", "P3D" -> returned as-is
      - Human shorthand: "8h" -> "PT8H", "3d" -> "P3D", "2.5h" -> "PT2H30M",
        "1d4h" -> "P1DT4H", "30m" -> "PT30M"
    """
    value = value.strip()
    if _ISO_DURATION_RE.match(value):
        return value.upper()

    m = _HUMAN_DURATION_RE.match(value)
    if not m or not any(m.groups()):
        raise ValueError(f"Cannot parse duration: {value!r}")

    days_raw = float(m.group(1) or 0)
    hours_raw = float(m.group(2) or 0)
    minutes_raw = float(m.group(3) or 0)

    days = int(days_raw)
    remaining_day_hours = (days_raw - days) * 24
    hours_raw += remaining_day_hours

    total_minutes = hours_raw * 60 + minutes_raw
    hours = int(total_minutes // 60)
    minutes = int(total_minutes % 60)

    parts_date = f"{days}D" if days else ""
    parts_time = ""
    if hours:
        parts_time += f"{hours}H"
    if minutes:
        parts_time += f"{minutes}M"

    if not parts_date and not parts_time:
        return "PT0H"

    result = "P"
    if parts_date:
        result += parts_date
    if parts_time:
        result += f"T{parts_time}"
    return result


# ---------------------------------------------------------------------------
# Link resolution helpers
# ---------------------------------------------------------------------------

def resolve_user_href(user_id_or_me: str) -> str:
    """Return the API href for a user. Handles 'me', numeric IDs, and usernames."""
    if user_id_or_me.lower() == "me":
        me = op_fetch("/users/me")
        return f"/api/v3/users/{me['id']}"

    # If it looks like a numeric ID, use it directly
    if user_id_or_me.isdigit():
        return f"/api/v3/users/{user_id_or_me}"

    # Otherwise, look up the user by name (partial match via ~ operator)
    import json
    filters = [{"name": {"operator": "~", "values": [user_id_or_me]}}]
    resp = op_fetch(f"/users?pageSize=1&filters={json.dumps(filters)}")
    elements = resp.get("_embedded", {}).get("elements", [])
    if elements:
        return f"/api/v3/users/{elements[0]['id']}"

    # Fallback: couldn't find user — will likely fail with a clear API error later
    return f"/api/v3/users/{user_id_or_me}"


def resolve_user_id(user_id_or_name: str) -> str:
    """Resolve 'me' / numeric id / username to a numeric user id string (for filters)."""
    href = resolve_user_href(user_id_or_name)
    return href.rsplit("/", 1)[-1]


def resolve_status_href(name: str) -> str | None:
    statuses = op_fetch("/statuses")
    for s in statuses.get("_embedded", {}).get("elements", []):
        if s["name"].lower() == name.lower():
            return f"/api/v3/statuses/{s['id']}"
    return None


def resolve_open_status_ids() -> list[str]:
    """Return all non-terminal (isClosed == False) status ids as strings."""
    resp = op_fetch("/statuses")
    return [
        str(s["id"])
        for s in resp.get("_embedded", {}).get("elements", [])
        if not s.get("isClosed", False)
    ]


def resolve_priority_href(name: str) -> str | None:
    priorities = op_fetch("/priorities")
    for p in priorities.get("_embedded", {}).get("elements", []):
        if p["name"].lower() == name.lower():
            return f"/api/v3/priorities/{p['id']}"
    return None


def resolve_type_href(project_id: str | int, name: str) -> str | None:
    types = op_fetch(f"/projects/{project_id}/types")
    for t in types.get("_embedded", {}).get("elements", []):
        if t["name"].lower() == name.lower():
            return f"/api/v3/types/{t['id']}"
    return None


def resolve_version_href(project_id: str | int, name_or_id: str) -> str | None:
    versions = op_fetch(f"/projects/{project_id}/versions")
    for v in versions.get("_embedded", {}).get("elements", []):
        if str(v["id"]) == name_or_id or v["name"].lower() == name_or_id.lower():
            return f"/api/v3/versions/{v['id']}"
    return None


def resolve_category_href(project_id: str | int, name_or_id: str) -> str | None:
    categories = op_fetch(f"/projects/{project_id}/categories")
    for c in categories.get("_embedded", {}).get("elements", []):
        if str(c["id"]) == name_or_id or c["name"].lower() == name_or_id.lower():
            return f"/api/v3/categories/{c['id']}"
    return None


# ---------------------------------------------------------------------------
# File helpers
# ---------------------------------------------------------------------------

def safe_path(p: str) -> str:
    from pathlib import PurePosixPath
    normalized = PurePosixPath(p).as_posix()
    if ".." in normalized:
        print("ERROR: Path traversal detected — '..' is not allowed", file=sys.stderr)
        sys.exit(1)
    return normalized.lstrip("/")


def check_file_size(file_path: str) -> int:
    cfg = get_config()
    size = Path(file_path).stat().st_size
    if size > cfg.max_file_size:
        mb_size = size / 1_048_576
        mb_limit = cfg.max_file_size / 1_048_576
        print(f"ERROR: File exceeds size limit ({mb_size:.1f} MB > {mb_limit:.1f} MB)", file=sys.stderr)
        sys.exit(1)
    return size