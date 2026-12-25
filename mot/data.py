"""The player database as arrays. Read once, then cached outside the repo.

Personal data stays on this machine: players are index numbers here and only counts leave this module.
"""
import datetime
import json
import sqlite3
from types import SimpleNamespace

import numpy as np

from .common import CACHE, DOWN, N, char_index

DB = DOWN / "db/melee_player_database/melee_player_database.db"
T0 = 2015  # half-year 0 is January to June 2015


def half(day):
    """Half-year index of a date, given as days since 1970."""
    d = datetime.date(1970, 1, 1) + datetime.timedelta(int(day))
    return (d.year - T0) * 2 + (d.month > 6)


def day(y, m, d=1):
    return (datetime.date(y, m, d) - datetime.date(1970, 1, 1)).days


def build():
    con = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    T = con.execute("select key, start, online, entrants, placings from tournament_info where start >= ? order by start, key",
                    (day(T0, 1) * 86400,)).fetchall()
    tix = {r[0]: i for i, r in enumerate(T)}
    pix, S, G, stats = {}, [], [], dict(sets=0, not_numeric=0, forfeits=0, score_mismatch=0, sets_with_games=0)

    def pid(x):
        return pix.setdefault(int(x), len(pix))

    q = "select tournament_key, p1_id, p2_id, winner_id, p1_score, p2_score, best_of, game_data from sets order by tournament_key, key"
    for tk, p1, p2, win, s1, s2, bo, gd in con.execute(q):
        t = tix.get(tk)
        if t is None:
            continue
        stats["sets"] += 1
        if not (str(p1).isdigit() and str(p2).isdigit() and win in (p1, p2)) or p1 == p2:
            stats["not_numeric"] += 1
            continue
        if s1 is None or s2 is None or s1 < 0 or s2 < 0:
            stats["forfeits"] += 1
            continue
        k = len(S)
        a, b = int(p1), int(p2)
        named = 0
        if gd and len(gd) > 4:
            g = json.loads(gd)
            rows = []
            for n, x in enumerate(g):
                w = x.get("winner_id")
                c = {x.get("winner_id"): x.get("winner_char"), x.get("loser_id"): x.get("loser_char")}
                if w in (a, b) and set(c) == {a, b}:
                    ca, cb = char_index(c[a] or ""), char_index(c[b] or "")
                    rows.append((k, n, ca, cb, w == a))
            ok = len(g) == s1 + s2 and len(rows) == len(g) and sum(r[4] for r in rows) == s1
            stats["sets_with_games"] += bool(g)
            stats["score_mismatch"] += bool(g) and not ok
            if ok:
                rows = [r for r in rows if r[2] >= 0 and r[3] >= 0]
                named = len(rows)
                G += rows
        S.append((t, pid(a), pid(b), win == p1, s1, s2, bo or 0, named))
    S, G = np.array(S, np.int64), np.array(G, np.int64)
    P = [(i, pix[int(p)], pl) for i, r in enumerate(T) for p, pl in json.loads(r[4] or "[]")
         if str(p).isdigit() and int(p) in pix and pl]
    CACHE.mkdir(parents=True, exist_ok=True)
    ids = np.array(list(pix), np.int64)
    np.savez(CACHE / "db.npz", S=S, G=G, P=np.array(P, np.int64), ids=ids,
             tday=np.array([r[1] // 86400 for r in T]), tonline=np.array([r[2] for r in T]), tent=np.array([r[3] or 0 for r in T]),
             stats=json.dumps(stats))


def load():
    f = CACHE / "db.npz"
    if not f.exists():
        build()
    z = np.load(f)
    d = SimpleNamespace(ids=z["ids"], tday=z["tday"], tonline=z["tonline"].astype(bool), tent=z["tent"], stats=json.loads(str(z["stats"])))
    d.thalf = np.array([half(x) for x in d.tday])
    s, g, p = z["S"].T, z["G"].T, z["P"].T
    d.sets = SimpleNamespace(t=s[0], p=s[1], q=s[2], y=s[3], a=s[4], b=s[5], best=s[6], named=s[7])
    d.games = SimpleNamespace(set=g[0], n=g[1], c=g[2], d=g[3], y=g[4])
    d.games.t, d.games.p, d.games.q = s[0][g[0]], s[1][g[0]], s[2][g[0]]
    d.place = SimpleNamespace(t=p[0], p=p[1], place=p[2])
    d.nplayers = len(d.ids)
    return d


def used(d):
    """The games the headline is fitted to: the first game of each set (decision D19), because the simulated worlds
    showed that all games are biased when players switch characters inside a set for reasons the model misses."""
    return d.games.n == 0


def large(d, a=None, b=None):
    """Large offline tournaments (256 entrants or more) that start on day a or later and before day b."""
    m = ~d.tonline & (d.tent >= 256)
    if a is not None:
        m = m & (d.tday >= a)
    if b is not None:
        m = m & (d.tday < b)
    return m


def finishers(d, tmask, top=64):
    """(tournament, player) for every top finish at the tournaments in tmask. The sheet of placings is used as given."""
    m = tmask[d.place.t] & (d.place.place <= top)
    return d.place.t[m], d.place.p[m]


def mix(d, a, b):
    """Section 3: the opponent mix from large offline tournaments in [a, b). Returns weights and counts."""
    _, who = finishers(d, large(d, a, b))
    g = d.games
    day_ = d.tday[g.t]
    inside = (day_ >= a) & (day_ < b)
    off = inside & ~d.tonline[g.t]

    def table(m):
        c = np.zeros((d.nplayers, N))
        last = np.full((d.nplayers, N), -1.0)
        for p, ch in ((g.p, g.c), (g.q, g.d)):
            np.add.at(c, (p[m], ch[m]), 1)
            np.maximum.at(last, (p[m], ch[m]), day_[m])
        return c, last

    co, lo = table(off)
    ca, la = table(inside)
    use_off = co.sum(1) >= 10
    c, last = np.where(use_off[:, None], co, ca), np.where(use_off[:, None], lo, la)
    main = np.where(c.sum(1) > 0, (c + last / 1e6).argmax(1), -1)  # ties go to the latest played
    m = main[who]
    count = np.bincount(m[m >= 0], minlength=N) + 0.5
    return count / count.sum(), dict(appearances=len(who), without_games=int((m < 0).sum()), tournaments=int(large(d, a, b).sum()))


if __name__ == "__main__":
    from .common import CHARS
    d = load()
    print(d.stats, d.nplayers, len(d.sets.t), len(d.games.t), "offline", int((~d.tonline[d.games.t]).sum()))
    w, info = mix(d, day(2022, 1), day(2024, 7))
    print(info)
    for i in np.argsort(-w):
        print(f"{CHARS[i]:18s} {w[i]:.4f}")
