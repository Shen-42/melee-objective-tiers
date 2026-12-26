"""One AI order from three agents that played themselves: python -m mot.ai_combined

The two Faynt agents are related, so they are averaged first, and that average then counts as much as slippi-ai.
Arena trained on Fox alone, so its Fox result is left out (design section 7.2).
"""
import pandas as pd

from .common import OUT


def combine(a):
    """a: character, Faynt Arena, Faynt Expert, slippi-ai, each a rank from 1 to 26."""
    a = a.set_index("character").astype(float)
    a.loc["Fox", "Faynt Arena"] = None
    t = pd.DataFrame(dict(faynt_average=a[["Faynt Arena", "Faynt Expert"]].mean(axis=1), slippi_ai=a["slippi-ai"], equal_weight_average=a.mean(axis=1)))
    t["average_place"] = (t.faynt_average + t.slippi_ai) / 2
    t = t.sort_values(["average_place", "slippi_ai"])                 # slippi-ai's rank breaks ties
    t.insert(0, "ai_rank", range(1, len(t) + 1))
    order = t.sort_values(["equal_weight_average", "slippi_ai"]).index
    t["equal_weight_rank"] = [order.get_loc(c) + 1 for c in t.index]
    return t.reset_index()[["ai_rank", "character", "average_place", "faynt_average", "slippi_ai", "equal_weight_average", "equal_weight_rank"]]


def main():
    t = combine(pd.read_csv(OUT / "ai_ranks.csv"))
    t.round(4).to_csv(OUT / "ai_combined_ranks.csv", index=False)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
