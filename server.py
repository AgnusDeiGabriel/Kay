"""Sèvè jwèt Kay: paj wèb + WebSocket + paryaj jeton.

Lanse l:  python server.py   (epi ouvri http://localhost:8080)
"""

import asyncio
import json
import os
import random
import secrets
import time
from pathlib import Path

from aiohttp import WSMsgType, web

from game import LEVELS, Kay, best_move

ROOT = Path(__file__).parent
DATA_FILE = Path(os.environ.get("KAY_DATA", ROOT / "data" / "users.json"))
STATIC = ROOT / "static"

START_TOKENS = 1000
MIN_BET = 10
MAX_BET = 100_000
REFILL_TO = 200          # bonis lè yon moun prèske pa gen jeton
REFILL_BELOW = MIN_BET
REFILL_EVERY = 24 * 3600
TURN_SECONDS = 90        # si w pa jwe nan tan sa a, ou pèdi
RECONNECT_SECONDS = 60   # tan pou retounen si koneksyon an koupe
NAME_MAX = 20
BOT_ID = "__bot__"
BOT_NAME = "Konpyoutè"
BOT_DELAY = 1.2          # segonn anvan konpyoutè a jwe (pou animasyon an fini)


# ---------------- Done itilizatè ----------------
def load_users():
    if DATA_FILE.exists():
        return json.loads(DATA_FILE.read_text(encoding="utf-8"))
    return {}


def save_users():
    DATA_FILE.parent.mkdir(exist_ok=True)
    tmp = DATA_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(users, ensure_ascii=False, indent=1), encoding="utf-8")
    os.replace(tmp, DATA_FILE)


users = load_users()          # id -> {name, secret, tokens, wins, losses, draws, refill}
sockets = {}                  # id -> WebSocketResponse (koneksyon aktyèl la)
rooms = {}                    # room id -> Room


def uname(uid):
    return BOT_NAME if uid == BOT_ID else users[uid]["name"]


def public_user(uid):
    u = users[uid]
    return {"id": uid, "name": u["name"], "tokens": u["tokens"],
            "wins": u["wins"], "losses": u["losses"], "draws": u["draws"]}


def maybe_refill(uid):
    u = users[uid]
    now = time.time()
    if u["tokens"] < REFILL_BELOW and now - u.get("refill", 0) > REFILL_EVERY \
            and not user_room(uid):
        u["tokens"] = REFILL_TO
        u["refill"] = now
        save_users()
        return True
    return False


# ---------------- Chanm (match) ----------------
class Room:
    def __init__(self, host, bet):
        self.id = secrets.token_hex(3)
        self.bet = bet
        self.players = [host]       # lis id; endèks = nimewo jwè nan jwèt la
        self.game = None
        self.status = "waiting"     # waiting | playing | done
        self.deadline = None
        self.timer = None
        self.dc_timers = {}
        self.result = None
        self.moves = 0
        self.players_left = set()
        self.bot = None             # nivo konpyoutè a ("fasil"...) si se yon match demo

    def summary(self):
        return {"id": self.id, "bet": self.bet, "status": self.status,
                "players": [uname(p) for p in self.players], "demo": bool(self.bot)}

    def state_for(self, uid):
        return {
            "type": "room",
            "room": self.summary(),
            "you": self.players.index(uid) if uid in self.players else None,
            "names": [uname(p) for p in self.players],
            "level": self.bot,
            "game": self.game.to_dict() if self.game else None,
            "deadline": self.deadline,
            "now": time.time(),
            "result": self.result,
            "moves": self.moves,
            "offline": [p != BOT_ID and p not in sockets for p in self.players],
        }


def user_room(uid):
    for r in rooms.values():
        if uid in r.players and r.status != "done":
            return r
    return None


async def send(uid, msg):
    ws = sockets.get(uid)
    if ws is not None and not ws.closed:
        try:
            await ws.send_json(msg)
        except ConnectionError:
            pass


async def push_room(room):
    for p in room.players:
        await send(p, room.state_for(p))


async def push_lobby():
    open_rooms = [r.summary() for r in rooms.values() if r.status == "waiting"]
    live = [r.summary() for r in rooms.values() if r.status == "playing" and not r.bot]
    board = sorted(users, key=lambda k: users[k]["tokens"], reverse=True)[:10]
    msg = {"type": "lobby", "rooms": open_rooms, "live": live,
           "online": len(sockets), "publicUrl": public_url,
           "leaders": [{"name": users[k]["name"], "tokens": users[k]["tokens"]} for k in board]}
    for uid in list(sockets):
        await send(uid, msg)
        await send(uid, {"type": "me", "user": public_user(uid)})


