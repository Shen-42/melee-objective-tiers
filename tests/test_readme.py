"""The numbers in the README and the findings must match the output files."""
import json
import re

import pandas as pd

from mot.common import CHARS, OUT, REPO

T = (REPO / "README.md").read_text()
F = (REPO / "docs/findings.md").read_text()
load = lambda f: json.loads((OUT / f).read_text())


def test_list_matches_the_ranking():
    r = pd.read_csv(OUT / "ranks.csv")
    found = re.findall(r"^\| (\d+) \| ([A-Z][\w.& ]+?)([*†]*) \| ([\d.]+)% \| (\d+) to (\d+) \| (\d+) to (\d+) \| (\d+) \| (\d+) \|", F, re.M)
    mark = lambda x: "*" * (not x.firm_rank) + "†" * bool(x.carried_over_from_online)
    assert [(int(a), b, s) for a, b, s, *_ in found] == [(x["rank"], x.character, mark(x)) for _, x in r.iterrows()]
    # A rebuild draws new random numbers, which can move the end of an interval by one place.
    assert all(abs(int(f[4]) - x.rank_low) <= 1 and abs(int(f[5]) - x.rank_high) <= 1 for f, (_, x) in zip(found, r.iterrows()))
    assert len(found) == len(CHARS)
    e = pd.read_csv(OUT / "expert_panel.csv").set_index("character").expert_rank
    assert [int(f[9]) for f in found] == e[r.character].tolist()


def test_numbers_and_length():
    c, p = load("claims.json"), load("predict.json")["models"]
    assert f"{c['games']:,}" in T and f"in all {c['checks']} checks" in F and not c["tiers_supported"]
    assert all(f"| {name} | {p[k]['all']['logloss']:.4f} |" in F for name, k in
               (("players only", "players only"), ("final", "final"), ("gradient boosting", "gradient boosting")))
    assert p["gradient boosting"]["all"]["logloss"] < p["players only"]["all"]["logloss"] < p["final"]["all"]["logloss"]
    assert f"{100 - 100 * load('data_shares.json')['offline_share']:.0f}% of those games were online" in T and abs(int(re.search(r"for only (\d+)% of such pairs", T)[1]) - 100 * c["pairs_ordered"]) < 1
    assert f"{sum(a['games'] for a in load('ai.json')['agents'].values()):,} games" in F
    assert not load("viability_check.json")["beats_usage"] and not any(b["passed"] for b in load("backtest.json").values())
    r = pd.read_csv(OUT / "ranks.csv").set_index("character")
    assert r.loc[["Ice Climbers", "Jigglypuff", "Peach"], "rank_worst_in_checks"].max() == 4 and (r.rank_best_in_checks["Roy"], r.rank_worst_in_checks["Roy"]) == (23, 25)
    assert (r.rank_best_in_checks["Fox"], r.rank_worst_in_checks["Fox"]) == (7, 11)
    assert len(T.split()) <= 2000


def test_experts():
    e = load("expert_panel.json")
    people = pd.read_csv(REPO / "data/expert_panel_people.csv")
    assert e["voters"] == len(people)
    for text in (T, F):
        assert set(re.findall(r"(?<!-)\b(\d+) (?:experts|players, each|players\. Each|top players)", text)) == {str(len(people))}
    c = e["rank_correlation"]
    for start, key in (("Against human results.** The rank correlation is ", "human_results"), ("with popularity is ", "popularity"),
                       ("for firm ranks) and ", "codsi"), ("rank correlation with experts is ", "human_results_top8"), ("they have a rank correlation of ", "ai combined")):
        assert start + f"{c[key]:.2f}" in F
    for name, games in (("Faynt Arena", "9,750"), ("Faynt Expert", "5,160"), ("slippi-ai", "6,192")):
        assert f"| {name} | {games} | {c['ai ' + name]:.2f} |" in F
    assert f"two experts are {e['mean_gap_between_two_experts']:.2f} places apart" in F
    h, x, a = (pd.read_csv(OUT / f).set_index("character")[k] for f, k in
               (("ranks.csv", "rank"), ("expert_panel.csv", "expert_rank"), ("ai_combined_ranks.csv", "ai_rank")))
    assert f"**Zelda** is {h['Zelda']}th in results, {x['Zelda']}rd with experts and {a['Zelda']}st in AI play" in T and "Zelda's 4th place shouldn't be trusted" in T
    assert f"**Falco** is {h['Falco']}th in results, {x['Falco']}rd with experts and {a['Falco']}th in AI play" in T
    assert f"**Sheik** is {h['Sheik']}th in results, {x['Sheik']}th with experts and {a['Sheik']}nd in AI play" in T
    r = pd.read_csv(OUT / "ranks.csv").set_index("character")
    assert f"Falco's goes no higher than {r.rank_low['Falco']}th" in T and f"anywhere from {r.rank_low['Zelda']}st to {r.rank_high['Zelda']}th" in T
    assert f"Ice Climbers have {100 * r.strength['Ice Climbers']:.1f}," in T
    average = lambda f: pd.read_csv(OUT / f).set_index("character").average_place
    assert f"Fox has {average('expert_panel.csv')['Fox']:.2f}" in T and f"Sheik has {average('ai_combined_ranks.csv')['Sheik']:.2f}" in T
    assert f"supplies {100 * pd.read_csv(OUT / 'switchers.csv').set_index('character').top1_share['Zelda']:.0f}% of the games" in T
    assert h["Marth"] - x["Marth"] == h["Yoshi"] - x["Yoshi"] == 8 and max(h[c] - a[c] for c in ("Marth", "Yoshi")) < 5 and "by 8 places each" in T
    assert f"Peach could be as low as {r.rank_high['Peach']}th" in T
    assert max(h["Sheik"], x["Sheik"], a["Sheik"]) == 6 and min(h["Bowser"], x["Bowser"], a["Bowser"]) == 25


def test_links_and_images_exist():
    for f in (REPO / "README.md", OUT / "README.md", REPO / "docs/findings.md"):
        for link in re.findall(r"\]\(([^)#]+)\)", f.read_text()):
            assert link.startswith("http") or (f.parent / link).exists(), (f, link)
