"""Side check outside the claim rule (design section 4): the online games published by Codsi and Vetta, by a plain ridge model.

Run with `python -m checks.codsi` after `mot.claims`. The file stays outside the repo; only the 26 ranks are written.
Character numbers are the game's own. Games ended by quitting are left out, since the recorded winner is unclear."""
import numpy as np
import pandas as pd
import scipy.sparse as sp
from scipy.stats import spearmanr
from sklearn.linear_model import LogisticRegression

from mot.common import CHARS, DOWN, N, OUT

IDS = ["Captain Falcon", "Donkey Kong", "Fox", "Mr. Game & Watch", "Kirby", "Bowser", "Link", "Luigi", "Mario", "Marth", "Mewtwo", "Ness", "Peach", "Pikachu",
       "Ice Climbers", "Jigglypuff", "Samus", "Yoshi", "Zelda", "Sheik", "Falco", "Young Link", "Dr. Mario", "Roy", "Pichu", "Ganondorf"]
g = pd.read_csv(DOWN / "repos/MeleeMetagame/slippiStat2.csv")
quits = g.lraStart.astype(str).str.lower() == "true"
g = g[~quits & g.win.isin([1, 2]) & g.p1Character.between(0, 25) & g.p2Character.between(0, 25)].drop_duplicates()
to = np.array([CHARS.index(x) for x in IDS])
c, e = to[g.p1Character.astype(int)], to[g.p2Character.astype(int)]
code, inv = np.unique(np.r_[g.p1Code, g.p2Code].astype(str), return_inverse=True)
p, q = inv[:len(g)], inv[len(g):]
n = np.bincount(inv)
ok = (n[p] >= 20) & (n[q] >= 20) & (c != e) & (p != q)
p, q, c, e, y = p[ok], q[ok], c[ok], e[ok], (g.win.to_numpy() == 1)[ok]
count = np.zeros((len(code), N))
np.add.at(count, (np.r_[p, q], np.r_[c, e]), 1)
main, m, r = count.argmax(1), len(p), np.arange(len(p))
P = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)] * 2, (np.r_[r, r], np.r_[p, q])), (m, len(code)))
C = sp.csr_matrix((np.r_[np.ones(m), -np.ones(m)] * 5, (np.r_[r, r], np.r_[c, e])), (m, N))
O = sp.csr_matrix(((c != main[p]) * 5.0 - (e != main[q]) * 5.0)[:, None])
s = LogisticRegression(fit_intercept=False, max_iter=2000).fit(sp.hstack([P, C, O]).tocsr(), y).coef_[0][len(code):len(code) + N]
t = pd.read_csv(OUT / "ranks.csv").set_index("character").loc[CHARS]
ex = pd.read_csv(OUT / "experts.csv").set_index("character").loc[CHARS].expert_rank
u = pd.DataFrame(dict(character=CHARS, rank_codsi=(-s).argsort().argsort() + 1, headline=t["rank"].to_numpy(), games=count.sum(0).astype(int),
                      switchers=((count >= 10) & (((count >= 10).sum(1) >= 2)[:, None])).sum(0)))
u.sort_values("rank_codsi").to_csv(OUT / "codsi.csv", index=False)
print(m, "games,", len(np.unique(np.r_[p, q])), "players; quits left out:", int(quits.sum()))
print("with the headline", round(spearmanr(-s, t["rank"])[0], 3), "firm ranks", round(spearmanr(-s[t.firm_rank], t["rank"][t.firm_rank])[0], 3), "with experts", round(spearmanr(-s, ex)[0], 3))
print(u.sort_values("rank_codsi").to_string(index=False))
