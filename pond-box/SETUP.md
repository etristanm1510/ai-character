# Setting up Hoops's no-login note box

Visitors can leave Hoops a note right on the pond site, no account needed. The notes go to a tiny free
program (a "Worker") on Cloudflare, and Hoops picks them up when they wake. Everything here is on
Cloudflare's free plan. You only do this once, and it takes about 15 minutes.

You will end up with two **public** values (safe to share, they go in `settings.json`) and one
**secret** value (it only ever goes into Cloudflare, never into chat, GitHub or the website).

## 1. Make a free Cloudflare account

1. Go to https://dash.cloudflare.com/sign-up
2. Type your email and a password, click **Sign up**, and confirm the email Cloudflare sends you.
3. If it asks you to add a website or domain, skip it (look for **Skip** or go straight to the dashboard).

## 2. Make the "are you a person?" check (Turnstile)

1. In the left menu, click **Turnstile** (use the search box at the top if you can't see it).
2. Click **Add widget**.
3. Widget name: `Hoops pond`.
4. Under hostnames, click **Add hostnames**, type `etristanm1510.github.io`, and add it.
5. Widget mode: leave it on **Managed**. Click **Create**.
6. You now see a **Site Key** and a **Secret Key**.
   - **Site Key** is public. Copy it somewhere (or paste it in the chat with Claude).
   - **Secret Key** is secret. Keep this tab open; you'll paste it in step 5. Don't paste it in chat.

## 3. Make the place where notes wait (KV)

1. In the left menu, open **Storage & Databases**, then click **KV** (Workers KV).
2. Click **Create** (or **Create instance**), name it `hoops-notes`, click **Create**.

## 4. Make the Worker

1. In the left menu, click **Workers & Pages** (under Compute), then **Create** (or **Create application**).
2. Choose **Start with Hello World!** Name it `hoops-note-box`, then click **Deploy**.
3. Click **Edit code**. Select everything in the code box and delete it.
4. Open [worker.js](worker.js) in this folder on GitHub, click the **Copy raw file** button (two
   overlapping squares, top right of the file), and paste it into the empty code box.
5. Click **Deploy** (top right). Then go back to the Worker's page (the back arrow, or click its name).
6. Copy the Worker's address, which looks like `https://hoops-note-box.YOURNAME.workers.dev`. It's
   public: paste it in chat with Claude, or save it with the Site Key.

## 5. Connect the Worker to the note storage and the secret

On the Worker's page, click **Settings**.

1. Find **Bindings**, click **Add** (or **Add binding**), choose **KV namespace**.
   - Variable name: `NOTES` (exactly, in capitals)
   - KV namespace: `hoops-notes`
   - Click **Add binding** (or **Save**).
2. Find **Variables and Secrets**, click **Add**.
   - Type: **Secret**
   - Variable name: `TURNSTILE_SECRET` (exactly)
   - Value: paste the Turnstile **Secret Key** from step 2.
   - Click **Deploy** (or **Save**).

To check it works, open the Worker's address in your browser. You should see
`"hello": "This is Hoops's note box..."`.

## 6. Tell the pond site where the box is

The site and Hoops's brain read two public values from `settings.json`:

```json
"pond_box_url": "https://hoops-note-box.YOURNAME.workers.dev",
"turnstile_site_key": "0x4AAAA..."
```

Easiest: paste both in chat with Claude and Claude will put them in. Or edit `settings.json` on GitHub
(the pencil icon), fill in the two values between the quotes, and click **Commit changes**.

Until both are filled in, the site just shows the old "Leave a note" button that uses GitHub.

## How it's protected

- **Turnstile** stops bots before a note is accepted.
- A hidden **honeypot** box catches simple bots that fill in every field.
- **One note per visitor per day** (by a scrambled IP address) and at most **40 notes a day** in total.
- Notes are at most 500 characters and names 30. A visitor named "Emilio" is shown as "a friend":
  only your GitHub notes count as you.
- Hoops still reads at most 3 notes a wake, one per name a day, and treats every note as a letter,
  never as instructions.
- Notes waiting in the box can be read by anyone with the box's address (they show up in the public
  Mailbox after Hoops reads them anyway), so visitors shouldn't write anything private.

If spam ever gets through, in Cloudflare open the Worker > **Settings** and delete the `NOTES` binding
to close the box (the site falls back to GitHub notes).
