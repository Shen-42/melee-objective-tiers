"""The tier rule on worked examples."""
import numpy as np

from mot.claims import decide, rank, tier_list
from mot.common import N


def above(pairs):
    a = np.zeros((N, N), bool)
    for x, y in pairs:
        a[x, y] = True
    return a


def test_a_tier_ends_when_its_first_member_is_above_the_next():
    firm = np.array([c < 5 for c in range(N)])
    # 0 is above 2, 3, 4. 2 is above 4 only.
    t, rest = tier_list(range(N), firm, above([(0, 2), (0, 3), (0, 4), (2, 4)]))
    assert t == [[0, 1], [2, 3], [4]] and rest == list(range(5, N))


def test_characters_without_a_firm_rank_neither_start_nor_split_a_tier():
    firm = np.array([c in (1, 2) for c in range(N)])
    t, rest = tier_list([0, 1, 2] + list(range(3, N)), firm, above([(0, 1), (0, 2)]))
    assert t == [[1, 2]] and rest[0] == 0


def test_every_part_of_the_rule_is_needed():
    mean = -np.arange(N) / 10.
    sd, firm = np.full((N, N), .01), np.ones(N, bool)
    same, swap = mean.copy(), mean.copy()
    swap[[0, 1]] = swap[[1, 0]]
    assert decide(mean, sd, [("V", same, "veto"), ("O", same, "other")], firm)["above"][0, 1]
    assert not decide(mean, sd, [("V", swap, "veto")], firm)["above"][0, 1]
    assert decide(mean, sd, [("O", swap, "other")] + [("O%d" % i, same, "other") for i in range(9)], firm)["above"][0, 1]
    assert not decide(mean, sd, [("O", swap, "other")] + [("O%d" % i, same, "other") for i in range(8)], firm)["above"][0, 1]
    assert not decide(mean, sd * 10, [], firm)["above"][0, 1]
    firm[1] = False
    assert not decide(mean, sd, [], firm)["above"][0, 1]


def test_rank_one_is_the_best():
    assert rank(np.arange(N, 0, -1.)[:, None])[:, 0].tolist() == list(range(1, N + 1))
