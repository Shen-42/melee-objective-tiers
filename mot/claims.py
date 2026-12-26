"""Ranks, intervals, "A is above B" and tiers (design section 10), from the saved fits.

    python -m mot.claims [ai]      writes out/ranks.csv, out/pairs.csv, out/checks.csv, out/matchups.csv, out/claims.json
"""
import json
import sys

import numpy as np
import pandas as pd
from scipy.stats import norm, spearmanr

from . import data
from .common import CACHE, CHARS, IDX, N, OUT
from .final import BOOT, END, START, at_level, levels, read
from .human import ratings, strength

SURE, SHARE = .95, .90


def tier_list(order, firm, above):
    """order: characters from best to worst. above[a, b]: "a is above b" holds. Returns the tiers and the unplaced."""
    tiers = []
    for c in (x for x in order if firm[x]):
        if tiers and not above[tiers[-1][0], c]:
            tiers[-1].append(c)
        else:
            tiers.append([c])
    return tiers, [x for x in order if not firm[x]]


def rank(x):
    """1 is best. x: characters x draws."""
    return N - np.argsort(np.argsort(x, axis=0), axis=0)


def decide(mean, sd, checks, firm):
    """above[a, b] and the parts of the rule. checks: list of (name, strengths, kind), kind 'veto' or 'other'."""
    diff = mean[:, None] - mean[None, :]
    p = norm.cdf(np.divide(diff, sd, out=np.zeros_like(diff), where=sd > 0))
    ahead = {n: x[:, None] > x[None, :] for n, x, _ in checks}
    veto = [ahead[n] for n, _, k in checks if k == "veto"]
    other = [ahead[n] for n, _, k in checks if k == "other"]
    v = np.all(veto, 0) if veto else np.ones((N, N), bool)
    o = np.mean(other, 0) if other else np.ones((N, N))
    return dict(p=p, veto=v, other=o, above=(p >= SURE) & v & (o >= SHARE) & firm[:, None] & firm[None, :], ahead=ahead)


def factor():
    """The simulation factor: the largest over all small and large worlds, for the final form."""
    f = OUT / "worlds_second.csv"
    t = pd.read_csv(f if f.exists() else OUT / "worlds_first.csv")
    return float(max(1, t[t.fit == "game1"].factor.max()))


def supported():
    """Tier lines need worlds A, B, C, D, F and G to pass, after a revision if there was one. For D, game 1 may stand in."""
    f = OUT / "worlds_second.csv"
    t = pd.read_csv(f if f.exists() else OUT / "worlds_first.csv")
    ok = t[t.fit.isin(["final", "game1"])].groupby(["size", "world", "fit"]).result.first().unstack() == "pass"
    is_d = ok.index.get_level_values("world") == "D"
    if "game1" in ok and ok.game1.notna().all():   # the headline uses game 1, so every world is judged on it too
        return bool(ok.game1.all() and ok.final[~is_d].all())
    return bool(np.where(is_d, ok.game1, ok.final).all())


def others(w8):
    equal, eight = np.full(N, 1 / N), np.zeros(N)
    eight[np.argsort(-w8)[:8]] = 1 / 8
    return equal, eight


