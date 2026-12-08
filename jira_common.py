"""Shared Jira helpers (Server/Data Center REST API v2, personal access token auth)."""
import os
from pathlib import Path

import requests


class JiraError(Exception):
    pass


def load_env(path=Path(__file__).with_name(".env")):
    """Load KEY=VALUE lines from .env into os.environ (no extra dependency)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


def make_session(token):
    session = requests.Session()
    session.headers.update({"Accept": "application/json", "Authorization": f"Bearer {token}"})
    return session


def field_ids(session, base, names):
    """Map custom field display names to ids (e.g. customfield_10042)."""
    resp = session.get(f"{base}/rest/api/2/field", timeout=30)
    if not resp.ok:
        raise JiraError(f"Jira error {resp.status_code} listing fields")
    by_name = {f["name"]: f["id"] for f in resp.json()}
    return {n: by_name[n] for n in names if n in by_name}


def search(session, base, jql, fields):
    """Return all issues matching JQL, paging with startAt."""
    issues, start = [], 0
    while True:
        payload = {"jql": jql, "fields": fields, "startAt": start, "maxResults": 100}
        resp = session.post(f"{base}/rest/api/2/search", json=payload, timeout=60)
        if not resp.ok:
            raise JiraError(f"Jira error {resp.status_code}: {resp.text[:300]}")
        data = resp.json()
        batch = data.get("issues", [])
        issues.extend(batch)
        start += len(batch)
        if not batch or start >= data.get("total", 0):
            return issues


def name_of(value):
    """Render a Jira field value (user/option/status/etc.) as plain text."""
    if value is None:
        return None
    if isinstance(value, dict):
        if "requestType" in value:  # Service Desk "Customer Request Type"
            return value["requestType"].get("name")
        return value.get("displayName") or value.get("value") or value.get("name")
    if isinstance(value, list):
        return ", ".join(filter(None, (name_of(v) for v in value))) or None
    return str(value)
