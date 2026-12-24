"""Logistic mixed model with sparse columns, fitted at the posterior mode (PQL).

logit P(win) = X u,   u ~ Normal(0, Q^-1),   Q = sum over blocks of R_b' R_b / sd_b^2.
Every block is a list of independent innovations R_b u with one standard deviation. For plain random effects
R_b is the identity. For skill over time it holds first values or steps.

All solves use conjugate gradients. The preconditioner has three parts: a dense one for the few shared columns
(characters, matchups, covariates), a banded one for each player's walk, and a diagonal for the rest.
"""
import os
from dataclasses import dataclass, field

import numba
import numpy as np
import scipy.sparse as sp
from scipy.linalg import cho_factor, cho_solve, cholesky_banded, cho_solve_banded
from scipy.special import expit


numba.set_num_threads(min(numba.get_num_threads(), int(os.environ.get("OMP_NUM_THREADS", 4))))


@numba.njit(parallel=True, fastmath=True, cache=True)
def _csr_dot(ptr, idx, val, v, out):
    for i in numba.prange(len(ptr) - 1):
        o = out[i]
        o[:] = 0
        for j in range(ptr[i], ptr[i + 1]):
            a, x = val[j], v[idx[j]]
            for k in range(len(o)):
                o[k] += a * x[k]


def dot(M, v):
    """Sparse matrix times one vector or many, on several threads."""
    w = np.ascontiguousarray(v if v.ndim == 2 else v[:, None], float)
    out = np.empty((M.shape[0], w.shape[1]))
    _csr_dot(M.indptr, M.indices, M.data, w, out)
    return out if v.ndim == 2 else out[:, 0]


@dataclass
class Block:
    name: str
    cols: slice            # columns of X that belong to it
    R: sp.csr_matrix       # innovations x all columns
    sd: float
    learn: bool = True
    exact: bool = False    # trace from one solve per member instead of draws
    members: int = field(init=False)

    def __post_init__(self):
        self.members = self.R.shape[0]


