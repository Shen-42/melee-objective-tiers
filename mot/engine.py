"""Logistic mixed model with sparse columns, fitted at the posterior mode (PQL).

logit P(win) = X u,   u ~ Normal(0, Q^-1),   Q = sum over blocks of R_b' R_b / sd_b^2.
Every block is a list of independent innovations R_b u with one standard deviation. For plain random effects
R_b is the identity. For skill over time it holds first values or steps.

All solves use conjugate gradients. The preconditioner has three parts: a dense one for the few shared columns
(characters, matchups, covariates) and one for each player's own columns (skill over time, and an effect for
each character played), whose small separate blocks are inverted outright.
"""
import os
from dataclasses import dataclass, field

import numba
import numpy as np
import scipy.sparse as sp
from scipy.special import expit


try:  # the same solver on the graphics card, if there is one; MOT_CPU=1 turns it off
    if os.environ.get("MOT_CPU"):
        raise ImportError
    import cupy as cp
    import cupyx.scipy.sparse as cs
    cp.cuda.runtime.getDeviceCount()
except Exception:
    cp = None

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
    """Sparse matrix times one vector or many: on the card, or on several threads."""
    if cp is not None and isinstance(M, cs.csr_matrix):
        return M @ v
    w = np.ascontiguousarray(v if v.ndim == 2 else v[:, None], float)
    out = np.empty((M.shape[0], w.shape[1]))
    _csr_dot(M.indptr, M.indices, M.data, w, out)
    return out if v.ndim == 2 else out[:, 0]


def up(x):
    if cp is None:
        return x
    return cs.csr_matrix(x) if sp.issparse(x) else cp.asarray(x)


def down(x):
    return x if cp is None else cp.asnumpy(x)


