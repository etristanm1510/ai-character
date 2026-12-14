"""Records money Hoops earned, from Emilio's "Hoops earned money" form.

Runs from .github/workflows/hoops-earned.yml when an issue with the
hoops-earned label is opened. Only the repo owner's entries count.
Adds the money to Hoops's purse (memory/wallet.json), marks the piece as
sold in the gallery, leaves news for Hoops's next wake, and answers the issue.
"""

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import studio  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
MEM = ROOT / "memory"


def fields(body):
    """Issue forms write '### Label' then the answer. Returns {label: answer}."""
    out, label = {}, None
    for line in (body or "").splitlines():
        if line.startswith("### "):
            label = line[4:].strip().lower()
            out[label] = ""
        elif label:
            out[label] += line + "\n"
    return {k: ("" if v.strip() == "_No response_" else v.strip()) for k, v in out.items()}


def find(f, word):
    return next((v for k, v in f.items() if word in k), "")


def dollars(text):
    """Reads '4.50', '$4.50', '4,50' or '1,200.00'. Returns None if there is no number."""
    t = (text or "").replace("$", "").replace(" ", "")
    t = t.replace(",", "") if "." in t else t.replace(",", ".")
    m = re.search(r"\d+(?:\.\d+)?", t)
    return round(float(m.group()), 2) if m else None


def load(name, default):
    p = MEM / name
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else default


def save(name, data):
    (MEM / name).write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


def record(issue, owner):
    """Returns (reply to post on the issue, number of the sell request to close or None)."""
    if issue["user"]["login"].lower() != owner.lower():
        return "Only Emilio can record money for Hoops, so this one doesn't count. Thanks for thinking of Hoops though!", None
    f = fields(issue.get("body"))
    amount = dollars(find(f, "how much")) or 0
    console = dollars(find(f, "console"))
    if amount < 0 or amount > 10000 or (amount == 0 and not console):
        return ("I couldn't read an amount here, so nothing was added. Open the form again and type just a number, "
                "like `4.50`."), None

    settings = json.loads((ROOT / "settings.json").read_text(encoding="utf-8"))
    wallet = studio.new_wallet_fields(load("wallet.json", {}))
    gallery = load("gallery.json", studio.new_gallery())
    state = load("state.json", {"name": "Hoops"})
    name = state.get("name", "Hoops")
    stamp = datetime.now(timezone.utc).isoformat(timespec="seconds")

    piece_text = find(f, "which piece").strip()
    where = find(f, "where")[:100]
    message = find(f, "message")[:1000]
    piece = None
    if piece_text:
        key = piece_text.lower().strip('"\' ')
        piece = next((w for w in gallery["works"] if w["id"].lower() == key.split()[0] or w["title"].lower() == key), None)
    if piece:
        piece["status"] = "sold"
        piece["sold_for"] = round(piece.get("sold_for", 0) + amount, 2)
        piece["sold_time"] = stamp

    if amount:
        wallet["earned_usd"] = round(wallet["earned_usd"] + amount, 2)
        wallet["earnings"].append({"time": stamp, "amount_usd": amount, "piece": piece["id"] if piece else "",
                                   "where": where, "issue": issue["number"]})
        news = f"You earned ${amount:.2f}"
        news += f' because your {piece["kind"]} "{piece["title"]}" sold' if piece else ""
        news += f" ({where})" if where else ""
        news += ". It is in your own money now."
        if message:
            news += f' Emilio wrote: "{message}"'
        wallet["news"].append({"time": stamp, "text": news})
    elif message:
        wallet["news"].append({"time": stamp, "text": f'Emilio wrote about your money: "{message}"'})

    if console and console > 0:
        settings["console_limit_usd"] = console
        (ROOT / "settings.json").write_text(json.dumps(settings, indent=2) + "\n", encoding="utf-8")

    save("wallet.json", wallet)
    save("gallery.json", gallery)

    base = settings.get("monthly_budget_usd", 3.0)
    own = studio.own_money(wallet)
    month_total = round(base + own, 2)
    limit = settings.get("console_limit_usd")
    lines = []
    if amount:
        lines.append(f"Added **${amount:.2f}** to {name}'s purse"
                     + (f" for {piece['id']} \"{piece['title']}\"" if piece else "") + ".")
    if console:
        lines.append(f"Noted: your Anthropic Console monthly limit is now **${console:.2f}**.")
    lines += [
        "",
        f"- {name}'s own money now: **${own:.2f}** (earned ${wallet['earned_usd']:.2f} in all)",
        f"- Your monthly allowance for {name}: ${base:.2f}",
        f"- So {name} can use up to about **${month_total:.2f}** of thinking this month. Their own money is only "
        "used after your allowance runs out, and whatever they don't use carries over to next month.",
    ]
    if piece_text and not piece:
        lines.append(f"- I couldn't find a piece called \"{piece_text}\" in the gallery, so no piece was marked sold. The money still counts.")
    if limit and month_total > limit - 0.10:
        lines += ["", f"**One thing for you:** your Anthropic Console limit is ${limit:.2f}, which is less than what {name} "
                  f"can now spend (${month_total:.2f}). Until you raise it, {name} stops at about ${limit - 0.10:.2f} a month "
                  "and the rest of their money waits. To raise it:",
                  "1. Open https://platform.claude.com/settings/limits and sign in.",
                  f"2. Next to the monthly spend limit, click the button to change it, type **{month_total + 1:.0f}** (or more), and save.",
                  "3. Come back here and fill in the form again with **0** as the amount and the new number in the "
                  "\"Console limit\" box, so the pond knows."]
    lines += ["", f"{name} will hear about it on their next wake."]
    sell_issue = (piece.get("offer") or {}).get("issue") if piece else None
    return "\n".join(lines), sell_issue


def main():
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    issue = event["issue"]
    owner = os.environ.get("GITHUB_REPOSITORY", "/").split("/")[0]
    reply, sell_issue = record(issue, owner)
    print(reply)
    if studio.REPO and studio.GH_TOKEN:
        studio.gh("POST", f"/repos/{studio.REPO}/issues/{issue['number']}/comments", {"body": reply})
        studio.gh("PATCH", f"/repos/{studio.REPO}/issues/{issue['number']}", {"state": "closed"})
        if sell_issue:   # the sale request is done too
            studio.gh("POST", f"/repos/{studio.REPO}/issues/{sell_issue}/comments",
                      {"body": f"Sold! Recorded in #{issue['number']}."})
            studio.gh("PATCH", f"/repos/{studio.REPO}/issues/{sell_issue}", {"state": "closed"})


if __name__ == "__main__":
    main()