class Model:
    """Columns are ordered: dense (shared) columns first, then the walk, then the rest."""

    def __init__(self, X, wins, games, blocks, dense, walk=slice(0, 0), weight=None):
        self.X, self.XT = X.tocsr().astype(float), X.T.tocsr().astype(float)
        self.k, self.n = np.asarray(wins, float), np.asarray(games, float)
        self.w = np.ones(len(self.k)) if weight is None else np.asarray(weight, float)
        self.blocks, self.dense, self.walk = blocks, dense, walk
        self.D, self.dim = self.X[:, :dense].tocsr(), X.shape[1]
        self.X2 = self.X.multiply(self.X).T.tocsr()
        self.u = np.zeros(self.dim)
        self.iters = 0

    def __getitem__(self, name):
        return next(b for b in self.blocks if b.name == name)

    # --- linear algebra
    def precision(self):
        Q = sp.csr_matrix((self.dim, self.dim))
        for b in self.blocks:
            Q = Q + (b.R.T @ b.R) / b.sd**2
        return Q.tocsr()

    def curvature(self, u):
        p = expit(self.X @ u)
        return p, self.w * self.n * p * (1 - p)

    def setup(self, W):
        """Prepare solves with A = X' W X + Q."""
        self.W, self.Q = W, self.precision()
        d, w = self.dense, self.walk
        A = (self.D.T @ self.D.multiply(W[:, None]).tocsr()).toarray() + self.Q[:d, :d].toarray()
        self.cd = cho_factor(A + 1e-10 * np.eye(d)) if d else None
        diag = self.X2 @ W + self.Q.diagonal()
        self.rest = 1 / diag
        if w.stop > w.start:
            off = self.Q.diagonal(1)[w.start:w.stop - 1]
            band = np.zeros((2, w.stop - w.start))
            band[1], band[0, 1:] = diag[w], off
            self.cw = cholesky_banded(band)
        else:
            self.cw = None

    def precond(self, r):
        z = r * (self.rest if r.ndim == 1 else self.rest[:, None])
        if self.cd is not None:
            z[:self.dense] = cho_solve(self.cd, r[:self.dense])
        if self.cw is not None:
            z[self.walk] = cho_solve_banded((self.cw, False), r[self.walk])
        return z

    def mult(self, v):
        W = self.W if v.ndim == 1 else self.W[:, None]
        return dot(self.XT, W * dot(self.X, v)) + dot(self.Q, v)

    def solve(self, B, x0=None, tol=1e-8, maxiter=3000):
        """A x = B for one right-hand side or many (as columns)."""
        one = B.ndim == 1
        B = B[:, None] if one else B
        x = np.zeros_like(B) if x0 is None else (x0[:, None] if one else x0).copy()
        r = B - self.mult(x)
        z = self.precond(r)
        p, rz = z.copy(), (r * z).sum(0)
        stop = tol * np.sqrt((B * B).sum(0)) + 1e-300
        for it in range(maxiter):
            on = np.sqrt((r * r).sum(0)) > stop
            if not on.any():
                break
            Ap = self.mult(p)
            pAp = (p * Ap).sum(0)
            a = np.where(on & (pAp > 0), rz / np.where(pAp > 0, pAp, 1), 0)
            x += a * p
            r -= a * Ap
            z = self.precond(r)
            new = (r * z).sum(0)
            p = z + np.where(on, new / np.where(rz != 0, rz, 1), 0) * p
            rz = new
        else:
            raise RuntimeError("conjugate gradients did not converge")
        self.iters = it
        return x[:, 0] if one else x

    # --- fitting
    def objective(self, u):
        e = self.X @ u
        ll = (self.w * (self.k * e - self.n * np.logaddexp(0, e))).sum()
        return ll - .5 * sum(((b.R @ u)**2).sum() / b.sd**2 for b in self.blocks)

    def mode(self, tol=1e-7, maxiter=40):
        """Newton's method from the current point, with step halving. Leaves the solver set up at the mode."""
        self.setup(self.curvature(self.u)[1])
        f = self.objective(self.u)
        for _ in range(maxiter):
            p, W = self.curvature(self.u)
            self.setup(W)
            g = self.XT @ (self.w * (self.k - self.n * p)) - self.Q @ self.u
            step = self.solve(g, tol=1e-6)
            t, new = 1.0, None
            while t > 1e-4:
                new = self.objective(self.u + t * step)
                if new >= f - 1e-9 * abs(f):
                    break
                t /= 2
            self.u = self.u + t * step
            done = np.abs(t * step).max() < tol ** .5 and abs(new - f) < tol * max(1, abs(f)) * 1e-2
            f = new
            if done:
                break
        self.setup(self.curvature(self.u)[1])
        return self

    def draws(self, m, rng, batch=25):
        """Draws of u minus the mode from Normal(0, A^-1), by perturb and solve."""
        out = []
        for i in range(0, m, batch):
            k = min(batch, m - i)
            B = dot(self.XT, np.sqrt(self.W)[:, None] * rng.normal(size=(self.X.shape[0], k)))
            for b in self.blocks:
                B += b.R.T @ rng.normal(size=(b.members, k)) / b.sd
            out.append(self.solve(B, tol=1e-6))
        return np.concatenate(out, 1)

    def covariance(self, L):
        """L A^-1 L' for a matrix L with few rows."""
        L = np.asarray(L.todense() if sp.issparse(L) else L, float)
        return L @ self.solve(L.T.copy(), tol=1e-8)

    def learn(self, rng, steps=40, probes=20, tol=.01, floor=1e-3, verbose=False):
        """Learn the standard deviations. MacKay's fixed point, which has the same solution as EM."""
        blocks, calm, self.trace = [b for b in self.blocks if b.learn], 0, []
        for it in range(steps):
            self.mode()
            z = self.draws(probes, rng) if any(not b.exact for b in blocks) else None
            change = 0
            for b in blocks:
                v = b.R @ self.u
                if b.exact:
                    tr = np.trace(self.covariance(b.R))
                else:
                    tr = ((b.R @ z)**2).sum() / probes
                free = b.members - tr / b.sd**2       # effective number of innovations
                em = (v @ v + tr) / b.members
                s2 = v @ v / free if free > .02 * b.members else em
                new = float(np.clip(np.sqrt(s2), max(floor, b.sd / 3), b.sd * 3))
                change = max(change, 0 if new <= floor * 1.01 and b.sd <= floor * 1.01 else abs(new / b.sd - 1))
                b.sd = new
            self.trace.append({b.name: round(b.sd, 4) for b in blocks})
            if verbose:
                print(it, self.trace[-1], f"cg {self.iters}", flush=True)
            calm = calm + 1 if change < tol else 0
            if calm == 3:
                break
        self.converged = calm == 3
        return self.mode()


def identity(cols, dim):
    k = cols.stop - cols.start
    return sp.csr_matrix((np.ones(k), (np.arange(k), np.arange(cols.start, cols.stop))), (k, dim))
