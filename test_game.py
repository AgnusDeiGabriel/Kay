import random
import unittest

from game import Kay, best_move


def empty_game():
    g = Kay()
    g.board = [0] * 12
    return g


class TestKay(unittest.TestCase):
    def test_start(self):
        g = Kay()
        self.assertEqual(sum(g.board), 48)
        self.assertEqual(g.legal_moves(), [0, 1, 2, 3, 4, 5])

    def test_stop_on_empty_pit(self):
        g = empty_game()
        g.board[2] = 1
        g.board[8] = 1
        g.play(2)
        self.assertEqual(g.board[3], 1)
        self.assertEqual(g.turn, 1)

    def test_relay_sowing(self):
        g = empty_game()
        g.board[0], g.board[1], g.board[6] = 1, 2, 1
        g.play(0)  # tonbe nan 1 (fè 3) -> ranmase 3 -> 2, 3, 4 (vid) -> fini
        self.assertEqual(g.board[:5], [0, 0, 1, 1, 1])
        self.assertEqual(g.store, [0, 0])

    def test_eat_four_on_opponent_side(self):
        g = empty_game()
        g.board[5], g.board[6], g.board[9] = 1, 3, 1
        g.play(5)
        self.assertEqual(g.store[0], 4)
        self.assertEqual(g.board[6], 0)
        self.assertEqual(g.turn, 1)

    def test_eat_four_on_own_side_mid_sowing(self):
        g = empty_game()
        g.board[0], g.board[1], g.board[9] = 2, 3, 1
        g.play(0)  # 1 fè 4 -> manje; 2 vid -> fini
        self.assertEqual(g.store[0], 4)
        self.assertEqual(g.board[:3], [0, 0, 1])

    def test_relay_then_eat(self):
        g = empty_game()
        g.board[0], g.board[1], g.board[3], g.board[9] = 1, 1, 3, 1
        g.play(0)  # 1 fè 2 -> ranmase -> 2 (1), 3 (fè 4) -> manje
        self.assertEqual(g.store[0], 4)
        self.assertEqual(g.board[:4], [0, 0, 1, 0])

    def test_must_feed(self):
        g = empty_game()
        g.board[0] = 1          # tonbe nan 1 (vid): pa ba advèsè a anyen
        g.board[4] = 2          # rive nan 6
        g.store = [20, 25]
        self.assertEqual(g.legal_moves(), [4])

    def test_steps_recorded(self):
        g = empty_game()
        g.board[0], g.board[1], g.board[6] = 1, 2, 1
        g.play(0)
        self.assertEqual(g.last_move["steps"],
                         [["pick", 0], ["drop", 1], ["pick", 1],
                          ["drop", 2], ["drop", 3], ["drop", 4]])

    def test_ends_when_four_seeds_left(self):
        g = empty_game()
        g.store = [24, 16]
        g.board[0], g.board[1], g.board[6], g.board[8] = 1, 3, 2, 2   # 8 sou tablo a
        g.play(0)  # 1 fè 4 -> manje -> rete 4 grenn
        self.assertEqual(sum(g.board), 4)
        self.assertTrue(g.over)
        self.assertEqual(g.winner, 0)
        self.assertEqual(g.store, [28, 16])   # 4 grenn ki rete yo pa pou pèsonn

    def test_four_left_tie_is_draw(self):
        g = empty_game()
        g.store = [18, 22]
        g.board[0], g.board[1], g.board[6], g.board[8] = 1, 3, 2, 2
        g.play(0)  # 0 manje 4 -> 22-22, rete 4
        self.assertTrue(g.over)
        self.assertIsNone(g.winner)

    def test_random_games_conserve_seeds_and_end(self):
        rnd = random.Random(1)
        for _ in range(300):
            g = Kay(first=rnd.randint(0, 1))
            n = 0
            while not g.over:
                g.play(rnd.choice(g.legal_moves()))
                self.assertEqual(sum(g.board) + sum(g.store), 48)
                n += 1
                self.assertLess(n, 2000)
            if g.winner is not None:
                self.assertGreater(g.store[g.winner], g.store[1 - g.winner])

    def test_ai_returns_legal_move(self):
        g = Kay()
        for lvl in ("fasil", "mwayen", "difisil"):
            self.assertIn(best_move(g, lvl), g.legal_moves())


if __name__ == "__main__":
    unittest.main()