def cancel_timer(room):
    if room.timer:
        room.timer.cancel()
        room.timer = None


def animation_seconds(game):
    """Apeprè konbyen tan animasyon dènye kou a pran (vitès 'dousman')."""
    lm = game.last_move
    if not lm or not lm.get("steps"):
        return 0
    drops = sum(1 for s in lm["steps"] if s[0] == "drop")
    picks = sum(1 for s in lm["steps"] if s[0] == "pick")
    caps = sum(1 for s in lm["steps"] if s[0] == "cap")
    return min(120, (drops * 0.4 + picks * 0.75 + caps * 1.3 + 1.2) * 1.8)


def start_turn_timer(room):
    cancel_timer(room)
    if room.bot:
        room.deadline = None   # pa gen revèy nan mòd demo
        return
    allowed = TURN_SECONDS + animation_seconds(room.game)
    room.deadline = time.time() + allowed
    moves_at_start = room.moves

    async def expire():
        await asyncio.sleep(allowed)
        if room.status == "playing" and room.moves == moves_at_start:
            room.game.resign(room.game.turn)
            await finish(room, reason="tan")

    room.timer = asyncio.create_task(expire())


async def finish(room, reason):
    """Peye moun ki genyen an epi fèmen chanm nan."""
    if room.status != "playing":
        return
    room.status = "done"
    cancel_timer(room)
    for t in room.dc_timers.values():
        t.cancel()
    room.deadline = None
    w = room.game.winner
    if room.bot:
        room.result = {"winner": w, "reason": reason, "pot": 0, "demo": True}
        await push_room(room)
        return
    pot = room.bet * 2
    a, b = room.players
    if w is None:
        users[a]["tokens"] += room.bet
        users[b]["tokens"] += room.bet
        users[a]["draws"] += 1
        users[b]["draws"] += 1
    else:
        win_id, lose_id = room.players[w], room.players[1 - w]
        users[win_id]["tokens"] += pot
        users[win_id]["wins"] += 1
        users[lose_id]["losses"] += 1
    save_users()
    room.result = {"winner": w, "reason": reason, "pot": pot}
    await push_room(room)
    await push_lobby()


# ---------------- Aksyon kliyan yo ----------------
async def on_create(uid, msg):
    if user_room(uid):
        return "already_in"
    try:
        bet = int(msg.get("bet", 0))
    except (TypeError, ValueError):
        return "bet_nan"
    if bet < MIN_BET or bet > MAX_BET:
        return "bet_range", {"min": MIN_BET, "max": MAX_BET}
    if users[uid]["tokens"] < bet:
        return "no_tokens"
    users[uid]["tokens"] -= bet          # jeton yo bloke jiskaske match la fini
    save_users()
    room = Room(uid, bet)
    rooms[room.id] = room
    await push_room(room)
    await push_lobby()


async def on_join(uid, msg):
    if user_room(uid):
        return "already_in"
    room = rooms.get(msg.get("room"))
    if not room or room.status != "waiting":
        return "room_gone"
    if users[uid]["tokens"] < room.bet:
        return "no_tokens_bet"
    users[uid]["tokens"] -= room.bet
    save_users()
    room.players.append(uid)
    room.status = "playing"
    room.game = Kay(first=random.randint(0, 1))
    start_turn_timer(room)
    await push_room(room)
    await push_lobby()


async def on_cancel(uid, msg):
    room = user_room(uid)
    if not room or room.status != "waiting":
        return "nothing_cancel"
    users[uid]["tokens"] += room.bet
    save_users()
    del rooms[room.id]
    await send(uid, {"type": "left"})
    await push_lobby()


async def on_move(uid, msg):
    room = user_room(uid)
    if not room or room.status != "playing":
        return "not_in_match"
    me = room.players.index(uid)
    if room.game.turn != me:
        return "not_your_turn"
    try:
        room.game.play(int(msg.get("pit")))
    except (TypeError, ValueError):
        return "bad_move"
    room.moves += 1
    if room.game.over:
        await finish(room, reason="nòmal")
    else:
        start_turn_timer(room)
        await push_room(room)
        schedule_bot(room)


