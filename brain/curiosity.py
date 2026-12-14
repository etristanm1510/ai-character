"""Keeps Hoops's curiosity wide.

- Now and then a random "spark" drifts by: a far-away subject Hoops has never
  met. Hoops can follow it or ignore it; nothing is forced.
- A wonder list: questions Hoops collects and comes back to later.
"""

import json
import random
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


def context(diary, reading, web, with_spark=True):
    lines = []
    if with_spark and random.random() < 0.6:
        lines.append(f"A stray thought drifts by: you have never really thought about {random.choice(SPARKS)}. "
                     "(Only if it interests you; it's fine to stay with what you're into.)")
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
