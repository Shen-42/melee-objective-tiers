"""What gets played, where it is stored, and how a saved game is read. No emulator code here.

Adapted from the first project's tiers/games.py. Results go to $MELEE_LOCAL/runs/mot_<suite>/games.jsonl.
A game that times out goes to the player with more stocks, then to the lower percent. An exact tie is half a
win for each side.
"""
import collections
import itertools
import json
import os
import random
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO / "games/probes"))
import common  # noqa: E402

CHARS = list(common.CHARACTERS)
STAGES = list(common.STAGES.values())
# The eight largest weights in the opponent mix (docs/designs/design.md, section 7.1), from `python -m mot.data`.
PANEL = ("Fox", "Sheik", "Falco", "Marth", "Captain Falcon", "Jigglypuff", "Peach", "Ice Climbers")
ALL = list(itertools.combinations(CHARS, 2))
PAIRS = [p for p in ALL if set(p) & set(PANEL)]
REST = [p for p in ALL if not set(p) & set(PANEL)]
EXPERT, GM = "Faynt-10M-Expert", "slippi-ai-gm"
ROUNDS, TOTAL_HOURS, EMULATORS = 30, 48.0, 8
# suite: (model, matchups, most rounds). "smoke" and "gate" have their own lists below.
SETS = {"E": (EXPERT, PAIRS, ROUNDS), "E2": (EXPERT, REST, ROUNDS), "S": (GM, PAIRS, 36)}
SUITES = ("E", "smoke", "S", "smokeS", "gate", "E2")
MODEL = {"E": EXPERT, "E2": EXPERT, "smoke": EXPERT, "S": GM, "smokeS": GM, "gate": GM}
# Console clock = 3.2e9 + 977 * (100,000 * suite + game + 10,000 * attempt). Each clock gives its own game seed.
# The first project's clocks all lie below 3.16e9.


def folder(suite):
    return common.RUNS / f"mot_{suite}"


def clock(suite, game, attempt):
    assert game < 10_000 and attempt < 10
    return 3_200_000_000 + 977 * (100_000 * SUITES.index(suite) + game + 10_000 * attempt)


def matchups(suite):
    return SETS[suite][1] if suite in SETS else []