async def on_demo(uid, msg):
    if user_room(uid):
        return "already_in"
    level = msg.get("level")
    if level not in LEVELS:
        return "pick_level"
    room = Room(uid, 0)
    room.bot = level
    room.players.append(BOT_ID)
    room.status = "playing"
    room.game = Kay(first=random.randint(0, 1))
    rooms[room.id] = room
    start_turn_timer(room)
    await push_room(room)
    schedule_bot(room)


def schedule_bot(room):
    if not room.bot or room.status != "playing" or room.players[room.game.turn] != BOT_ID:
        return

    async def bot_turn():
        await asyncio.sleep(BOT_DELAY)
        if room.status != "playing" or room.players[room.game.turn] != BOT_ID:
            return
        pit = await asyncio.to_thread(best_move, room.game.clone(), room.bot)
        if room.status != "playing":
            return
        room.game.play(pit)
        room.moves += 1
        if room.game.over:
            await finish(room, reason="nòmal")
        else:
            await push_room(room)
            schedule_bot(room)   # si moun nan pa ka jwe, jwèt la deja fini; sinon se tou pa l

    asyncio.create_task(bot_turn())


async def on_resign(uid, msg):
    room = user_room(uid)
    if not room or room.status != "playing":
        return "not_in_match"
    room.game.resign(room.players.index(uid))
    await finish(room, reason="abandon")


def leave_done_rooms(uid):
    for rid, r in list(rooms.items()):
        if r.status == "done" and uid in r.players:
            r.players_left.add(uid)
            if r.players_left >= set(r.players) - {BOT_ID}:
                del rooms[rid]


async def on_leave(uid, msg):
    # Kite ekran rezilta a pou tounen nan lobi a.
    leave_done_rooms(uid)
    await send(uid, {"type": "left"})
    await push_lobby()


async def on_rename(uid, msg):
    name = clean_name(msg.get("name"))
    if not name:
        return "bad_name"
    users[uid]["name"] = name
    save_users()
    await push_lobby()


# Kòd erè yo: kliyan an tradui yo (HT/FR/EN). `msg` la rete an kreyòl pou
# kliyan ki pa konnen kòd yo.
ERRORS = {
    "already_in": "Ou deja nan yon match.",
    "bet_nan": "Paryaj la dwe yon chif.",
    "bet_range": "Paryaj la dwe ant {min} ak {max} jeton.",
    "no_tokens": "Ou pa gen ase jeton.",
    "room_gone": "Match sa a pa disponib ankò.",
    "no_tokens_bet": "Ou pa gen ase jeton pou paryaj sa a.",
    "nothing_cancel": "Pa gen match pou anile.",
    "not_in_match": "Ou pa nan yon match.",
    "not_your_turn": "Se pa tou pa w.",
    "bad_move": "Kou sa pa valab.",
    "pick_level": "Chwazi yon nivo.",
    "bad_name": "Non an pa valab.",
}


def error_msg(err):
    """`err` se yon kòd, oswa (kòd, paramèt)."""
    code, params = (err, {}) if isinstance(err, str) else err
    return {"type": "error", "code": code, "params": params,
            "msg": ERRORS.get(code, code).format(**params)}


HANDLERS = {"create": on_create, "join": on_join, "cancel": on_cancel,
            "move": on_move, "resign": on_resign, "leave": on_leave,
            "rename": on_rename, "demo": on_demo}


def clean_name(name):
    name = " ".join(str(name or "").split())[:NAME_MAX]
    return name or None


# ---------------- Koneksyon ----------------
async def on_disconnect(uid):
    room = user_room(uid)
    if not room:
        return
    if room.status == "waiting":
        return  # match la rete ouvè; li ka retounen
    await push_room(room)

    async def forfeit():
        await asyncio.sleep(RECONNECT_SECONDS)
        if uid not in sockets and room.status == "playing":
            room.game.resign(room.players.index(uid))
            await finish(room, reason="dekonekte")

    room.dc_timers[uid] = asyncio.create_task(forfeit())