def main(ai=False):
    d = data.load()
    R = ratings(d, data.half(data.day(2023, 7)))
    w, info = data.mix(d, START, END)
    z = read("draws")
    L = levels(d, R)
    at, mode = z["at"], z["u"]
    S = lambda u, a=at, w=w, level=0.0, wob=False, s=None: strength(u, a, w, level, wob, s)[1]
    k = factor()
    mean = S(mode)[:, 0]
    s0 = strength(mode, at, w)[0][:, 0]
    draws = S(mode[:, None] + z["draws"])
    boots = np.stack([S(read(f"boot_{i}"))[:, 0] for i in range(BOOT)], 1)
    checks = []
    for f in sorted((CACHE / "final").glob("check_*.pkl")):
        x = read(f.stem)
        name = f.stem[6:].replace("_", " ")
        if name.startswith("Zelda"):
            zelda = S(x["u"], x["at"])[:, 0]
            continue
        checks.append((name, S(x["u"], x["at"])[:, 0], "veto" if name[0] == "V" else "other"))
    has_matchups = "matchup" in at
    equal, eight = others(w)
    if has_matchups:
        checks += [("O9 equal mix", S(mode, w=equal)[:, 0], "other"), ("O10 top-eight mix", S(mode, w=eight)[:, 0], "other")]
    checks.append(("O13 other wobbling rule", S(mode, wob=True)[:, 0], "other"))
    human = dict(mean=mean.copy(), draws=draws)
    if ai:
        a = np.load(CACHE / "ai_combined.npz")
        draws = np.stack([strength(mode, at, w, s=x[:, None])[1][:, 0] for x in a["s"]], 1)
        mean = draws.mean(1)
        checks = [(n, np.stack([strength(mode, at, w, s=x[:, None])[1][:, 0] for x in a["check " + n]], 1).mean(1) if "check " + n in a else x, q)
                  for n, x, q in checks]
        checks.append(("O15 without AI", human["mean"], "other"))
        for n in ("O16 AI bias halved", "O17 AI bias doubled"):
            checks.append((n, np.stack([strength(mode, at, w, s=x[:, None])[1][:, 0] for x in a[n]], 1).mean(1), "other"))

    def spread(x):
        return (x[:, None] - x[None, :]).std(-1, ddof=1)
    post, boot = spread(draws), spread(boots)
    # With AI, the human input already carries the larger spread and the simulation factor.
    sd = post if ai else np.maximum(post, boot) * k

    # Labels
    sw = pd.read_csv(OUT / "switchers.csv").set_index("character").loc[CHARS]
    games, people = at_level(d, R, L["q64"])
    games8, people8 = at_level(d, R, L["q8"])
    extra, extra8 = (games < 200) | (people < 5), (games8 < 200) | (people8 < 5)
    r0 = rank(mean[:, None])[:, 0]
    zmoved = int(abs(rank(zelda[:, None])[IDX["Zelda"], 0] - r0[IDX["Zelda"]]))
    identified = sw.identified.to_numpy().copy()
    if zmoved >= 3:
        identified[IDX["Zelda"]] = False
    firm = identified & ~extra
    rule = decide(mean, sd, checks, firm)
    order = np.argsort(-mean)
    tiers, unplaced = tier_list(order, firm, rule["above"])

    # Rank intervals: draws spread out until every character's own spread matches the larger, scaled one.
    own = np.sqrt((sd**2).sum(1) / (2 * (N - 1)))
    raw = np.sqrt((post**2).sum(1) / (2 * (N - 1)))
    wide = mean[:, None] + (draws - draws.mean(1, keepdims=True)) * (own / raw)[:, None]
    lo, hi = np.percentile(rank(wide), [2.5, 97.5], axis=1, method="nearest")
    ranks_in = np.stack([rank(x[:, None])[:, 0] for _, x, _ in checks])
    s8 = S(mode, level=L["r8"])[:, 0]
    tier_of = {c: i + 1 for i, t in enumerate(tiers) for c in t}
    out = pd.DataFrame(dict(
        rank=r0, character=CHARS, unsupported_tier=[tier_of.get(c, "") for c in range(N)], strength=mean.round(4), log_odds=(s0 - s0.mean()).round(3),
        rank_low=lo.astype(int), rank_high=hi.astype(int), rank_best_in_checks=ranks_in.min(0), rank_worst_in_checks=ranks_in.max(0),
        firm_rank=firm, identified=identified, extrapolated_top64=extra, carried_over_from_online=sw.carried_over_from_online.to_numpy(),
        rank_top8_level=rank(s8[:, None])[:, 0], extrapolated_top8=extra8, switchers=sw.switchers.to_numpy(), games_at_level=games,
        players_at_level=people, rank_without_ai=rank(human["mean"][:, None])[:, 0], mix_share=w.round(4)))
    out.sort_values("rank").to_csv(OUT / "ranks.csv", index=False)
    pd.DataFrame([dict(a=CHARS[a], b=CHARS[b], probability=round(rule["p"][a, b], 4), veto_checks=bool(rule["veto"][a, b]),
                       other_checks=round(float(rule["other"][a, b]), 3), above=bool(rule["above"][a, b]))
                  for i, a in enumerate(order) for b in order[i + 1:]]).to_csv(OUT / "pairs.csv", index=False)
    pd.DataFrame([dict(check=n, kind=q, rank_correlation=round(spearmanr(x, mean)[0], 3), firm_rank_correlation=round(spearmanr(x[firm], mean[firm])[0], 3),
                       largest_move=int(np.abs(rank(x[:, None])[:, 0] - r0).max()), who=CHARS[int(np.abs(rank(x[:, None])[:, 0] - r0).argmax())],
                       **{c: int(v) for c, v in zip(CHARS, rank(x[:, None])[:, 0])}) for n, x, q in checks]).to_csv(OUT / "checks.csv", index=False)
    pd.DataFrame(strength(mode, at, w)[2][:, :, 0].round(4), CHARS, CHARS).to_csv(OUT / "matchups.csv")
    f = np.flatnonzero(firm)
    pairs = [(a, b) for i, a in enumerate(f) for b in f[i + 1:]]
    ordered = np.mean([rule["above"][a, b] or rule["above"][b, a] for a, b in pairs]) if pairs else 0
    fixed = next(x for n, x, _ in checks if n.startswith("V1"))
    names = [n for n, _, _ in checks]
    summary = dict(factor=k, mix=info, levels=L, firm=int(firm.sum()), not_identified=[CHARS[c] for c in range(N) if not identified[c]],
                   extrapolated=[CHARS[c] for c in range(N) if extra[c]], zelda_moves=zmoved, pairs_firm=len(pairs), pairs_ordered=float(ordered),
                   fixed_effects_correlation=float(spearmanr(fixed[firm], mean[firm])[0]), checks=len(names), ai=ai,
                   tiers_supported=supported(), tiers=[[CHARS[c] for c in t] for t in tiers], unplaced=[CHARS[c] for c in unplaced], sds=z["sds"], games=z["games"],
                   players=z["players"], dropped_players=z["dropped"], rows=z["rows"],
                   equal_neighbours=[[CHARS[a], CHARS[b]] for a, b in zip(order, order[1:]) if not rule["above"][a, b]],
                   blockers={CHARS[a] + " > " + CHARS[b]: [n for n, _, q in checks if q == "veto" and not rule["ahead"][n][a, b]]
                             for a, b in zip(order, order[1:]) if firm[a] and firm[b]})
    (OUT / "claims.json").write_text(json.dumps(summary, indent=1, default=float))
    print(out.sort_values("rank").to_string(index=False))
    print(json.dumps({a: summary[a] for a in ("factor", "firm", "pairs_ordered", "fixed_effects_correlation", "tiers", "unplaced")}, default=float))


if __name__ == "__main__":
    main("ai" in sys.argv[1:])
