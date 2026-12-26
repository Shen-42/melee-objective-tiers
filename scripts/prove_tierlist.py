"""Draws the screenshot's own contents with mot.tierlist and compares: python -m scripts.prove_tierlist

Writes docs/reference/tierlist_match.png: the screenshot, the drawing, and their difference made four times brighter.
"""
import numpy as np
from PIL import Image

from mot.common import REPO
from mot.tierlist import draw
from scripts.crop_portraits import ORDER

SIZES = {"S": 4, "A": 3, "B+": 4, "B-": 2, "C+": 2, "C-": 4, "D": 5, "F": 2}
AVERAGES = ("1.68 2.36 3.18 3.56 4.66 5.82 6.84 8.74 9.62 9.69 10.11 12.23 12.61 "
            "14.83 15.53 16.42 17.31 17.66 17.95 20.22 21.63 22.07 22.78 23.49 24.26 25.74").split()


def screenshot():
    return np.asarray(Image.open(REPO / "docs/reference/tierlist_target.png").convert("RGB"), float)


def redrawn():
    rows, tiers = iter([(str(i + 1), c, v) for i, (c, v) in enumerate(zip(ORDER, AVERAGES))]), []
    for name, n in SIZES.items():
        tiers.append((name, name, [next(rows) for _ in range(n)]))
    return np.asarray(draw(tiers), float)


def main():
    a, b = screenshot(), redrawn()
    d = np.abs(a - b)
    gap = np.full((24, a.shape[1], 3), 255.)
    Image.fromarray(np.vstack([a, gap, b, gap, (4 * d).clip(0, 255)]).astype("uint8")).save(REPO / "docs/reference/tierlist_match.png", optimize=True)
    print(f"mean difference {d.mean():.2f} of 255; {100 * (d.max(2) > 16).mean():.1f}% of pixels differ by more than 16")


if __name__ == "__main__":
    main()
