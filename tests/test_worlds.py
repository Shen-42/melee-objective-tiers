"""Do the simulated worlds contain the problem each one claims to? Needs the database cache."""
import numpy as np
import pytest

from mot import data, worlds
from mot.common import CACHE, CHARS, IDX, N

pytestmark = pytest.mark.skipif(not (CACHE / "db.npz").exists(), reason="no database cache")


@pytest.fixture(scope="module")
def d():
    return data.load()


def skill(d):
    return np.random.default_rng(0).normal(0, worlds.SKILL, d.nplayers)


def make(d, w):
    rng = np.random.default_rng(12345)
    return worlds.simulate(d, w, "small", rng, skill(d))


@pytest.mark.parametrize("w", "ABCDFG")
def test_shape(d, w):
    e, truth, k = make(d, w)
    g, s = e.games, e.sets
    assert 55_000 < len(g.p) < 75_000
    assert abs(truth.mean()) < 1e-12 and .2 < truth.std() < .65
    assert (g.p == s.p[g.set]).all() and (g.q == s.q[g.set]).all() and (g.p != g.q).all()
    assert set(np.unique(g.y)) == {0, 1}
    won, n = np.bincount(g.set, g.y, len(s.p)), np.bincount(g.set, minlength=len(s.p))
    clear = 2 * won != n
    assert ((2 * won > n) == (s.y == 1))[clear].all()
    assert (k is not None) == (w == "C")


def test_specialist_plays_four_fifths(d):
    e, _, k = make(d, "C")
    g = e.games
    who = np.r_[g.p[g.c == k], g.q[g.d == k]]
    share = np.bincount(who).max() / len(who)
    assert .78 < share < .90, (CHARS[k], share)


def test_stronger_players_on_stronger_characters(d):
    """In world B mains' win rates follow character strength more closely than in world A."""
    def link(w):
        e, truth, _ = make(d, w)
        g = e.games
        c = np.zeros((e.nplayers, N))
        np.add.at(c, (g.p, g.c), 1)
        np.add.at(c, (g.q, g.d), 1)
        m = c.argmax(1)
        x = truth[m[g.p]] - truth[m[g.q]]
        return np.corrcoef(x, g.y)[0, 1]
    assert link("B") > link("A") + .05


def test_real_data_is_not_changed(d):
    before = d.sets.p.copy(), d.games.y.copy(), d.sets.y.copy()
    make(d, "C")
    assert (before[0] == d.sets.p).all() and (before[1] == d.games.y).all() and (before[2] == d.sets.y).all()


def test_fox_is_a_character():
    assert CHARS[IDX["Fox"]] == "Fox"


def test_the_factor_is_the_smallest_that_covers():
    z = np.arange(1, 21) * 1.0            # 95% of 20 is 19
    k = worlds.widen(z)
    assert k == 19 / 1.96 and (z <= 1.96 * k).mean() >= .95 > (z <= 1.96 * k * .999).mean()
    assert worlds.widen(np.full(50, .5)) == 1