async def ws_handler(request):
    ws = web.WebSocketResponse(heartbeat=20)
    await ws.prepare(request)
    uid = None
    try:
        async for raw in ws:
            if raw.type != WSMsgType.TEXT:
                continue
            try:
                msg = json.loads(raw.data)
            except json.JSONDecodeError:
                continue
            if not isinstance(msg, dict):
                continue

            if uid is None:
                if msg.get("type") != "hello":
                    continue
                uid = msg.get("id")
                if uid not in users or users[uid]["secret"] != msg.get("secret"):
                    name = clean_name(msg.get("name"))
                    if not name:
                        await ws.send_json({"type": "need_name"})
                        uid = None
                        continue
                    uid = secrets.token_hex(8)
                    users[uid] = {"name": name, "secret": secrets.token_hex(16),
                                  "tokens": START_TOKENS, "wins": 0, "losses": 0,
                                  "draws": 0, "refill": 0}
                    save_users()
                old = sockets.get(uid)
                sockets[uid] = ws
                if old is not None and old is not ws:
                    await old.close()
                refilled = maybe_refill(uid)
                await ws.send_json({"type": "welcome", "id": uid,
                                    "secret": users[uid]["secret"],
                                    "user": public_user(uid), "refilled": refilled,
                                    "rules": {"minBet": MIN_BET, "turn": TURN_SECONDS}})
                room = user_room(uid) or next(
                    (r for r in rooms.values() if r.status == "done" and uid in r.players
                     and uid not in r.players_left), None)
                if room:
                    t = room.dc_timers.pop(uid, None)
                    if t:
                        t.cancel()
                    await push_room(room)
                await push_lobby()
                continue

            handler = HANDLERS.get(msg.get("type"))
            if handler:
                if msg.get("type") in ("create", "join", "demo"):
                    leave_done_rooms(uid)
                err = await handler(uid, msg)
                if err:
                    await ws.send_json(error_msg(err))
    finally:
        if uid is not None and sockets.get(uid) is ws:
            del sockets[uid]
            await on_disconnect(uid)
            await push_lobby()
    return ws


async def index(request):
    return web.FileResponse(STATIC / "index.html")


# ---------------- Lyen piblik tinel la ----------------
# Si TUNNEL_METRICS mete (pa egzanp http://quick-tunnel:2000), sèvè a mande
# cloudflared ki lyen trycloudflare.com li jwenn, li ekri l nan log yo, li sere l
# nan dosye done a, epi li montre l nan lobi a pou moun ka pataje l.
public_url = os.environ.get("PUBLIC_URL") or None


async def watch_tunnel(app):
    global public_url
    metrics = os.environ.get("TUNNEL_METRICS")
    if not metrics:
        return
    import aiohttp
    started = time.time()
    warned = False
    async with aiohttp.ClientSession() as s:
        while True:
            if not public_url and not warned and time.time() - started > 30:
                warned = True
                print("\n[!] Mwen poko jwenn lyen tinel la nan " + metrics + ".\n"
                      "    Verifye kontenè tinel la ap kouri:  docker compose ps -a\n"
                      "    Epi gade log li:                     docker compose logs quick-tunnel\n",
                      flush=True)
            try:
                async with s.get(metrics.rstrip("/") + "/quicktunnel",
                                 timeout=aiohttp.ClientTimeout(total=5)) as r:
                    host = (await r.json(content_type=None)).get("hostname")
                if host:
                    url = f"https://{host}"
                    if url != public_url:
                        public_url = url
                        line = "=" * (len(url) + 16)
                        print(f"\n{line}\n  Lyen piblik: {url}\n{line}\n", flush=True)
                        try:
                            DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
                            (DATA_FILE.parent / "public_url.txt").write_text(url + "\n", encoding="utf-8")
                        except OSError:
                            pass
                        await push_lobby()
            except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
                pass
            # Tcheke souvan anvan nou jwenn lyen an, apre sa yon fwa pa minit
            # (lyen an chanje si kontenè tinel la relanse).
            await asyncio.sleep(3 if not public_url else 60)


async def start_background(app):
    app["tunnel_task"] = asyncio.create_task(watch_tunnel(app))


async def stop_background(app):
    app["tunnel_task"].cancel()


def make_app():
    app = web.Application()
    app.on_startup.append(start_background)
    app.on_cleanup.append(stop_background)
    app.router.add_get("/", index)
    app.router.add_get("/ws", ws_handler)
    app.router.add_static("/static", STATIC)
    return app


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    print(f"Kay ap mache sou http://localhost:{port}")
    web.run_app(make_app(), port=port, print=None)
