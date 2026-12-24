"""H0: fit Kasumovic's model to Kasumovic's data and compare with the paper's Table 1."""
import numpy as np
import pandas as pd
import scipy.sparse as sp

from .common import CHARS, DATA, DOWN, IDX, N, OUT, char_index, seed
from .engine import Block, Model, identity

SRC = DOWN / "repos/masters-thesis-2022"


def main():
    w, l = pd.read_csv(SRC / "Melee winners3.csv"), pd.read_csv(SRC / "Melee losers3.csv")
    assert (w.MatchID == l.MatchID).all()
    ci = lambda s: np.array([char_index(x.replace("ZZ", "")) if isinstance(x, str) else -1 for x in s])
    a, b = ci(w.Characters), ci(l.Characters)
    named = (a >= 0) & (b >= 0)
    ids, inv = np.unique(np.r_[w.ID, l.ID], return_inverse=True)
    p, q = inv[:len(w)], inv[len(w):]
    r, ones = np.arange(len(w)), np.ones(len(w))
    k = r[named]
    P = len(ids)
    X = sp.csr_matrix((np.r_[ones[:len(k)], -ones[:len(k)], ones, -ones], (np.r_[k, k, r, r], np.r_[a[named], b[named], N + p, N + q])),
                      (len(w), N + P))
    m = Model(X, np.ones(len(w)), np.ones(len(w)), [Block("char", slice(0, N), identity(slice(0, N), N + P), 10, learn=False),
                                                    Block("player", slice(N, N + P), identity(slice(N, N + P), N + P), 1.5)], N)
    m.learn(np.random.default_rng(seed("H0")), probes=40, steps=60)
    V = m.covariance(np.eye(N, N + P) - np.eye(N, N + P)[IDX["Fox"]])
    t = pd.read_csv(DATA / "kasumovic_table1.csv").rename(columns={"estimate": "paper"})
    t["ours"] = [m.u[IDX[c]] - m.u[IDX["Fox"]] for c in t.character]
    t["se"] = [V[IDX[c], IDX[c]]**.5 for c in t.character]
    n = np.bincount(np.r_[a[named], b[named]], minlength=N)
    t["matches"] = [n[IDX[c]] for c in t.character]
    t["difference"] = t.ours - t.paper
    t.round(3).to_csv(OUT / "h0_reproduction.csv", index=False)
    big = t.matches >= 30
    res = dict(matches=len(w), named=int(named.sum()), players=P, player_sd=m["player"].sd, converged=m.converged,
               worst=float(t.difference[big].abs().max()), corr=float(np.corrcoef(t.ours, t.paper)[0, 1]))
    res["pass"] = bool(res["worst"] <= .10 and res["corr"] >= .99 and abs(res["player_sd"] - 2.333) <= .10)
    print(t.round(3).to_string()), print(res)
    return res


if __name__ == "__main__":
    main()
