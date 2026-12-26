"""Draws a tier list in the look of SmashWiki's Melee tier table (docs/reference/tierlist_target.png).

All positions were measured from that screenshot. It was taken at twice the normal size, so some edges fall between two pixels.
"""
from functools import lru_cache

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .common import REPO

ASSETS = REPO / "assets"
WIDTH, HEIGHT, PER_ROW, BORDER = 1698, 682, 13, 5
PAGE, WHITE, TEXT = "#222222", "#ffffff", "#cccccc"
LEFT = [5, 135, 265, 395, 526, 656, 786, 916, 1046, 1176, 1306, 1437, 1567]
RIGHT = [130, 260, 390, 521, 651, 781, 911, 1041, 1171, 1301, 1432, 1562, 1692]
# For each block of rows: the top and bottom of the header, rank, portrait and value cells, then where text and portraits sit.
BLOCKS = [dict(cells=[(2.8, 75.2), (80.5, 145.2), (150.5, 269), (274, 339)], header=49.6, rank=123.8, portrait=158, value=317.2),
          dict(cells=[(344, 415.3), (420.5, 485.4), (490.5, 609.2), (614, 680.2)], header=390.6, rank=465, portrait=499, value=658.8)]
STYLES = {"S": ("#482827", "#2e0402"), "A": ("#4a3a29", "#301b04"), "B+": ("#4d4d2b", "#33330a"), "B-": ("#304c2a", "#123208"),
          "C+": ("#304c4d", "#123233"), "C-": ("#26264a", "#000031"), "D": ("#48284b", "#2e0431"), "F": ("#362738", "#160118")}
SIZE, FINE = 32.5, 8          # text size in pixels; text is drawn FINE times larger and reduced, which places it between pixels
THICKER = 3                  # widens strokes by this many of the FINE steps on each side: the screenshot's type is a little heavier than Arimo
PORTRAIT_X = 11


def rgb(h):
    return np.array([int(h[i:i + 2], 16) for i in (1, 3, 5)], float)


def slug(name):
    return name.lower().replace("&", "and").replace(".", "").replace(" ", "_")


@lru_cache
def font(bold, size):
    return ImageFont.truetype(str(ASSETS / "fonts" / f"Arimo-{'Bold' if bold else 'Regular'}.ttf"), size, layout_engine=ImageFont.Layout.BASIC)


@lru_cache
def portrait(name):
    return np.asarray(Image.open(ASSETS / "portraits" / f"{slug(name)}.png").convert("RGBA"), float)


def cover(n, a, b):
    """How much of each of n pixels lies between a and b."""
    i = np.arange(n)
    return np.clip(np.minimum(i + 1, b) - np.maximum(i, a), 0, 1)


def fill(img, x0, y0, x1, y1, color):
    m = np.outer(cover(img.shape[0], y0, y1), cover(img.shape[1], x0, x1))[..., None]
    img += m * (rgb(color) - img)


def cell(img, x0, x1, y, style):
    inside, edge = STYLES[style]
    fill(img, x0, y[0], x1, y[1], edge)
    fill(img, x0 + BORDER, y[0] + BORDER, x1 - BORDER, y[1] - BORDER, inside)


def write(img, text, x, baseline, color, bold=False, size=SIZE, center=True, extra=THICKER):
    """Text with its middle (or left end) at x. Returns its width."""
    f = font(bold, size * FINE)
    ends = np.cumsum([0] + [f.getlength(c) / FINE - (.074 * size if text[i:i + 2] == "11" else 0) for i, c in enumerate(text)])   # 11 is set tight
    w = ends[-1]
    x = x - w / 2 if center else x
    x0, y0 = int(np.floor(x)) - 2, int(np.floor(baseline - size))
    big = Image.new("L", ((int(w) + 7) * FINE, int(size * 1.5) * FINE))
    for c, a in zip(text, ends):
        ImageDraw.Draw(big).text(((x + a - x0) * FINE, (baseline - y0) * FINE), c, font=f, fill=255, anchor="ls", stroke_width=extra)
    m = np.asarray(big.reduce(FINE), float)[..., None] / 255
    part = img[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]
    part += m[:part.shape[0], :part.shape[1]] * (rgb(color) - part)
    return w


def wrap(text, width, size):
    lines, f = [""], font(False, size * FINE)
    for word in text.split():
        longer = f"{lines[-1]} {word}".strip()
        if f.getlength(longer) / FINE > width:
            lines.append(word)
        else:
            lines[-1] = longer
    return lines


def split(values, k):
    """Cuts sorted values into the k runs with the least squared distance to their own means: exact k-means on a line. Returns run lengths."""
    v = np.asarray(values, float)
    n, cost = len(v), lambda a, b: ((v[a:b] - v[a:b].mean()) ** 2).sum()
    best = {(0, 0): (0., None)}
    for j in range(1, k + 1):
        for b in range(j, n + 1):
            best[j, b] = min((best[j - 1, a][0] + cost(a, b), a) for a in range(j - 1, b) if (j - 1, a) in best)
    ends = [n]
    for j in range(k, 0, -1):
        ends.append(best[j, ends[-1]][1])
    return np.diff(ends[::-1]).tolist()


def draw(tiers, caption=None):
    """tiers: (label, style, [(rank, character, value), ...]) from best to worst, all as text. Returns a picture."""
    places = [(label, style, *x) for label, style, members in tiers for x in members]
    assert len(places) == 2 * PER_ROW, len(places)
    size, step = 27, 37
    lines = wrap(caption, WIDTH - 40, size) if caption else []
    img = np.full((HEIGHT + (26 + step * len(lines) if lines else 0), WIDTH, 3), rgb(PAGE))
    for b, block in enumerate(BLOCKS):
        row = places[b * PER_ROW:(b + 1) * PER_ROW]
        head, rank_y, portrait_y, value_y = block["cells"]
        for k, (label, style, rank, character, value) in enumerate(row):
            if k == 0 or row[k - 1][0] != label:            # a tier that starts here, or carries on from the row above
                last = max(j for j in range(k, PER_ROW) if row[j][0] == label)
                cell(img, LEFT[k], RIGHT[last], head, style)
                write(img, label, (LEFT[k] + RIGHT[last]) / 2, block["header"], WHITE, bold=True)
            for y in (rank_y, portrait_y, value_y):
                cell(img, LEFT[k], RIGHT[k], y, style)
            middle = (LEFT[k] + RIGHT[k]) / 2
            write(img, rank, middle, block["rank"], TEXT)
            write(img, value, middle, block["value"], TEXT)
            p = portrait(character)
            y, x = block["portrait"], LEFT[k] + PORTRAIT_X
            part = img[y:y + p.shape[0], x:x + p.shape[1]]
            part += p[..., 3:] / 255 * (p[..., :3] - part)
    for i, t in enumerate(lines):
        write(img, t, LEFT[0] + BORDER, HEIGHT + 34 + i * step, TEXT, size=size, center=False)
    return Image.fromarray(img.round().clip(0, 255).astype("uint8"))
