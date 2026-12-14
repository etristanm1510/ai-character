"""Hoops's own schedule and long-term projects.

Kept apart from hoops.py so it is easy to read on its own:
  - Hoops chooses how long to sleep until their next wake.
  - Hoops can start projects (things they want to do or learn over days),
    work on them across wakes, finish them, or drop them.
"""

from datetime import datetime, timedelta

# ---------------------------------------------------------------- next wake

# Hoops picks one of these (minutes). GitHub checks every 15 minutes.
WAKE_CHOICES = [15, 30, 60, 120, 240, 480]
LOW_MONEY_MIN_WAIT = 120   # when thinking money runs low, Hoops can't wake more often than this


def wake_schema():
    return {"type": "string", "enum": [str(m) for m in WAKE_CHOICES],
            "description": "minutes until you want to wake up again: sooner if something is going on "
                           "or you are excited, later if you are sleepy or content"}


def set_next_wake(state, d, now, low_money):
    try:
        minutes = int(d.get("next_wake_minutes", 60))
    except (TypeError, ValueError):
        minutes = 60
    if minutes not in WAKE_CHOICES:
        minutes = 60
    if low_money:
        minutes = max(minutes, LOW_MONEY_MIN_WAIT)
    state["next_wake"] = (now + timedelta(minutes=minutes)).isoformat(timespec="seconds")
    state["chose_to_sleep_minutes"] = minutes
    return minutes


# ---------------------------------------------------------------- projects

MAX_ACTIVE = 3
PROJECT_MOVES = ["none", "start", "work", "finish", "drop"]


def new_projects():
    return {"projects": []}


def active(projects):
    return [p for p in projects["projects"] if p["status"] == "active"]


def project_schema_props(projects):
    ids = [p["id"] for p in active(projects)] or ["none"]
    return {
        "project_move": {"type": "string", "enum": PROJECT_MOVES,
                         "description": "start a new project, work on / finish / drop one of yours, or none"},
        "project_id": {"type": "string", "enum": ids + (["none"] if "none" not in ids else []),
                       "description": "which of your projects (for work, finish, drop), else none"},
        "project_title": {"type": "string",
                          "description": "for start: a short name for the new project, else empty"},
        "project_why": {"type": "string",
                        "description": "for start: why you want to do it, else empty"},
        "project_note": {"type": "string",
                         "description": "what you actually did on it this time, what you learned, or what's next. Empty for none"},
    }


def projects_context(projects):
    act = active(projects)
    done = [p for p in projects["projects"] if p["status"] == "done"][-5:]
    lines = ["\nYour projects (things you chose to work on over many days):"]
    if not act:
        lines.append("- none yet. You can start one whenever something makes you want to do, make, "
                     "learn or figure out something bigger than one moment.")
    for p in act:
        lines.append(f'- id {p["id"]}: "{p["title"]}" (because {p["why"]})')
        for s in p["log"][-4:]:
            lines.append(f"    · {s['note']}")
    if done:
        lines.append("Projects you finished: " + "; ".join(p["title"] for p in done))
    return "\n".join(lines)


def apply_project(d, projects, stamp):
    """Returns a one-line summary for the log, or ''."""
    move = d.get("project_move", "none")
    note = (d.get("project_note") or "").strip()[:500]
    if move == "start":
        title = (d.get("project_title") or "").strip()[:80]
        if not title or len(active(projects)) >= MAX_ACTIVE:
            return ""
        pid = f"p{len(projects['projects']) + 1}"
        projects["projects"].append({
            "id": pid, "title": title, "why": (d.get("project_why") or "").strip()[:200],
            "status": "active", "started": stamp, "ended": None,
            "log": [{"time": stamp, "note": note}] if note else [],
        })
        return f"started project: {title}"
    if move in ("work", "finish", "drop"):
        p = next((p for p in active(projects) if p["id"] == d.get("project_id")), None)
        if not p:
            return ""
        if note:
            p["log"].append({"time": stamp, "note": note})
            p["log"] = p["log"][-60:]
        if move != "work":
            p["status"], p["ended"] = ("done" if move == "finish" else "dropped"), stamp
        return f"{move} project: {p['title']}"
    return ""
