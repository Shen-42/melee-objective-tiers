"""Compares the committed ranking with the sealed 14th list. See scripts/unseal.md."""
import json

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from .common import CHARS, DATA, OUT


def main():
    new = pd.read_csv(DATA / "official_list_14.csv").set_index("character")["rank"].reindex(CHARS).to_numpy(float)
    r = pd.read_csv(OUT / "ranks.csv").set_index("character").reindex(CHARS)
    e = pd.read_csv(OUT / "experts.csv").set_index("character").reindex(CHARS)
    old = pd.read_csv(DATA / "official_lists.csv")
    old = old[old.list == 13].set_index("character")["rank"].reindex(CHARS).to_numpy(float)
    firm, out = r.firm_rank.to_numpy(bool), {}
    for name, x in (("this project's strength rank", r["rank"].to_numpy(float)), ("average of six experts", e.expert_rank.to_numpy(float)), ("13th official list", old)):
        d = x - new
        out[name] = dict(rank_correlation=round(float(spearmanr(x, new)[0]), 3), firm_ranks_only=round(float(spearmanr(x[firm], new[firm])[0]), 3),
                         mean_absolute_difference=round(float(np.abs(d).mean()), 2),
                         largest={CHARS[i]: dict(here=float(x[i]), list14=float(new[i])) for i in np.argsort(-np.abs(d))[:6]})
    (OUT / "sealed_test.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
