"""Steps H1 to H6, one at a time, and the rule for keeping H2 and H6 (design sections 5.2 and 5.3).

Prints and saves only log loss, calibration, spreads and convergence. Character estimates are saved to the cache
and stay unread until the model form is committed.
"""
import json
import pickle
import sys
import time
from dataclasses import asdict

import numpy as np

from . import data
from .common import CACHE, OUT, seed
from .human import H1, Form, Human, loss, ratings

CUT = data.day(2023, 7), data.day(2024, 1), data.day(2024, 7)


def interval(d, r, change, name, boot=1000, mask=None):
    """Mean per game and 95% interval from resampling tournaments."""
    m = np.ones(len(r.n), bool) if mask is None else mask
    t, inv = np.unique(r.t[m], return_inverse=True)
    a, b = np.bincount(inv, change[m]), np.bincount(inv, r.n[m])
    w = np.random.default_rng(seed(name)).multinomial(len(t), np.ones(len(t)) / len(t), boot)
    return float(a.sum() / b.sum()), *np.percentile((w @ a) / (w @ b), [2.5, 97.5]).tolist()


def calibration(r, bins=10):
    """Observed minus expected win rate by decile of the forecast, both sides of every game counted."""
    p, k, n = np.r_[r.prob, 1 - r.prob], np.r_[r.k, r.n - r.k], np.r_[r.n, r.n]
    o = np.argsort(p, kind="stable")
    g = np.minimum((np.cumsum(n[o]) - n[o] / 2) / n.sum() * bins, bins - 1).astype(int)
    e, s, c = (np.bincount(g, x[o], bins) for x in (p * n, k, n))
    return np.round((s - e) / c, 4).tolist()


def run(d, form, name, cut=CUT[0], end=CUT[1], sds=None, seed_name=None):
    """Fit on games before `cut`, score on games from `cut` to `end`. Everything is cached under `name`."""
    f = CACHE / f"step1_{name}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    t0, g = time.time(), d.games
    day, use = d.tday[g.t], data.used(d)
    rng = np.random.default_rng(seed(seed_name or name))
    R = ratings(d, data.half(cut)) if form.level else None
    if sds:
        form.sds = {**form.sds, **sds}
    h = Human(d, use & (day < cut), form, R).fit(rng)
    r = h.predict(use & (day >= cut) & (day < end), cut, rng)
    k = h.dense
    out = dict(name=name, form=asdict(form), sds=h.sds, converged=h.converged, rhat=h.m.rhat["dense"], spread_rhat=h.worst_spread, minutes=(time.time() - t0) / 60,
               rows=len(h.r.k), players=len(h.players), dropped=h.dropped, test=r, at=h.at, dense=k,
               u=h.m.u[:k].copy(), draws=h.m.D[:, ::3] - h.m.u[:k, None])
    f.write_bytes(pickle.dumps(out))
    return out


def show(d, new, old=None):
    r = new["test"]
    l = loss(r)
    off = ~d.tonline[r.t]
    row = dict(step=new["name"], games=int(r.n.sum()), logloss=round(l.sum() / r.n.sum(), 5), offline=round(l[off].sum() / r.n[off].sum(), 5),
               sds={k: round(v, 3) for k, v in new["sds"].items()}, converged=new["converged"], rhat=round(new["rhat"], 3), spread_rhat=round(new["spread_rhat"], 3), minutes=round(new["minutes"], 1),
               calibration=calibration(r))
    if old is not None:
        c = l - loss(old["test"])
        row["change"] = [round(x, 6) for x in interval(d, r, c, "steps")]
        row["change_offline"] = [round(x, 6) for x in interval(d, r, c, "steps", mask=off)]
        row["against"] = old["name"]
        row["keep"] = row["change"][2] < 0
    print(json.dumps(row), flush=True)
    return row


def main():
    d = data.load()
    f1 = run(d, H1, "H1")
    log = [show(d, f1)]
    f = Form(comfort=False, level=False, online=False, matchups=False)
    h2 = run(d, f, "H2")
    log.append(show(d, h2, f1))
    walk = log[-1]["keep"]
    last, sds = (h2, h2["sds"]) if walk else (f1, f1["sds"])
    for name, more in (("H3", {}), ("H4", dict(level=True)), ("H5", dict(level=True, online=True)), ("H6", dict(level=True, online=True, matchups=True))):
        form = Form(**{**dict(walk=walk, comfort=True, level=False, online=False, matchups=False), **more})
        new = run(d, form, name, sds=sds)
        log.append(show(d, new, last))
        last, sds = new, new["sds"]
    choice = dict(walk=bool(walk), matchups=bool(log[-1]["keep"]), data="game 1 of each set")
    (OUT / "steps.json").write_text(json.dumps(dict(steps=log, choice=choice), indent=1))
    print("kept:", choice)


if __name__ == "__main__":
    main()
