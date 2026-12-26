"""What the self-play results say, and whether they help (design section 7.2).

    y[agent, c] = a[agent] + b * s[c] + d[agent] * logpop[c] + e * trained[agent, c] + r[agent, c]

y comes from each agent's games through the first project's Bayesian model. r is leftover bias with a learned size
per agent; the two Faynt agents' biases may be correlated. s comes from the human model as differences from the mean.
"""
import json
import pickle
import sys

import numpy as np
import pandas as pd

from . import selfplay
from .common import CACHE, CHARS, DATA, IDX, N, OUT, seed

STAGES = ["Final Destination", "Battlefield", "Pokemon Stadium", "Dream Land", "Fountain of Dreams", "Yoshi's Story"]
TRAINED = ["Fox", "Falco", "Marth", "Sheik", "Jigglypuff", "Captain Falcon", "Peach", "Dr. Mario", "Ice Climbers", "Yoshi", "Samus",
           "Donkey Kong", "Luigi", "Ganondorf", "Mario", "Link", "Young Link", "Ness"]   # from the model file's own settings
FILES = dict(arena="ai_arena_games.csv", expert="ai_expert_games.csv", slippi="ai_slippi_games.csv")


def strengths(agent):
    """Posterior mean and covariance of an agent's centred strengths, in log-odds."""
    g = pd.read_csv(DATA / FILES[agent])
    f = CACHE / f"ai_{agent}_{len(g)}.pkl"
    if f.exists():
        return pickle.loads(f.read_bytes())
    ties = g.winner.isna() | (g.winner == 0)
    y = np.where(ties, .5, (g.winner == 1) * 1.0)
    K, G = selfplay.counts(g.p1.map(IDX), g.p2.map(IDX), g.stage.map({s: i for i, s in enumerate(STAGES)}), y)
    for draws in (1200, 3600, 10800):   # longer chains until R-hat is under 1.01
        z, info = selfplay.fit(K, G, draws=draws, seed=seed(f"ai {agent}") % 2**32)
        print(agent, len(g), "games,", draws, "draws, R-hat", round(info["rhat"], 4), flush=True)
        if info["rhat"] < 1.01:
            break
    x = z[:, :, selfplay.iT].reshape(-1, N)
    x = x - x.mean(1, keepdims=True)
    out = dict(mean=x.mean(0), cov=np.cov(x.T), rhat=info["rhat"], games=len(g))
    f.write_bytes(pickle.dumps(out))
    return out


def logpop():
    p = pd.read_csv(DATA / "popularity.csv").set_index("character").player_slots
    x = np.log(p[CHARS].to_numpy(float))
    return x - x.mean()


def contrasts(n):
    """n-1 orthonormal directions that add up to zero."""
    return np.linalg.svd(np.eye(n) - 1 / n)[0][:, :n - 1].T


