// Hoops's note box: a tiny Cloudflare Worker that lets anyone leave Hoops a note
// without an account. Paste this whole file into a Cloudflare Worker (see SETUP.md).
//
// What it does:
//   POST /note   a visitor leaves a note (checked by Turnstile, a honeypot and rate limits)
//   GET  /notes  Hoops's brain picks up new notes (?after=<last id it read>)
//
// It needs, in the Worker's settings:
//   NOTES             a KV namespace binding (where notes wait for Hoops)
//   TURNSTILE_SECRET  a secret: the Turnstile "Secret key" (never put this in the website)
//   ALLOWED_ORIGIN    optional text: the pond site's address (default below)
//
// Notes are only stored and handed over as plain text. Hoops treats them as letters, never instructions.

const DEFAULT_ORIGIN = "https://etristanm1510.github.io";
const MAX_NOTE = 500;
const MAX_NAME = 30;
const KEEP = 100;          // notes kept waiting at most
const PER_DAY_TOTAL = 40;  // notes accepted from everyone together per day (stops floods)
const OWNER_NAMES = /emilio|etristan|owner|admin/i;  // only Emilio's GitHub notes count as Emilio

export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    const origin = env.ALLOWED_ORIGIN || DEFAULT_ORIGIN;
    const cors = {
      "Access-Control-Allow-Origin": origin,
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
      "Vary": "Origin",
    };
    const reply = (body, status = 200) =>
      new Response(JSON.stringify(body), { status, headers: { "Content-Type": "application/json", ...cors } });

    if (request.method === "OPTIONS") return new Response(null, { headers: cors });
    if (!env.NOTES) return reply({ ok: false, error: "The note box isn't finished being set up yet." }, 503);

    if (request.method === "GET" && url.pathname === "/notes") {
      const after = parseInt(url.searchParams.get("after") || "0", 10) || 0;
      const notes = (await env.NOTES.get("notes", "json")) || [];
      return reply({ notes: notes.filter(n => n.id > after) });
    }

    if (request.method === "POST" && url.pathname === "/note") {
      if (request.headers.get("Origin") !== origin) return reply({ ok: false, error: "Notes can only be left from the pond." }, 403);
      let data;
      try { data = await request.json(); } catch { return reply({ ok: false, error: "That note got scrambled. Try again?" }, 400); }

      // Honeypot: a hidden box people never see. Bots fill it; pretend all went well.
      if ((data.website || "").trim()) return reply({ ok: true });

      const text = String(data.note || "").replace(/\r/g, "").trim();
      if (!text) return reply({ ok: false, error: "Write something first!" }, 400);
      if (text.length > MAX_NOTE) return reply({ ok: false, error: `Keep it under ${MAX_NOTE} characters.` }, 400);
      let name = String(data.name || "").replace(/[^\p{L}\p{N} _.'-]/gu, "").trim().slice(0, MAX_NAME);
      if (!name || OWNER_NAMES.test(name)) name = "a friend";

      // Turnstile: Cloudflare's free "are you a person?" check.
      const ip = request.headers.get("CF-Connecting-IP") || "";
      const form = new FormData();
      form.append("secret", env.TURNSTILE_SECRET || "");
      form.append("response", String(data.token || ""));
      if (ip) form.append("remoteip", ip);
      const check = await fetch("https://challenges.cloudflare.com/turnstile/v0/siteverify", { method: "POST", body: form })
        .then(r => r.json()).catch(() => ({ success: false }));
      if (!check.success) return reply({ ok: false, error: "The 'are you a person' check didn't pass. Try again?" }, 403);

      // One note per visitor (by a scrambled IP address, never stored plainly) per day.
      const ipKey = "ip:" + await sha256(ip + (env.TURNSTILE_SECRET || "").slice(0, 8));
      if (await env.NOTES.get(ipKey)) return reply({ ok: false, error: "Hoops reads one note per friend each day. Come back tomorrow!" }, 429);
      const day = "day:" + new Date().toISOString().slice(0, 10);
      const today = parseInt((await env.NOTES.get(day)) || "0", 10);
      if (today >= PER_DAY_TOTAL) return reply({ ok: false, error: "Hoops's mailbox is full for today. Try tomorrow!" }, 429);

      const notes = (await env.NOTES.get("notes", "json")) || [];
      const id = (notes.length ? notes[notes.length - 1].id : parseInt((await env.NOTES.get("last_id")) || "0", 10)) + 1;
      notes.push({ id, time: new Date().toISOString().slice(0, 19) + "Z", name, text });
      await env.NOTES.put("notes", JSON.stringify(notes.slice(-KEEP)));
      await env.NOTES.put("last_id", String(id));
      await env.NOTES.put(ipKey, "1", { expirationTtl: 86400 });
      await env.NOTES.put(day, String(today + 1), { expirationTtl: 2 * 86400 });
      return reply({ ok: true });
    }

    return reply({ ok: true, hello: "This is Hoops's note box. Leave notes from the pond site." });
  },
};

async function sha256(s) {
  const buf = await crypto.subtle.digest("SHA-256", new TextEncoder().encode(s));
  return [...new Uint8Array(buf)].map(b => b.toString(16).padStart(2, "0")).join("");
}
