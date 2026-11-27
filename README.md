# Kay

The classic Haitian game of kay, online. Play other people for virtual tokens, or practice against the computer in
demo mode. The interface is available in 3 languages: **Haitian Creole (HT)**, **French (FR)** and **English (EN)**.

## Contents

1. [Game rules](#1-game-rules)
2. [Tokens, bets and matches](#2-tokens-bets-and-matches)
3. [Running it](#3-running-it)
4. [Deploying on Proxmox with Docker](#4-deploying-on-proxmox-with-docker)
5. [How the game is built](#5-how-the-game-is-built)
6. [Languages (HT / FR / EN)](#6-languages-ht--fr--en)
7. [Tests](#7-tests)
8. [Files](#8-files)

---

## 1. Game rules

### The board

- The board has **12 pits**: each player owns the **6 pits** on their side.
- Every pit starts with **4 seeds**, so there are **48 seeds** in total.
- Each player has a **store** (the large pit at the end) where the seeds they capture go. Seeds in a store never
  return to the board.
- Who moves first is chosen at random.

On screen, your pits are on the bottom row and your opponent's are on top. Your store is on the right, theirs on the
left:

```
            ┌────┬────┬────┬────┬────┬────┐
  ┌──────┐  │ 11 │ 10 │  9 │  8 │  7 │  6 │  ┌──────┐     ← opponent's pits
  │their │  ├────┼────┼────┼────┼────┼────┤  │ your │
  │store │  │  0 │  1 │  2 │  3 │  4 │  5 │  │store │     ← your pits
  └──────┘  └────┴────┴────┴────┴────┴────┘  └──────┘
              sowing direction: ──► right along the bottom, ◄── left along the top
```

Seeds travel counterclockwise: right along your row, up, then left along your opponent's row, and back to your side.

### A move

1. On your turn, choose a pit **on your side** that has seeds.
2. Pick up all of its seeds and sow them **one at a time** into the following pits. If you go all the way around the
   board, you also sow into the pit you started from.
3. Look at where the **last seed** lands:
   - **In a pit that was empty** (it now holds 1 seed): your turn ends.
   - **In a pit that already had seeds**: pick up every seed in that pit and keep sowing from there. This can happen
     several times in one move.
   - **It brings the pit to exactly 4**: you capture those 4 seeds (see below) and your turn ends.

### Capturing

- **Every time** a seed you sow brings a pit to **exactly 4 seeds**, you capture those 4 seeds: they go to your store
  and the pit is emptied.
- This works **on either side of the board**, yours or your opponent's.
- It can happen several times during a single move. If the seed that made 4 wasn't your last one, you keep sowing.
- The player who is moving always gets the captured seeds, even when the pit is on the other player's side.

Example: one of your opponent's pits holds 3 seeds. One of the seeds you are sowing lands there and makes 4: you capture
those 4 seeds and keep sowing with the seeds still in your hand.

### Feeding your opponent

- If your opponent has **no seeds** on their side, you **must** play a move that gives them some.
- Pits that wouldn't feed them are not highlighted, and the server rejects them.
- If no move can feed them, you can't play and the game ends (see rule 4 below).

### How the game ends

After every move the server checks these rules, in this order:

1. **Someone has captured more than 24 seeds** (25 or more): they win immediately.
2. **24 to 24**: draw.
3. **4 or fewer seeds remain on the board**: the game ends. Whoever captured more seeds wins. The seeds left on the
   board go to no one. Equal captures means a draw.
4. **The player to move can't play**, or **60 moves go by with no captures**: the game ends. Each player takes the
   seeds left on their own side, and whoever has more in total wins. Equal totals means a draw.

A match can also end because of:

- **Resigning**: press "Resign" twice (the second click confirms). You lose.
- **Time**: in betting matches you have **90 seconds** per move, plus the time the previous move's animation takes.
  If time runs out, you lose.
- **Disconnecting**: if your connection drops during a match, you have **60 seconds** to come back. After that, you
  lose.

### Example opening move

The bottom player starts with pit **0** (4 seeds) and sows into pits 1, 2, 3, 4. Pit 4 already had seeds (it now has
5), so they pick up those 5 and keep going: 5, 6, 7, 8, 9. Pit 9 also had seeds, so they pick up again... After 5
pickups like this, the last seed lands in pit 2, which was empty, and the turn ends. The board now looks like this (no
seeds were captured):

```
pit:    0  1  2  3  4  5 |  6  7  8  9 10 11
seeds:  2  7  1  6  1  6 |  6  6  0  1  6  6
```

---

## 2. Tokens, bets and matches

- Every new player starts with **1,000** virtual tokens. They are not real money.
- If you drop below **10 tokens** and aren't in a match, you get a **200-token bonus**, at most once every 24 hours.
- To create a match, choose your bet: between **10** and **100,000** tokens. The tokens are held right away.
- You can cancel a match that hasn't started and get your tokens back.
- Another player with enough tokens can accept the match. Their tokens are held too, and the match starts.
- The winner takes all the tokens on the table (**2 × the bet**). In a draw, each player gets their own tokens back.
- The lobby shows matches waiting for an opponent, matches in progress, and the 10 players with the most tokens.
- **Demo mode**: play the computer for free, with no bet and no clock. There are 3 levels: Easy, Medium, Hard.
- The server computes everything (rules, tokens, clock), so nobody can cheat from their browser.

---

## 3. Running it

You need Python 3 (the Docker image uses 3.13).

```
pip install -r requirements.txt
python server.py
```

Open http://localhost:8080. People on the same Wi-Fi can play by opening `http://<your computer's IP>:8080`.

Environment variables (all optional):

| Variable         | What it does                                                         | Default            |
|------------------|----------------------------------------------------------------------|--------------------|
| `PORT`           | Port the server listens on                                           | `8080`             |
| `KAY_DATA`       | File where player accounts are stored                                | `data/users.json`  |
| `PUBLIC_URL`     | Public link shown on the "Invite your friends" card                  | (empty)            |
| `TUNNEL_METRICS` | cloudflared metrics address, used to discover the quick-tunnel link  | (empty)            |

---

## 4. Deploying on Proxmox with Docker

### 4.1 Prepare a machine on Proxmox

Create a VM (Debian 12 or Ubuntu 24.04), or a Debian 12 LXC with **Nesting** and **keyctl** enabled
(Options → Features). Then install Docker on it:

```
apt update && apt install -y curl git
curl -fsSL https://get.docker.com | sh
```

A small machine with 1 CPU, 512 MB of RAM and 4 GB of disk is enough.

### 4.2 Copy the code to the machine

Either with git (if the code is on GitHub), or from Windows with `scp`:

```
ssh root@<machine-IP> mkdir -p /opt/kay
scp -r game.py server.py static requirements.txt Dockerfile .dockerignore docker-compose.yml .env.example root@<machine-IP>:/opt/kay/
```

### 4.3 Start it (the tunnel comes up automatically)

```
cd /opt/kay
docker compose up -d --build
docker compose logs kay
```

There's nothing to configure: a Cloudflare tunnel starts on its own and the public link appears in the logs:

```
  Lyen piblik: https://xxxx-xxxx-xxxx.trycloudflare.com
```

The link also appears in the game lobby (the "Invite your friends" card, with Copy and WhatsApp buttons) and is saved
to `/data/public_url.txt`. It stays the same when you update the game (`docker compose up -d --build kay`). It only
changes if the `quick-tunnel` container restarts (for example, when the machine reboots).

### 4.4 (Optional) Permanent link on your own domain

You need a domain managed by Cloudflare (for example `your-domain.com`).

1. Go to https://one.dash.cloudflare.com → **Networks** → **Tunnels** → **Create a tunnel**.
2. Choose **Cloudflared**, give it a name (for example `kay`) and click **Save tunnel**.
3. On the "Install and run connector" page, choose **Docker** and copy the token (the long string after `--token`).
4. Under **Public Hostname**, set:
   - **Subdomain:** `kay` (or whatever you like), **Domain:** your domain
   - **Service:** `HTTP` → `kay:8080`
5. Save.

On the Proxmox machine:

```
cd /opt/kay
cp .env.example .env
nano .env          # paste the token after TUNNEL_TOKEN= and put your domain in PUBLIC_URL=
docker compose down
docker compose up -d --build kay tunnel
```

The game will be available at `https://kay.your-domain.com`. WebSockets work over the Cloudflare tunnel with no
extra configuration.

### 4.5 Useful commands

```
docker compose logs -f kay            # follow what's happening
docker compose up -d --build          # update after changing the code
docker compose cp data/users.json kay:/data/users.json && docker compose restart kay   # import existing accounts
docker compose cp kay:/data/users.json ./backup-users.json                            # make a backup
```

Player accounts live in the `kay-data` Docker volume, so they survive container updates.
**Don't restart the server while betting matches are in progress**: matches exist only in the server's memory, so
tokens held in those matches would be lost.

### 4.6 What the Docker setup contains

- **`Dockerfile`**: `python:3.13-slim` image. It copies only `game.py`, `server.py` and `static/`, runs as a non-root
  user (`kay`, uid 1000), stores data in the `/data` volume, and has a `HEALTHCHECK` that requests the page every 30
  seconds.
- **`docker-compose.yml`** defines 3 services:
  - `kay`: the game. Port 8080 is not exposed on the local network by default (uncomment `ports:` if you want that).
  - `quick-tunnel`: an account-free Cloudflare quick tunnel. The server asks it for its link
    (`TUNNEL_METRICS=http://quick-tunnel:2000`).
  - `tunnel`: a permanent tunnel using `TUNNEL_TOKEN`. It's in a compose `profile`, so it only starts when you name it
    (`docker compose up -d kay tunnel`).

---

## 5. How the game is built

The game has 3 parts, with no framework and no build step:

```
 Browser (static/index.html)  ⇄  WebSocket /ws  ⇄  server.py (aiohttp)  →  game.py (rules + computer player)
                                                         │
                                                         └→ data/users.json (accounts and tokens)
```

The server is the source of truth. The browser sends what the player wants to do (for example "play pit 3"); the
server validates it, applies the rules, and sends the new state to both players.

### 5.1 `game.py`: rules and computer player

Constants:

| Constant           | Value | Meaning                                                        |
|--------------------|-------|----------------------------------------------------------------|
| `PITS`             | 6     | pits per player                                                |
| `TOTAL`            | 12    | pits on the board                                              |
| `START_SEEDS`      | 4     | seeds in each pit at the start                                 |
| `CAPTURE_AT`       | 4     | a pit reaching this count is captured                          |
| `NO_CAPTURE_LIMIT` | 60    | moves without a capture before the game ends                   |
| `LAST_SEEDS`       | 4     | if this many seeds or fewer remain on the board, the game ends |
| `MAX_DROPS`        | 2000  | safety cap: after 2000 drops in one move, no more pickups      |

The **`Kay`** class:

- `board`: 12 numbers (seeds per pit). Player 0 owns pits 0–5, player 1 owns pits 6–11.
- `store`: `[seeds captured by player 0, seeds captured by player 1]`.
- `turn`, `over`, `winner` (0, 1, or `None` for a draw), `plies_no_capture`.
- `_sow(pit)`: sows from a pit **without changing the game**. Returns the new board, the number of seeds captured, and
  the list of steps. The algorithm:
  1. Take the pit's seeds; `i = pit`.
  2. While seeds remain in hand: `i = (i + 1) % 12`, drop one seed.
  3. If the pit reaches 4: capture it, set it to 0, and continue (if that was the last seed, the loop ends).
  4. If that was the last seed and the pit holds more than 1: pick them all up and continue.
- `legal_moves()`: the player's non-empty pits. If the opponent has no seeds, only moves that feed them.
- `play(pit)`: validates the move, applies it, switches turns, and calls `_check_end()` (the end rules from section 1).
- `resign(p)`, `clone()` (fast copy for the computer player, without animation steps), `to_dict()` (state sent to the
  browser).
- `last_move`: `{"player", "pit", "steps", "captured"}`. `steps` is a list of `["pick" | "drop" | "cap", pit]` that the
  browser uses to animate the move.

**Computer player** (`best_move`): minimax with alpha-beta pruning.

- Evaluation: its captured seeds minus the opponent's; +1000 for a win, −1000 for a loss, 0 for a draw.
- Search depth: **Easy** = 1 move (and 70% of the time it plays a random move), **Medium** = 3, **Hard** = 6.
- It shuffles the moves before searching so it doesn't play the same way every time.

### 5.2 `server.py`: web server, WebSocket and betting

Built on **aiohttp** (the only dependency, listed in `requirements.txt`).

- Routes: `/` (the page), `/ws` (WebSocket), `/static/...`.
- **Accounts**: each browser has an `id` and a `secret` stored in `localStorage`. There are no passwords. Accounts are
  stored in `users.json`: `id → {name, secret, tokens, wins, losses, draws, refill}`. The server writes to a `.tmp`
  file first and then replaces the old file, so it is never left half-written.
- **`Room`** (a match): `bet`, `players` (list of ids), `game`, `status` (`waiting` → `playing` → `done`), `deadline`,
  `result`, `moves`, `bot` (the computer's level in demo mode). Matches live in memory only.
- **Clock**: `TURN_SECONDS = 90`, plus the previous move's animation time (`animation_seconds`, capped at 120 seconds).
  No clock in demo mode. `RECONNECT_SECONDS = 60` for a disconnected player.
- **Computer player** moves 1.2 seconds after its turn starts (`BOT_DELAY`). The search runs in a thread
  (`asyncio.to_thread`) so it doesn't block the server.
- **Tunnel**: if `TUNNEL_METRICS` is set, the server asks cloudflared for its `trycloudflare.com` link, prints it to
  the logs, writes it to `public_url.txt`, and sends it to the lobby.

Other constants: `START_TOKENS = 1000`, `MIN_BET = 10`, `MAX_BET = 100_000`, `REFILL_TO = 200`, `REFILL_BELOW = 10`,
`REFILL_EVERY = 24 h`, `NAME_MAX = 20`.

### 5.3 WebSocket protocol

All messages are JSON with a `type` field.

**Browser → server**

| `type`   | Fields             | What it does                                         |
|----------|--------------------|------------------------------------------------------|
| `hello`  | `id, secret, name` | Log in (or create an account if the id isn't valid)  |
| `create` | `bet`              | Create a betting match                               |
| `join`   | `room`             | Accept a match                                       |
| `cancel` |                    | Cancel the match you created                         |
| `demo`   | `level`            | Start a match against the computer                   |
| `move`   | `pit`              | Play a pit                                           |
| `resign` |                    | Resign                                               |
| `leave`  |                    | Leave the result screen                              |
| `rename` | `name`             | Change your name                                     |

**Server → browser**

| `type`      | Contents                                                                            |
|-------------|-------------------------------------------------------------------------------------|
| `need_name` | The server needs a name to create the account                                       |
| `welcome`   | `id`, `secret`, `user`, `refilled`, `rules` (`minBet`, `turn`)                      |
| `me`        | Updated player info (tokens, wins…)                                                 |
| `lobby`     | `rooms` (waiting), `live` (in progress), `online`, `publicUrl`, `leaders`           |
| `room`      | Match state: `room`, `you`, `names`, `level`, `game`, `deadline`, `now`, `result`, `moves`, `offline` |
| `left`      | You left the match; go back to the lobby                                            |
| `error`     | `code`, `params`, `msg` (see below)                                                 |

**Error codes**: `already_in`, `bet_nan`, `bet_range` (`min`, `max`), `no_tokens`, `room_gone`, `no_tokens_bet`,
`nothing_cancel`, `not_in_match`, `not_your_turn`, `bad_move`, `pick_level`, `bad_name`. The browser translates the
code into the player's language. `msg` is always in Haitian Creole, as a fallback for clients that don't know the
codes.

### 5.4 `static/index.html`: the game page

A single HTML file with inline CSS and JavaScript, no libraries.

- **Screens**: connecting, name entry, lobby, match (waiting / playing), and the result overlay.
- **Board**: a CSS grid (8 columns: store, 6 pits, store). Seeds are positioned using the golden angle so they don't
  pile up on top of each other.
- **Animation**: when a new move arrives, the page replays the `lastMove.steps` one at a time: a hand holding the seeds
  moves across the board, seeds fly into pits, pits that reach 4 glow red, and a caption explains what's happening.
  The "Skip ⏭" button finishes the animation instantly. If the tab is hidden, the animation is skipped automatically.
- **Sound**: short tones generated with Web Audio (no sound files), toggled with the 🔊 / 🔇 button.
- **Stored in the browser** (`localStorage`): `kay_id`, `kay_secret`, `kay_name`, `kay_sound`, `kay_lang`.
- If the connection drops, the page reconnects on its own every 1.5 seconds.

---

## 6. Languages (HT / FR / EN)

- The **HT · FR · EN** buttons in the header switch the language instantly, even in the middle of a match.
- Haitian Creole is the default. The player's choice is saved in `localStorage` (`kay_lang`).
- All text lives in the `I18N` object in `static/index.html`, with one section per language (`ht`, `fr`, `en`).
- Static HTML text carries an attribute: `data-i18n` (text), `data-i18n-ph` (placeholder), `data-i18n-aria`
  (aria-label). The `applyStatic()` function fills them in.
- In JavaScript, `t("key", { param })` returns the text in the current language; `{name}` placeholders are replaced by
  the matching parameter. For French and English plurals, an entry can be a function (`plFr`, `plEn`).
- If a key is missing in a language, the page falls back to the Creole text.
- The computer player's name is translated on the page (`pname()`), even though the server sends it in Creole.

**Adding a language**: copy the `en` section of `I18N`, translate the strings, add the language to `LOCALES` (for
number formatting), and add a `<button data-lang="..">` to `#langSw`.

---

## 7. Tests

```
python -m unittest test_game
```

The tests cover the rules in `game.py` and the computer player.

---

## 8. Files

- `game.py`: game rules and the computer player
- `server.py`: web server + WebSocket, lobby, betting, clock
- `static/index.html`: the game page (3 languages)
- `test_game.py`: rule tests
- `requirements.txt`: Python dependency (`aiohttp`)
- `data/users.json`: player accounts and tokens (created automatically; in Docker it's `/data/users.json`)
- `Dockerfile`, `.dockerignore`, `docker-compose.yml`, `.env.example`: Docker and Cloudflare tunnel setup
