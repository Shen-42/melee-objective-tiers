"""The tier list drawing must match the screenshot it copies."""
import numpy as np

from mot.common import CHARS
from mot.tierlist import ASSETS, slug
from scripts.prove_tierlist import redrawn, screenshot


def test_every_character_has_a_portrait():
    assert {p.stem for p in (ASSETS / "portraits").glob("*.png")} == {slug(c) for c in CHARS}


def test_drawing_matches_the_screenshot():
    a, b = screenshot(), redrawn()
    assert a.shape == b.shape == (682, 1698, 3)
    d = np.abs(a - b)
    assert d.mean() < 1.5
    # Away from the text, which has a slightly different font, nearly every pixel agrees.
    portraits = np.r_[d[158:260].reshape(-1, 3), d[499:602].reshape(-1, 3)]
    assert (portraits.max(1) > 16).mean() < .005
