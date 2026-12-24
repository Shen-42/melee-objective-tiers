"""Could a top-ten player who uses only one character win a major? A simulation from the model (design section 8.1).

    python -m mot.viability form       choose the size of the random form on majors before July 2023, then validate
    python -m mot.viability            the main result, out/viability.csv
"""
import datetime
import json
import sys

import numba as nb
import numpy as np
import pandas as pd

from . import data
from .common import CHARS, DATA, IDX, N, OUT, seed
from .final import END, fit_final
from .human import PA, PB, frozen_history, ratings, strength

DRAWS, PER_DRAW = 200, 50
FORMS = [0.0, .25, .5, .75, 1.0, 1.5, 2.0]


# --- the bracket
def seeding(n=64):
    o = [0]
    while len(o) < n:
        o = [y for x in o for y in (x, 2 * len(o) - 1 - x)]
    return np.array(o)


ORDER = seeding()


@nb.njit(cache=True)
def play_set(i, j, V, M, lv, slope, main, second, form, need):
    """True if i beats j. Each starts on the main; after losing a game a player may change if the model prefers it."""
    a, b, x, y = main[i], main[j], 0, 0
    level = (lv[i] + lv[j]) / 2

    def odds(a, b):
        return V[i, a] - V[j, b] + (slope[a] - slope[b]) * level + M[a, b] + form[i] - form[j]
    while x < need and y < need:
        if np.random.random() < 1 / (1 + np.exp(-odds(a, b))):
            x += 1
            if second[j] >= 0:
                b = main[j] if odds(a, main[j]) <= odds(a, second[j]) else second[j]
        else:
            y += 1
            if second[i] >= 0:
                a = main[i] if odds(main[i], b) >= odds(second[i], b) else second[i]
    return x > y


