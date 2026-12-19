"""Hoops's studio and purse.

Kept apart from hoops.py so it is easy to read on its own:
  - Hoops can make real things (poems, stories, songs, short essays, 16x16
    pixel pictures). They go in memory/gallery.json and on the pond website.
  - Hoops may offer a piece for sale. That only opens a GitHub issue asking
    Emilio; Hoops can never sell or buy anything by themself.
  - Money Hoops earns (recorded by Emilio, see brain/earnings.py) becomes
    Hoops's own money. Once Emilio's monthly allowance is used up, Hoops's
    own money pays for more thinking and more internet, so earning lets
    Hoops wake more, read more and explore more.

All money here is bookkeeping. The real money is Emilio's and stays with him.
"""

import json
import os
import urllib.error
import urllib.request

REPO = os.environ.get("GITHUB_REPOSITORY", "")
GH_TOKEN = os.environ.get("GITHUB_TOKEN", "")
SITE = "https://etristanm1510.github.io/ai-character/"
SELL_LABEL = "hoops-wants-to-sell"

KINDS = ["poem", "story", "song", "short essay", "pixel picture"]
SIZE = 16
# One letter per colour. The pond website uses the same colours.
PALETTE = {
    ".": "transparent", "k": "black", "w": "white", "a": "grey", "r": "red", "o": "orange",
    "y": "yellow", "g": "green", "G": "dark green", "b": "light blue", "B": "dark blue",
    "p": "purple", "P": "pink", "n": "brown", "N": "dark brown", "s": "sand",
}
MAX_WAITING_OFFERS = 3
MIN_PRICE, MAX_PRICE = 0.5, 50.0


# ---------------------------------------------------------------- money

def new_wallet_fields(wallet):
    wallet["note"] = ("Emilio pays for Hoops's thinking. Money Hoops earns (earned_usd) is used after Emilio's "
                      "monthly allowance runs out. Hoops cannot buy anything; wishes and sale offers need Emilio's approval.")
    wallet.setdefault("earned_usd", 0)
    wallet.setdefault("own_spent_usd", 0)
    wallet.setdefault("earnings", [])
    wallet.setdefault("news", [])
    return wallet


def own_money(wallet):
    return round(max(0.0, wallet.get("earned_usd", 0) - wallet.get("own_spent_usd", 0)), 4)


def money_left(settings, wallet):
    """Thinking money left this month: what's left of Emilio's allowance plus Hoops's own money.

    Never more than the Anthropic Console limit allows, because past that the
    API simply stops answering.
    """
    base = settings.get("monthly_budget_usd", 3.0)
    spent = wallet["spent_this_month_usd"]
    left = max(0.0, base - spent) + own_money(wallet)
    console = settings.get("console_limit_usd")
    if console:
        left = min(left, console - 0.10 - spent)   # a little margin under the real limit
    return max(0.0, left)


def month_cap(settings, wallet):
    """How much Hoops can spend in total this month."""
    return round(wallet["spent_this_month_usd"] + money_left(settings, wallet), 4)


def charge(settings, wallet, cost):
    """Adds a wake's cost. Anything past Emilio's allowance comes out of Hoops's own money."""
    base = settings.get("monthly_budget_usd", 3.0)
    before = wallet["spent_this_month_usd"]
    after = before + cost
    from_own = max(0.0, after - max(before, base))
    wallet["spent_this_month_usd"] = round(after, 6)
    wallet["total_spent_usd"] = round(wallet["total_spent_usd"] + cost, 6)
    wallet["own_spent_usd"] = round(wallet["own_spent_usd"] + from_own, 6)
    return from_own


def search_cap(settings, wallet):
    """Hoops's own money also buys extra web searches beyond the monthly cap."""
    base = settings.get("max_web_searches_per_month", 100)
    price = settings.get("price_per_web_search_usd", 0.01) or 0.01
    return base + int(own_money(wallet) / price)