def combine(mean, cov, agents, name, hide=None, spread=1.0, no_pop=False, samples=1000, chains=4):
    """Draws of s given the human estimate (mean, cov) and the agents' strengths.

    hide: a character whose human estimate is not used. spread scales the learned size of the agents' bias.
    """
    import jax
    import jax.numpy as jnp
    import numpyro
    import numpyro.distributions as dist
    from numpyro.infer import MCMC, NUTS
    numpyro.set_host_device_count(chains)
    known = np.array([c for c in range(N) if c != hide])
    B = contrasts(len(known))
    hm, hv = B @ mean[known], B @ cov[np.ix_(known, known)] @ B.T
    pop, trained = logpop(), np.array([c in TRAINED for c in CHARS]) * 1.0
    use = {a: np.array([c for c in range(N) if not (a == "arena" and c == IDX["Fox"])]) for a in agents}
    C = {a: contrasts(len(use[a])) for a in agents}
    faynt = [a for a in agents if a != "slippi"]
    groups = ([faynt] if faynt else []) + ([["slippi"]] if "slippi" in agents else [])
    scale = float(np.std(mean[known])) + .1
    Lh = np.linalg.cholesky(hv + 1e-9 * np.eye(len(hv)))

    def model():
        z = numpyro.sample("z", dist.Normal(0, 1).expand([len(hm)]).to_event(1))
        s = jnp.zeros(N).at[known].set(B.T @ (hm + Lh @ z))
        if hide is not None:
            s = s.at[hide].set(scale * numpyro.sample("hidden", dist.Normal(0, 1)))
        s = numpyro.deterministic("s", s - s.mean())
        b = numpyro.sample("b", dist.Normal(1, .5))
        rho = numpyro.sample("rho", dist.Uniform(-1, 1)) if len(faynt) == 2 else 0.0
        mu, tau = {}, {}
        for a in agents:
            d = 0.0 if no_pop else numpyro.sample(f"d_{a}", dist.Normal(0, .3))
            m = b * s + d * pop
            if a == "slippi":
                m = m + numpyro.sample("e", dist.Normal(0, 1)) * trained
            tau[a] = numpyro.sample(f"tau_{a}", dist.HalfNormal(.5)) * spread
            mu[a] = C[a] @ m[use[a]]
        for g in groups:
            V = [[tau[p] * tau[q] * (1.0 if p == q else rho) * (C[p] @ (use[p][:, None] == use[q][None]) @ C[q].T)
                  + (C[p] @ agents[p]["cov"][np.ix_(use[p], use[p])] @ C[p].T if p == q else 0) for q in g] for p in g]
            V = jnp.block(V)
            y = np.concatenate([C[p] @ agents[p]["mean"][use[p]] for p in g])
            numpyro.sample("y_" + g[0], dist.MultivariateNormal(jnp.concatenate([mu[p] for p in g]), V + 1e-6 * jnp.eye(len(y))), obs=y)

    m = MCMC(NUTS(model, target_accept_prob=.9), num_warmup=800, num_samples=samples, num_chains=chains, chain_method="vectorized", progress_bar=False)
    m.run(jax.random.PRNGKey(seed(f"combine {name} {hide}") % 2**31))
    x = {k: np.asarray(v) for k, v in m.get_samples(group_by_chain=True).items()}
    rhat = max(float(np.max(numpyro.diagnostics.split_gelman_rubin(v))) for k, v in x.items() if k != "s")
    return {k: v.reshape(-1, *v.shape[2:]) for k, v in x.items()}, rhat


def useful(mean, cov, agents, characters):
    """H7: hide each identified character's human estimate and predict it, from AI and from popularity alone."""
    pop, rows = logpop(), []
    for c in characters:
        others = np.array([k for k in range(N) if k != c])
        truth = mean[c] - mean[others].mean()
        x, rhat = combine(mean, cov, agents, "hide", hide=c)
        s = x["s"].mean(0)
        ai = s[c] - s[others].mean()
        A = np.c_[np.ones(len(others)), pop[others]]
        w = 1 / (np.diag(cov)[others] + np.var(mean))
        beta = np.linalg.solve(A.T @ (A * w[:, None]), A.T @ (w * mean[others]))
        rows.append(dict(character=CHARS[c], error_ai=(ai - truth)**2, error_pop=(beta @ [1, pop[c]] - mean[others].mean() - truth)**2, rhat=rhat))
    t = pd.DataFrame(rows)
    diff = (t.error_ai - t.error_pop).to_numpy()
    b = np.random.default_rng(seed("H7")).choice(diff, (10000, len(diff))).mean(1)
    lo, hi = np.percentile(b, [2.5, 97.5])
    return t, dict(mse_ai=t.error_ai.mean(), mse_pop=t.error_pop.mean(), change=diff.mean(), low=lo, high=hi, keep=bool(diff.mean() < 0 and hi < 0),
                   worst_rhat=t.rhat.max(), characters=len(t))


def world_e(cov, repeats=20, which="first"):
    """World E: agents with bias of standard deviation 0.5. Does the combined interval still cover the truth?"""
    out = []
    for r in range(repeats):
        rng = np.random.default_rng(seed(f"world {which} E {r}"))
        truth = rng.normal(0, .4, N)
        truth -= truth.mean()
        mean = rng.multivariate_normal(truth, cov)
        agents = {}
        shared = rng.normal(0, .5, N)
        for a in ("arena", "expert", "slippi"):
            V = np.eye(N) * .1**2
            bias = np.sqrt(.5) * shared + np.sqrt(.5) * rng.normal(0, .5, N) if a != "slippi" else rng.normal(0, .5, N)
            agents[a] = dict(mean=rng.multivariate_normal(truth + bias, V), cov=V)
        x, rhat = combine(mean, cov, agents, f"E{r}", samples=500)
        s = x["s"]
        lo, hi = np.percentile(s, [2.5, 97.5], 0)
        out.append(dict(rep=r, coverage=((truth >= lo) & (truth <= hi)).mean(), human_only=(np.abs(mean - truth) <= 1.96 * np.sqrt(np.diag(cov))).mean(),
                        error=np.abs(s.mean(0) - truth).mean(), error_human=np.abs(mean - truth).mean(), rhat=rhat))
    t = pd.DataFrame(out)
    print(t.mean().round(3).to_dict(), "pass" if t.coverage.mean() >= .90 else "FAIL")
    t.round(4).to_csv(OUT / f"world_e_{which}.csv", index=False)
    return t