@nb.njit(cache=True)
def bracket(order, V, M, lv, slope, main, second, sd):
    """A 64-player double-elimination bracket. Row k of every table is seed k. Returns the winner's row."""
    form = np.random.normal(0, 1, 64) * sd
    up, n = order.copy(), 64
    low = np.empty(0, np.int64)
    first = True
    while n > 1:
        win, lose = np.empty(n // 2, np.int64), np.empty(n // 2, np.int64)
        for k in range(n // 2):
            i, j = up[2 * k], up[2 * k + 1]
            w = play_set(i, j, V, M, lv, slope, main, second, form, 3)
            win[k], lose[k] = (i, j) if w else (j, i)
        up, n = win, n // 2
        if first:  # losers of round one play each other
            low, first = lose, False
        else:      # losers of this round meet the survivors below, from the far side of the bracket
            m = len(low)
            nxt = np.empty(m, np.int64)
            for k in range(m):
                i, j = low[k], lose[m - 1 - k]
                nxt[k] = i if play_set(i, j, V, M, lv, slope, main, second, form, 3) else j
            low = nxt
        if len(low) > 1:
            m = len(low) // 2
            nxt = np.empty(m, np.int64)
            for k in range(m):
                i, j = low[2 * k], low[2 * k + 1]
                nxt[k] = i if play_set(i, j, V, M, lv, slope, main, second, form, 3) else j
            low = nxt
    i, j = up[0], low[0]
    if play_set(i, j, V, M, lv, slope, main, second, form, 3) or play_set(i, j, V, M, lv, slope, main, second, form, 3):
        return i
    return j


@nb.njit(cache=True)
def start(s):
    np.random.seed(s)


# --- players from the model
class Players:
    """Skill and character values for a set of players, for the mode and for posterior draws."""

    def __init__(self, d, R, h, cut, draws, rng, half=None):
        self.d, self.R, self.h = d, R, h
        self.U = h.m.u[:, None] + (h.m.draws(draws, rng, tol=1e-4) if draws else 0)
        self.hist = frozen_history(d, h.train, cut)
        self.half = max(R.by) if half is None else half
        self.rating = R.by[self.half]
        g = d.games
        c = np.zeros((d.nplayers, N))
        np.add.at(c, (g.p[h.train], g.c[h.train]), 1), np.add.at(c, (g.q[h.train], g.d[h.train]), 1)
        self.count = c

    def table(self, who, k):
        """V (value of each player on each character), main, second, for draw k."""
        h, u = self.h, self.U[:, k]
        at, who = h.at, np.asarray(who)
        key = who * h.H + min(self.half, h.H - 1)
        j = np.searchsorted(h.nodes, key, side="right") - 1
        ok = (j >= 0) & (h.nodes[np.maximum(j, 0)] // h.H == who)
        main = np.where(h.overall[who] >= 0, h.overall[who], -1)
        base = np.where(ok, u[at["skill"]][np.maximum(j, 0)] + u[at["mu"]][np.maximum(main, 0)], np.nan)
        P, C = np.repeat(who, N), np.tile(np.arange(N), len(who))
        _, off, gap = self.hist(P, 0, C)
        i = np.minimum(np.searchsorted(h.pcs, P * N + C), len(h.pcs) - 1)
        pc = np.where(h.pcs[i] == P * N + C, u[at["pc"]][i], 0)
        sh = u[at["shared"]]
        V = (u[at["char"]][C] + pc + off * (sh[0] + sh[1] * gap + u[at["cost"]][C])).reshape(-1, N)
        n = self.count[who].copy()
        r = np.arange(len(who))
        main = np.where(n.sum(1) > 0, n.argmax(1), -1)
        n[r, np.maximum(main, 0)] = 0
        second = np.where(n.max(1) >= 20, n.argmax(1), -1)
        return base, V, main, second

    def shared(self, k):
        u, at, M = self.U[:, k], self.h.at, np.zeros((N, N))
        if "matchup" in at:
            M[PA, PB] = u[at["matchup"]]
            M -= M.T
        return M, u[at["level"]].copy()


def fill(base, main, rating, w, rng):
    """Players without a fitted skill: read it off their rating. Without a known main: draw one from the mix."""
    ok = np.isfinite(base)
    b = np.polyfit(rating[ok], base[ok], 1) if ok.sum() > 5 else [1, 0]
    return np.where(ok, base, np.polyval(b, rating)), np.where(main >= 0, main, rng.choice(N, len(main), p=w))


def run_field(P, who, sd, brackets, rng, w, draws):
    """Winners' characters over many brackets for a given field. Fewer than 64 players: hopeless entrants fill the bracket."""
    out = np.zeros(N)
    who = np.asarray(who)[np.argsort(-P.rating[who])][:64]
    for b in range(brackets):
        k = b % draws
        base, V, main, second = P.table(who, k)
        base, main = fill(base, main, P.rating[who], w, rng)
        V = V + base[:, None]
        pad = 64 - len(who)
        lv = np.r_[P.rating[who], np.full(pad, 0.)]
        V = np.r_[V, np.full((pad, N), -30.)]
        main, second = np.r_[main, np.zeros(pad, int)], np.r_[second, np.full(pad, -1)]
        M, sl = P.shared(k)
        x = bracket(ORDER, V, M, lv, sl, main, second, sd)
        out[main[x]] += 1
    return out


def majors(d, a, b):
    """Open majors in [a, b) found in the database: (event row, database tournament). Matched by date and size."""
    m = pd.read_csv(DATA / "majors.csv")
    day = np.array([(datetime.date.fromisoformat(x) - datetime.date(1970, 1, 1)).days for x in m.date])
    out = []
    for r, t in zip(m.itertuples(), day):
        if not (a <= t < b) or r.entrants < 256:
            continue
        near = np.flatnonzero(~d.tonline & (np.abs(d.tday - t) <= 4) & (np.abs(d.tent - r.entrants) <= .15 * r.entrants))
        if len(near):
            i = near[np.abs(d.tent[near] - r.entrants).argmin()]
            who = d.place.p[(d.place.t == i) & (d.place.place <= 64)]
            if len(who) >= 32:
                out.append((r.tournament, [IDX[c] for c in r.winner_characters.split("|")], np.unique(who), t))
    return out


def score(p, chars):
    return float(np.mean([np.log(p[c]) for c in chars]))


def choose_form():
    d, cut = data.load(), data.day(2023, 7)
    R = ratings(d, data.half(cut))
    h = fit_final(d, R, np.random.default_rng(seed("viability fit")), cut, "before2023h2")
    w, _ = data.mix(d, cut - 912, cut)
    rng = np.random.default_rng(seed("viability form"))
    start(seed("viability form") % 2**31)
    past = majors(d, data.day(2018, 1), cut)
    total, by_half = np.zeros(len(FORMS)), {}
    for name, chars, who, t in past:
        x = data.half(t)
        if x not in by_half:
            by_half[x] = Players(d, R, h, cut, 0, rng, half=x)
        for i, sd in enumerate(FORMS):
            n = run_field(by_half[x], who, sd, 200, rng, w, 1)
            total[i] += score((n + .5) / (n + .5).sum(), chars)
    sd = FORMS[int(total.argmax())]
    P = Players(d, R, h, cut, 50, rng, half=data.half(cut) - 1)
    P.rating = R.by[data.half(cut)]
    rows = []
    for name, chars, who, t in majors(d, cut, END):
        n = run_field(P, who, sd, 1000, rng, w, 50)
        c = P.count[who]
        use = np.bincount(c.argmax(1)[c.sum(1) > 0], minlength=N) + .5
        rows.append(dict(event=name, model=score((n + .5) / (n + .5).sum(), chars), usage=score(use / use.sum(), chars)))
    t = pd.DataFrame(rows)
    out = dict(form_sd=sd, events_for_form=len(past), log_likelihood=dict(zip(map(str, FORMS), total.round(2).tolist())), events=rows,
               model=float(t.model.mean()), usage=float(t.usage.mean()), beats_usage=bool(t.model.mean() > t.usage.mean()))
    (OUT / "viability_check.json").write_text(json.dumps(out, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != "events"}, indent=1), len(rows), "events in the check")


def main():
    d = data.load()
    R = ratings(d, data.half(data.day(2023, 7)))
    rng = np.random.default_rng(seed("viability"))
    start(seed("viability") % 2**31)
    h = fit_final(d, R, rng)
    P = Players(d, R, h, END, DRAWS, rng)
    sd = json.loads((OUT / "viability_check.json").read_text())["form_sd"]
    w, _ = data.mix(d, data.day(2022, 1), END)
    who, n = np.unique(data.finishers(d, data.large(d, END - 365, END))[1], return_counts=True)
    S = strength(h.m.u, h.at, w)[1][:, 0]
    best = np.argsort(-S)
    pcsd = h.m["pc"].sd
    solo, duo = np.zeros(N), np.zeros((N, N))
    tried = np.zeros((N, N))
    runs = 0
    for k in range(DRAWS):
        base, V, main, second = P.table(who, k)
        base, main = fill(base, main, P.rating[who], w, rng)
        V = V + base[:, None]
        M, sl = P.shared(k)
        u, at = P.U[:, k], h.at
        top = np.argsort(-base)[:10]
        value, sh = u[at["char"]], u[at["shared"]]
        # The usual cost of a second character: the field's own typical experience gap.
        has = second >= 0
        gap = np.median(P.hist(who[has], 0, second[has])[2]) if has.any() else 0
        for _ in range(PER_DRAW):
            t = rng.choice(top)
            q = n * (np.arange(len(who)) != t)
            f = np.r_[t, rng.choice(len(who), 63, replace=False, p=q / q.sum())]
            f = f[np.argsort(-P.rating[who[f]])]
            z = int(np.flatnonzero(f == t)[0])
            VV, mm, ss = V[f].copy(), main[f].copy(), second[f].copy()
            own = rng.normal(0, pcsd, N)
            runs += 1
            for c in range(N):
                VV[z] = base[t] + value + own
                mm[z], ss[z] = c, -1
                solo[c] += bracket(ORDER, VV, M, P.rating[who[f]], sl, mm, ss, sd) == z
                for c2 in [x for x in best if x != c][:5]:
                    VV[z] = base[t] + value + own + (np.arange(N) != c) * (sh[0] + sh[1] * gap + u[at["cost"]])
                    ss[z] = c2
                    tried[c, c2] += 1
                    duo[c, c2] += bracket(ORDER, VV, M, P.rating[who[f]], sl, mm, ss, sd) == z
    two = np.divide(duo, tried, out=np.zeros_like(duo), where=tried > 0)
    p = solo / runs
    t = pd.DataFrame(dict(character=CHARS, win_a_major=p.round(4), simulation_error=np.sqrt(p * (1 - p) / runs).round(4), above_1_percent=p > .01,
                          best_second=[CHARS[i] for i in two.argmax(1)], with_second=two.max(1).round(4)))
    t.sort_values("win_a_major", ascending=False).to_csv(OUT / "viability.csv", index=False)
    print(t.sort_values("win_a_major", ascending=False).to_string(index=False))


if __name__ == "__main__":
    choose_form() if "form" in sys.argv else main()
