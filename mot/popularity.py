"""How often each character appears in the replay collection the agents could learn from, with labels corrected.

In archives 1, 2, 4, 5 and 6 the game's external character number was read as an internal one (decision D7).
Labels that merge two characters are split in proportion to the sizes of those characters' replay archives.
"""
import collections
import json

import pandas as pd

from .common import CHARS, DATA, DOWN

EXTERNAL = ["Captain Falcon", "Donkey Kong", "Fox", "Mr. Game & Watch", "Kirby", "Bowser", "Link", "Luigi", "Mario", "Marth", "Mewtwo",
            "Ness", "Peach", "Pikachu", "Ice Climbers", "Jigglypuff", "Samus", "Yoshi", "Zelda", "Sheik", "Falco", "Young Link",
            "Dr. Mario", "Roy", "Pichu", "Ganondorf"]
INTERNAL = dict(MARIO=0, FOX=1, CPTFALCON=2, DK=3, KIRBY=4, BOWSER=5, LINK=6, SHEIK=7, NESS=8, PEACH=9, PIKACHU=12, SAMUS=13, YOSHI=14,
                JIGGLYPUFF=15, MEWTWO=16, LUIGI=17, MARTH=18, ZELDA=19, YLINK=20, DOC=21, FALCO=22, PICHU=23, GAMEANDWATCH=24,
                GANONDORF=25, ROY=26)
FOLDER = dict(CPTFALCON="Captain Falcon", DK="Donkey Kong", GAMEANDWATCH="Mr. Game & Watch", ICE_CLIMBERS="Ice Climbers", YLINK="Young Link",
              DOC="Dr. Mario")


def name(folder):
    return FOLDER.get(folder, folder.title())


def main():
    size = collections.Counter()
    for f in json.loads((DOWN / "hf/tree.json").read_text()):
        if "_a" in f["path"] and f["path"].endswith(".tar.gz"):  # 30 later files named _m1, _m2 ... are not in the metadata
            size[name(f["path"].split("/")[0]), f["path"].rsplit("_a", 1)[1][0]] += f["size"]
    total = collections.Counter()
    for a in "123456":
        n = collections.Counter()
        for r in json.loads((DOWN / f"hf/metadata_a{a}.json").read_text()):
            n[r["p1"]] += 1
            n[r["p2"]] += 1

        def split(count, x, y):
            s = size[x, a] / (size[x, a] + size[y, a])
            total[x] += count * s
            total[y] += count * (1 - s)

        for k, v in n.items():
            if a == "3":
                split(v, "Sheik", "Zelda") if k == "ZELDA_SHEIK" else total.update({name(k): v})
            elif k == "ZELDA_SHEIK":
                split(v, "Luigi", "Sheik")
            elif k == "ICE_CLIMBERS":
                split(v, "Mewtwo", "Ness")
            else:
                total[EXTERNAL[INTERNAL[k]]] += v
    assert set(total) == set(CHARS)
    t = pd.DataFrame(sorted(((c, round(v)) for c, v in total.items()), key=lambda x: -x[1]), columns=["character", "player_slots"])
    t["share"] = (t.player_slots / t.player_slots.sum()).round(5)
    t.to_csv(DATA / "popularity.csv", index=False)
    print(t.to_string(index=False), t.player_slots.sum())


if __name__ == "__main__":
    main()
