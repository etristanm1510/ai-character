"""Cheap check run every 15 minutes: is it time for Hoops to wake?

Prints "yes" or "no". Wakes when Hoops's chosen time has come, or when
Emilio (the repo owner) has a note waiting. Needs no extra packages.
"""

import json
import os
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def owner_note_waiting():
    repo, token = os.environ.get("GITHUB_REPOSITORY", ""), os.environ.get("GITHUB_TOKEN", "")
    if not (repo and token):
        return False
    req = urllib.request.Request(
        f"https://api.github.com/repos/{repo}/issues?state=open&labels=note-for-hoops&per_page=30",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json",
                 "User-Agent": "hoops-brain"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            issues = json.loads(r.read().decode())
    except Exception:
        return False
    owner = repo.split("/")[0].lower()
    return any(i["user"]["login"].lower() == owner and "pull_request" not in i for i in issues)


def main():
    state = json.loads((ROOT / "memory" / "state.json").read_text(encoding="utf-8"))
    nxt = state.get("next_wake")
    now = datetime.now(timezone.utc)
    # Two minutes of slack, because GitHub's 15-minute checks don't land exactly on time.
    due = not nxt or (datetime.fromisoformat(nxt) - now).total_seconds() < 120
    if due:
        print("yes")
    elif owner_note_waiting():
        print("yes")
    else:
        print("no")


if __name__ == "__main__":
    main()
