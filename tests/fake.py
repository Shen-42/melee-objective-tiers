"""A small made-up database with the same layout as mot.data.load()."""
from types import SimpleNamespace

import numpy as np

from mot import data
from mot.common import N


def make(players=60, tournaments=80, seed=0):
    rng = np.random.default_rng(seed)
    tday = np.sort(rng.integers(data.day(2021, 1), data.day(2023, 12), tournaments))
    d = SimpleNamespace(tday=tday, tonline=rng.random(tournaments) < .5, tent=rng.integers(20, 600, tournaments), nplayers=players)
    d.thalf = np.array([data.half(x) for x in tday])
    main = rng.integers(0, N, players)
    S, G = [], []
    for t in range(tournaments):
        for _ in range(30):
            p, q = rng.choice(players, 2, replace=False)
            k, wins = len(S), rng.integers(0, 2, 3)
            for n, y in enumerate(wins):
                c = main[p] if rng.random() < .8 else rng.integers(N)
                e = main[q] if rng.random() < .8 else rng.integers(N)
                G.append((k, n, c, e, y))
            S.append((t, p, q, wins.sum() >= 2, wins.sum(), 3 - wins.sum(), 3, 3))
    s, g = np.array(S, np.int64).T, np.array(G, np.int64).T
    d.sets = SimpleNamespace(t=s[0], p=s[1], q=s[2], y=s[3], a=s[4], b=s[5], best=s[6], named=s[7])
    d.games = SimpleNamespace(set=g[0], n=g[1], c=g[2], d=g[3], y=g[4], t=s[0][g[0]], p=s[1][g[0]], q=s[2][g[0]])
    d.place = SimpleNamespace(t=np.repeat(np.arange(tournaments), 20), p=rng.integers(0, players, 20 * tournaments),
                              place=np.tile(np.arange(1, 21), tournaments))
    return d
