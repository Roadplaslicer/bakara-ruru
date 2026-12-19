#!/usr/bin/env python3
"""Punto banco third-card rules engine.

Cards are ranks: A, 2-9, 10, J, Q, K (or T). Aces count 1, tens and faces 0.
The engine decides whether the Player and the Banker draw a third card and
settles a coup. Nothing here is random; it is the rule table only.

Usage:
    python baccarat_rules.py judge P1 P2 B1 B2 [next cards in deal order ...]
    python baccarat_rules.py table
"""

from __future__ import annotations

import sys
from dataclasses import dataclass

POINTS = {"A": 1, "T": 0, "10": 0, "J": 0, "Q": 0, "K": 0}
POINTS.update({str(n): n for n in range(2, 10)})


def point(card: str | int) -> int:
    """Point value of a card: A=1, 2-9 face value, 10/J/Q/K=0."""
    if isinstance(card, int):
        if not 0 <= card <= 9:
            raise ValueError(f"point value out of range: {card}")
        return card
    key = card.strip().upper()
    if key not in POINTS:
        raise ValueError(f"unknown card: {card!r}")
    return POINTS[key]


def total(cards) -> int:
    """Hand total: the last digit of the sum of points."""
    return sum(point(c) for c in cards) % 10


def player_draws(player_total: int) -> bool:
    """The Player draws on 0-5 and stands on 6-7 (8-9 is a natural)."""
    return player_total <= 5


def banker_draws(banker_total: int, player_third: int | None) -> bool:
    """Banker decision. player_third is the point of the Player's third
    card, or None when the Player stood."""
    if player_third is None:
        return banker_total <= 5
    t, x = banker_total, player_third
    if t <= 2:
        return True
    if t == 3:
        return x != 8
    if t == 4:
        return 2 <= x <= 7
    if t == 5:
        return 4 <= x <= 7
    if t == 6:
        return x in (6, 7)
    return False


@dataclass(frozen=True)
class Coup:
    player: tuple
    banker: tuple
    player_total: int
    banker_total: int
    natural: bool
    winner: str  # "player", "banker" or "tie"

    def describe(self) -> str:
        names = {"player": "Player wins", "banker": "Banker wins", "tie": "Tie"}
        tag = " (natural)" if self.natural else ""
        return (
            f"Player {' '.join(map(str, self.player))} = {self.player_total}, "
            f"Banker {' '.join(map(str, self.banker))} = {self.banker_total}"
            f"{tag}: {names[self.winner]}"
        )


def settle(player_total: int, banker_total: int) -> str:
    if player_total > banker_total:
        return "player"
    if banker_total > player_total:
        return "banker"
    return "tie"


def play_coup(first_four, draw_next) -> Coup:
    """Play one coup.

    first_four: cards in deal order P1, B1, P2, B2.
    draw_next: a function returning the next card when a third card is due.
    Third cards are requested Player first, then Banker.
    """
    p1, b1, p2, b2 = first_four
    player = [p1, p2]
    banker = [b1, b2]
    pt, bt = total(player), total(banker)
    natural = pt >= 8 or bt >= 8
    if not natural:
        player_third = None
        if player_draws(pt):
            card = draw_next()
            player.append(card)
            player_third = point(card)
        if banker_draws(bt, player_third):
            banker.append(draw_next())
    pt, bt = total(player), total(banker)
    return Coup(tuple(player), tuple(banker), pt, bt, natural, settle(pt, bt))


def judge(cards) -> Coup:
    """cards: P1, P2, B1, B2, then any cards that may be needed, in the order
    they would be dealt (Player third first, then Banker third)."""
    cards = list(cards)
    if len(cards) < 4:
        raise ValueError("need four cards: P1 P2 B1 B2")
    p1, p2, b1, b2 = cards[:4]
    rest = iter(cards[4:])

    def draw_next():
        try:
            return next(rest)
        except StopIteration:
            raise ValueError("a third card is due but no card was given") from None

    return play_coup((p1, b1, p2, b2), draw_next)


def print_table() -> None:
    """Banker's third-card table, as the rules engine answers it."""
    print("Banker total | Player's third card: 0 1 2 3 4 5 6 7 8 9")
    for label, t in (("0-2", 0), ("3", 3), ("4", 4), ("5", 5), ("6", 6), ("7", 7)):
        cells = " ".join("D" if banker_draws(t, x) else "-" for x in range(10))
        print(f"{label:>12} | {'':20}{cells}")
    print("D = draws, - = stands. If the Player stood, the Banker draws on 0-5.")


def main(argv) -> int:
    if len(argv) >= 2 and argv[1] == "table":
        print_table()
        return 0
    if len(argv) >= 6 and argv[1] == "judge":
        try:
            print(judge(argv[2:]).describe())
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        return 0
    print(__doc__)
    return 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