def first_world_e(cov):
    f = CACHE / "world_e_first.csv"   # kept in the cache, so a rebuild with an empty cache runs it again
    if not f.exists():
        world_e(cov).to_csv(f, index=False)
    return pd.read_csv(f)


def human():
    """Centred offline strengths from the final model, with the larger of posterior and bootstrap spread, times the factor."""
    from .claims import factor
    from .final import BOOT, read
    z = read("draws")
    c = z["at"]["char"]
    centre = lambda x: x - x.mean(0)
    s, post = centre(z["u"][c]), centre(z["draws"][c])
    boot = centre(np.stack([read(f"boot_{i}")[c] for i in range(BOOT)], 1))
    a, b = np.cov(post), np.cov(boot)
    size = np.sqrt(np.maximum(np.diag(b) / np.diag(a), 1)) * factor()
    return s, a * size[:, None] * size[None]


def main():
    """Prints errors only (design section 5.3). `python -m mot.ai agents` lists the ranks, after the decision is committed."""
    agents = {a: strengths(a) for a in FILES if (DATA / FILES[a]).exists()}
    mean, cov = human()
    e = first_world_e(cov)
    sw = pd.read_csv(OUT / "switchers.csv").set_index("character").loc[CHARS]
    t, h7 = useful(mean, cov, agents, np.flatnonzero(sw.identified.to_numpy()))
    x, rhat = combine(mean, cov, agents, "final")
    q = lambda v: [float(v.mean()), *np.percentile(v, [2.5, 97.5]).tolist()]
    h7 |= dict(agents={a: dict(games=v["games"], rhat=float(v["rhat"])) for a, v in agents.items()}, world_e=float(e.coverage.mean()),
               world_e_passed=bool(e.coverage.mean() >= .90), rhat=rhat,
               popularity={a: q(x[f"d_{a}"]) for a in agents}, bias_size={a: q(x[f"tau_{a}"]) for a in agents}, b=q(x["b"]))
    h7["used"] = bool(h7["keep"] and h7["world_e_passed"])
    s = x["s"].mean(0)
    move = lambda y: float(np.abs(np.argsort(np.argsort(-y)) - np.argsort(np.argsort(-s))).max())
    vary = {"bias halved": dict(spread=.5), "bias doubled": dict(spread=2.0), "no popularity term": dict(no_pop=True)}
    h7["varied"] = {n: move(combine(mean, cov, agents, n, **k)[0]["s"].mean(0)) for n, k in vary.items()}
    h7["varied"] |= {f"without {a}": move(combine(mean, cov, {b: v for b, v in agents.items() if b != a}, f"no {a}")[0]["s"].mean(0)) for a in agents if len(agents) > 1}
    (OUT / "ai.json").write_text(json.dumps(h7, indent=1))
    print(json.dumps({k: v for k, v in h7.items() if k != "varied"}, indent=1))
    if h7["used"]:
        from .final import read
        z = read("draws")["at"]["char"]
        out = dict(s=x["s"][::10])
        for n, k in (("O16 AI bias halved", .5), ("O17 AI bias doubled", 2.0)):
            out[n] = combine(mean, cov, agents, n, spread=k)[0]["s"][::10]
        for g in sorted((CACHE / "final").glob("check_*.pkl")):
            u = pickle.loads(g.read_bytes())
            c = u["u"][u["at"]["char"]] if "char" in u["at"] else u["u"][z]
            n = g.stem[6:].replace("_", " ")
            out["check " + n] = combine(c - c.mean(), cov, agents, n)[0]["s"][::10]
        np.savez(CACHE / "ai_combined.npz", **out)


def show_agents():
    names = dict(arena="Faynt Arena", expert="Faynt Expert", slippi="slippi-ai")
    t = pd.DataFrame({"character": CHARS} | {names[a]: pd.Series(-strengths(a)["mean"]).rank().astype(int) for a in FILES if (DATA / FILES[a]).exists()})
    t.to_csv(OUT / "ai_ranks.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    show_agents() if "agents" in sys.argv else main()
