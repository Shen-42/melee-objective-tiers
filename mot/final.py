"""The final model on all data to June 2024, its bootstrap and every check refit (design sections 5.1 and 10).

    python -m mot.final        saves everything to the cache and prints no character estimate

Most checks leave rows out. That is done by giving those rows weight zero, so every check shares one layout and
starts from the final answer. Mains and experience always come from all earlier named games.
"""
import json
import pickle
import sqlite3
import time

import numpy as np

from . import data
from .common import CACHE, CHARS, IDX, N, OUT, seed
from .engine import identity  # noqa: F401
from .human import H1, Form, Human, history, lookup, ratings, sides, strength

START, END = data.day(2022, 1), data.day(2024, 7)
FIGURES = ["aMSa", "Hungrybox", "Axe", "Zain"]
DRAWS, BOOT = 400, 50


def chosen():
    c = json.loads((OUT / "steps.json").read_text())["choice"]
    return dict(walk=c["walk"], matchups=c["matchups"])


def person(d, tag):
    """The database's player with this tag and the most sets. Ids are looked up here and never written out."""
    con = sqlite3.connect(f"file:{data.DB}?mode=ro", uri=True)
    ids = {int(r[0]) for r in con.execute("select player_id from players where lower(tag) = lower(?)", (tag,)) if str(r[0]).isdigit()}
    n = np.bincount(d.sets.p, minlength=d.nplayers) + np.bincount(d.sets.q, minlength=d.nplayers)
    at = [i for i, x in enumerate(d.ids) if int(x) in ids]
    return max(at, key=lambda i: n[i])


def levels(d, R):
    """R8 on the scale where the top 64 average 0, the marks for "extrapolated", and where the top 64 sit among all."""
    by = R.by[max(R.by)]
    t = data.large(d, END - 365, END)
    r64, r8 = by[data.finishers(d, t)[1]], by[data.finishers(d, t, 8)[1]]
    seen = np.unique(np.r_[d.sets.p, d.sets.q])
    return dict(r64=float(r64.mean()), r8=float(r8.mean()), q64=float(np.percentile(r64, 25)), q8=float(np.percentile(r8, 25)),
                percentile=float((by[seen] < r64.mean()).mean()))


def at_level(d, R, mark):
    """Named games on each character, and different players on it, in games whose players average at least `mark`."""
    g, h = d.games, d.thalf[d.games.t]
    m = ((R.of(g.p, h) + R.of(g.q, h)) / 2 >= mark) & (h > 0)
    games = np.bincount(np.r_[g.c[m], g.d[m]], minlength=N)
    key = np.unique(np.r_[g.p[m] * N + g.c[m], g.q[m] * N + g.d[m]])
    return games, np.bincount(key % N, minlength=N)


def switched(d):
    """Sets in which a player used more than one character."""
    g = d.games
    out = np.zeros(len(d.sets.p), bool)
    for c in (g.c, g.d):
        lo, hi = np.full(len(out), 99), np.full(len(out), -1)
        np.minimum.at(lo, g.set, c), np.maximum.at(hi, g.set, c)
        out |= hi > lo
    return out


