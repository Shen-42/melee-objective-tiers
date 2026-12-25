"""Does the model's rank say where the 13th list, and later the experts, moved? (design section 9)

    python -m mot.backtest       fits are cached; prints errors only
"""
import json
import sys

import numpy as np
import pandas as pd

from . import data
from .common import CACHE, CHARS, DATA, IDX, N, OUT, seed
from .final import chosen
from .human import Form, Human, Ratings, strength


def ranks_before(d, cut, name):
    f = CACHE / f"backtest_{name}.npy"
    if not f.exists():
        R = Ratings(d, data.half(cut))
        R.d = d
        h = Human(d, data.used(d) & (d.tday[d.games.t] < cut), Form(**chosen()), R).fit(np.random.default_rng(seed("backtest " + name)))
        w, _ = data.mix(d, cut - 912, cut)     # the 30 months before the cut-off
        np.save(f, strength(h.m.u, h.at, w)[1][:, 0])
    return rank(np.load(f))


def rank(x):
    return pd.Series(-np.asarray(x)).rank().to_numpy()


def error(old, new, model=None):
    """Mean absolute error when each character is predicted from the others."""
    X = np.c_[np.ones(len(old)), old] if model is None else np.c_[np.ones(len(old)), old, model]
    e = []
    for i in range(len(old)):
        m = np.arange(len(old)) != i
        e.append(abs(X[i] @ np.linalg.lstsq(X[m], new[m], rcond=None)[0] - new[i]))
    return float(np.mean(e))


def test(old, new, model, name):
    base, with_model = error(old, new), error(old, new, model)
    rng = np.random.default_rng(seed("shuffle " + name))
    shuffled = np.array([error(old, new, rng.permutation(model)) for _ in range(2000)])
    beaten = float((with_model < shuffled).mean())
    return dict(error_old_rank_only=base, error_with_model=with_model, share_of_shuffles_beaten=beaten, passed=bool(with_model < base and beaten > .95),
                characters=len(old))


def official(n):
    t = pd.read_csv(DATA / "official_lists.csv")
    return t[t.list == n].set_index("character")["rank"].reindex(CHARS).to_numpy(float)


def main():
    d = data.load()
    a = ranks_before(d, data.day(2021, 1), "2021-01")
    b = ranks_before(d, data.day(2021, 7), "2021-07")
    print("fits ready", flush=True)
    if "fit" in sys.argv:
        return
    e = pd.read_csv(OUT / "experts.csv").set_index("character").average_position.reindex(CHARS).rank().to_numpy()
    keep = np.arange(N) != IDX["Ice Climbers"]
    out = {"12th to 13th list": test(official(12), official(13), a, "a"),
           "13th list to 2025-26 experts": test(official(13), e, b, "b"),
           "13th list to 2025-26 experts, no Ice Climbers": test(official(13)[keep], e[keep], b[keep], "c")}
    (OUT / "backtest.json").write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
