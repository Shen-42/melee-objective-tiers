"""Every list holds the 26 characters once, and the games were played on a balanced schedule."""
import subprocess
import sys
from collections import Counter

import pandas as pd
import pytest

from mot.common import CHARS, DATA, REPO


def test_official_and_expert_lists_are_complete():
    o = pd.read_csv(DATA / "official_lists.csv")
    assert o["list"].nunique() == 13 and all(sorted(x.character) == sorted(CHARS) for _, x in o.groupby("list"))
    e = pd.read_csv(DATA / "expert_lists.csv")
    key = [c for c in e.columns if c in ("list", "list_id", "expert", "date", "source", "url")]
    assert all(set(x.character) == set(CHARS) and len(x) == 26 for _, x in e.groupby(key, dropna=False))


@pytest.mark.parametrize("name,rounds", [("expert", 30), ("slippi", 36)])
def test_played_games_are_balanced(name, rounds):
    g = pd.read_csv(DATA / f"ai_{name}_games.csv")
    pair = [tuple(sorted(x)) for x in zip(g.p1, g.p2)]
    n = Counter(pair)
    assert len(n) == 172 and set(n.values()) == {rounds} and g.game.is_unique
    first = Counter((a, x) for a, x in zip(pair, g.p1))
    assert all(first[a, a[0]] == rounds / 2 for a in n)
    stages = Counter(zip(pair, g.stage))
    assert set(stages.values()) == {rounds // 6}


def test_console_clocks_are_unique():
    """Each clock gives a game its own seed. Runs apart, because the games code has its own module names."""
    code = ("import schedule as s; x=[s.clock(u,g,a) for u in s.SUITES for g in range(0,9000,7) for a in range(10)];"
            "assert len(set(x))==len(x) and min(x)>=3200000000 and max(x)<2**32")
    subprocess.run([sys.executable, "-c", code], cwd=REPO / "games", check=True, env={"PATH": "/usr/bin", "HOME": "/tmp", "PYTHONDONTWRITEBYTECODE": "1"})