def variety(d):
    """For each (player, tournament, character): how many different characters it was used against."""
    g, T = d.games, len(d.tday)
    k = np.unique(np.r_[(g.p * T + g.t) * N * N + g.c * N + g.d, (g.q * T + g.t) * N * N + g.d * N + g.c])
    return np.unique(k // N, return_counts=True)


def masks(d, h, R):
    """Rows kept by each check that leaves rows out."""
    r, g, s, out = h.r, d.games, d.sets, {}
    c = np.zeros((d.nplayers, N))
    np.add.at(c, (g.p, g.c), 1), np.add.at(c, (g.q, g.d), 1)
    two = (c >= 50).sum(1) >= 2
    off = r.online == 0
    out["V3 offline only"] = off
    out["V4 players with 50 games on each of two characters"] = two[r.p] & two[r.q]
    for tag in FIGURES:
        i = person(d, tag)
        out[f"V5 without {tag}"] = (r.p != i) & (r.q != i)
    for k in range(N):
        i = c[:, k].argmax()
        out[f"V6 without the largest {CHARS[k]} contributor"] = (r.p != i) & (r.q != i)
    out["O4 games from 2022"] = r.day >= START
    out["O5 no switches inside a set"] = ~switched(d)[r.set]
    named = np.bincount(s.t, s.named > 0, len(d.tday)) / np.maximum(np.bincount(s.t, minlength=len(d.tday)), 1)
    out["O6 tournaments with 80% of sets named"] = named[r.t] >= .8
    gap = np.abs(R.of(r.p, r.half) - R.of(r.q, r.half))
    out["O7 similar prior ratings"] = (gap <= np.median(gap[r.half > 0])) & (r.half > 0)
    key, n = variety(d)
    T = len(d.tday)

    def few(p, ch):
        a = lookup(h.hist, d, p, r.t, ch)[1] > 0
        return a & (n[np.searchsorted(key, (p * T + r.t) * N + ch)] < 3)
    out["O8 off-main only against three or more characters"] = ~few(r.p, r.c) & ~few(r.q, r.d)
    out["O14 online only"] = ~off
    sheik = c.argmax(1) == IDX["Sheik"]
    z = IDX["Zelda"]
    out["Zelda without Sheik mains"] = ~((r.c == z) & sheik[r.p] | (r.d == z) & sheik[r.q])
    return out


def fit_final(d, R, rng, cut=None, name="final"):
    """The final form on every game before `cut` (or all). Cached with its sds and mode."""
    form = Form(**chosen())
    m = data.used(d) & (True if cut is None else d.tday[d.games.t] < cut)
    f = CACHE / f"fit_{name}.pkl"
    if f.exists():
        z = pickle.loads(f.read_bytes())
        h = Human(d, m, Form(**chosen(), sds=z["sds"]), R)
        h.m.u, h.m.D, h.m.F, h.converged = z["u"].copy(), z["D"], z["F"], z["converged"]
        return h
    h = Human(d, m, form, R).fit(rng)
    f.write_bytes(pickle.dumps(dict(sds=h.sds, u=h.m.u, D=h.m.D, F=h.m.F, converged=h.converged, rhat=h.m.rhat)))
    return h


def main():
    t0 = time.time()
    d = data.load()
    R = ratings(d, data.half(data.day(2023, 7)))
    rng = np.random.default_rng(seed("final"))
    say = lambda *a: print(f"{(time.time() - t0) / 60:6.1f} min", *a, flush=True)
    folder = CACHE / "final"
    folder.mkdir(parents=True, exist_ok=True)

    def once(name, make):
        f = folder / f"{name.replace(' ', '_').replace('/', '_').replace('%', '')}.pkl"
        if not f.exists():
            f.write_bytes(pickle.dumps(make()))
            say(name)
        return pickle.loads(f.read_bytes())

    h = fit_final(d, R, rng)
    m, k, mode, W = h.m, h.dense, h.m.u.copy(), h.m.w.copy()
    say("final fit", {a: round(b, 3) for a, b in h.sds.items()})
    once("draws", lambda: dict(at=h.at, u=mode[:k], draws=m.D[:, ::m.D.shape[1] // DRAWS] - mode[:k, None], converged=h.converged, sds=h.sds, rows=len(h.r.k),
                               players=len(h.players), dropped=h.dropped, games=int(h.r.n.sum()), levels=levels(d, R)))

    def refit(w=None, sds=None):
        m.u, m.w = mode.copy(), W if w is None else w   # start from the final answer; spreads are held
        old = {b.name: b.sd for b in m.blocks}
        for b in m.blocks:
            b.sd = (sds or {}).get(b.name, b.sd)
        try:
            m.sample(rng, burn=60, keep=240, learn=False, start=False)
            return m.u[:k].copy()
        finally:
            for b in m.blocks:
                b.sd = old[b.name]
            m.u, m.w = mode.copy(), W

    # Checks first, then the bootstrap.
    for name, keep in masks(d, h, R).items():
        once("check " + name, lambda: dict(u=refit(W * keep), at=h.at, games=float(h.r.n[keep].sum())))
    learned = {b.name: b.sd for b in m.blocks if b.learn}
    once("check O2 no sorting", lambda: dict(u=refit(sds=dict(mu=1e-3)), at=h.at))
    once("check O3 double sorting", lambda: dict(u=refit(sds=dict(mu=2 * learned["mu"])), at=h.at))
    once("check O11 spreads halved", lambda: dict(u=refit(sds={a: b / 2 for a, b in learned.items()}), at=h.at))
    once("check O12 spreads doubled", lambda: dict(u=refit(sds={a: b * 2 for a, b in learned.items()}), at=h.at))

    def boot(i):
        e = np.random.default_rng(seed(f"bootstrap {i}")).exponential(size=d.nplayers)
        return refit(W * e[h.r.p] * e[h.r.q])
    for i in range(BOOT):
        once(f"boot {i}", lambda: boot(i))

    # These need a layout of their own.
    every = data.used(d)
    held = {a: b for a, b in h.sds.items()}

    def other(form, mask=every, learn=False):
        x = Human(d, mask, form, R, hist=h.hist if form.comfort and mask is every else None)
        x.fit(np.random.default_rng(seed("other")), learn=learn, **({} if learn else dict(burn=300, keep=600)))
        return dict(u=x.m.u[:x.dense].copy(), at=x.at)
    c = chosen()
    once("check V1 player fixed effects", lambda: other(Form(**{**c, "walk": False}, fixed_players=True, sds=held)))
    # V2, game 1 only, is the headline itself (decision D19). All games are fitted for information and count in no rule.
    once("info all games", lambda: other(Form(**c), np.ones(len(d.games.p), bool), learn=True))
    once("check V7 cost by main left", lambda: other(Form(**c, cost_on_left=True, sds=held)))
    once("check O1 baseline H1", lambda: other(H1, learn=True))
    say("done")


def read(name):
    return pickle.loads((CACHE / "final" / f"{name}.pkl").read_bytes())


__all__ = ["strength", "history", "sides", "read"]

if __name__ == "__main__":
    main()
