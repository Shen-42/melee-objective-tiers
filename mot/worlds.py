"""Simulated worlds with a known answer (design section 9): real players, characters and pairings, made-up winners.

    python -m mot.worlds run small|large first|second     one job per world and repeat, resumable
    python -m mot.worlds report first|second

How each world is built (details the design leaves open are logged in docs/decisions.md):
- true character strengths: Normal(0, 0.4);
- player skill: a draw from H1's estimates, with each character's mains re-centred to the same average, so that
  the only link between skill and character is the one the world puts in;
- the winner of a set follows from its simulated games; ratings are refitted to those sets.
"""
import json
import multiprocessing
import os
import pickle
import sys
from concurrent.futures import ProcessPoolExecutor
from types import SimpleNamespace

import numpy as np
import pandas as pd
from scipy.special import expit
from scipy.stats import spearmanr

from . import data
from .common import CACHE, CHARS, N, OUT, seed
from .human import H1, Form, Human, Ratings, history, lookup

SD, SKILL, REPEATS = .4, 2.165, dict(small=20, large=3)
WORLDS = dict(small="ABCDFG", large="BDF")
PASS = dict(A=.90, B=.85, C=.85, D=.80, F=.85, G=.85)


def subset(d, tmask):
    """The database cut down to the named games of some tournaments, with players renumbered."""
    g, s = d.games, d.sets
    m = tmask[g.t]
    sid, gset = np.unique(g.set[m], return_inverse=True)
    pid = np.unique(np.r_[s.p[sid], s.q[sid]])
    new = np.full(d.nplayers, -1)
    new[pid] = np.arange(len(pid))
    e = SimpleNamespace(tday=d.tday, tonline=d.tonline, tent=d.tent, thalf=d.thalf, nplayers=len(pid), old=pid)
    e.sets = SimpleNamespace(t=s.t[sid], p=new[s.p[sid]], q=new[s.q[sid]], y=s.y[sid].copy())
    e.games = SimpleNamespace(set=gset, n=g.n[m], c=g.c[m], d=g.d[m], y=g.y[m].copy(), t=g.t[m], p=new[g.p[m]], q=new[g.q[m]])
    k = new[d.place.p] >= 0
    e.place = SimpleNamespace(t=d.place.t[k], p=new[d.place.p[k]], place=d.place.place[k])
    return e