def jobs(suite):
    """Every game of a suite in playing order: game, round, chars, models, stage. "cpu" is the level 9 CPU."""
    m = MODEL[suite]
    out = []
    if suite in ("E", "E2"):
        for r in range(ROUNDS):
            block = []
            for i, pair in enumerate(matchups(suite)):  # stages cycle; ports alternate overall and within each stage
                flip = (r + r // 6 + i) % 2
                block.append(dict(game=r * len(matchups(suite)) + i, round=r, chars=list(pair[::-1] if flip else pair),
                                  models=[m, m], stage=STAGES[(r + i // 2) % 6]))
            random.Random(f"mot-{suite}-{r}").shuffle(block)
            out += block
        return out
    if suite == "S":  # 6 rounds balance the stages, 12 balance stages and ports
        for r in range(SETS["S"][2]):
            block = [dict(game=r * len(PAIRS) + i, round=r, chars=list(p[::-1] if (r + r // 6 + i) % 2 else p),
                          models=[m, m], stage=STAGES[(r + i) % 6]) for i, p in enumerate(PAIRS)]
            random.Random(f"mot-S-{r}").shuffle(block)
            out += block
        return out
    rng = random.Random(f"mot-{suite}")
    if suite == "gate":  # five mirrors each against the level 9 CPU, agent on port 1
        rows = [([c, c], [m, "cpu"], STAGES[(i + 5 * j) % 6]) for j, c in enumerate(("Fox", "Marth", "Sheik", "Jigglypuff")) for i in range(5)]
        rng.shuffle(rows)
    else:  # smoke: awkward transforms first, then every character that is left
        rows = [(c, [m, m], s) for c, s in ((["Sheik", "Zelda"], 24), (["Zelda", "Sheik"], 18), (["Sheik", "Ice Climbers"], 6),
                                            (["Zelda", "Fox"], 8), (["Kirby", "Sheik"], 26), (["Mr. Game & Watch", "Peach"], 25))]
        left = [c for c in CHARS if c not in {x for r in rows for x in r[0]}]
        left += rng.sample(CHARS, 28 - len(left))
        rng.shuffle(left)
        rows += [(left[2 * i:2 * i + 2], [m, m], STAGES[i % 6]) for i in range(14)]
    return [dict(game=g, round=0, chars=c, models=mm, stage=s) for g, (c, mm, s) in enumerate(rows)]


def load(path):
    """All records of a games.jsonl. A last line cut off by a crash is dropped, here and in the file."""
    path = Path(path)
    if not path.exists():
        return []
    raw = path.read_bytes()
    if raw and not raw.endswith(b"\n"):
        raw = raw[:raw.rfind(b"\n") + 1]
        os.truncate(path, len(raw))
    return [json.loads(x) for x in raw.splitlines()]


def valid(path):
    seen = {}
    for r in load(path):
        if r["valid"]:
            assert r["game"] not in seen, f"duplicate game {r['game']} in {path}"
            seen[r["game"]] = r
    return [seen[g] for g in sorted(seen)]


def score(r, port):
    """1 win, 0 loss, 0.5 exact tie, for the player on this port (1 or 2)."""
    return .5 if r["winner"] is None else float(r["winner"] == port)


def read_state(d):
    p = Path(d) / "state.json"
    return json.loads(p.read_text()) if p.exists() else dict(active_s=0.0, last_round=None)


def hours_used(but=None):
    """Emulator hours of every suite so far, tests included."""
    return sum(read_state(folder(s))["active_s"] for s in SUITES if s != but) / 3600


def write_json(path, obj):
    tmp = Path(str(path) + ".tmp")
    tmp.write_text(json.dumps(obj, indent=1))
    os.replace(tmp, path)


def rounds_done(suite):
    """Complete rounds, counted from the first; and valid games per round."""
    per = collections.Counter(r["round"] for r in valid(folder(suite) / "games.jsonl"))
    n = 0
    while per[n] == len(matchups(suite)):
        n += 1
    return n, per


def check():
    assert len(PAIRS) == 172 and len(REST) == 153 and len(PANEL) == 8
    for suite, total in (("E", 5160), ("E2", 4590)):
        js = jobs(suite)
        assert len(js) == total == len({j["game"] for j in js})
        by = collections.defaultdict(list)
        for j in js:
            by[tuple(sorted(j["chars"]))].append(j)
        assert len(by) == len(matchups(suite))
        for p, g in by.items():
            assert collections.Counter(x["stage"] for x in g) == {s: 5 for s in STAGES}, p
            assert sum(x["chars"][0] == p[0] for x in g) == 15, p
    s = collections.defaultdict(list)
    for j in jobs("S"):
        if j["round"] < 12:
            s[tuple(sorted(j["chars"]))].append(j)
    for p, g in s.items():
        assert collections.Counter(x["stage"] for x in g if x["round"] < 6) == {k: 1 for k in STAGES}
        assert sum(x["chars"][0] == p[0] for x in g) == 6 and collections.Counter(x["stage"] for x in g) == {k: 2 for k in STAGES}
        assert len({(x["stage"], x["chars"][0]) for x in g}) == 12, p
    for x in ("smoke", "smokeS"):
        assert len(jobs(x)) == 20 and {c for j in jobs(x) for c in j["chars"]} == set(CHARS)
        assert all(j["chars"][0] != j["chars"][1] for j in jobs(x))
    assert len(jobs("gate")) == 20
    ck = [clock(x, j["game"], k) for x in SUITES for j in jobs(x) for k in range(10)]
    assert len(set(ck)) == len(ck) and min(ck) >= 3.2e9 and max(ck) < 2**32
    return {x: len(jobs(x)) for x in SUITES}, max(ck)


if __name__ == "__main__":
    print("schedule ok:", *check())
