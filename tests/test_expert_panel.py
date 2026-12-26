"""The expert panel: complete lists, one vote each, world top-100 evidence, and the average on a small example."""
import json

import numpy as np
import pandas as pd
import pytest

from mot.common import CHARS, DATA, OUT
from mot.expert_panel import places, trimmed


@pytest.fixture(scope="module")
def lists():
    return pd.read_csv(DATA / "expert_panel_lists.csv")


@pytest.fixture(scope="module")
def people():
    return pd.read_csv(DATA / "expert_panel_people.csv")


def test_every_list_has_all_26_characters_once(lists):
    for k, t in lists.groupby("list_id"):
        assert len(t) == 26 and set(t.character) == set(CHARS), k
        assert not t.duplicated(["tier_order", "position_in_tier"]).any(), k


def test_one_vote_per_person(lists, people):
    assert (lists.groupby("expert").list_id.nunique() == 1).all()
    assert people.name.is_unique and set(people.name) == set(lists.expert)
    assert people.name.str.lower().is_unique


def test_every_person_was_in_the_world_top_100(people):
    assert people.best_global_rank.between(1, 100).all() and (people.best_global_rank % 1 == 0).all()
    assert people.nearest_global_rank.between(1, 100).all() and (people.best_global_rank <= people.nearest_global_rank).all()
    assert people.best_ranking.str.fullmatch(r"(SSBMRank|MPGR)( Summer)? 20\d\d").all()
    assert not people.best_ranking.eq("MPGR Summer 2022").any()             # North America only, so not a world ranking


def test_every_list_and_ranking_has_a_link(lists, people):
    for c in (lists.source_url, people.list_url, people.best_ranking_url, people.nearest_ranking_url):
        assert c.str.startswith("https://").all()
    assert (pd.to_datetime(lists.date).dt.year >= 2021).all()


def test_average_on_a_small_example():
    votes = np.array([[1, 5]] * 18 + [[26, 1], [26, 9]])        # 20 voters: one vote goes at each end
    assert trimmed(votes)[0] == pytest.approx((17 + 26) / 18)
    assert trimmed(votes)[1] == 5
    assert trimmed(np.array([[1.], [2], [9]]))[0] == 4           # under ten voters nothing is dropped
    assert trimmed(np.arange(50.)[:, None])[0] == np.arange(3, 47).mean()       # 2.5 votes round up to 3


def test_tied_characters_share_their_places():
    t = pd.DataFrame(dict(list_id="x", character=CHARS, tier_order=[1] * 3 + [2] * 23, position_in_tier=[*range(1, 4), *range(1, 24)], ordered_within_tier="no"))
    p = places(t)
    assert (p[CHARS[:3]] == 2).all() and (p[CHARS[3:]] == 15).all() and p.sum() == 351


def test_output_matches_the_data(people):
    out = json.loads((OUT / "expert_panel.json").read_text())
    t = pd.read_csv(OUT / "expert_panel.csv")
    assert out["voters"] == len(people) and set(t.character) == set(CHARS)
    assert t.average_place.is_monotonic_increasing