XP = np if cp is None else cp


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
    """Columns are ordered: dense (shared) columns first, then the rest. `group` names the owner of each of the rest."""

    def __init__(self, X, wins, games, blocks, dense, group=None, weight=None):
        self.X, self.XT = X.tocsr().astype(float), X.T.tocsr().astype(float)
        self.k, self.n = np.asarray(wins, float), np.asarray(games, float)
        self.w = np.ones(len(self.k)) if weight is None else np.asarray(weight, float)
        self.blocks, self.dense = blocks, dense
        self.dim = X.shape[1]
        self._own(np.arange(self.dim - dense) if group is None else np.asarray(group))
        self.u = np.zeros(self.dim)
        self.iters, self.inv, self.coarse = 0, None, None

    def __getitem__(self, name):
        return next(b for b in self.blocks if b.name == name)

    def _own(self, group):
        """Which pairs of columns with one owner meet in a row, so that their products can be summed quickly."""
        S = self.X[:, self.dense:].tocsr()
        S.sum_duplicates()
        c = np.diff(S.indptr)
        I, J, R, V = [], [], [], []
        for k in np.unique(c[c > 0]):
            rows = np.flatnonzero(c == k)
            at = S.indptr[rows][:, None] + np.arange(k)
            col, val = S.indices[at], S.data[at]
            for a in range(k):
                for b in range(k):
                    m = group[col[:, a]] == group[col[:, b]]
                    I.append(col[m, a]), J.append(col[m, b]), R.append(rows[m]), V.append(val[m, a] * val[m, b])
        n = self.dim - self.dense
        I, J, R, V = (np.concatenate(x) if x else np.zeros(0, int) for x in (I, J, R, V))
        key, pos = np.unique(I.astype(np.int64) * n + J, return_inverse=True)
        self.own = (key // max(n, 1), key % max(n, 1), sp.csr_matrix((V, (pos, R)), (len(key), self.X.shape[0])), n)
        order = np.argsort(group, kind="stable")
        _, first, size = np.unique(group[order], return_index=True, return_counts=True)
        self.place = np.empty(n, int)                       # position inside the owner's block
        self.place[order] = np.arange(n) - np.repeat(first, size)
        self.owner_of = np.empty(n, int)
        self.owner_of[order] = np.repeat(np.arange(len(size)), size)
        self.members = [(s, order[first[size == s][:, None] + np.arange(s)]) for s in np.unique(size)]
        self.owner_rank = np.empty(len(size), int)          # rank among owners with blocks of the same size
        for s in np.unique(size):
            self.owner_rank[size == s] = np.arange((size == s).sum())
        self.size_of = size

    def _invert_own(self, B):
        """Inverse of the block-diagonal matrix B, one small dense block per owner."""
        B = B.tocoo()
        o, s_of, I, J, V = self.owner_of[B.row], self.size_of, [], [], []
        for s, mem in self.members:
            m = s_of[o] == s
            D = np.zeros((len(mem), s, s))
            np.add.at(D, (self.owner_rank[o[m]], self.place[B.row[m]], self.place[B.col[m]]), B.data[m])
            I.append(np.repeat(mem, s, 1).ravel()), J.append(np.tile(mem, (1, s)).ravel()), V.append(np.linalg.inv(D).ravel())
        return sp.csr_matrix((np.concatenate(V), (np.concatenate(I), np.concatenate(J))), B.shape)

    # --- linear algebra
    def precision(self):
        Q = sp.csr_matrix((self.dim, self.dim))
        for b in self.blocks:
            Q = Q + (b.R.T @ b.R) / b.sd**2
        return Q.tocsr()

    def curvature(self, u):
        p = expit(self.X @ u)
        return p, self.w * self.n * p * (1 - p)

    def setup(self, W, fresh=True):
        """Prepare solves with A = X' W X + Q. An old preconditioner still gives right answers, only slower."""
        self.W, self.Q = W, self.precision()
        A = (self.XT @ self.X.multiply(W[:, None]).tocsr() + self.Q).tocsr().astype(float)
        self.A = up(A)
        if not fresh and self.coarse is not None:
            return
        d, (i, j, T, n) = self.dense, self.own
        E = A[:d, :d].toarray()
        if n:
            self.inv = up(self._invert_own(sp.csc_matrix((T @ W, (i, j)), (n, n)) + self.Q[d:, d:].tocsc()))
            if d:  # coarse matrix Z' A Z, where each column of Z is a shared column with the players' best reply
                C = A[d:, :d].tocsr()
                self.C, self.CT = up(C), up(C.T.tocsr())
                for k in range(0, d, 64):
                    Z = np.zeros((self.dim, min(64, d - k)))
                    Z[np.arange(k, k + Z.shape[1]), np.arange(Z.shape[1])] = 1
                    Z = up(Z)
                    Z[d:] = -dot(self.inv, up(C[:, k:k + 64].toarray()))
                    V = self.mult(Z)
                    E[:, k:k + 64] = down(V[:d] - dot(self.CT, dot(self.inv, V[d:])))
        self.coarse = up(np.linalg.inv((E + E.T) / 2 + 1e-10 * np.eye(d))) if d else up(np.zeros((0, 0)))

    def precond(self, r):
        d, z = self.dense, XP.empty_like(r)
        if self.inv is None:
            return self.coarse @ r
        y = dot(self.inv, r[d:])
        if d:
            z[:d] = self.coarse @ (r[:d] - dot(self.CT, y))
            y = y - dot(self.inv, dot(self.C, z[:d]))
        z[d:] = y
        return z

    def mult(self, v):
        return dot(self.A, v)

    def solve(self, B, x0=None, tol=1e-8, maxiter=3000):
        """A x = B for one right-hand side or many (as columns), by preconditioned conjugate gradients."""
        one = B.ndim == 1
        B = up(np.ascontiguousarray(B[:, None] if one else B, float))
        x = XP.zeros_like(B) if x0 is None else up(np.array(x0[:, None] if one else x0, float))
        r = B - self.mult(x)
        z = self.precond(r)
        p, rz = z.copy(), (r * z).sum(0)
        stop = tol * XP.sqrt((B * B).sum(0)) + 1e-300
        for it in range(maxiter):
            on = XP.sqrt((r * r).sum(0)) > stop
            if not bool(on.any()):
                break
            Ap = self.mult(p)
            pAp = (p * Ap).sum(0)
            a = XP.where(on & (pAp > 0), rz / XP.where(pAp > 0, pAp, 1), 0)
            x += a * p
            r -= a * Ap
            z = self.precond(r)
            new = (r * z).sum(0)
            p = z + XP.where(on, new / XP.where(rz != 0, rz, 1), 0) * p
            rz = new
        else:
            raise RuntimeError("conjugate gradients did not converge")
        self.iters, x = it, down(x)
        return x[:, 0] if one else x

    # --- fitting
    def objective(self, u):
        e = self.X @ u
        ll = (self.w * (self.k * e - self.n * np.logaddexp(0, e))).sum()
        return ll - .5 * sum(((b.R @ u)**2).sum() / b.sd**2 for b in self.blocks)

    def mode(self, tol=1e-7, maxiter=40):
        """Newton's method from the current point, with step halving. Leaves the solver set up at the mode."""
        f = self.objective(self.u)
        for i in range(maxiter):
            p, W = self.curvature(self.u)
            self.setup(W, fresh=i == 0)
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
        self.setup(self.curvature(self.u)[1], fresh=i > 2)
        return self

    def draws(self, m, rng, batch=50, tol=1e-6, x0=None):
        """Draws of u minus the mode from Normal(0, A^-1), by perturb and solve."""
        out = []
        for i in range(0, m, batch):
            k = min(batch, m - i)
            B = dot(self.XT, np.sqrt(self.W)[:, None] * rng.normal(size=(self.X.shape[0], k)))
            for b in self.blocks:
                B += b.R.T @ rng.normal(size=(b.members, k)) / b.sd
            out.append(self.solve(B, tol=tol, x0=None if x0 is None else x0[:, i:i + k]))
        return np.concatenate(out, 1)

    def covariance(self, L, tol=1e-8):
        """L A^-1 L' for a matrix L with few rows."""
        L = np.asarray(L.todense() if sp.issparse(L) else L, float)
        return L @ self.solve(L.T.copy(), tol=tol)

    def learn(self, rng, steps=40, probes=20, tol=.01, floor=1e-3, verbose=False):
        """Learn the standard deviations. MacKay's fixed point, which has the same solution as EM."""
        blocks, calm, self.trace = [b for b in self.blocks if b.learn], 0, []
        noise, z, exact = int(rng.integers(2**62)), None, [b for b in blocks if b.exact]
        L = sp.vstack([b.R for b in exact]).tocsr().T.toarray() if exact else None   # one column per member
        V = None  # the same probes and right-hand sides every time, solved from the previous answers
        for it in range(steps):
            self.mode()
            if len(exact) < len(blocks):
                z = self.draws(probes, np.random.default_rng(noise), tol=1e-3, x0=z)
            if exact:
                V = self.solve(L, x0=V, tol=1e-3)
                own = dict(zip([b.name for b in exact], np.split((L * V).sum(0), np.cumsum([b.members for b in exact])[:-1])))
            change = 0
            for b in blocks:
                v = b.R @ self.u
                if b.exact:
                    tr = own[b.name].sum()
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
