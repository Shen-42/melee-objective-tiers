"""How ranks and uncertainty change as parts are added to the model (H1 to H6), from the fits of `mot.steps` (games before July 2023).

Run with `python -m checks.step_moves`. Writes out/step_moves.csv. Ranks are of the log-odds effect of each character."""
import pickle

import numpy as np
import pandas as pd

from mot.common import CACHE, CHARS, OUT

rows, ranks, before = [], {}, None
for name in ("H1", "H2", "H3", "H4", "H5", "H6"):
    x = pickle.loads((CACHE / f"step1_{name}.pkl").read_bytes())
    s = x["at"]["char"]
    u, D = x["u"][s], x["draws"][s]
    if abs(D.mean(1)).max() < .5 * abs(u).max():   # stored as distances from the mean
        D = D + u[:, None]
    u, D = u - u.mean(), D - D.mean(0)
    r = (-u).argsort().argsort() + 1
    lo, hi = np.percentile((-D).argsort(0).argsort(0) + 1, [2.5, 97.5], axis=1)
    row = dict(step=name, mean_rank_interval_width=(hi - lo).mean().round(1), mean_sd=D.std(1).mean().round(3))
    if before is not None:
        m = np.abs(r - before)
        row |= dict(mean_move=m.mean().round(2), largest_move=int(m.max()), who=CHARS[int(m.argmax())])
    rows.append(row)
    ranks[name], before = r, r
t = pd.DataFrame(rows)
t.to_csv(OUT / "step_moves.csv", index=False)
print(t.to_string(index=False))
pd.DataFrame(ranks, CHARS).to_csv(OUT / "step_ranks.csv", index_label="character")
