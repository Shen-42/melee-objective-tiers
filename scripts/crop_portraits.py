"""Cuts the 26 portraits out of docs/reference/tierlist_target.png. Run once: python -m scripts.crop_portraits

The outermost pixel of a portrait is mixed with the cell behind it. Its color is taken from the pixel next to it and the
mix becomes transparency, so the portrait can sit on any tier color.
"""
import numpy as np
from PIL import Image

from mot.common import REPO
from mot.tierlist import ASSETS, BLOCKS, LEFT, PORTRAIT_X, slug

ORDER = ["Fox", "Marth", "Jigglypuff", "Falco", "Sheik", "Captain Falcon", "Peach", "Ice Climbers", "Pikachu", "Yoshi", "Samus", "Luigi", "Dr. Mario",
         "Ganondorf", "Mario", "Donkey Kong", "Young Link", "Link", "Mr. Game & Watch", "Mewtwo", "Roy", "Pichu", "Ness", "Zelda", "Kirby", "Bowser"]
SIDE = 104


def main():
    a = np.asarray(Image.open(REPO / "docs/reference/tierlist_target.png").convert("RGB"), float)
    for i, name in enumerate(ORDER):
        x, y = LEFT[i % 13] + PORTRAIT_X, BLOCKS[i // 13]["portrait"]
        c, behind = a[y:y + SIDE, x:x + SIDE], a[y + 4, x - 3]
        out = np.dstack([c, np.full((SIDE, SIDE), 255.)])
        flat = np.abs(c - behind).max(2) < 7
        rows, cols = np.flatnonzero(~flat.all(1)), np.flatnonzero(~flat.all(0))
        out[:, [j for j in range(SIDE) if j not in cols], 3] = 0
        out[[j for j in range(SIDE) if j not in rows], :, 3] = 0
        for axis, edge, step in ((0, rows[0], 1), (0, rows[-1], -1), (1, cols[0], 1), (1, cols[-1], -1)):
            line, near = c.take(edge, axis), c.take(edge + step, axis)
            v = near - behind
            mix = np.clip(np.median((line - behind)[np.abs(v).sum(1) > 60] @ np.ones(3) / v[np.abs(v).sum(1) > 60].sum(1)), 0, 1)
            if mix < .85:
                where = (edge, slice(None)) if axis == 0 else (slice(None), edge)
                out[where + (slice(3),)], out[where + (3,)] = near, np.minimum(out[where + (3,)], 255 * mix)
        Image.fromarray(out.round().astype("uint8")).save(ASSETS / "portraits" / f"{slug(name)}.png", optimize=True)


if __name__ == "__main__":
    main()
