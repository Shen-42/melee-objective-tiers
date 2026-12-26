import numpy as np
import pytest

from mot import data, human
from mot.common import N

from fake import make


@pytest.fixture(scope="module")
def d():
    return make()


def slow_status(d, p, t, c):
    """The definition in the design, written out plainly."""
    g, day = d.games, d.tday
    w, tot, last = np.zeros(N), np.zeros(N), np.full(N, -1)
    for who, ch in ((g.p, g.c), (g.q, g.d)):
        for i in np.flatnonzero((who == p) & (day[g.t] < day[t])):
            tot[ch[i]] += 1
            if day[g.t[i]] >= day[t] - 365:
                w[ch[i]] += 1
                last[ch[i]] = max(last[ch[i]], day[g.t[i]])
    if not w.sum():
        return 0, 0, 0.0
    top = max(range(N), key=lambda k: (w[k], last[k]))
    mains = {k for k in range(N) if w[k] >= .3 * w.sum()} or {top}
    if c in mains:
        return 1, 0, 0.0
    return 1, 1, np.log1p(tot[c]) - np.log1p(tot[top])


def test_history_matches_the_definition(d):
    s = human.history(d, np.ones(len(d.games.p), bool))
    rng = np.random.default_rng(0)
    for i in rng.choice(len(s.p), 150, replace=False):
        want = slow_status(d, s.p[i], s.t[i], s.c[i])
        assert (s.known[i], s.off[i]) == want[:2]
        assert abs(s.gap[i] - want[2]) < 1e-9


def test_no_feature_uses_later_games(d):
    """Change everything that happens from a date on: features and ratings before it must not move."""
    cut = data.day(2022, 7)
    d2 = make()
    late = d2.tday[d2.games.t] >= cut
    d2.games.c[late] = (d2.games.c[late] + 5) % N
    d2.games.y[late] = 1 - d2.games.y[late]
    ls = d2.tday[d2.sets.t] >= cut
    d2.sets.y[ls] = 1 - d2.sets.y[ls]
    everything = np.ones(len(d.games.p), bool)
    a, b = human.history(d, everything), human.history(d2, everything)
    early, early2 = a.day <= cut, b.day <= cut
    n = min(early.sum(), early2.sum())
    ka, kb = [{(p, t, c): (k, o, round(g, 9)) for p, t, c, k, o, g, y in zip(s.p, s.t, s.c, s.known, s.off, s.gap, s.day) if y < cut} for s in (a, b)]
    assert n > 100 and ka == kb
    ra, rb = human.Ratings(d, data.half(cut)), human.Ratings(d2, data.half(cut))
    for h in range(1, data.half(cut) + 1):
        assert np.allclose(ra.by[h], rb.by[h], atol=1e-6)


def test_held_out_status_uses_training_only(d):
    cut = data.day(2022, 7)
    train = d.tday[d.games.t] < cut
    f = human.frozen_history(d, train, cut)
    p = np.arange(d.nplayers)
    late = np.flatnonzero(d.tday >= cut)[0]
    real_day = d.tday[late]
    d.tday[late] = cut   # the window that ends at the cut must agree with the plain definition
    c = np.random.default_rng(1).integers(0, N, d.nplayers)
    known, off, gap = f(p, None, c)
    for i in p:
        want = slow_status(d, i, late, c[i])
        assert (known[i], off[i]) == want[:2] and abs(gap[i] - want[2]) < 1e-9
    d.tday[late] = real_day


def test_swapping_sides_gives_the_same_fit(d):
    cut = data.day(2023, 7)
    train = d.tday[d.games.t] < cut
    R = human.Ratings(d, data.half(cut))
    e = make()
    g, s = e.games, e.sets
    g.p, g.q, g.c, g.d, g.y = g.q, g.p, g.d, g.c, 1 - g.y
    s.p, s.q, s.y = s.q, s.p, 1 - s.y
    R2 = human.Ratings(e, data.half(cut))
    f = human.H6
    a = human.Human(d, train, f, R).fit(None, learn=False, exact=False)
    b = human.Human(e, train, f, R2).fit(None, learn=False, exact=False)
    assert np.abs(a.m.u - b.m.u).max() < 1e-4
    test = d.tday[d.games.t] >= cut
    ra, rb = a.predict(test, cut, np.random.default_rng(0)), b.predict(test, cut, np.random.default_rng(0))
    assert np.abs(np.sort(ra.eta) - np.sort(-rb.eta)).max() < 1e-3


def test_strength_formula():
    at = dict(char=slice(0, N), matchup=slice(N, N + 325))
    u = np.zeros(N + 325)
    u[1] = 1.0
    w = np.ones(N) / N
    s, S, p = human.strength(u, at, w)
    q = 1 / (1 + np.exp(-1))
    assert abs(S[1, 0] - (25 * q + .5) / 26) < 1e-12 and abs(S[0, 0] - (25 * .5 + 1 - q) / 26) < 1e-12
    u[N + human.PAIR[1, 4]] = .5     # character 1 has the lower index, so a positive value favours it
    _, S2, p2 = human.strength(u, at, w)
    assert p2[1, 4, 0] > p[1, 4, 0] and abs(p2[1, 4, 0] + p2[4, 1, 0] - 1) < 1e-12


def test_v7_puts_the_cost_on_the_main_at_the_time(d):
    """The cost column must be the most used character of the 12 months before, never the one being played."""
    s = human.history(d, np.ones(len(d.games.p), bool))
    g, day = d.games, d.tday
    off = np.flatnonzero(s.off == 1)
    assert len(off) and (s.top[off] >= 0).all() and (s.top[off] != s.c[off]).all()
    for i in np.random.default_rng(1).choice(off, 40):
        w = np.zeros(N)
        for who, ch in ((g.p, g.c), (g.q, g.d)):
            m = (who == s.p[i]) & (day[g.t] < s.day[i]) & (day[g.t] >= s.day[i] - 365)
            np.add.at(w, ch[m], 1)
        assert w[s.top[i]] == w.max()
