"""Exact sampling against answers worked out by direct integration."""
import numpy as np
import scipy.sparse as sp
from scipy.special import expit

from mot.engine import Block, Model, identity, split_rhat


def two(k, n, learn, sd=1.0, weight=None):
    """Two effects with one spread, each seen in its own row."""
    return Model(sp.eye(2, format="csr"), k, n, [Block("a", slice(0, 2), identity(slice(0, 2), 2), sd, learn, True, prior=1.0)], 2, weight=weight)


def grid(k, n, sds, w=1.0):
    """Posterior mean and sd of the first effect, and mean spread, by summing over a fine grid."""
    x = np.linspace(-9, 9, 1801)
    like = [np.exp(w * (a * x - b * np.logaddexp(0, x))) for a, b in zip(k, n)]
    tot = m1 = m2 = ms = 0
    for s in sds:
        p = np.exp(-x**2 / (2 * s * s)) / s
        a, b = like[0] * p, like[1] * p
        z = a.sum() * b.sum() * (np.exp(-s * s / 2) if len(sds) > 1 else 1)
        c = z / a.sum()
        tot, m1, m2, ms = tot + z, m1 + c * (a * x).sum(), m2 + c * (a * x * x).sum(), ms + z * s
    return m1 / tot, np.sqrt(m2 / tot - (m1 / tot)**2), ms / tot


def test_known_spread_and_sparse_data():
    m = two([3., 0.], [3., 1.], False).sample(np.random.default_rng(1), 200, 20000)
    mean, sd, _ = grid([3, 0], [3, 1], [1.0])
    assert abs(m.D[0].mean() - mean) < .03 and abs(m.D[0].std() - sd) < .03


def test_learned_spread():
    m = two([9., 1.], [10., 8.], True).sample(np.random.default_rng(2), 200, 20000)
    mean, sd, s = grid([9, 1], [10, 8], np.linspace(.005, 6, 1200))
    assert abs(m.D[0].mean() - mean) < .05 and abs(m.D[0].std() - sd) < .05 and abs(m.S["a"].mean() - s) < .04


def test_fractional_weights():
    m = two([3., 2.], [4., 4.], False, weight=[.37, .37]).sample(np.random.default_rng(3), 200, 20000)
    mean, sd, _ = grid([3, 2], [4, 4], [1.0], .37)
    assert abs(m.D[0].mean() - mean) < .03 and abs(m.D[0].std() - sd) < .03


def test_intervals_cover_the_truth():
    """Many small problems with truths drawn from the prior: 90% intervals should cover 90%."""
    rng, hit, tot = np.random.default_rng(4), 0, 0
    for _ in range(25):
        sd = abs(rng.normal())
        u = np.r_[rng.normal(0, sd, 12)]
        a = np.repeat(np.arange(12), 6)
        b = (a + 1 + rng.integers(0, 11, len(a))) % 12
        X = sp.csr_matrix((np.r_[np.ones(72), -np.ones(72)], (np.r_[np.arange(72)] .repeat(1).tolist() * 2, np.r_[a, b])), (72, 12))
        y = rng.random(72) < expit(X @ u)
        m = Model(X, y, np.ones(72), [Block("a", slice(0, 12), identity(slice(0, 12), 12), 1.0, True, True)], 12).sample(rng, 100, 600)
        lo, hi = np.percentile(m.D, [5, 95], 1)
        hit, tot = hit + ((u > lo) & (u < hi)).sum(), tot + 12
    assert .84 < hit / tot < .96, hit / tot


def test_rhat_flags_a_drifting_chain():
    r = np.random.default_rng(0)
    assert split_rhat(r.normal(size=4000)) < 1.01 < 1.5 < split_rhat(np.linspace(0, 5, 4000) + r.normal(size=4000))


def test_solver_recovers_when_a_spread_collapses():
    """Many effects, no signal: the spread heads for zero, far from where the solver was built."""
    rng = np.random.default_rng(5)
    a = rng.integers(0, 300, 3000)
    b = (a + 1 + rng.integers(0, 299, 3000)) % 300
    r = np.arange(3000)
    X = sp.csr_matrix((np.r_[np.ones(3000), -np.ones(3000)], (np.r_[r, r], np.r_[a, b])), (3000, 300))
    m = Model(X, rng.random(3000) < .5, np.ones(3000), [Block("a", slice(0, 300), identity(slice(0, 300), 300), 2.0, prior=1.0)], 0)
    m.sample(rng, 200, 200, start=False)
    assert m["a"].sd < .25 and np.isfinite(m.F).all()
