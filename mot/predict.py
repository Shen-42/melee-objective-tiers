"""The one-time score on January to June 2024, and the main test of character effects (design section 9).

    python -m mot.predict      prints scores only
"""
import json
import pickle
import time

import numpy as np
from scipy.special import expit, logit

from . import data
from .common import CACHE, N, OUT, seed
from .engine import Block, Model, identity
from .final import chosen, fit_final
from .human import H1, Form, Human, frozen_history, loss, ratings, rows
from .steps import interval

CUT, END = data.day(2024, 1), data.day(2024, 7)


def slope(p, k, n):
    x, b = logit(np.clip(p, 1e-9, 1 - 1e-9)), .5
    for _ in range(60):
        q = expit(b * x)
        b += ((k - n * q) * x).sum() / (n * q * (1 - q) * x * x).sum()
    return float(b)


def scores(p, r, m=None):
    m = np.ones(len(p), bool) if m is None else m
    p, k, n = np.clip(p[m], 1e-9, 1 - 1e-9), r.k[m], r.n[m]
    return dict(logloss=float(-(k * np.log(p) + (n - k) * np.log(1 - p)).sum() / n.sum()),
                brier=float((k * (1 - p)**2 + (n - k) * p**2).sum() / n.sum()),
                slope=slope(p, k, n) if np.ptp(p) > 0 else None, games=int(n.sum()))


def cycles(h, train_rows, test_eta, test_rows, rng, iters=300):
    """A two-dimensional cycle term on the characters (blade-chest style) added to the final model's log-odds.

    c's edge over d: blade[c].chest[d] - blade[d].chest[c], fitted to the training games with a small penalty chosen
    on the last half-year of the training data.
    """
    eta = h.m.X @ h.m.u
    late = train_rows.half == train_rows.half.max()

    def fit(m, lam):
        z = rng.normal(0, .01, (2, N, 2))
        k, n = np.zeros((N, N)), np.zeros((N, N))
        # quadratic approximation around the final model: one weighted residual per ordered pair
        p = expit(eta[m]); w = train_rows.n[m] * p * (1 - p); g = train_rows.k[m] - train_rows.n[m] * p
        np.add.at(k, (train_rows.c[m], train_rows.d[m]), g); np.add.at(n, (train_rows.c[m], train_rows.d[m]), w)
        G, H = k - k.T, n + n.T
        v = np.zeros_like(z); s = np.zeros_like(z)
        for i in range(1, iters + 1):
            E = z[0] @ z[1].T - z[1] @ z[0].T
            D = (G - H * E)
            grad = np.stack([D @ z[1], -D @ z[0]]) - lam * z
            v = .9 * v + .1 * grad; s = .999 * s + .001 * grad**2
            z = z + .02 * (v / (1 - .9**i)) / (np.sqrt(s / (1 - .999**i)) + 1e-8)
        return z[0] @ z[1].T - z[1] @ z[0].T

    best = min((3., 10., 30., 100., 300.), key=lambda lam: -ll(eta[late] + fit(~late, lam)[train_rows.c[late], train_rows.d[late]], train_rows, late))
    return test_eta + fit(np.ones(len(eta), bool), best)[test_rows.c, test_rows.d], best


def ll(e, r, m):
    return float((r.k[m] * e - r.n[m] * np.logaddexp(0, e)).sum())


def features(d, R, h, r, status):
    """Eight features known before the game, as seen by p."""
    s = h.m.u[h.at["char"]] if "char" in h.at else np.zeros(N)
    M = np.zeros((N, N))
    if "matchup" in h.at:
        from .human import PA, PB
        M[PA, PB] = h.m.u[h.at["matchup"]]
        M -= M.T
    a, b = R.of(r.p, r.half), R.of(r.q, r.half)
    return np.c_[a - b, (a + b) / 2, s[r.c] - s[r.d], M[r.c, r.d], status[0][2], status[1][2], r.online, d.sets.best[r.set]]


