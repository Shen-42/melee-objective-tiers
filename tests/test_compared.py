"""The groups on out/tierlists_compared.png."""
import pandas as pd

from mot.common import CHARS, OUT
from mot.report import CLOSE, HIGHER, LOWER, OTHER, groups


def test_cutoffs():
    g = groups([("a", 10, 5, 5), ("b", 10, 5, 6), ("c", 10, 15, 15), ("d", 10, 14, 15), ("e", 10, 12, 14), ("f", 10, 12, 8), ("g", 10, 12, 7), ("h", 10, 4, 16), ("i", 20, 1, 1)])
    names = {k: [q[0] for q in v] for k, v in g.items()}
    assert names == {HIGHER: ["i", "a"], LOWER: ["c"], CLOSE: ["f", "e"], OTHER: ["b", "g", "h", "d"]}


def test_every_character_once_and_in_the_right_group():
    h, e, a = (pd.read_csv(OUT / f).set_index("character")[k] for f, k in (("ranks.csv", "rank"), ("expert_panel.csv", "expert_rank"), ("ai_combined_ranks.csv", "ai_rank")))
    g = groups([(c, h[c], e[c], a[c]) for c in CHARS])
    assert sorted(q[0] for v in g.values() for q in v) == sorted(CHARS)
    assert all(q[1:] == (h[q[0]], e[q[0]], a[q[0]]) for v in g.values() for q in v)
    for _, r, x, y in g[HIGHER]:
        assert r - x >= 5 and r - y >= 5
    for _, r, x, y in g[LOWER]:
        assert x - r >= 5 and y - r >= 5
    for q in g[CLOSE]:
        assert max(q[1:]) - min(q[1:]) <= 4
    for _, r, x, y in g[OTHER]:
        assert min(abs(r - x), abs(r - y), abs(x - y)) <= 4      # the chart's note says two of the lists are close
        assert max(r, x, y) - min(r, x, y) > 4 and not (r - x >= 5 and r - y >= 5) and not (x - r >= 5 and y - r >= 5)
