#!/usr/bin/env python3
"""Exact enumeration of the first coup from a fresh shoe.

Every ordered sequence of six cards from the shoe is counted once; the sixth
card is never needed in the rules but keeps all branches on the same
denominator P(n, 6), so the totals are integers and nothing is rounded until
printing. Deal order is P1, B1, P2, B2, then third cards by the rules engine.

Usage:
    python enumerate_shoe.py            # 8 decks
    python enumerate_shoe.py --decks 6
"""

from __future__ import annotations

import argparse
from fractions import Fraction

from baccarat_rules import banker_draws, player_draws, settle

RANK_COUNT = [4] * 10  # per deck, indexed by point value
RANK_COUNT[0] = 16     # 10, J, Q, K


def enumerate_shoe(decks: int = 8) -> dict:
    if decks < 1:
        raise ValueError("decks must be at least 1")
    n = 52 * decks
    c = [k * decks for k in RANK_COUNT]
    out = {"player": 0, "banker": 0, "tie": 0, "natural": 0, "banker_six": 0}

    def finish(ways, depth, pt, bt, natural=False):
        # scale every branch up to six cards drawn so all share P(n, 6)
        for k in range(depth, 6):
            ways *= n - k
        w = settle(pt, bt)
        out[w] += ways
        if natural:
            out["natural"] += ways
        if w == "banker" and bt == 6:
            out["banker_six"] += ways

    def draw(ways, depth, take):
        for v in range(10):
            if c[v]:
                w = ways * c[v]
                c[v] -= 1
                take(w, depth + 1, v)
                c[v] += 1

    def start(ways, depth, p1, b1, p2, b2):
        pt, bt = (p1 + p2) % 10, (b1 + b2) % 10
        if pt >= 8 or bt >= 8:
            finish(ways, depth, pt, bt, natural=True)
        elif player_draws(pt):
            def after_player(w, d, p3):
                pt2 = (pt + p3) % 10
                if banker_draws(bt, p3):
                    draw(w, d, lambda w2, d2, b3: finish(w2, d2, pt2, (bt + b3) % 10))
                else:
                    finish(w, d, pt2, bt)
            draw(ways, depth, after_player)
        elif banker_draws(bt, None):
            draw(ways, depth, lambda w, d, b3: finish(w, d, pt, (bt + b3) % 10))
        else:
            finish(ways, depth, pt, bt)

    def go(ways, depth, seq):
        if len(seq) == 4:
            p1, b1, p2, b2 = seq
            start(ways, depth, p1, b1, p2, b2)
            return
        for v in range(10):
            if c[v]:
                w = ways * c[v]
                c[v] -= 1
                go(w, depth + 1, seq + (v,))
                c[v] += 1

    go(1, 0, ())
    denom = 1
    for i in range(6):
        denom *= n - i
    if out["player"] + out["banker"] + out["tie"] != denom:
        raise AssertionError("branch counts do not sum to P(n, 6)")
    out.update(cards=n, denom=denom)
    return out


def edges(row: dict) -> dict:
    """House edge as an exact Fraction for each bet (negative = player ahead)."""
    d, pw, bw, tw, b6 = (row[k] for k in ("denom", "player", "banker", "tie", "banker_six"))
    return {
        "player": Fraction(bw - pw, d),
        "banker_5pct": Fraction(20 * pw - 19 * bw, 20 * d),
        "banker_no_commission": -Fraction(bw - pw, d) + Fraction(b6, 2 * d),
        "tie_8to1": Fraction(d - 9 * tw, d),
        "tie_9to1": Fraction(d - 10 * tw, d),
    }


def pct(x, digits=4) -> str:
    return f"{float(x) * 100:.{digits}f}%"


def report(decks: int) -> None:
    row = enumerate_shoe(decks)
    d = row["denom"]
    he = edges(row)
    print(f"decks {decks} ({row['cards']} cards), orderings counted: {d}")
    print(f"  Player wins  {row['player']}  {pct(Fraction(row['player'], d))}")
    print(f"  Banker wins  {row['banker']}  {pct(Fraction(row['banker'], d))}")
    print(f"  Tie          {row['tie']}  {pct(Fraction(row['tie'], d))}")
    print(f"  natural      {pct(Fraction(row['natural'], d))}")
    print(f"  Banker wins on 6  {pct(Fraction(row['banker_six'], d))}")
    print("  house edge")
    print(f"    Player                 {pct(he['player'])}")
    print(f"    Banker (5% commission) {pct(he['banker_5pct'])}")
    print(f"    Banker (no commission) {pct(he['banker_no_commission'])}")
    print(f"    Tie 8:1                {pct(he['tie_8to1'])}")
    print(f"    Tie 9:1                {pct(he['tie_9to1'])}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--decks", type=int, default=8)
    report(ap.parse_args().decks)
