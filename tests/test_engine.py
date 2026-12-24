import numpy as np
import scipy.sparse as sp
from scipy.special import expit

from mot.engine import Block, Model, identity


def tiny(seed=0):
    """3 shared columns, 6 walks of 4 half-years, 5 other effects; few enough for a dense answer."""
    rng = np.random.default_rng(seed)
    dim, rows = 3 + 24 + 5, 400
    X = np.zeros((rows, dim))
    for i in range(rows):
        a, b = rng.choice(6, 2, replace=False)
        t = rng.integers(4)
        X[i, 3 + 4 * a + t], X[i, 3 + 4 * b + t] = 1, -1
        X[i, rng.integers(3)] += 1
        X[i, rng.integers(3)] -= 1
        X[i, 27 + rng.integers(5)] = rng.choice([-1, 1])
    first = sp.csr_matrix((np.ones(6), (np.arange(6), 3 + 4 * np.arange(6))), (6, dim))
    r = np.arange(18)
    lo = np.array([3 + 4 * p + t for p in range(6) for t in range(3)])
    step = sp.csr_matrix((np.r_[np.ones(18), -np.ones(18)], (np.r_[r, r], np.r_[lo + 1, lo])), (18, dim))
    blocks = [Block("a", slice(0, 3), identity(slice(0, 3), dim), .7, exact=True), Block("first", slice(3, 27), first, 1.2),
              Block("step", slice(3, 27), step, .4), Block("c", slice(27, 32), identity(slice(27, 32), dim), .5, exact=True)]
    n = rng.integers(1, 5, rows)
    k = rng.binomial(n, expit(X @ rng.normal(0, .6, dim)))
    return Model(sp.csr_matrix(X), k, n, blocks, 3, np.r_[np.repeat(np.arange(6), 4), 6 + np.arange(5)]), X


def dense(m, X):
    Q = sum((b.R.T @ b.R).toarray() / b.sd**2 for b in m.blocks)
    u = np.zeros(X.shape[1])
    for _ in range(50):
        p = expit(X @ u)
        A = X.T @ (X * (m.n * p * (1 - p))[:, None]) + Q
        u = u + np.linalg.solve(A, X.T @ (m.k - m.n * p) - Q @ u)
    return u, np.linalg.inv(A)


def test_mode_and_covariance_match_a_dense_solve():
    m, X = tiny()
    u, V = dense(m, X)
    m.mode()
    assert np.abs(m.u - u).max() < 1e-5
    assert np.abs(m.covariance(np.eye(X.shape[1])) - V).max() < 1e-5


def test_draws_have_the_right_spread():
    m, X = tiny()
    _, V = dense(m, X)
    z = m.mode().draws(6000, np.random.default_rng(1), batch=1000)
    assert np.abs(z.mean(1)).max() < .06
    assert np.abs(z @ z.T / 6000 - V).max() < .08


def test_swapping_the_players_flips_the_sign():
    m, X = tiny()
    s = Model(sp.csr_matrix(-X), m.n - m.k, m.n, m.blocks, 3)
    assert np.abs(m.mode().u - s.mode().u).max() < 1e-6


def test_standard_deviation_is_recovered():
    rng = np.random.default_rng(3)
    P, rows = 1500, 30000
    a, b = rng.integers(P, size=rows), rng.integers(P, size=rows)
    keep = a != b
    a, b = a[keep], b[keep]
    r = np.arange(len(a))
    X = sp.csr_matrix((np.r_[np.ones(len(a)), -np.ones(len(a))], (np.r_[r, r], np.r_[a, b])), (len(a), P))
    n = np.full(len(a), 5)
    k = rng.binomial(n, expit(X @ rng.normal(0, 1.5, P)))
    m = Model(X, k, n, [Block("p", slice(0, P), identity(slice(0, P), P), .5)], 0).learn(rng)
    assert m.converged and abs(m["p"].sd / 1.5 - 1) < .08
