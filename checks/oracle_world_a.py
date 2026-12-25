"""Can any method reach a rank correlation of 0.90 in small world A? An oracle that knows every true spread, and one that also knows
every player's true skill, on trial seeds. Run with `python -m checks.oracle_world_a`."""
import pickle

import numpy as np
from scipy.optimize import minimize
from scipy.special import expit
from scipy.stats import spearmanr

from mot import data, worlds
from mot.common import CACHE, N, seed
from mot.human import H1, Human

d = data.load()
skill = pickle.loads((CACHE / "h1_skill.pkl").read_bytes())
a, b, spread = [], [], []
for rep in range(930, 950):
    e, truth, _ = worlds.simulate(d, "A", "small", np.random.default_rng(seed(f"world trial small A {rep}")), skill)
    h = Human(e, np.ones(len(e.games.p), bool), H1, min_games=1)
    h.m["player"].sd, h.m["char"].sd = worlds.SKILL, worlds.SD
    h.m.mode()
    a.append(spearmanr(h.m.u[h.at["char"]], truth)[0])
    r = h.r
    n = np.bincount(np.r_[r.c, r.d], np.r_[r.n, r.n], minlength=N)
    spread.append(np.sort(n)[:8])
    if hasattr(e, "z"):
        off = e.z[r.p] - e.z[r.q]

        def f(s):
            q = off + s[r.c] - s[r.d]
            g = r.k - r.n * expit(q)
            return -(r.k * q - r.n * np.logaddexp(0, q)).sum() + (s @ s) / (2 * worlds.SD**2), -np.bincount(r.c, g, N) + np.bincount(r.d, g, N) + s / worlds.SD**2
        b.append(spearmanr(minimize(f, np.zeros(N), jac=True, method="L-BFGS-B").x, truth)[0])
print("knows the true spreads:", round(np.mean(a), 3), "| also knows every player's skill:", round(np.mean(b), 3) if b else None)
print("games of the eight rarest characters:", np.mean(spread, 0).round())
