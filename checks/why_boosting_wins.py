"""Where the final model loses to gradient boosting and to players alone, on the one-time test. Diagnosis only.
Run with `python -m checks.why_boosting_wins` after `mot.predict`."""
import pickle

import numpy as np

from mot import data
from mot.common import CACHE, OUT
from mot.human import ratings
from mot.predict import CUT, scores, slope  # noqa: F401
from mot.steps import interval

d = data.load()
get = lambda n: pickle.loads((CACHE / f"predict_{n}.pkl").read_bytes())
r = get("final")
P = {"final": r.prob, "players only": get("players"), "boosting": get("boosting"), "no characters": get("no_characters").prob, "H1": get("H1").prob}
g, day = d.games, d.tday[d.games.t]
use = data.used(d) & (day < CUT)
n = np.bincount(g.p[use], minlength=d.nplayers) + np.bincount(g.q[use], minlength=d.nplayers)
sets = np.bincount(np.r_[d.sets.p[d.tday[d.sets.t] < CUT], d.sets.q[d.tday[d.sets.t] < CUT]], minlength=d.nplayers)
low = np.minimum(n[r.p], n[r.q])
R = ratings(d, data.half(data.day(2023, 7)))
groups = {"all games": low >= 0, "both players in the final model": low >= 20, "both with 100+ first games": low >= 100, "a player it dropped": low < 20,
          "a player with no named game": low == 0}
out = []
for name, m in groups.items():
    row = f"{name:32s} {int(r.n[m].sum()):6d} games"
    for k, p in P.items():
        s = scores(p, r, m)
        row += f" | {k} {s['logloss']:.4f} (slope {s['slope']:.2f})"
    out.append(row)
q = lambda p: -(r.k * np.log(np.clip(p, 1e-9, 1)) + (r.n - r.k) * np.log(np.clip(1 - p, 1e-9, 1)))
m = low >= 20
for k in ("players only", "boosting", "no characters"):
    out.append(f"{k} minus final where the final model knows both: {[round(x, 4) for x in interval(d, r, q(P[k]) - q(P['final']), 'why', mask=m)]}")
print("\n".join(out))
(OUT / "why_boosting_wins.txt").write_text("\n".join(out) + "\n")
