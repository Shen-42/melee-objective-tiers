"""The human model: design matrix, fitting and prediction (design section 5).

Character estimates are never printed here. Fits go to the cache, and `mot.steps` prints only log loss,
calibration, spreads and convergence until the model form is committed (section 5.3).
"""
import pickle
from dataclasses import dataclass, field
from types import SimpleNamespace

import numpy as np
import scipy.sparse as sp
from scipy.special import expit

from . import data
from .common import CACHE, IDX, N
from .engine import XP, Block, Model, identity, up

PA, PB = np.triu_indices(N, 1)
PAIR = np.zeros((N, N), int)
PAIR[PA, PB] = PAIR[PB, PA] = np.arange(len(PA))
WOBBLE_END = data.day(2019, 5, 1)
MIN_GAMES = 20


# --- ratings (H4)
def ratings(d, learn_before):
    """Ratings from the cache, or fitted once."""
    f = CACHE / f"ratings_{learn_before}.pkl"
    if not f.exists():
        f.write_bytes(pickle.dumps(Ratings(d, learn_before)))
    r = pickle.loads(f.read_bytes())
    r.d = d
    return r


class Ratings:
    """Player-only ratings: one static effect per player, set winner as outcome, all sets from earlier half-years."""

    def __init__(self, d, learn_before):
        self.d, s = d, d.sets
        self.half = d.thalf[s.t]
        self.sd = None
        self.sd = self._fit(self.half < learn_before, learn=True)[1]
        self.by, last = {}, None
        for h in range(1, max(learn_before, self.half.max()) + 2):
            r, _, last = self._fit(self.half < h, start=last)
            self.by[h] = r - self._anchor(h, r)
        self.by[0] = np.zeros(d.nplayers)
        self.d = self.half = None

    def _fit(self, m, learn=False, start=None):
        s, P = self.d.sets, self.d.nplayers
        a, b = np.minimum(s.p[m], s.q[m]), np.maximum(s.p[m], s.q[m])
        y = np.where(s.p[m] == a, s.y[m], 1 - s.y[m])
        key, inv = np.unique(a * P + b, return_inverse=True)
        n, k = np.bincount(inv), np.bincount(inv, y)
        r = np.arange(len(key))
        X = sp.csr_matrix((np.r_[np.ones(len(r)), -np.ones(len(r))], (np.r_[r, r], np.r_[key // P, key % P])), (len(r), P))
        mod = Model(X, k, n, [Block("p", slice(0, P), identity(slice(0, P), P), self.sd or 2.0)], 0)
        if start is not None:
            mod.u = start.copy()
        if learn:
            mod.learn(np.random.default_rng(1))
        else:
            mod.mode()
        return mod.u, mod["p"].sd, mod.u

    def _anchor(self, h, r):
        """Mean rating of top-64 finishers at large offline tournaments in the 12 months before half-year h."""
        d = self.d
        end = data.day(data.T0 + h // 2, 7 if h % 2 else 1)
        days = np.sort(d.tday[data.large(d)])
        ends = [end] + [x for x in range(end - 30, days[0], -30)]
        for e in ends:  # the most recent earlier window with three tournaments
            t = data.large(d, e - 365, e)
            if t.sum() >= 3:
                break
        else:
            t = data.large(d, days[0], days[0] + 365)
        return r[data.finishers(d, t)[1]].mean()

    def of(self, player, half):
        out = np.zeros(len(player))
        for h in np.unique(half):
            m = half == h
            out[m] = self.by[h][player[m]]
        return out


# --- who plays what: mains at a point in time (H3)
def sides(d, mask):
    """One record per player, tournament and character with its named games, sorted by player and day."""
    g = d.games
    t = np.r_[g.t[mask], g.t[mask]]
    p, c = np.r_[g.p[mask], g.q[mask]], np.r_[g.c[mask], g.d[mask]]
    key, n = np.unique(p * len(d.tday) * N + t * N + c, return_counts=True)
    p, t, c = key // (len(d.tday) * N), key // N % len(d.tday), key % N
    o = np.lexsort((c, t, d.tday[t], p))
    return SimpleNamespace(p=p[o], t=t[o], c=c[o], n=n[o], day=d.tday[t[o]])


def _status(window, total, c, last):
    """(main known, off-main, experience gap) for character c given earlier games in the window and in all."""
    s = sum(window.values())
    if not s:
        return 0, 0, 0.0
    top = max(window, key=lambda k: (window[k], last[k]))
    off = c != top and window.get(c, 0) < .3 * s
    if off and window[top] < .3 * s:   # nobody reaches 30%: only the most used one is a main
        off = c != top
    return 1, int(off), float(np.log1p(total.get(c, 0)) - np.log1p(total[top])) if off else 0.0


def history(d, mask):
    """Status of every (player, tournament, character) in the data being fitted, from earlier tournaments only."""
    s = sides(d, mask)
    known, off, gap = np.zeros(len(s.p), int), np.zeros(len(s.p), int), np.zeros(len(s.p))
    top = np.full(len(s.p), -1)   # the most used character of the last 12 months
    P, C, M, DAY = s.p.tolist(), s.c.tolist(), s.n.tolist(), s.day.tolist()
    i, n = 0, len(P)
    while i < n:
        p, first, total, last, window = P[i], i, {}, {}, {}
        old = i
        while i < n and P[i] == p:
            j = i
            while j < n and P[j] == p and DAY[j] == DAY[i]:
                j += 1
            while DAY[old] < DAY[i] - 365:
                window[C[old]] -= M[old]
                if not window[C[old]]:
                    del window[C[old]]
                old += 1
            for k in range(i, j):
                known[k], off[k], gap[k] = _status(window, total, C[k], last)
                if window:
                    top[k] = max(window, key=lambda x: (window[x], last[x]))
            for k in range(i, j):
                window[C[k]] = window.get(C[k], 0) + M[k]
                total[C[k]] = total.get(C[k], 0) + M[k]
                last[C[k]] = DAY[k]
            i = j
        del first
    s.known, s.off, s.gap, s.top = known, off, gap, top
    s.key = s.p * len(d.tday) * N + s.t * N + s.c
    s.order = np.argsort(s.key)
    s.key = s.key[s.order]
    return s


def place(s, d, p, t, c):
    return s.order[np.searchsorted(s.key, p * len(d.tday) * N + t * N + c)]


def lookup(s, d, p, t, c):
    i = place(s, d, p, t, c)
    return s.known[i], s.off[i], s.gap[i]


def frozen_history(d, mask, end):
    """Status for held-out games: the last 12 months of the training data stand in for the window."""
    s = sides(d, mask)
    P = d.nplayers
    total = sp.csr_matrix((s.n, (s.p, s.c)), (P, N)).toarray()
    r = s.day >= end - 365
    win = sp.csr_matrix((s.n[r], (s.p[r], s.c[r])), (P, N)).toarray()
    last = np.full((P, N), -1)
    np.maximum.at(last, (s.p, s.c), s.day)
    known = win.sum(1) > 0
    top = (win + last / 1e6).argmax(1)
    share = win / np.maximum(win.sum(1), 1)[:, None]
    off = known[:, None] & (share < .3)
    off[np.arange(P), top] = False
    gap = np.where(off, np.log1p(total) - np.log1p(total[np.arange(P), top])[:, None], 0)
    return lambda p, t, c: (known[p].astype(int), off[p, c].astype(int), gap[p, c])


# --- rows
def rows(d, mask):
    """One row per set and character pair: wins of p, games."""
    g = d.games
    key, inv = np.unique(g.set[mask] * N * N + g.c[mask] * N + g.d[mask], return_inverse=True)
    s = key // (N * N)
    r = SimpleNamespace(set=s, c=key // N % N, d=key % N, k=np.bincount(inv, g.y[mask]), n=np.bincount(inv).astype(float))
    r.p, r.q, r.t = d.sets.p[s], d.sets.q[s], d.sets.t[s]
    r.online, r.half, r.day = d.tonline[r.t].astype(float), d.thalf[r.t], d.tday[r.t]
    return r


@dataclass
class Form:
    """Which parts are in the model."""
    walk: bool = True        # H2
    comfort: bool = True     # H3
    level: bool = True       # H4
    online: bool = True      # H5
    matchups: bool = True    # H6
    wobble: bool = True      # separate Ice Climbers effect, from H2 on
    chars: bool = True       # False only in the main test of character effects
    fixed_players: bool = False   # V1
    cost_on_left: bool = False    # V7
    sds: dict = field(default_factory=dict)

    @property
    def off_costs(self):
        return self.comfort and self.chars


H1 = Form(walk=False, comfort=False, level=False, online=False, matchups=False, wobble=False)
H2 = Form(comfort=False, level=False, online=False, matchups=False)
H3 = Form(level=False, online=False, matchups=False)
H4 = Form(online=False, matchups=False)
H5 = Form(matchups=False)
H6 = Form()
PRIOR = dict(char=1., mu=1., level=.5, online=.5, matchup=.5, cost=.5, first=3., step=1., player=3., pc=1.)  # half-Normal scales
START = dict(char=.4, mu=.5, level=.05, online=.1, matchup=.1, cost=.2, first=2.0, step=.4, player=2.0, pc=.6)


class Human:
    """Training rows, column layout and the fitted model."""

    def __init__(self, d, train, form, ratings=None, hist=None, min_games=MIN_GAMES, weight=None, y=None):
        self.d, self.form, self.ratings = d, form, ratings
        g = d.games
        count = np.bincount(g.p[train], minlength=d.nplayers) + np.bincount(g.q[train], minlength=d.nplayers)
        self.keep = count >= min_games
        use = train & self.keep[g.p] & self.keep[g.q]
        self.dropped = int(((count > 0) & ~self.keep).sum())
        self.train, self.r = train, rows(d, use)
        r = self.r
        if y is not None:
            r.k = y(r)
        self.players = np.flatnonzero(np.bincount(np.r_[r.p, r.q], minlength=d.nplayers))
        side = sides(d, train)
        tot = sp.csr_matrix((side.n, (side.p, side.c)), (d.nplayers, N)).toarray()
        last = np.full((d.nplayers, N), -1)
        np.maximum.at(last, (side.p, side.c), side.day)
        self.overall = np.where(tot.sum(1) > 0, (tot + last / 1e6).argmax(1), -1)  # index for mu
        self.hist = hist if hist is not None or not form.comfort else history(d, train)
        self._layout()
        X = self.columns(r, self._status(r))
        self.m = Model(X, r.k, r.n, self._blocks(), self.dense, self.owner, weight)

    def _status(self, r):
        if not self.form.comfort:
            return None
        return [lookup(self.hist, self.d, p, r.t, c) for p, c in ((r.p, r.c), (r.q, r.d))]

    def _layout(self):
        f, r, at = self.form, self.r, 0
        self.at = {}

        def add(name, k):
            nonlocal at
            self.at[name] = slice(at, at + k)
            at += k

        if f.chars:
            add("char", N)
            if f.level:
                add("level", N)
            if f.online:
                add("online", N)
            if f.wobble:
                add("wobble", 1)
            if f.matchups:
                add("matchup", len(PA))
        if f.comfort:
            add("shared", 3)      # common off-main cost, experience slope, unknown-main flag
            if f.chars:
                add("cost", N)
                if not f.fixed_players:
                    add("mu", N)
        self.dense = at
        # one node per player and half-year seen, or one per player
        half = r.half if f.walk and not f.fixed_players else np.zeros_like(r.half)
        self.H = int(self.d.thalf.max()) + 1
        self.nodes = np.unique(np.r_[r.p * self.H + half, r.q * self.H + half])
        add("skill", len(self.nodes))
        self.owner = self.nodes // self.H
        if f.comfort:
            self.pcs = np.unique(np.r_[r.p * N + r.c, r.q * N + r.d])
            add("pc", len(self.pcs))
            self.owner = np.r_[self.owner, self.pcs // N]
        self.dim = at

    def _blocks(self):
        f, sd, dim, B = self.form, {**START, **self.form.sds}, self.dim, []

        def plain(name, s=None, learn=True, exact=False):
            c = self.at[name]
            B.append(Block(name, c, identity(c, dim), s or sd[name], learn, exact, PRIOR.get(name, 1.)))

        for k in ("char", "level", "online"):
            if k in self.at:
                plain(k, exact=True)
        if "wobble" in self.at:
            plain("wobble", 1.0, learn=False)
        if "matchup" in self.at:
            plain("matchup")
        if "shared" in self.at:
            plain("shared", 10.0, learn=False)
        for k in ("cost", "mu"):
            if k in self.at:
                plain(k, exact=True)
        c, k = self.at["skill"], len(self.nodes)
        if f.fixed_players:
            B.append(Block("player", c, identity(c, dim), 10.0, learn=False))
        elif not f.walk:
            B.append(Block("player", c, identity(c, dim), sd["player"], prior=PRIOR["player"]))
        else:
            who, half = self.nodes // self.H, self.nodes % self.H
            new = np.r_[True, who[1:] != who[:-1]]
            a = np.flatnonzero(new)
            B.append(Block("first", c, sp.csr_matrix((np.ones(len(a)), (np.arange(len(a)), c.start + a)), (len(a), dim)), sd["first"],
                           prior=PRIOR["first"], move=self._move(c, a, new, True)))
            b = np.flatnonzero(~new)
            v, i = 1 / np.sqrt(half[b] - half[b - 1]), np.arange(len(b))
            B.append(Block("step", c, sp.csr_matrix((np.r_[v, -v], (np.r_[i, i], c.start + np.r_[b, b - 1])), (len(b), dim)), sd["step"],
                           prior=PRIOR["step"], move=self._move(c, a, new, False)))
        if "pc" in self.at:
            plain("pc")
        return B

    @staticmethod
    def _move(c, a, new, first):
        """Scaling every first level shifts a player's whole path. Scaling every step stretches the path from its start."""
        at = up(a[np.cumsum(new) - 1] + c.start)

        def move(u):
            out = XP.zeros_like(u)
            out[c] = u[at] if first else u[c] - u[at]
            return out
        return move

    def columns(self, r, status, extra=None):
        """Sparse design matrix for rows r. For held-out rows, `extra` collects the variance of unseen parts."""
        f, n = self.form, len(r.p)
        i, V, I, J = np.arange(n), [], [], []

        def put(name, col, val):
            ok = val != 0
            V.append(val[ok]), I.append(i[ok]), J.append(self.at[name].start + col[ok])

        one = np.ones(n)
        if f.chars:
            put("char", r.c, one), put("char", r.d, -one)
            if f.level:
                x = (self.ratings.of(r.p, r.half) + self.ratings.of(r.q, r.half)) / 2 * (r.half > 0)
                put("level", r.c, x), put("level", r.d, -x)
            if f.online:
                put("online", r.c, r.online), put("online", r.d, -r.online)
            if f.wobble:
                ic, old = IDX["Ice Climbers"], (r.online == 0) & (r.day < WOBBLE_END)
                put("wobble", 0 * r.c, old * ((r.c == ic) * 1.0 - (r.d == ic)))
            if f.matchups:
                put("matchup", PAIR[r.c, r.d], np.sign(r.d - r.c).astype(float))
        if f.comfort:
            for (known, off, gap), p, c, s in ((status[0], r.p, r.c, one), (status[1], r.q, r.d, -one)):
                put("shared", 0 * p, s * off), put("shared", 0 * p + 1, s * off * gap), put("shared", 0 * p + 2, s * (1 - known))
                if f.chars:
                    who = np.where(self.overall[p] >= 0, self.overall[p], 0)
                    left = c
                    if f.cost_on_left:   # V7: the main at the time, which is known whenever off is 1
                        left = np.maximum(self.hist.top[place(self.hist, self.d, p, r.t, c)], 0)
                    put("cost", left, s * off)
                    if "mu" in self.at:
                        seen = self.keep[p] & (self.overall[p] >= 0)
                        put("mu", who, s * seen)
                        if extra is not None and (~seen).any():
                            for k in range(N):
                                put("mu", 0 * p + k, s * ~seen / N)
        half = r.half if f.walk and not f.fixed_players else np.zeros_like(r.half)
        for p, s in ((r.p, one), (r.q, -one)):
            key = p * self.H + half
            if extra is None:
                put("skill", np.searchsorted(self.nodes, key), s)
            else:  # the player's latest half-year in training
                j = np.searchsorted(self.nodes, key, side="right") - 1
                ok = (j >= 0) & (self.nodes[np.maximum(j, 0)] // self.H == p)
                put("skill", np.maximum(j, 0), s * ok)
                gap_ = half - self.nodes[np.maximum(j, 0)] % self.H
                extra += self.new_player_var() * ~ok
                if f.walk:
                    extra += ok * gap_ * self.m["step"].sd**2
        if f.comfort:
            for p, c, s in ((r.p, r.c, one), (r.q, r.d, -one)):
                j = np.minimum(np.searchsorted(self.pcs, p * N + c), len(self.pcs) - 1)
                ok = self.pcs[j] == p * N + c
                put("pc", j, s * ok)
                if extra is not None:
                    extra += ~ok * self.m["pc"].sd**2
        return sp.csr_matrix((np.concatenate(V).astype(float), (np.concatenate(I), np.concatenate(J))), (n, self.dim))

    def new_player_var(self):
        names = [b.name for b in self.m.blocks]
        return self.m["first" if "first" in names else "player"].sd**2

    # --- results
    def fit(self, rng, learn=True, exact=True, burn=400, keep=1200, start=True):
        """Exact posterior sampling (decision D17), from a quick approximate start. exact=False stops at the quick fit."""
        if exact:
            if learn and start:
                self.fit(rng, exact=False)
            self.m.sample(rng, burn, keep, learn=learn, start=False)
            # Judged on every shared effect (characters, matchups, costs), which are what gets reported. The spread of
            # player-with-character effects mixes slowly; the worst R-hat of any spread is kept beside it.
            self.converged = self.m.rhat["dense"] < 1.05
            self.worst_spread = max((v for k, v in self.m.rhat.items() if k != "dense"), default=1.0)
            return self
        self.quick(rng, learn)
        self.converged = not learn or self.m.converged
        return self

    def quick(self, rng, learn, **kw):
        self.m.learn(rng, probes=100 if self.form.matchups and self.form.chars else 20, **kw) if learn else self.m.mode()
        return self

    @property
    def sds(self):
        return {b.name: b.sd for b in self.m.blocks if b.learn}

    def predict(self, test, end, rng, draws=50):
        """Chance that p wins, for held-out games, averaged over draws. Unseen parts are averaged by the probit approximation."""
        r = rows(self.d, test)
        extra = np.zeros(len(r.p))
        if self.form.comfort:
            h = frozen_history(self.d, self.train, end)
            status = [h(r.p, r.t, r.c), h(r.q, r.t, r.d)]
        else:
            status = None
        X = self.columns(r, status, extra)
        r.eta = X @ self.m.u
        dev, r.prob = self.m.draws(draws, rng), np.zeros(len(r.p))
        for i in range(draws):
            r.prob += expit((r.eta + X @ dev[:, i]) / np.sqrt(1 + np.pi * extra / 8)) / draws
        r.unseen = ~self.keep[r.p] | ~self.keep[r.q]
        if status:
            r.off = (status[0][1] + status[1][1]) > 0
            r.known = (status[0][0] * status[1][0]) > 0
        return r


def strength(u, at, w, level=0.0, wobble=False, s=None):
    """s and S for one or many parameter vectors (columns). S[c] is the expected win rate against the mix w."""
    u = u[:, None] if u.ndim == 1 else u
    if s is None:
        s = u[at["char"]].copy()
        if "level" in at:
            s += level * u[at["level"]]
        if wobble and "wobble" in at:
            s[IDX["Ice Climbers"]] += u[at["wobble"]][0]
    e = s[:, None, :] - s[None, :, :]
    if "matchup" in at:
        m = u[at["matchup"]]
        e[PA, PB] += m
        e[PB, PA] -= m
    p = expit(e)
    p[np.arange(N), np.arange(N)] = .5
    return s, np.einsum("cdk,d->ck", p, w), p


def loss(r):
    """Log loss per row, summed over its games."""
    q = np.clip(r.prob, 1e-9, 1 - 1e-9)
    return -(r.k * np.log(q) + (r.n - r.k) * np.log(1 - q))
