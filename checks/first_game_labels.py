"""What the firm-rank tests would say on the headline's own data, the first game of each set. For information (decision D28).

Run with `python -m checks.first_game_labels`. Also counts how much of the data is offline."""
import json

import numpy as np
import pandas as pd

from mot import data
from mot.common import CHARS, OUT
from mot.final import levels
from mot.human import ratings
from mot.switchers import table, tests

d = data.load()
g, h, use = d.games, d.thalf[d.games.t], data.used(d)
R = ratings(d, data.half(data.day(2023, 7)))
mark = levels(d, R)["q64"]
top = use & (h > 0) & ((R.of(g.p, h) + R.of(g.q, h)) / 2 >= mark)
off = ~d.tonline[g.t]
a = tests(table(d, use))
n = np.bincount(np.r_[g.c[top], g.d[top]], minlength=len(CHARS))
n_off = np.bincount(np.r_[g.c[top & off], g.d[top & off]], minlength=len(CHARS))
people = (table(d, top) > 0).sum(0)
o = tests(table(d, use & off))
t = pd.DataFrame(dict(character=CHARS, identified=a.identified, top3_share=a.top3.round(3), games_at_level=n, players_at_level=people,
                      firm_on_first_games=a.identified & (n >= 200) & (people >= 5), offline_games_at_level=n_off, identified_offline=o.identified))
t["firm_now"] = pd.read_csv(OUT / "switchers.csv").set_index("character").firm_rank.reindex(CHARS).to_numpy()
t.to_csv(OUT / "first_game_labels.csv", index=False)
count = table(d, use).sum(1)
kept = use & (count[g.p] >= 20) & (count[g.q] >= 20)
s = dict(named_first_games=int(use.sum()), fitted_games=int(kept.sum()), offline_fitted_games=int((kept & off).sum()), offline_share=round(float((kept & off).sum() / kept.sum()), 4),
         firm_now=int(t.firm_now.sum()), firm_on_first_games=int(t.firm_on_first_games.sum()), identified_offline=int(o.identified.sum()))
(OUT / "data_shares.json").write_text(json.dumps(s, indent=1))
print(s)
print(t.to_string(index=False))
