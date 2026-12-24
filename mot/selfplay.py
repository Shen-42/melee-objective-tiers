"""Bayesian logistic model of who wins, and the ranking that follows from it. Needs numpy only.
Copied from the first project (tiers/rank.py), without its tier cutting.

For a game between a and b, the log-odds that a wins are
    strength[a] - strength[b] + matchup[a,b] + stage[a,s] - stage[b,s] + port (if a is on port 1) or - port
strength ~ N(0, 1.5), port ~ N(0, 0.5), matchup ~ N(0, s1), stage ~ N(0, s2), with s1 and s2 learned from
half-normal priors of scale 0.5 and 0.3. Matchup and stage effects shrink toward zero unless the games show
otherwise. An exact tie is half a win for each side. Fitted with Hamiltonian Monte Carlo, 8 chains.

A character's score is its expected win rate against the other 25, equally weighted, averaged over both ports
and all six stages. Ranks are computed in every posterior draw, so each rank has a 95% interval.
"""
import itertools

import numpy as np

N, S = 26, 6
A, B = np.array(list(itertools.combinations(range(N), 2))).T
M = len(A)
D = np.zeros((M, N))
D[np.arange(M), A], D[np.arange(M), B] = 1, -1
PORT = np.array([1., -1.])[None, None, :, None]  # second-last axis: 0 = a on port 1, 1 = a on port 2
STRENGTH, SCALE = 1.5, np.array([.5, .3])
CENTRE = .02  # only differences in strength matter, so the average strength is held near zero
iT, iM, iC = slice(0, N), slice(N, N + M), slice(N + M, N + M + N * S)
iP, iS = N + M + N * S, slice(N + M + N * S + 1, N + M + N * S + 3)
DIM = N + M + N * S + 3


def counts(p1, p2, stage, y):
    """Games as arrays (character index on each port, stage index, port 1's score) -> wins of a, games."""
    p1, p2 = np.asarray(p1), np.asarray(p2)
    index = np.zeros((N, N), int)
    index[A, B] = index[B, A] = np.arange(M)
    o = (p1 > p2).astype(int)
    K, G = np.zeros((M, 2, S)), np.zeros((M, 2, S))
    np.add.at(G, (index[p1, p2], o, stage), 1)
    np.add.at(K, (index[p1, p2], o, stage), np.where(o == 0, y, 1 - np.asarray(y)))
    return K, G


def eta(x):
    s = np.exp(x[:, iS])
    c = x[:, iC].reshape(-1, N, S) * s[:, 1, None, None]
    e = x[:, iT] @ D.T + x[:, iM] * s[:, 0, None]
    return e[:, :, None, None] + (D @ c)[:, :, None, :] + x[:, iP, None, None, None] * PORT


def logp_grad(x, K, G):
    e, s = eta(x), np.exp(x[:, iS])
    p = 1 / (1 + np.exp(-e))
    r = K - G * p
    t, zm, zc, port = x[:, iT], x[:, iM], x[:, iC], x[:, iP]
    lp = (K * e - G * np.logaddexp(0, e)).sum((1, 2, 3))
    lp += -.5 * (t**2).sum(1) / STRENGTH**2 - .5 * (zm**2).sum(1) - .5 * (zc**2).sum(1)
    mean = t.mean(1)
    lp += -.5 * (mean / CENTRE)**2 - .5 * (port / .5)**2 + (-.5 * (s / SCALE)**2 + x[:, iS]).sum(1)
    g, rm, rs = np.zeros_like(x), r.sum((2, 3)), r.sum(2)
    gc = (D.T @ rs).reshape(len(x), -1)
    g[:, iT] = rm @ D - t / STRENGTH**2 - mean[:, None] / CENTRE**2 / N
    g[:, iM] = rm * s[:, :1] - zm
    g[:, iC] = gc * s[:, 1:] - zc
    g[:, iP] = (r * PORT).sum((1, 2, 3)) - port / .25
    g[:, iS] = -(s / SCALE)**2 + 1
    g[:, iS.start] += (rm * zm).sum(1) * s[:, 0]
    g[:, iS.start + 1] += (gc * zc).sum(1) * s[:, 1]
    return lp, g


@np.errstate(over="ignore", invalid="ignore", divide="ignore")  # a step that blows up is rejected
def fit(K, G, chains=8, warmup=600, draws=1200, seed=0, length=1.6):
    rng = np.random.default_rng(seed)
    x = rng.normal(0, .3, (chains, DIM))
    x[:, iS] = np.log([.3, .15]) + rng.normal(0, .3, (chains, 2))
    var, step, mu, h, logbar = np.ones(DIM), .05, np.log(.5), 0., 0.
    lp, g = logp_grad(x, K, G)
    out, hist, acc, k = [], [], [], 0
    for it in range(warmup + draws):
        k += 1
        n = max(1, min(60, int(np.ceil(length * rng.uniform(.6, 1.4) / step))))
        q, gq, sd = x.copy(), g, np.sqrt(var)
        m0 = rng.normal(size=x.shape)  # momentum in the scaled space
        m = m0 + .5 * step * sd * gq
        for j in range(n):
            q = q + step * sd * m
            lq, gq = logp_grad(q, K, G)
            m = m + (step if j < n - 1 else .5 * step) * sd * gq
        a = np.nan_to_num(np.exp(np.minimum(0, lq - lp + .5 * (m0**2).sum(1) - .5 * (m**2).sum(1))))
        ok = rng.random(chains) < a
        x[ok], lp[ok], g = q[ok], lq[ok], np.where(ok[:, None], gq, g)
        if it < warmup:  # dual averaging toward 0.8 acceptance; scales relearned at a few points
            h += (.8 - a.mean() - h) / (k + 10)
            logstep = mu - np.sqrt(k) / .05 * h
            w = k**-.75
            logbar = w * logstep + (1 - w) * logbar
            step = float(np.exp(np.clip(logstep, -8, 1)))
            hist.append(x.copy())
            if it in (100, 200, 350):
                z = np.array(hist[len(hist) // 2:])
                var = (z - z.mean(0)).reshape(-1, DIM).var(0) * .95 + .05 * 1e-1
                hist, k, h, mu, logbar = [], 0, 0., np.log(max(step, .02) * 3), np.log(step)
            if it == warmup - 1:
                step = float(np.exp(logbar))
        else:
            out.append(x.copy()), acc.append(a.mean())
    out = np.array(out)  # draws, chains, parameters
    return out, dict(accept=float(np.mean(acc)), step=step, rhat=float(rhat(out).max()))


def rhat(z):
    """Split R-hat for every parameter."""
    h = len(z) // 2
    z = np.concatenate([z[:h], z[h:2 * h]], 1)
    w, b = z.var(0, ddof=1).mean(0), z.mean(0).var(0, ddof=1)
    return np.sqrt((h - 1) / h + b / w)


def matchup_table(z):
    """Win probability of a over b in every draw, averaged over ports and stages: draws x 26 x 26."""
    z = z.reshape(-1, DIM)
    p = np.concatenate([(1 / (1 + np.exp(-eta(c)))).mean((2, 3)) for c in np.array_split(z, max(1, len(z) // 400))])
    t = np.full((len(z), N, N), .5)
    t[:, A, B], t[:, B, A] = p, 1 - p
    return t


def ranking(t):
    """Score (expected win rate) and rank of every character in every draw. Rank 1 is best."""
    w = (t.sum(2) - .5) / (N - 1)
    return w, (-w).argsort(1).argsort(1) + 1
