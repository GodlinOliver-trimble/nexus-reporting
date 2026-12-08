#!/usr/bin/env python3
"""Small JSON API for the report UI.

    GET /api/tickets/<cis|etools>?days=N   -> tickets created in the last N days
Run:  python3 api.py   (listens on 127.0.0.1:8000)
"""
import json
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

import jira_common as jc

jc.load_env()
import os  # noqa: E402  (after load_env so .env is already applied)

STANDARD_FIELDS = [
    "summary", "status", "priority", "issuetype", "assignee", "reporter",
    "created", "updated", "resolutiondate", "labels",
]
MAX_DAYS = 365

SOURCES = {
    "cis": {
        "base_env": "JIRA_BASE_URL",
        "token_env": "JIRA_API_TOKEN",
        "jql": (
            'project = "Business Applications Support" '
            'AND "Customer Request Type" in ("DX Support Request (APP)") '
            'AND "DX Categorization" = AXP AND createdDate >= -{days}d'
        ),
        "custom": {"Customer Request Type": "requestType", "DX Categorization": "dxCategorization"},
    },
    "etools": {
        "base_env": "ETOOLS_JIRA_BASE_URL",
        "token_env": "ETOOLS_JIRA_API_TOKEN",
        "jql": 'reporter in (svcacct_xops_itsm) AND project = "NEX" AND createdDate >= -{days}d',
        "custom": {},
    },
}


def fetch(source, days):
    cfg = SOURCES[source]
    base = os.environ.get(cfg["base_env"], "").rstrip("/")
    token = os.environ.get(cfg["token_env"])
    if not base or not token:
        raise jc.JiraError(f"{cfg['base_env']} / {cfg['token_env']} missing in .env")
    session = jc.make_session(token)
    custom = jc.field_ids(session, base, cfg["custom"]) if cfg["custom"] else {}
    jql = cfg["jql"].format(days=days)
    issues = jc.search(session, base, jql, STANDARD_FIELDS + list(custom.values()))
    tickets = []
    for issue in issues:
        f = issue["fields"]
        t = {
            "key": issue["key"],
            "summary": f.get("summary"),
            "url": f"{base}/browse/{issue['key']}",
            "type": jc.name_of(f.get("issuetype")),
            "status": jc.name_of(f.get("status")),
            "priority": jc.name_of(f.get("priority")),
            "assignee": jc.name_of(f.get("assignee")),
            "reporter": jc.name_of(f.get("reporter")),
            "created": f.get("created"),
            "updated": f.get("updated"),
            "resolved": f.get("resolutiondate"),
            "labels": f.get("labels") or [],
        }
        for label, out_key in cfg["custom"].items():
            if label in custom:
                t[out_key] = jc.name_of(f.get(custom[label]))
        tickets.append(t)
    return {"source": source, "days": days, "jql": jql, "count": len(tickets), "tickets": tickets}


class Handler(BaseHTTPRequestHandler):
    def _send(self, status, body):
        data = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url = urlparse(self.path)
        parts = url.path.strip("/").split("/")
        if len(parts) != 3 or parts[:2] != ["api", "tickets"] or parts[2] not in SOURCES:
            return self._send(404, {"error": "not found"})
        try:
            days = int(parse_qs(url.query).get("days", ["7"])[0])
        except ValueError:
            return self._send(400, {"error": "days must be an integer"})
        if not 1 <= days <= MAX_DAYS:
            return self._send(400, {"error": f"days must be between 1 and {MAX_DAYS}"})
        try:
            self._send(200, fetch(parts[2], days))
        except Exception as exc:  # report Jira/network failures to the UI
            self._send(502, {"error": str(exc)})

    def log_message(self, fmt, *args):
        sys.stderr.write("%s - %s\n" % (self.address_string(), fmt % args))


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", 8000), Handler)
    print("API listening on http://127.0.0.1:8000")
    server.serve_forever()
