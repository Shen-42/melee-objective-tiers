"""The bracket simulation on cases with a known answer."""
import numpy as np

from mot.common import N
from mot.viability import ORDER, bracket, start


def table(edge):
    V = np.zeros((64, N))
    V[5] += edge
    z = np.zeros(64, np.int64)
    return V, np.zeros((N, N)), np.zeros(64), np.zeros(N), z, z - 1


def wins(edge, n=4000, sd=0.0):
    start(1)
    return np.bincount([bracket(ORDER, *table(edge), sd) for _ in range(n)], minlength=64) / n


def test_equal_players_win_equally_often():
    w = wins(0)
    assert abs(w - 1 / 64).max() < 5 * np.sqrt(1 / 64 / 4000)


def test_seeds_meet_in_the_usual_order():
    assert sorted(ORDER) == list(range(64)) and all(a + b == 63 for a, b in zip(ORDER[::2], ORDER[1::2]))


def test_a_far_better_player_nearly_always_wins():
    assert wins(4)[5] > .98 and wins(-4)[5] < .001


def test_a_second_character_helps_only_when_it_is_better():
    V, M, lv, sl, main, second = table(0)
    V[5, 1] = 3.0
    second[5] = 1
    start(2)
    helped = np.mean([bracket(ORDER, V, M, lv, sl, main, second, 0.0) == 5 for _ in range(2000)])
    V[5, 1] = -3.0
    not_helped = np.mean([bracket(ORDER, V, M, lv, sl, main, second, 0.0) == 5 for _ in range(4000)])
    assert helped > .3 and abs(not_helped - 1 / 64) < .01
