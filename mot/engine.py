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
    if v.size == len(v) and M.nnz < 2e6:
        return M @ v  # too small to share among threads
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
    prior: float = 1.0     # half-Normal scale for the standard deviation when sampling
    move: object = None    # how u changes when the block's effects are scaled; default: its own columns
    members: int = field(init=False)

    def __post_init__(self):
        self.members = self.R.shape[0]

    def direction(self, u, xp):
        if self.move is not None:
            return self.move(u)
        out = xp.zeros_like(u)
        out[self.cols] = u[self.cols]
        return out


class Model:
    """Columns are ordered: dense (shared) columns first, then the rest. `group` names the owner of each of the rest."""

    def __init__(self, X, wins, games, blocks, dense, group=None, weight=None):
        self.X, self.XT = X.tocsr().astype(float), X.T.tocsr().astype(float)
        self.k, self.n = np.asarray(wins, float), np.asarray(games, float)
        self.w = np.ones(len(self.k)) if weight is None else np.asarray(weight, float)
        self.blocks, self.dense = blocks, dense
        self.dim = X.shape[1]
        self._own(np.arange(self.dim - dense) if group is None else np.asarray(group))
        self.u, self.F = np.zeros(self.dim), None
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
        """Draws of u minus its centre: exact ones if the model was sampled, else from Normal(0, A^-1) by perturb and solve."""
        if getattr(self, "F", None) is not None:
            pick = np.linspace(0, self.F.shape[1] - 1, m).round().astype(int)
            return self.F[:, pick] - self.u[:, None]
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


    # --- exact sampling (the revision, decision D17)
    def sample(self, rng, burn=300, keep=600, thin_all=6, tol=1e-5, learn=True, start=True):
        """Draw from the exact posterior by Polya-Gamma data augmentation (Polson, Scott and Windle 2013).

        Given auxiliary weights, the coefficients are Normal and are drawn in one block by perturb and solve. Each
        learned standard deviation has a half-Normal prior (`prior`), and is updated twice, holding the effects and then
        holding the standardised effects, so that it mixes well whatever the data say (Yu and Meng 2011).
        Leaves `u` at the posterior mean, dense draws in `D`, and every `thin_all`-th full draw in `F`.
        """
        if start:
            self.mode()
        g = XP.random.default_rng(int(rng.integers(2**62)))
        X, XT = up(self.X), up(self.XT)
        k, n = up(self.w * self.k), up(self.w * self.n)
        b_, kap = n, k - n / 2
        shape = XP.maximum(b_, 1e-9)   # rows with weight zero carry nothing
        stack = sp.vstack([b.R for b in self.blocks]).tocsr()
        RA, RAT, size = up(stack), up(stack.T.tocsr()), np.array([b.members for b in self.blocks])
        cut = np.r_[0, np.cumsum(size)]
        per_sd = lambda: up(np.repeat([1 / b.sd for b in self.blocks], size))
        u, d = up(self.u), self.dense
        D, F, S, mean = [], [], [], 0
        ks = (XP.arange(1, 25) - .5)**2
        kfar = (np.arange(25, 4000) - .5)**2

        def refresh(eta):
            """A preconditioner at the expected weights and the current standard deviations."""
            e = np.abs(down(eta)) + 1e-9
            self.setup(down(b_) * np.tanh(e / 2) / (2 * e))

        eta = X @ u
        refresh(eta)
        self.steps_cg, best, last = [], 10**9, 0
        for it in range(burn + keep):
            # 1. weights: PG(n, eta) as a sum of gammas, with the mean of the tail
            c2 = eta**2 / (4 * np.pi**2)
            om = XP.zeros_like(eta)
            for q in ks.tolist():
                om += g.standard_gamma(shape) / (q + c2)
            om += b_ * float((1 / kfar).sum())
            om /= 2 * np.pi**2
            # 2. coefficients
            B = XT @ (kap + XP.sqrt(om) * g.standard_normal(len(om)))
            q = per_sd()
            B += RAT @ (q * g.standard_normal(len(q)))
            q2 = q * q

            def mult(v, om=om, q2=q2):
                return XT @ (om * (X @ v)) + RAT @ (q2 * (RA @ v))
            try:
                u, its = self._cg(mult, B, u, tol, maxiter=250)
            except RuntimeError:    # a spread has moved far from where the solver was built: rebuild it and solve again
                refresh(X @ u)
                best, last = 10**9, it
                u, its = self._cg(mult, B, u, tol, maxiter=3000)
            self.steps_cg.append(its)
            # 3. standard deviations
            if learn:
                eta = X @ u
                for i, b in enumerate(self.blocks):
                    if not b.learn:
                        continue
                    v = (RA @ u)[cut[i]:cut[i + 1]]
                    ss = float(v @ v)
                    s = grid_draw(lambda s: -b.members * np.log(s) - ss / (2 * s**2) - s**2 / (2 * b.prior**2), rng)
                    move = b.direction(u, XP)
                    x = X @ move
                    prec, lin = float((om * x * x).sum()), float(((kap - om * (eta - x)) * x).sum())
                    # effects scale with the new value: eta = rest + (s2 / s) x
                    s2 = grid_draw(lambda t: lin * (t / s) - prec * (t / s)**2 / 2 - t**2 / (2 * b.prior**2), rng)
                    u, eta, b.sd = u + (s2 / s - 1) * move, eta + (s2 / s - 1) * x, s2
            eta = X @ u
            best = min(best, its)
            if it in (10, 40, 100, burn) or (its > 1.7 * best + 10 and it - last > 20):
                best, last = 10**9, it  # a solver built for old values still gives right answers, only slower
                refresh(eta)
            if it >= burn:
                mean = mean + u / keep
                D.append(down(u[:d]))
                S.append([b.sd for b in self.blocks if b.learn])
                if (it - burn) % thin_all == 0:
                    F.append(down(u).astype(np.float32))
        self.u, self.D, self.F = down(mean), np.array(D).T, np.array(F).T
        self.S = {b.name: np.array(S)[:, i] for i, b in enumerate([b for b in self.blocks if b.learn])}
        if learn:
            for b in self.blocks:
                if b.learn:
                    b.sd = float(self.S[b.name].mean())
        self.rhat = {q: split_rhat(v) for q, v in self.S.items()} if learn else {}
        self.rhat["dense"] = float(max(split_rhat(v) for v in self.D)) if d else 1.0
        return self

    def _cg(self, mult, b, x, tol, maxiter=1000):
        r = b - mult(x)
        z = self.precond(r[:, None])[:, 0]
        p, rz, stop = z.copy(), r @ z, tol * float(XP.sqrt(b @ b))
        for it in range(maxiter):
            if (it % 4 == 0 or it < 8) and float(XP.sqrt(r @ r)) <= stop:
                return x, it
            Ap = mult(p)
            a = rz / (p @ Ap)
            x, r = x + a * p, r - a * Ap
            z = self.precond(r[:, None])[:, 0]
            new = r @ z
            p, rz = z + new / rz * p, new
        raise RuntimeError(f"conjugate gradients did not converge: {[(b.name, round(b.sd, 4)) for b in self.blocks]}, "
                           f"left {float(XP.sqrt(r @ r)) / stop:.1f} times the tolerance")


def grid_draw(logp, rng):
    """One draw of a positive number from an unnormalised log density: a fine grid around its peak."""
    lo, hi = np.log(1e-4), np.log(30)
    for _ in range(4):
        x = np.linspace(lo, hi, 120)
        f = logp(np.exp(x)) + x
        i = f.argmax()
        good = np.flatnonzero(f > f[i] - 14)
        lo, hi = x[max(good[0] - 1, 0)], x[min(good[-1] + 1, len(x) - 1)]
    p = np.exp(f - f.max())
    j = rng.choice(len(x), p=p / p.sum())
    return float(np.clip(np.exp(x[j] + (rng.random() - .5) * (x[1] - x[0])), 1e-4, 30))


def split_rhat(v):
    """Split R-hat of one chain cut into four."""
    n = len(v) // 4
    c = np.asarray(v[:4 * n]).reshape(4, n)
    w = c.var(1, ddof=1).mean()
    return float(np.sqrt((n - 1) / n + c.mean(1).var(ddof=1) / w)) if w > 0 else 1.0


def identity(cols, dim):
    k = cols.stop - cols.start
    return sp.csr_matrix((np.ones(k), (np.arange(k), np.arange(cols.start, cols.stop))), (k, dim))
