"""Who switches characters, and which characters human results can identify (design section 6).

The minimums below were committed in the design before anyone was counted.
"""
import json

import numpy as np
import pandas as pd

from . import data
from .common import CHARS, IDX, N, OUT

GAMES, SWITCHERS, TOP1, TOP3, JOIN = 10, 30, .25, .50, 5


def table(d, mask=None):
    """Named games per player and character."""
    g, c = d.games, np.zeros((d.nplayers, N), np.int64)
    m = np.ones(len(g.p), bool) if mask is None else mask
    np.add.at(c, (g.p[m], g.c[m]), 1)
    np.add.at(c, (g.q[m], g.d[m]), 1)
    return c


def largest_group(big):
    """Characters in the largest connected group. big: player x character, True where a player has enough games."""
    b = big.astype(np.int64)
    link = b.T @ b >= JOIN
    left, best = set(range(N)), set()
    while left:
        group, todo = set(), [left.pop()]
        while todo:
            x = todo.pop()
            group.add(x)
            new = [y for y in left if link[x, y]]
            left -= set(new)
            todo += new
        best = max(best, group, key=len)
    return best


def tests(c):
    """The four tests on a player x character table of games."""
    big = c >= GAMES
    sw = big & (big.sum(1) >= 2)[:, None]
    out = []
    for k in range(N):
        g = np.sort(c[sw[:, k], k])[::-1]
        tot = max(g.sum(), 1)
        keep = np.ones(len(c), bool)
        if len(g):
            keep[np.where(sw[:, k], c[:, k], -1).argmax()] = False
        joined = k in largest_group(big & keep[:, None])
        r = dict(switchers=len(g), games=int(g.sum()), top1=g[:1].sum() / tot, top3=g[:3].sum() / tot, joined=joined)
        r["identified"] = r["switchers"] >= SWITCHERS and r["top1"] <= TOP1 and r["top3"] <= TOP3 and joined
        out.append(r)
    return pd.DataFrame(out)


def main():
    d = data.load()
    off = ~d.tonline[d.games.t]
    c = table(d)
    a, o = tests(c), tests(table(d, off))
    t = pd.DataFrame(dict(character=CHARS, players=(c > 0).sum(0), named_games=c.sum(0), players_10_games=(c >= GAMES).sum(0),
                          switchers=a.switchers, switcher_games=a.games, top1_share=a.top1.round(3), top3_share=a.top3.round(3),
                          connected=a.joined, identified=a.identified, offline_switchers=o.switchers, offline_switcher_games=o.games,
                          offline_top1_share=o.top1.round(3), offline_top3_share=o.top3.round(3), offline_connected=o.joined,
                          carried_over_from_online=~o.identified))
    # Zelda: how many of her games come from players whose most used character is Sheik
    mine = c.argmax(1) == IDX["Sheik"]
    share = c[mine, IDX["Zelda"]].sum() / c[:, IDX["Zelda"]].sum()
    # "Extrapolated to top level": too few games, or too few players, at the level of the top 64 (or top 8)
    from .final import at_level, levels
    from .human import ratings
    R = ratings(d, data.half(data.day(2023, 7)))
    L = levels(d, R)
    for name, mark in (("top64", L["q64"]), ("top8", L["q8"])):
        n, who = at_level(d, R, mark)
        t[f"games_at_{name}_level"], t[f"players_at_{name}_level"], t[f"extrapolated_{name}"] = n, who, (n < 200) | (who < 5)
    t["firm_rank"] = t.identified & ~t.extrapolated_top64
    print({k: round(v, 3) for k, v in L.items()})
    t.sort_values("switchers", ascending=False).to_csv(OUT / "switchers.csv", index=False)
    print(t.sort_values("switchers", ascending=False).to_string(index=False))
    print(f"players with two or more characters at {GAMES}+ games: {((c >= GAMES).sum(1) >= 2).sum()} of {(c.sum(1) >= 20).sum()} with 20+ games")
    print(f"Zelda games by Sheik mains: {share:.3f}")
    (OUT / "zelda.json").write_text(json.dumps(dict(share_of_games_from_sheik_mains=round(float(share), 4))))


if __name__ == "__main__":
    main()
