"""The average of six experts' 2025-26 lists, plain and adjusted for their own mains (design section 8.2)."""
import json

import numpy as np
import pandas as pd

from .common import CHARS, DATA, IDX, N, OUT

LISTS = dict(hbox_2025="Hungrybox", hbox_2026_may="Hungrybox", hbox_2026_nov="Hungrybox", zain_2025="Zain", zain_2026="Zain",
             moky_2025="moky", mango_2026="Mang0", amsa_2026="aMSa", smashpapi_2026="Smash Papi")
MAINS = {"Hungrybox": ["Jigglypuff"], "Zain": ["Marth"], "moky": ["Fox"], "Mang0": ["Falco", "Fox"], "aMSa": ["Yoshi"], "Smash Papi": ["Bowser"]}


def positions():
    """list x character: places 1 to 26."""
    e = pd.read_csv(DATA / "expert_lists.csv").sort_values(["list_id", "tier_order", "position_in_tier"])
    out = {}
    for k, t in e.groupby("list_id"):
        assert len(t) == N and set(t.character) == set(CHARS), k
        x = np.zeros(N)
        x[[IDX[c] for c in t.character]] = np.arange(1, N + 1)
        out[k] = x
    return out


def main():
    P = positions()
    people = sorted(set(LISTS.values()))
    Y = np.stack([np.mean([P[k] for k, v in LISTS.items() if v == p], 0) for p in people])
    W = np.ones_like(Y)
    m = people.index("Mang0")
    W[m, P["mango_2026"] >= 16] = .5            # said to be rushed
    own = np.array([[c in MAINS.get(p, []) for c in CHARS] for p in people], float)
    plain = np.average(Y, 0, W)
    # position[v, c] = q[c] + own * main + noise, by weighted least squares
    y = Y.ravel()
    X = np.c_[np.tile(np.eye(N), (len(people), 1)), own.ravel()]
    w = W.ravel()
    A = X.T @ (X * w[:, None])
    b = np.linalg.solve(A, X.T @ (w * y))
    r = y - X @ b
    # Six people, so read this interval as rough.
    s2 = (w * r**2).sum() / (len(y) - N - 1)
    se = float(np.sqrt(s2 * np.linalg.inv(A)[-1, -1]))
    no = [i for i, p in enumerate(people) if p != "Smash Papi"]
    t = pd.DataFrame(dict(character=CHARS, average_position=plain.round(2), adjusted_position=b[:N].round(2),
                          without_smash_papi=np.average(Y[no], 0, W[no]).round(2), best=Y.min(0), worst=Y.max(0)))
    t.insert(1, "expert_rank", t.average_position.rank(method="average"))
    t.sort_values("average_position").to_csv(OUT / "experts.csv", index=False)
    h = [k for k in P if k.startswith("hbox")]
    e = pd.read_csv(DATA / "expert_lists.csv")
    h.sort(key=lambda k: e[e.list_id == k].date.iloc[0])
    H = np.stack([P[k] for k in h])
    change = np.abs(np.diff(H, axis=0))
    gap = [float(np.abs(Y[i] - Y[j]).mean()) for i in range(len(Y)) for j in range(i)]
    out = dict(experts=people, own=float(b[-1]), own_interval=[float(b[-1] - 1.96 * se), float(b[-1] + 1.96 * se)],
               hungrybox=dict(lists=h, mean_move_between_lists=change.mean(1).round(2).tolist(),
                              range_by_character={c: [int(H[:, i].min()), int(H[:, i].max())] for i, c in enumerate(CHARS)}),
               mean_gap_between_two_experts=float(np.mean(gap)))
    (OUT / "experts.json").write_text(json.dumps(out, indent=1))
    print(t.sort_values("average_position").to_string(index=False))
    print(out["own"], out["own_interval"], out["mean_gap_between_two_experts"])


if __name__ == "__main__":
    main()
