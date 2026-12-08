#!/usr/bin/env python3
"""Fetch Jira tickets matching a JQL filter and list their details (Jira Server/Data Center)."""
import os
import sys
from pathlib import Path

import requests


def load_env(path=Path(__file__).with_name(".env")):
    """Load KEY=VALUE lines from .env into os.environ (no extra dependency)."""
    if not path.exists():
        return
    for line in path.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.split("=", 1)
            os.environ.setdefault(key.strip(), value.strip().strip("\"'"))


load_env()

def require(name):
    return os.environ.get(name) or sys.exit(f"{name} missing: set it in .env")


JIRA_BASE_URL = require("JIRA_BASE_URL")
JIRA_EMAIL = require("JIRA_EMAIL")  # not needed for PAT Bearer auth; kept for reference
JIRA_API_TOKEN = require("JIRA_API_TOKEN")

JQL = (
    'project = "Business Applications Support" '
    'AND "Customer Request Type" in ("DX Support Request (APP)") '
    'AND "DX Categorization" = AXP '
    "AND createdDate >= -7d"
)

# Extra custom fields to show, looked up by display name.
CUSTOM_FIELD_NAMES = ["Customer Request Type", "DX Categorization"]
STANDARD_FIELDS = [
    "summary", "status", "priority", "issuetype", "assignee", "reporter",
    "created", "updated", "resolutiondate", "labels",
]


def resolve_custom_fields(session, base):
    """Map custom field display names to their ids (e.g. customfield_10042)."""
    resp = session.get(f"{base}/rest/api/2/field", timeout=30)
    resp.raise_for_status()
    by_name = {f["name"]: f["id"] for f in resp.json()}
    return {name: by_name[name] for name in CUSTOM_FIELD_NAMES if name in by_name}


def fetch_issues(session, base, fields):
    """Yield all issues for JQL, paging with startAt."""
    url = f"{base}/rest/api/2/search"
    start, page = 0, 100
    while True:
        payload = {"jql": JQL, "fields": fields, "startAt": start, "maxResults": page}
        resp = session.post(url, json=payload, timeout=60)
        if not resp.ok:
            sys.exit(f"Jira error {resp.status_code}: {resp.text[:500]}")
        data = resp.json()
        issues = data.get("issues", [])
        yield from issues
        start += len(issues)
        if not issues or start >= data.get("total", 0):
            break


def name_of(value):
    """Render a Jira field value (user/option/status/etc.) as plain text."""
    if value is None:
        return "-"
    if isinstance(value, dict):
        if "requestType" in value:  # Service Desk "Customer Request Type"
            return value["requestType"].get("name", "-")
        return value.get("displayName") or value.get("value") or value.get("name") or str(value)
    if isinstance(value, list):
        return ", ".join(name_of(v) for v in value) or "-"
    return str(value)


def main():
    base = JIRA_BASE_URL.rstrip("/")
    session = requests.Session()
    session.headers.update({
        "Accept": "application/json",
        "Authorization": f"Bearer {JIRA_API_TOKEN}",
    })

    custom = resolve_custom_fields(session, base)
    fields = STANDARD_FIELDS + list(custom.values())

    count = 0
    for issue in fetch_issues(session, base, fields):
        f = issue["fields"]
        count += 1
        print(f"{issue['key']}  {f.get('summary')}")
        print(f"  URL:        {base}/browse/{issue['key']}")
        print(f"  Type:       {name_of(f.get('issuetype'))}")
        print(f"  Status:     {name_of(f.get('status'))}")
        print(f"  Priority:   {name_of(f.get('priority'))}")
        print(f"  Assignee:   {name_of(f.get('assignee'))}")
        print(f"  Reporter:   {name_of(f.get('reporter'))}")
        print(f"  Created:    {f.get('created')}")
        print(f"  Updated:    {f.get('updated')}")
        print(f"  Resolved:   {f.get('resolutiondate') or '-'}")
        print(f"  Labels:     {name_of(f.get('labels'))}")
        for label, field_id in custom.items():
            print(f"  {label + ':':<11} {name_of(f.get(field_id))}")
        print()

    print(f"Total tickets: {count}")


if __name__ == "__main__":
    main()
