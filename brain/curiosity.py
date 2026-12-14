"""Keeps Hoops's curiosity wide.

- Notices when Hoops keeps circling the same few things and says so (things
  get a little dull when you do them again and again).
- Now and then a random "spark" drifts by: a far-away subject Hoops has never
  met. Hoops can follow it or ignore it; nothing is forced.
- A wonder list: questions Hoops collects and comes back to later.
"""

import json
import random
import re
from collections import Counter
from pathlib import Path

MEM = Path(__file__).resolve().parent.parent / "memory"
WONDERS_FILE = MEM / "wonders.json"
MAX_OPEN = 20

SPARKS = [
    "volcanoes", "how bridges stay up", "jazz", "the moon", "origami", "octopuses", "ancient Egypt",
    "how bread rises", "chess", "northern lights", "how airplanes fly", "bees and their dances",
    "deserts", "the deep sea", "dinosaurs", "how music is written", "rainbows", "robots",
    "the history of maps", "mushrooms", "the stars sailors used to navigate", "kites", "glass blowing",
    "how languages change", "penguins", "the Amazon rainforest", "trains", "poetry", "painting with light",
    "how the internet works", "earthquakes", "chocolate", "snowflakes", "the Olympic Games", "pyramids",
    "lighthouses", "honey", "how clocks work", "whales and their songs", "the Silk Road", "fireflies",
    "coral reefs", "magic tricks", "how cities are planned", "the human heart", "comets", "puzzles",
    "Costa Rica's volcanoes and cloud forests", "sloths", "board games", "how photos are taken",
    "dance", "medieval castles", "tea", "how rivers shape land", "inventors", "the Moon landing",
    "how video games are made", "spiders and their webs", "storms", "gardening", "sign language",
    "the periodic table", "space telescopes", "animated films", "the Arctic", "knots", "pottery",
    "how vaccines work", "famous libraries", "bicycles", "tides", "math puzzles", "folk tales",
    "architecture", "recycling", "migration of birds", "the history of writing", "deserts at night",
]

STOP = set("""a an and the of to in on at for with by from about my me i is are was were be it its this that
what why how do does did can could would should will just some more most very like into out up down over
look looking find finding see seeing things thing something other their there them they you your again then
than so not no yes or if as but all any each when where who which while also new pond hoops near first maybe""".split())

_wonders = {"open": [], "explored": []}


def load():
    global _wonders
    if WONDERS_FILE.exists():
        _wonders = json.loads(WONDERS_FILE.read_text(encoding="utf-8"))
    _wonders.setdefault("open", [])
    _wonders.setdefault("explored", [])
    return _wonders


def save():
    WONDERS_FILE.write_text(json.dumps(_wonders, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def _words(text):
    return [w for w in re.findall(r"[a-z]+", (text or "").lower()) if len(w) > 3 and w not in STOP]


def recent_focus(diary, reading, web, n=10):
    """Words Hoops keeps coming back to across their last few wakes, reads and searches."""
    bits = [e.get("what", "") for e in diary[-n:]]
    bits += [r.get("topic", "") + " " + r.get("title", "") for r in reading.get("log", [])[-5:]]
    for t in web.get("log", [])[-5:]:
        bits += t.get("searches", []) + [t.get("topic", ""), t.get("wanted", "")]
    counts = Counter()
    for b in bits:
        counts.update(set(_words(b)))   # count each word once per item
    return [w for w, c in counts.most_common(6) if c >= 3]


def context(diary, reading, web, with_spark=True):
    lines = []
    focus = recent_focus(diary, reading, web)
    if focus:
        lines.append(f"\nLately your mind keeps coming back to: {', '.join(focus)}. You've spent a lot of time on that, "
                     "so it feels a bit familiar now. Something new, or something completely different, might feel more exciting.")
    if with_spark and random.random() < 0.6:
        lines.append(f"A stray thought drifts by: you have never thought about {random.choice(SPARKS)}. "
                     "(Only if it interests you.)")
    if _wonders["open"]:
        lines.append("Questions on your wonder list: " + "; ".join(f'[{w["id"]}] {w["q"]}' for w in _wonders["open"][-10:]))
    return "\n".join(lines)


def schema_props():
    ids = [w["id"] for w in _wonders["open"]] + ["none"]
    return {
        "new_wonder": {"type": "string",
                       "description": "a new question you want to explore someday (anything at all), or empty"},
        "explored_wonder": {"type": "string", "enum": ids,
                            "description": "a question from your wonder list that you explored this time, or none"},
    }


def apply(d, stamp):
    q = (d.get("new_wonder") or "").strip()[:200]
    if q and q.lower() not in {w["q"].lower() for w in _wonders["open"]}:
        n = len(_wonders["open"]) + len(_wonders["explored"]) + 1
        _wonders["open"].append({"id": f"w{n}", "q": q, "time": stamp})
        _wonders["open"] = _wonders["open"][-MAX_OPEN:]
    done = d.get("explored_wonder")
    for w in list(_wonders["open"]):
        if w["id"] == done:
            _wonders["open"].remove(w)
            _wonders["explored"] = (_wonders["explored"] + [{**w, "explored": stamp}])[-100:]