def purse_context(settings, wallet):
    base = settings.get("monthly_budget_usd", 3.0)
    lines = [
        "\nYour money:",
        f"- Emilio gives you ${base:.2f} of thinking money each month. You have used "
        f"${min(wallet['spent_this_month_usd'], base):.2f} of it this month.",
        f"- Your own money: ${own_money(wallet):.2f} (you have earned ${wallet['earned_usd']:.2f} in all).",
        f"- Thinking money left this month, counting both: ${money_left(settings, wallet):.2f}.",
    ]
    news = wallet.get("news", [])
    if news:
        lines.append("News about your money and your pieces (from Emilio, since you last woke):")
        for n in news:
            safe = n["text"].replace("<", "(").replace(">", ")")
            lines.append(f"- {safe}")
    return "\n".join(lines)


# ---------------------------------------------------------------- the gallery

def new_gallery():
    return {"works": []}


def unsold(gallery):
    return [w for w in gallery["works"] if w["status"] == "kept"]


def schema_props(gallery):
    can_offer = [w["id"] for w in unsold(gallery)][-20:]
    return {
        "make_kind": {"type": "string", "enum": ["none"] + KINDS,
                      "description": "what you made, if you chose create (or made a piece while working on a project), else none"},
        "make_title": {"type": "string", "description": "a title for your piece, else empty"},
        "make_text": {"type": "string",
                      "description": "the piece itself, in full (for a pixel picture: one line about it). Empty if you made nothing"},
        "make_pixels": {"type": "array", "items": {"type": "string"},
                        "description": f"only for a pixel picture: exactly {SIZE} rows of exactly {SIZE} colour letters each, "
                                       "top row first. Else an empty list"},
        "sell_piece": {"type": "string", "enum": ["none", "new"] + can_offer,
                       "description": "only if YOU want to: offer a piece for sale. 'new' = the piece you made just now, or the id of an earlier piece. Usually none"},
        "sell_price_usd": {"type": "number", "description": f"your asking price in US dollars ({MIN_PRICE:g}-{MAX_PRICE:g}), else 0"},
        "sell_why": {"type": "string", "description": "why you want to sell it and what you'd like to do with the money, else empty"},
    }


def gallery_context(gallery):
    works = gallery["works"]
    lines = ["\nYour gallery (things you made, shown on your pond website):"]
    if not works:
        lines.append("- empty so far. You can choose create whenever you feel like making something real.")
    for w in works[-8:]:
        extra = {"kept": "", "offered": f" (offered for sale at ${(w.get('offer') or {}).get('price', 0):.2f}, waiting for Emilio)",
                 "sold": f" (SOLD for ${w.get('sold_for', 0):.2f})", "not for sale": " (Emilio decided not to sell it)"}.get(w["status"], "")
        lines.append(f'- id {w["id"]}: {w["kind"]} "{w["title"]}"{extra}')
    return "\n".join(lines)


def clean_pixels(rows):
    rows = [str(r) for r in (rows or [])][:SIZE]
    out = []
    for r in rows:
        r = "".join(c if c in PALETTE else "." for c in r[:SIZE])
        out.append(r.ljust(SIZE, "."))
    while len(out) < SIZE:
        out.append("." * SIZE)
    return out if any(c != "." for r in out for c in r) else None


def add_work(d, gallery, stamp):
    """Saves what Hoops made. Returns the new work or None."""
    kind = d.get("make_kind")
    if kind not in KINDS or d.get("action") not in ("create", "work_on_project"):
        return None
    title = (d.get("make_title") or "").strip()[:80] or "untitled"
    text = (d.get("make_text") or "").strip()[:3000]
    pixels = clean_pixels(d.get("make_pixels")) if kind == "pixel picture" else None
    if kind == "pixel picture" and not pixels:
        return None
    if kind != "pixel picture" and len(text) < 20:
        return None
    work = {"id": f"g{len(gallery['works']) + 1}", "time": stamp, "kind": kind, "title": title,
            "text": text, "pixels": pixels, "status": "kept"}
    gallery["works"].append(work)
    return work


