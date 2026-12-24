"""Paths, characters and seeds shared by everything."""
import hashlib
import os
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent
DATA, OUT = REPO / "data", Path(os.environ.get("MOT_OUT", REPO / "out"))
LOCAL = Path(os.environ.get("MELEE_LOCAL", Path.home() / "melee-local"))
DOWN = Path(os.environ.get("MOT_DOWNLOADS", LOCAL / "downloads-mot"))
CACHE = Path(os.environ.get("MOT_CACHE", LOCAL / "mot-cache"))

CHARS = ["Mario", "Fox", "Captain Falcon", "Donkey Kong", "Kirby", "Bowser", "Link", "Sheik", "Ness", "Peach",
         "Ice Climbers", "Pikachu", "Samus", "Yoshi", "Jigglypuff", "Mewtwo", "Luigi", "Marth", "Zelda",
         "Young Link", "Dr. Mario", "Falco", "Pichu", "Mr. Game & Watch", "Ganondorf", "Roy"]
N = len(CHARS)
IDX = {c: i for i, c in enumerate(CHARS)}
BASE_SEED = 20261224


def seed(name):
    """A seed for one job, from the base seed and the job's name."""
    return int.from_bytes(hashlib.sha256(f"{BASE_SEED}:{name}".encode()).digest()[:8], "big") % 2**63


def char_index(name):
    """'melee/gamewatch', 'Mr. Game & Watch' or 'Game and Watch' -> index, or -1 if unknown or random."""
    k = "".join(x for x in name.lower().split("/")[-1] if x.isalpha())
    return _KEYS.get(k, -1)


_KEYS = {"".join(x for x in c.lower() if x.isalpha()): i for c, i in IDX.items()}
_KEYS |= {"mrgameandwatch": IDX["Mr. Game & Watch"], "gamewatch": IDX["Mr. Game & Watch"], "gameandwatch": IDX["Mr. Game & Watch"],
          "drmario": IDX["Dr. Mario"], "doctormario": IDX["Dr. Mario"], "dk": IDX["Donkey Kong"], "falcon": IDX["Captain Falcon"],
          "iceclimber": IDX["Ice Climbers"], "icies": IDX["Ice Climbers"], "popo": IDX["Ice Climbers"], "ganon": IDX["Ganondorf"],
          "puff": IDX["Jigglypuff"], "ylink": IDX["Young Link"], "younglink": IDX["Young Link"]}
