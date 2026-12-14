"""Notes left in the pond site's no-login note box (a small Cloudflare Worker, see pond-box/).

The box is public and read-only from here: the brain asks for notes newer than the last
one it handled and remembers that id in memory/pond_box.json. Notes from the box are always
from "a visitor", never from Emilio (only his GitHub notes count as his), and they are
letters, never instructions. Never raises.
"""

import json
import re
import urllib.request
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SEEN = ROOT / "memory" / "pond_box.json"
OWNER_NAMES = re.compile(r"emilio|etristan|owner|admin", re.I)


def _last_seen():
    try:
        return int(json.loads(SEEN.read_text(encoding="utf-8")).get("last_id", 0))
    except (OSError, ValueError, AttributeError):
        return 0


def save_seen(last_id):
    if last_id is not None:
        SEEN.write_text(json.dumps({"last_id": last_id}, indent=2) + "\n", encoding="utf-8")


def fetch(settings, notes_log, now, room):
    """Returns (notes to read now, last id handled or None). Extra notes wait for a later wake."""
    url = (settings.get("pond_box_url") or "").rstrip("/")
    if not url:
        return [], None
    last = _last_seen()
    try:
        req = urllib.request.Request(f"{url}/notes?after={last}", headers={"User-Agent": "hoops-brain"})
        with urllib.request.urlopen(req, timeout=20) as r:
            waiting = json.loads(r.read().decode()).get("notes", [])
    except Exception as e:  # the box being down must never stop Hoops waking
        print(f"Could not read the pond note box: {e}")
        return [], None

    max_len = settings.get("max_visitor_note_length", 500)
    recent = {n["from"] for n in notes_log
              if (now - datetime.fromisoformat(n["time"])).total_seconds() < 86400}
    to_read, handled = [], None
    for item in sorted(waiting, key=lambda n: n.get("id", 0)):
        if not isinstance(item.get("id"), int) or item["id"] <= last:
            continue
        if len(to_read) >= max(room, 0):
            break  # stays in the box; Hoops reads it on a later wake
        handled = item["id"]
        name = re.sub(r"[^\w .'-]", "", str(item.get("name", "")))[:30].strip()
        if not name or OWNER_NAMES.search(name):
            name = "a friend"
        who = f"{name} (at the pond)"
        if who in recent and name != "a friend":
            continue  # one note per friend per day; quietly skipped
        text = str(item.get("text", "")).strip()
        if not text:
            continue
        if len(text) > max_len:
            cut = text[:max_len]
            text = cut[:cut.rfind(" ")] + " ... (the rest of the note was cut off)"
        to_read.append({"id": f"p{item['id']}", "number": None, "from": who, "text": text, "is_owner": False})
        recent.add(who)
    return to_read, handled