def boosting(d, R, h, r):
    from sklearn.ensemble import HistGradientBoostingClassifier
    t = h.r
    st = h._status(t)
    X, Xs = features(d, R, h, t, st), features(d, R, h, r, [h.frozen(r.p, r.t, r.c), h.frozen(r.q, r.t, r.d)])

    def flip(X):
        F = X[:, [0, 1, 2, 3, 5, 4, 6, 7]].copy()
        F[:, [0, 2, 3]] *= -1
        return F
    Z = np.r_[X, X, flip(X), flip(X)]
    y = np.r_[np.ones(len(X)), np.zeros(len(X)), np.ones(len(X)), np.zeros(len(X))]
    w = np.r_[t.k, t.n - t.k, t.n - t.k, t.k]
    m = HistGradientBoostingClassifier(random_state=seed("boosting") % 2**31).fit(Z, y, sample_weight=w)
    return (m.predict_proba(Xs)[:, 1] + 1 - m.predict_proba(flip(Xs))[:, 1]) / 2


def main():
    f = OUT / "predict.json"
    if f.exists():
        f = OUT / "predict_rebuilt.json"  # the one-time score stays as it was; a rebuild is written beside it
    d = data.load()
    day = d.tday[d.games.t]
    use = data.used(d)
    train, test = use & (day < CUT), use & (day >= CUT) & (day < END)
    R = ratings(d, data.half(data.day(2023, 7)))
    t0 = time.time()

    def cached(name, make):
        g = CACHE / f"predict_{name}.pkl"
        if not g.exists():
            g.write_bytes(pickle.dumps(make()))
            print(name, "fitted", round((time.time() - t0) / 60, 1), "min", flush=True)
        return pickle.loads(g.read_bytes())

    h = fit_final(d, R, np.random.default_rng(seed("predict final")), CUT, "before2024")
    h.frozen = frozen_history(d, train, CUT)
    rng = lambda n: np.random.default_rng(seed("predict " + n))
    final = cached("final", lambda: h.predict(test, CUT, rng("draws")))
    r = final
    P = dict(final=final.prob, coin=np.full(len(r.k), .5))
    P["H1"] = cached("H1", lambda: Human(d, train, H1).fit(rng("H1")).predict(test, CUT, rng("H1 draws"))).prob

    def players():
        t = rows(d, train)
        a = np.arange(len(t.p))
        import scipy.sparse as sp
        X = sp.csr_matrix((np.r_[np.ones(len(a)), -np.ones(len(a))], (np.r_[a, a], np.r_[t.p, t.q])), (len(a), d.nplayers))
        m = Model(X, t.k, t.n, [Block("player", slice(0, d.nplayers), identity(slice(0, d.nplayers), d.nplayers), 2.0)], 0)
        m.learn(rng("players"))
        v = m.draws(50, rng("players draws"))
        e, u = m.u[r.p] - m.u[r.q], (v[r.p] - v[r.q]).var(1)
        return expit(e / np.sqrt(1 + np.pi * u / 8))
    P["players only"] = cached("players", players)
    e, lam = cached("cycles", lambda: cycles(h, h.r, logit(np.clip(final.prob, 1e-9, 1 - 1e-9)), r, rng("cycles")))
    P["final + cycle term"] = expit(e)
    P["gradient boosting"] = cached("boosting", lambda: boosting(d, R, h, r))

    def no_characters():
        x = Human(d, train, Form(walk=chosen()["walk"], comfort=True, level=False, online=False, matchups=False, wobble=False, chars=False), R)
        return x.fit(rng("plain")).predict(test, CUT, rng("plain draws"))
    plain = cached("no_characters", no_characters)
    assert (plain.set == r.set).all() and (plain.c == r.c).all()

    base = loss(r)
    out = dict(games=int(r.n.sum()), tournaments=len(np.unique(r.t)), cycle_penalty=lam, models={})
    for name, p in P.items():
        q = np.clip(p, 1e-9, 1 - 1e-9)
        l = -(r.k * np.log(q) + (r.n - r.k) * np.log(1 - q))
        out["models"][name] = dict(all=scores(p, r), offline=scores(p, r, ~d.tonline[r.t]))
        if name != "final":  # below zero: this model beats the final one
            out["models"][name]["change_from_final"] = interval(d, r, l - base, "predict")
    m = r.known & r.off
    out["characters"] = dict(games=int(r.n[m].sum()), left_out_unknown_main=int(r.n[~r.known].sum()), change=interval(d, r, base - loss(plain), "characters", mask=m),
                             offline_change=interval(d, r, base - loss(plain), "characters", mask=m & ~d.tonline[r.t]),
                             offline_games=int(r.n[m & ~d.tonline[r.t]].sum()), everyone=interval(d, r, base - loss(plain), "characters"))
    out["characters"]["passed"] = out["characters"]["change"][2] < 0
    f.write_text(json.dumps(out, indent=1))
    print(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
