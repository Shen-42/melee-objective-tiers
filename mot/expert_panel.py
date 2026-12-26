"""The average of every expert on the panel, by the rules of decision D30: python -m mot.expert_panel

Everyone on the panel has been ranked in the world top 100. mot/experts.py is the older average of six, used by the recorded tests.
"""
import json
import math

import numpy as np
import pandas as pd
from scipy import stats

from .common import CHARS, DATA, OUT

TRIM = .05


def places(t):
    """One list -> the place of each character. Characters in a tier without an order share the average of its places."""
    t = t.sort_values(["tier_order", "position_in_tier"])
    assert sorted(t.character) == sorted(CHARS), t.list_id.iloc[0]
    p = pd.Series(np.arange(1., len(t) + 1), t.character.to_numpy())
    shared = p.groupby(t.tier_order.to_numpy()).transform("mean")
    return p.where(t.ordered_within_tier.to_numpy() == "yes", shared)


def trimmed(x):
    """Mean of each column without its k highest and k lowest values, k = 5% of the rows to the nearest whole vote (half goes up)."""
    x = np.sort(np.asarray(x, float), axis=0)
    k = math.floor(TRIM * len(x) + .5)
    return x[k:len(x) - k].mean(0)


def rank(average):
    return pd.Series(average).round(9).rank(method="min").astype(int)


def main():
    lists = pd.read_csv(DATA / "expert_panel_lists.csv", parse_dates=["date"])
    people = pd.read_csv(DATA / "expert_panel_people.csv").set_index("name")
    votes = pd.DataFrame({name: places(t) for name, t in lists.groupby("expert")}).T[CHARS]
    assert set(votes.index) == set(people.index)
    recent = lists.groupby("expert").date.first().dt.year >= 2025
    groups = {"all": votes, "recent": votes[recent[votes.index]], "top50": votes[people.best_global_rank[votes.index] <= 50]}
    mains = people.mains.str.split("/").explode().value_counts()
    t = pd.DataFrame(dict(character=CHARS, average_place=trimmed(votes), plain_average=votes.mean().to_numpy(), median_place=votes.median().to_numpy(),
                          sd=votes.std().to_numpy(), best_place=votes.min().to_numpy(), worst_place=votes.max().to_numpy(),
                          voters_maining=[int(mains.get(c, 0)) for c in CHARS]))
    t.insert(0, "expert_rank", rank(t.average_place))
    t["rank_plain_average"] = rank(t.plain_average)
    t["rank_2025_26_lists"] = rank(trimmed(groups["recent"]))
    t["rank_top_50_voters"] = rank(trimmed(groups["top50"]))
    t = t.sort_values(["expert_rank", "plain_average"])
    t.round(4).to_csv(OUT / "expert_panel.csv", index=False)

    s = t.set_index("character")
    ours = pd.read_csv(OUT / "ranks.csv").set_index("character")
    six = pd.read_csv(OUT / "experts.csv").set_index("character").average_position
    ai = pd.read_csv(OUT / "ai_ranks.csv").set_index("character")
    ai["combined"] = pd.read_csv(OUT / "ai_combined_ranks.csv").set_index("character").average_place
    popularity = pd.read_csv(DATA / "popularity.csv").set_index("character").player_slots
    codsi = pd.read_csv(OUT / "codsi.csv").set_index("character").rank_codsi
    official = pd.read_csv(DATA / "official_lists.csv")
    last = official[official.list == 13].set_index("character")["rank"]
    corr = lambda x: float(s.average_place.corr(x[s.index], method="spearman"))
    order = sorted(votes.index)
    gaps = [float(np.abs(votes.loc[a] - votes.loc[b]).mean()) for i, a in enumerate(order) for b in order[:i]]
    own = np.array([np.mean([votes.loc[n, c] - votes.drop(n)[c].mean() for c in people.mains[n].split("/")]) for n in votes.index])
    margin = float(stats.t.ppf(.975, len(own) - 1) * own.std(ddof=1) / len(own) ** .5)
    years = lists.date.dt.year
    loose = lists.ordered_within_tier.eq("no").groupby(lists.expert).mean()
    out = dict(voters=len(votes), voters_2025_26=len(groups["recent"]), voters_top_50=len(groups["top50"]), dropped_at_each_end=math.floor(TRIM * len(votes) + .5),
               first_year=int(years.min()), last_year=int(years.max()), unordered_lists=int((loose == 1).sum()), partly_ordered_lists=int(loose.between(0, 1, inclusive="neither").sum()),
               mean_gap_between_two_experts=float(np.mean(gaps)),
               own_main_against_other_voters=dict(places=float(own.mean()), low=float(own.mean() - margin), high=float(own.mean() + margin)),
               rank_correlation=dict(human_results=corr(ours["rank"]), human_results_top8=corr(ours.rank_top8_level), six_experts=corr(six), official_list_13=corr(last),
                                     popularity=corr(-popularity), codsi=corr(codsi), **{f"ai {k}": corr(ai[k]) for k in ai}),
               largest_move={k: int((s[f"rank_{k}"] - s.expert_rank).abs().max()) for k in ("plain_average", "2025_26_lists", "top_50_voters")})
    (OUT / "expert_panel.json").write_text(json.dumps(out, indent=1))
    print(t.round(2).to_string(index=False))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
