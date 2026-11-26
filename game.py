"""Règ jwèt Kay (jan nou te konn jwe l lakay).

Tablo: 12 twou. Jwè 0 gen twou 0-5, jwè 1 gen twou 6-11.
Simen an ale nan sans opoze ak zegwi mont (endèks k ap monte, mod 12).

Règ yo:
- Chak twou kòmanse ak 4 grenn (48 grenn an tou).
- Ou pran tout grenn nan yon twou bò kote w epi simen yo youn pa youn.
- Chak fwa yon grenn ou simen fè yon twou rive 4 (kit bò kote w, kit bò
  advèsè a), ou manje 4 grenn sa yo.
- Si dènye grenn nan tonbe nan yon twou ki gen grenn deja, ou ranmase tout
  grenn twou sa a epi ou kontinye simen.
- Tou pa w fini lè dènye grenn nan tonbe nan yon twou vid (oswa li fè 4).
- Si advèsè a pa gen grenn, ou OBLIJE jwe yon kou ki ba l grenn.
- Moun ki manje plis pase 24 grenn genyen. 24-24 se match nil.
- Si rete sèlman 4 grenn (oswa mwens) sou tablo a, jwèt la fini: moun ki
  manje plis grenn lan genyen (4 grenn ki rete yo pa pou pèsonn).
- Si moun ki pou jwe a pa ka jwe, oswa si 60 kou pase san pyès moun manje,
  jwèt la fini: chak moun pran grenn ki rete bò kote l.
"""

import random

PITS = 6
TOTAL = 12
START_SEEDS = 4
CAPTURE_AT = 4
NO_CAPTURE_LIMIT = 60
LAST_SEEDS = 4     # si rete 4 grenn oswa mwens sou tablo a, jwèt la fini
MAX_DROPS = 2000   # sekirite: yon sèl kou pa ka simen plis pase sa


def side(p):
    return range(p * PITS, p * PITS + PITS)


def owner(pit):
    return pit // PITS


class Kay:
    def __init__(self, first=0):
        self.board = [START_SEEDS] * TOTAL
        self.store = [0, 0]
        self.turn = first
        self.over = False
        self.winner = None  # 0, 1, oswa None (nil) lè over=True
        self.plies_no_capture = 0
        self.record = True     # sere etap yo pou animasyon (AI a pa bezwen yo)
        # {"player", "pit", "steps": [["pick"|"drop"|"cap", pit], ...], "captured": n}
        self.last_move = None

    # ---------- itil ----------
    def seeds_on_side(self, p, board=None):
        b = board if board is not None else self.board
        return sum(b[i] for i in side(p))

    def _sow(self, pit, record=False):
        """Simen soti nan `pit`. Retounen (tablo, kantite grenn manje, etap)
        san modifye jwèt la."""
        b = self.board[:]
        steps = [["pick", pit]] if record else None
        hand = b[pit]
        b[pit] = 0
        i = pit
        eaten = 0
        drops = 0
        while hand:
            i = (i + 1) % TOTAL
            b[i] += 1
            hand -= 1
            drops += 1
            if record:
                steps.append(["drop", i])
            if b[i] == CAPTURE_AT:
                eaten += b[i]
                b[i] = 0
                if record:
                    steps.append(["cap", i])
                continue          # si se te dènye grenn nan, tou a fini
            if hand == 0 and b[i] > 1 and drops < MAX_DROPS:
                hand = b[i]       # twou a te gen grenn: ranmase epi kontinye
                b[i] = 0
                if record:
                    steps.append(["pick", i])
        return b, eaten, steps

    # ---------- API ----------
    def legal_moves(self, p=None):
        if self.over:
            return []
        p = self.turn if p is None else p
        moves = [i for i in side(p) if self.board[i] > 0]
        opp = 1 - p
        if self.seeds_on_side(opp) == 0:
            moves = [m for m in moves if self.seeds_on_side(opp, self._sow(m)[0]) > 0]
        return moves

    def play(self, pit):
        p = self.turn
        if pit not in self.legal_moves():
            raise ValueError("Kou sa pa valab")
        b, eaten, steps = self._sow(pit, record=self.record)
        self.store[p] += eaten
        self.board = b
        self.plies_no_capture = 0 if eaten else self.plies_no_capture + 1
        self.last_move = {"player": p, "pit": pit, "steps": steps, "captured": eaten}
        self.turn = 1 - p
        self._check_end()

    def resign(self, p):
        self._finish(winner=1 - p)

    def _check_end(self):
        if self.store[0] > 24:
            return self._finish(0)
        if self.store[1] > 24:
            return self._finish(1)
        if self.store[0] == 24 and self.store[1] == 24:
            return self._finish(None)
        if sum(self.board) <= LAST_SEEDS:
            if self.store[0] == self.store[1]:
                return self._finish(None)
            return self._finish(0 if self.store[0] > self.store[1] else 1)
        if not self.legal_moves() or self.plies_no_capture >= NO_CAPTURE_LIMIT:
            for q in (0, 1):
                for i in side(q):
                    self.store[q] += self.board[i]
                    self.board[i] = 0
            if self.store[0] == self.store[1]:
                return self._finish(None)
            return self._finish(0 if self.store[0] > self.store[1] else 1)

    def _finish(self, winner):
        self.over = True
        self.winner = winner

    def clone(self):
        g = Kay.__new__(Kay)
        g.board = self.board[:]
        g.store = self.store[:]
        g.turn = self.turn
        g.over = self.over
        g.winner = self.winner
        g.plies_no_capture = self.plies_no_capture
        g.last_move = None
        g.record = False
        return g

    def to_dict(self):
        return {
            "board": self.board,
            "store": self.store,
            "turn": self.turn,
            "over": self.over,
            "winner": self.winner,
            "legal": self.legal_moves(),
            "lastMove": self.last_move,
        }


# ---------------- Konpyoutè (AI) ----------------
LEVELS = {"fasil": 1, "mwayen": 3, "difisil": 6}


def best_move(game, level="mwayen", rnd=random):
    """Chwazi yon kou pou jwè ki gen tou a. Minimax ak koupe alfa-beta."""
    moves = game.legal_moves()
    if not moves:
        return None
    if level == "fasil" and rnd.random() < 0.7:
        return rnd.choice(moves)
    me = game.turn
    depth = LEVELS.get(level, 3)

    def score(g):
        if g.over:
            if g.winner == me:
                return 1000
            if g.winner is None:
                return 0
            return -1000
        return g.store[me] - g.store[1 - me]

    def search(g, d, alpha, beta):
        if g.over or d == 0:
            return score(g)
        maximizing = g.turn == me
        best = -10_000 if maximizing else 10_000
        for m in g.legal_moves():
            child = g.clone()
            child.play(m)
            v = search(child, d - 1, alpha, beta)
            if maximizing:
                best = max(best, v)
                alpha = max(alpha, v)
            else:
                best = min(best, v)
                beta = min(beta, v)
            if beta <= alpha:
                break
        return best

    rnd.shuffle(moves)  # pou konpyoutè a pa jwe menm jan chak fwa
    best_val, choice = None, moves[0]
    for m in moves:
        child = game.clone()
        child.play(m)
        v = search(child, depth - 1, -10_000, 10_000)
        if best_val is None or v > best_val:
            best_val, choice = v, m
    return choice