def simulate(d, world, size, rng, skill):
    """Returns the made-up database and the true strengths (centred, offline, on main, at top-64 level)."""
    if size == "small":  # whole tournaments, until about 60,000 games
        per = np.bincount(d.games.t, minlength=len(d.tday))
        o = rng.permutation(np.flatnonzero(per))
        tm = np.zeros(len(per), bool)
        tm[o[:np.searchsorted(np.cumsum(per[o]), 60_000) + 1]] = True
    else:
        tm = np.ones(len(d.tday), bool)
    e = subset(d, tm)
    g, s = e.games, e.sets
    char = rng.normal(0, SD, N)
    count = np.zeros((e.nplayers, N))
    np.add.at(count, (g.p, g.c), 1)
    np.add.at(count, (g.q, g.d), 1)
    main = count.argmax(1)
    z = skill[e.old].copy()
    for c in range(N):
        z[main == c] -= z[main == c].mean() if (main == c).any() else 0
    z /= z.std()
    if world == "B":
        x = char[main] - char[main].mean()
        z = np.sqrt(.75) * z + .5 * x / x.std()
    z *= SKILL
    k = None
    if world == "C":  # one specialist takes over 80% of one character's games
        n = count.sum(0)
        k = int(rng.choice(np.flatnonzero(n >= 100)))
        who = int(rng.choice(np.flatnonzero(main == k)))
        z[who] = 2 * SKILL
        left = (g.c == k) & (g.d != k) & (s.q[g.set] != who)
        right = (g.d == k) & (g.c != k) & (s.p[g.set] != who)
        games = np.bincount(np.r_[g.set[left], g.set[right]], minlength=len(s.p))
        take = rng.permutation(np.flatnonzero(games))
        take = take[:np.searchsorted(np.cumsum(games[take]), .8 * n[k]) + 1]
        L = np.bincount(g.set[left], minlength=len(s.p))
        for i in take:
            if L[i] >= games[i] - L[i]:
                s.p[i] = who
            else:
                s.q[i] = who
        g.p, g.q = s.p[g.set], s.q[g.set]
    eta = z[g.p] - z[g.q] + char[g.c] - char[g.d]
    if world == "D":  # switches inside a set to 13 of the characters are favoured
        lucky = np.zeros(N, bool)
        lucky[rng.choice(N, 13, replace=False)] = True
        first = np.full((len(s.p), 2), -1)
        o = np.argsort(-g.n, kind="stable")
        first[g.set[o], 0], first[g.set[o], 1] = g.c[o], g.d[o]
        eta += .5 * ((g.c != first[g.set, 0]) & lucky[g.c]) - .5 * ((g.d != first[g.set, 1]) & lucky[g.d])
    if world == "F":  # an off-main cost that differs by character
        cost = rng.normal(-.3, .3, N)
        h = history(e, np.ones(len(g.p), bool))
        eta += cost[g.c] * lookup(h, e, g.p, g.t, g.c)[1] - cost[g.d] * lookup(h, e, g.q, g.t, g.d)[1]
    if world == "G":  # strength depends on level and on playing online; the truth is offline at top-64 level
        top = data.finishers(e, data.large(e, data.day(2022, 1), data.day(2024, 7)))[1]
        level = ((z[g.p] + z[g.q]) / 2 - z[top].mean()) / SKILL
        a, b = rng.normal(0, .2, N), rng.normal(0, .2, N)
        eta += (a[g.c] - a[g.d]) * level + (b[g.c] - b[g.d]) * e.tonline[g.t]
    g.y = (rng.random(len(eta)) < expit(eta)).astype(np.int64)
    won, n = np.bincount(g.set, g.y, len(s.p)), np.bincount(g.set, minlength=len(s.p))
    s.y = np.where(2 * won == n, rng.integers(0, 2, len(n)), 2 * won > n).astype(np.int64)
    e.z = z  # true skill, used only by checks
    return e, char - char.mean(), k


def estimate(e, form, rng, mask=None, exact=True):
    """Centred strengths and their standard deviations from a fit that learns its own spreads. The first run used exact=False."""
    R = Ratings(e, 17) if form.level else None
    h = Human(e, np.ones(len(e.games.p), bool) if mask is None else mask, form, R).fit(rng, exact=exact)
    if h.m.F is None:
        L = np.zeros((N, h.dim))
        L[:, h.at["char"]] = np.eye(N) - 1 / N
        return L @ h.m.u, np.sqrt(np.diag(h.m.covariance(L, tol=1e-5))), h.sds, h.converged
    c = h.m.D[h.at["char"]]
    c = c - c.mean(0)
    return c.mean(1), c.std(1), h.sds, h.converged


def job(a):
    world, size, rep, which, form = a
    f = CACHE / "worlds" / f"{which}_{size}_{world}_{rep}.json"
    old = json.loads(f.read_text()) if f.exists() else {}
    if old and (which == "first" or "game1" in old):
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    d = data.load()
    skill = pickle.loads((CACHE / "h1_skill.pkl").read_bytes())
    rng = np.random.default_rng(seed(f"world {which} {size} {world} {rep}"))
    e, truth, k = simulate(d, world, size, rng, skill)
    out = dict(world=world, size=size, rep=rep, games=len(e.games.p), character=None if k is None else CHARS[k], truth=truth.tolist())
    fits = dict(final=(form, None))
    if which != "first":
        fits["game1"] = (form, data.used(e))   # every world, once game 1 became the headline (decision D19)
    if world == "B":
        fits["H1"] = (H1, None)
    if world == "D":
        fits["game1"] = (form, e.games.n == 0)
    if old:
        assert np.allclose(old["truth"], truth)
        out = old
    for name, (fm, mask) in fits.items():
        if name in out:
            continue
        est, sd, sds, ok = estimate(e, fm, rng, mask, exact=which != "first")
        out[name] = dict(est=est.tolist(), sd=sd.tolist(), sds=sds, converged=ok)
    f.write_text(json.dumps(out))
    print(world, size, rep, {k: v["converged"] for k, v in out.items() if isinstance(v, dict)}, flush=True)


