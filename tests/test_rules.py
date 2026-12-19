import os
import sys
import unittest
from fractions import Fraction

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from baccarat_rules import banker_draws, judge, player_draws, point, total  # noqa: E402
from enumerate_shoe import edges, enumerate_shoe  # noqa: E402

# Banker table written out by hand from the published rule, one row per
# Banker total. Columns are the Player's third card 0..9. 1 = Banker draws.
BANKER_TABLE = {
    0: "1111111111",
    1: "1111111111",
    2: "1111111111",
    3: "1111111101",
    4: "0011111100",
    5: "0000111100",
    6: "0000001100",
    7: "0000000000",
}


class Points(unittest.TestCase):
    def test_card_values(self):
        self.assertEqual([point(c) for c in ("A", "2", "9", "10", "J", "Q", "K", "T")],
                         [1, 2, 9, 0, 0, 0, 0, 0])

    def test_total_drops_tens(self):
        self.assertEqual(total(["7", "8"]), 5)
        self.assertEqual(total(["9", "9"]), 8)
        self.assertEqual(total(["K", "10"]), 0)

    def test_unknown_card(self):
        with self.assertRaises(ValueError):
            point("Z")


class Tableau(unittest.TestCase):
    def test_player(self):
        self.assertEqual([player_draws(t) for t in range(8)],
                         [True] * 6 + [False] * 2)

    def test_banker_full_table(self):
        for t, row in BANKER_TABLE.items():
            for x, flag in enumerate(row):
                self.assertEqual(banker_draws(t, x), flag == "1", f"banker {t} vs {x}")

    def test_banker_when_player_stood(self):
        self.assertEqual([banker_draws(t, None) for t in range(8)],
                         [True] * 6 + [False] * 2)


class Coups(unittest.TestCase):
    def test_player_natural_nine(self):
        c = judge(["5", "4", "3", "A"])  # Player 9, Banker 4
        self.assertTrue(c.natural)
        self.assertEqual((c.player_total, c.banker_total, c.winner), (9, 4, "player"))
        self.assertEqual(len(c.banker), 2)

    def test_example_player_draws_banker_stands(self):
        c = judge(["4", "A", "7", "9", "8"])  # Player 5 draws 8 -> 3, Banker 6 stands on 8
        self.assertEqual((c.player_total, c.banker_total, c.winner), (3, 6, "banker"))
        self.assertEqual(len(c.banker), 2)

    def test_banker_draws_after_player_stood(self):
        c = judge(["6", "K", "A", "3", "2"])  # Player 6 stands, Banker 4 draws a 2
        self.assertEqual((c.player_total, c.banker_total), (6, 6))
        self.assertEqual(c.winner, "tie")
        self.assertEqual(len(c.banker), 3)

    def test_missing_card_is_an_error(self):
        with self.assertRaises(ValueError):
            judge(["2", "2", "3", "3"])  # Player 4 must draw


class Shoe(unittest.TestCase):
    def test_eight_decks_exact_integers(self):
        r = enumerate_shoe(8)
        self.assertEqual(r["denom"], 4998398275503360)
        self.assertEqual(r["player"], 2230518282592256)
        self.assertEqual(r["banker"], 2292252566437888)
        self.assertEqual(r["tie"], 475627426473216)
        self.assertEqual(r["natural"], 1714696016515584)
        self.assertEqual(r["banker_six"], 269232304455680)

    def test_eight_deck_edges(self):
        e = edges(enumerate_shoe(8))
        for key, want in (("player", 1.2351), ("banker_5pct", 1.0579),
                          ("banker_no_commission", 1.4581),
                          ("tie_8to1", 14.3596), ("tie_9to1", 4.8440)):
            self.assertAlmostEqual(float(e[key]) * 100, want, places=4, msg=key)

    def test_six_decks_sum(self):
        r = enumerate_shoe(6)
        self.assertEqual(r["player"] + r["banker"] + r["tie"], r["denom"])
        self.assertEqual(r["cards"], 312)

    def test_edges_are_exact_fractions(self):
        self.assertIsInstance(edges(enumerate_shoe(8))["player"], Fraction)


if __name__ == "__main__":
    unittest.main()