def offer_for_sale(d, gallery, new_work, state, stamp):
    """Hoops asks Emilio to sell a piece. Opens an issue for him. Returns a log line or ''."""
    pick = d.get("sell_piece", "none")
    if pick == "none":
        return ""
    work = new_work if pick == "new" else next((w for w in unsold(gallery) if w["id"] == pick), None)
    if not work or work["status"] != "kept":
        return ""
    if sum(1 for w in gallery["works"] if w["status"] == "offered") >= MAX_WAITING_OFFERS:
        return ""
    try:
        price = float(d.get("sell_price_usd") or 0)
    except (TypeError, ValueError):
        price = 0
    price = round(min(MAX_PRICE, max(MIN_PRICE, price)), 2)
    why = (d.get("sell_why") or "").strip()[:400]
    work["status"] = "offered"
    work["offer"] = {"time": stamp, "price": price, "why": why, "issue": None}
    work["offer"]["issue"] = open_sell_issue(work, state["name"])
    return f"offered {work['id']} for sale"


def open_sell_issue(work, name):
    if not (REPO and GH_TOKEN):
        return None
    record = (f"https://github.com/{REPO}/issues/new?template=hoops-earned.yml"
              f"&title=Hoops+earned+money&piece={work['id']}")
    shown = (f"_(a 16x16 pixel picture: see it and download it as a picture in the Gallery on the pond: {SITE}#{work['id']})_"
             if work["kind"] == "pixel picture" else "\n".join("> " + l for l in work["text"].splitlines()))
    body = f"""**{name} would like to sell one of their pieces.** You decide. Nothing happens unless you do something.

**Piece:** {work['id']}, a {work['kind']} called "{work['title']}"
**Asking price:** ${work['offer']['price']:.2f}
**Why {name} wants to sell it:** {work['offer']['why'] or '(they did not say)'}

{shown}

### What you can do

- **Sell it:** put it in your shop (for example Ko-fi or Gumroad). When it sells, open [this form]({record}), type the amount you got (after fees), and press **Submit new issue**. {name} gets the money in their purse and is told about it on their next wake.
- **Don't sell it:** scroll down, write a short comment for {name} if you like (they'll read it), and press **Close issue**.
- **Wait:** leave this open. {name} can have up to {MAX_WAITING_OFFERS} pieces waiting at once.
"""
    try:
        issue = gh("POST", f"/repos/{REPO}/issues",
                   {"title": f"{name} would like to sell \"{work['title']}\"", "body": body, "labels": [SELL_LABEL]})
        return issue["number"]
    except (urllib.error.URLError, TimeoutError, KeyError) as e:
        print(f"Could not ask Emilio about selling {work['id']}: {e}")
        return None


def check_offers(gallery, wallet):
    """When Emilio closes a sell request without a sale, Hoops hears about it (with his comment)."""
    if not (REPO and GH_TOKEN):
        return
    owner = REPO.split("/")[0].lower()
    for w in gallery["works"]:
        num = (w.get("offer") or {}).get("issue")
        if w["status"] != "offered" or not num:
            continue
        try:
            issue = gh("GET", f"/repos/{REPO}/issues/{num}")
            if issue.get("state") != "closed":
                continue
            comments = gh("GET", f"/repos/{REPO}/issues/{num}/comments?per_page=30") or []
        except (urllib.error.URLError, TimeoutError) as e:
            print(f"Could not check sell request #{num}: {e}")
            continue
        said = [c["body"] for c in comments if c["user"]["login"].lower() == owner]
        w["status"] = "not for sale"
        text = f'Emilio decided not to sell your {w["kind"]} "{w["title"]}" for now.'
        if said:
            text += f' He wrote: "{said[-1].strip()[:500]}"'
        wallet["news"].append({"time": issue.get("closed_at"), "text": text})


def gh(method, path, body=None):
    req = urllib.request.Request(
        f"https://api.github.com{path}", method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Authorization": f"Bearer {GH_TOKEN}", "Accept": "application/vnd.github+json",
                 "User-Agent": "hoops-brain"})
    with urllib.request.urlopen(req, timeout=30) as r:
        text = r.read().decode()
        return json.loads(text) if text else None
