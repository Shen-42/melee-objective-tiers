"""An independent look at the headline: plain ridge logistic regression from scikit-learn, sharing no fitting code with the model.

Effects: player in each calendar year, character, and "not this player's most used character". Named first games of each set only.
Run with `python -m checks.simple_model` after `mot.claims`. Decides nothing."""
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression

from mot import data
from mot.common import CHARS, N, OUT

d = data.load()
g = d.games
use = (g.n == 0) & (g.c >= 0) & (g.d >= 0) & (g.c != g.d)
p, q, c, e, y, t = (np.asarray(x)[use] for x in (g.p, g.q, g.c, g.d, g.y, g.t))
year = (d.tday[t] - d.tday.min()) // 365
count = np.zeros((d.nplayers, N))
np.add.at(count, (np.r_[p, q], np.r_[c, e]), 1)
main, total = count.argmax(1), count.sum(1)
ok = (total[p] >= 20) & (total[q] >= 20)
p, q, c, e, y, year = (x[ok] for x in (p, q, c, e, y, year))
_, node = np.unique(np.r_[p * 100 + year, q * 100 + year], return_inverse=True)
m, r = len(p), np.arange(len(p))
P = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[r, r], node)), (m, node.max() + 1))
C = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)], (np.r_[r, r], np.r_[c, e])), (m, N))
off = sp.csr_matrix(((c != main[p]) * 1.0 - (e != main[q]) * 1.0)[:, None])
t = pd.read_csv(OUT / "ranks.csv").set_index("character").loc[CHARS]
x = pd.read_csv(OUT / "experts.csv").set_index("character").loc[CHARS]
ex = x.expert_rank
firm = t.firm_rank.to_numpy()
out = pd.DataFrame(index=CHARS)
for name, cols, scale in (("no player effect", [C], 1), ("players", [P * 2.0, C * 5], 1), ("players + off-main", [P * 2.0, C * 5, off * 5], 1)):
    f = LogisticRegression( fit_intercept=False, max_iter=2000).fit(sp.hstack(cols).tocsr(), y)
    b = f.coef_[0]
    at = cols[0].shape[1] if len(cols) > 1 else 0
    s = b[at:at + N]
    out[name] = (-s).argsort().argsort() + 1
    print(f"{name}: with headline log-odds {spearmanr(s, t.log_odds)[0]:.3f} (firm ranks {spearmanr(s[firm], t.log_odds[firm])[0]:.3f}), with headline strength {spearmanr(s, t.strength)[0]:.3f}, with experts {spearmanr(-s, ex)[0]:.3f}")
print("headline strength with experts", round(spearmanr(t['rank'], ex)[0], 3), "| AI", {k: round(spearmanr(v, ex)[0], 3) for k, v in pd.read_csv(OUT / 'ai_ranks.csv').set_index('character').loc[CHARS].items()})
out["headline"], out["experts"] = t["rank"], ex.round(1)
print(m, "games\n", out.sort_values("headline").to_string())
out.sort_values("headline").to_csv(OUT / "simple_model.csv", index_label="character")