def h1_skill(d):
    """One draw of every player's skill from H1, fitted to all games. Players without an estimate get a draw from the prior."""
    f = CACHE / "h1_skill.pkl"
    if f.exists():
        return
    rng = np.random.default_rng(seed("h1 skill"))
    h = Human(d, np.ones(len(d.games.p), bool), H1).fit(rng, exact=False)  # as when the worlds were first made
    u = h.m.u + h.m.draws(1, rng)[:, 0]
    x = rng.normal(0, h.sds["player"], d.nplayers)
    x[h.nodes // h.H] = u[h.at["skill"]]
    f.write_bytes(pickle.dumps(x))


def run(size, which, form, workers=int(os.environ.get("MOT_WORKERS", 3))):
    h1_skill(data.load())
    jobs = [(w, size, r, which, form) for r in range(REPEATS[size]) for w in WORLDS[size]]
    with ProcessPoolExecutor(workers if size == "small" else 1, multiprocessing.get_context("spawn")) as ex:  # CUDA cannot be forked
        list(ex.map(job, jobs))


def widen(z, cover=.95):
    """The smallest number, at least 1, that makes intervals of 1.96 standard deviations cover this share of the errors."""
    z = np.sort(np.abs(z))
    return max(1.0, z[int(np.ceil(cover * len(z) - 1e-9)) - 1] / 1.96)


def report(which):
    rows, bias, factor = [], [], []
    for size in ("small", "large"):
        for w in WORLDS[size]:
            fs = sorted((CACHE / "worlds").glob(f"{which}_{size}_{w}_*.json"))
            if not fs:
                continue
            R = [json.loads(f.read_text()) for f in fs]
            T = np.array([r["truth"] for r in R])
            for name in [k for k in ("final", "H1", "game1") if k in R[0]]:
                E, S = (np.array([r[name][k] for r in R]) for k in ("est", "sd"))
                m = np.ones_like(E, bool) if w != "C" else np.array([[c == r["character"] for c in CHARS] for r in R])
                z = np.abs(E - T) / S
                b = (E - T).mean(0)
                rows.append(dict(size=size, world=w, fit=name, repeats=len(R), coverage=(z[m] <= 1.96).mean(),
                                 rank_corr=np.mean([spearmanr(a, t)[0] for a, t in zip(E, T)]), mean_abs_bias=np.abs(b).mean(),
                                 worst_bias_over_sd=np.abs(b / S.mean(0)).max(), mean_sd=S.mean(),
                                 converged=np.mean([r[name]["converged"] for r in R]),
                                 factor=widen(z[m])))
                bias += [dict(size=size, world=w, fit=name, character=c, bias=b[i], sd=S[:, i].mean()) for i, c in enumerate(CHARS)]
    t = pd.DataFrame(rows)

    def ok(r):
        if r.fit == "H1" or (r.fit == "game1" and which == "first"):
            return ""
        if r["size"] == "large":
            good = r.worst_bias_over_sd <= 2
        else:
            good = r.coverage >= PASS[r.world] and (r.world != "A" or r.rank_corr >= .90)
        if r.world == "B" and r["size"] == "small":  # the design gives large worlds one test only: bias under two standard deviations
            h = t[(t["size"] == r["size"]) & (t.world == "B") & (t.fit == "H1")]
            good = good and r.mean_abs_bias < h.mean_abs_bias.iloc[0]
        return "pass" if good else "FAIL"

    t["result"] = t.apply(ok, axis=1)
    name = "worlds_first" if which == "first" else "worlds_second"
    f = OUT / f"{name}.csv"
    if which == "first" and f.exists():
        f = OUT / "worlds.csv"  # the first results are frozen
    t.round(3).to_csv(f, index=False)
    pd.DataFrame(bias).round(3).to_csv(OUT / f"{f.stem}_by_character.csv", index=False)
    print(t.round(3).to_string(index=False))


if __name__ == "__main__":
    choice = json.loads((OUT / "steps.json").read_text())["choice"]
    form = Form(walk=choice["walk"], matchups=choice["matchups"])
    if sys.argv[1] == "run":
        run(sys.argv[2], sys.argv[3], form)
    else:
        report(sys.argv[2])
