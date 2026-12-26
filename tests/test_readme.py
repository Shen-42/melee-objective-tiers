"""The README's list and main numbers must match the output files."""
import json
import re

import pandas as pd

from mot.common import CHARS, OUT, REPO

T = (REPO / "README.md").read_text()


def test_list_matches_the_ranking():
    r = pd.read_csv(OUT / "ranks.csv")
    line = next(x for x in T.splitlines() if x.startswith("Each rank is followed"))
    found = re.findall(r"(\d+) ([A-Z][\w.& ]+?)([*†]?) \((\d+)-(\d+)\)", line)
    mark = lambda x: "*" if not x.firm_rank else "†" if x.carried_over_from_online else ""
    assert [(int(a), b, s) for a, b, s, _, _ in found] == [(x["rank"], x.character, mark(x)) for _, x in r.iterrows()]
    # A rebuild draws new random numbers, which can move the end of an interval by one place.
    assert all(abs(int(lo) - x.rank_low) <= 1 and abs(int(hi) - x.rank_high) <= 1 for (*_, lo, hi), (_, x) in zip(found, r.iterrows()))
    assert len(found) == len(CHARS)


def test_numbers_and_length():
    load = lambda f: json.loads((OUT / f).read_text())
    c, p = load("claims.json"), load("predict.json")["models"]
    assert f"{c['games']:,}" in T and f"in all {c['checks']} checks" in T and not c["tiers_supported"]
    assert all(f"({p[k]['all']['logloss']:.3f})" in T for k in ("players only", "final")) and f"(log loss {p['gradient boosting']['all']['logloss']:.3f})" in T
    assert f"{100 - 100 * load('data_shares.json')['offline_share']:.0f}% of the games were online" in T and abs(int(re.search(r"Only (\d+)% of the pairs", T)[1]) - 100 * c["pairs_ordered"]) < 1
    assert f"{sum(a['games'] for a in load('ai.json')['agents'].values()):,} games" in T
    assert not load("viability_check.json")["beats_usage"] and not any(b["passed"] for b in load("backtest.json").values())
    r = pd.read_csv(OUT / "ranks.csv").set_index("character")
    assert r.loc[["Ice Climbers", "Jigglypuff", "Peach"], "rank_worst_in_checks"].max() == 4 and (r.rank_best_in_checks["Roy"], r.rank_worst_in_checks["Roy"]) == (23, 25)
    assert (r.rank_best_in_checks["Fox"], r.rank_worst_in_checks["Fox"]) == (7, 11)
    assert len(T.split()) < 800
