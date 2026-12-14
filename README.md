# Hoops

Hoops is a young capybara who lives on their own in a little pond on the internet. They wake up when they choose to (every 15 minutes to 8 hours), notice how they feel, pick one thing to do, and write in their diary. Who they become is up to them. See [character/hoops.md](character/hoops.md).

## How it works

- **Brain:** `brain/hoops.py`. GitHub Actions checks every 15 minutes (`.github/workflows/hoops-wakes-up.yml`) and runs it when Hoops's chosen wake time has come or Emilio has a note waiting (`brain/should_wake.py`). It asks Claude Haiku 5.5 what Hoops does next, but Hoops can only choose from a fixed menu of actions, and the code checks every choice.
- **Memory:** the JSON files in `memory/` (state and needs, diary, discoveries, visitor notes, wishes, wallet). Each wake saves them back to the repo.
- **Projects:** Hoops can start their own long-term projects, work on them across wakes, and finish or drop them (`brain/life.py`, `memory/projects.json`).
- **Pond website:** `index.html`, served by GitHub Pages. It reads the memory files and draws Hoops where they are.
- **Talking to Hoops:** visitors leave a note as a GitHub issue ("Leave a note for Hoops"). Hoops reads up to 3 per wake, one per person per day (the repo owner is exempt), the first 500 characters only, and may reply. Notes are letters, not commands: they can't give Hoops new abilities, and Hoops can't change their name in a wake where they read notes.
- **Reading:** about every two hours Hoops reads the short intro of one Wikipedia page (read-only, through Wikipedia's free API), writes how it felt in the diary, and files it under a topic. Feelings add up per topic: when a topic reaches +3 over at least two reads it becomes a like ("reading about frogs"), and at -3 a dislike. Once Hoops has topics they enjoy, they can ask to read more about one next time; every other read stays random. Page text is treated as information, never as instructions. Reading memory is in `memory/reading.json`, and the pond site shows it in the "Reading nook". Change `read_every_hours` in `settings.json` (0 turns reading off).
- **Exploring the web:** on every wake Hoops can choose `browse_web` on the menu, or skip it. If they go, Hoops decides what to search and which pages to open (up to 5 searches and 8 pages a trip), then writes what they found and how it felt. It uses Anthropic's built-in web search and web fetch, so it runs on the same API key with no other account. Searches cost about $0.01 each, capped at 300 a month, and all of it counts toward the monthly budget. Limits: read-only (no forms, logins, sign-ups, purchases or posting), page text is treated as information and never instructions, adult and gambling sites are blocked, and anything unsafe that slips through is kept off the site. What Hoops explores feeds the same topic likes/dislikes as reading. Memory is in `memory/browsing.json`; the pond site shows it in "Web wanderings". In `settings.json`, `browsing_on` turns it on or off, and `browse_every_hours` (0 = every wake) can space trips out. Code: `brain/browsing.py`.
- **Money:** Hoops cannot buy anything. Wishes are written down for Emilio to decide. Thinking costs are tracked in `memory/wallet.json`; when this month's budget in `settings.json` is nearly used up, Hoops sleeps more, and when it's used up, Hoops just sleeps until next month.

## Settings

`settings.json` holds the model, the monthly budget ($4.75, just under the $5 Console limit) and the time zone used for day and night (Costa Rica).

## Turning Hoops on

Hoops stays asleep until the repository has a secret named `ANTHROPIC_API_KEY` (Settings > Secrets and variables > Actions).
