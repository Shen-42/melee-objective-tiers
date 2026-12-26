"""One look for all charts: colors, type and a canvas measured in the pixels a reader sees on GitHub (830 wide)."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
from matplotlib import font_manager  # noqa: E402

from .common import OUT  # noqa: E402
from .tierlist import ASSETS, portrait  # noqa: E402

WIDTH, MARGIN, SHARP = 830, 24, 2                # SHARP: image pixels per canvas pixel
PAPER, PANEL, GRID, LINE = "#222222", "#2c2c2c", "#3b3b3b", "#8c8c8c"
INK, SOFT = "#f2f2f2", "#bdbdbd"
HUMAN, EXPERT, AI = "#4a94ea", "#dd8730", "#2fb48c"
BAND = (("#e2b23e", "#222222"), ("#5d7893", "#ffffff"), ("#474d55", "#f2f2f2"))   # fill and text for ranks 1-8, 9-17 and 18-26, light to dark
MARK = {HUMAN: "o", EXPERT: "s", AI: "D"}        # each source also has its own shape
TITLE, SUB, BODY, SMALL = 23, 15, 15, 14         # text sizes in canvas pixels

for _f in ("Regular", "Bold"):
    font_manager.fontManager.addfont(str(ASSETS / "fonts" / f"Arimo-{_f}.ttf"))
plt.rcParams.update({"font.family": "Arimo", "text.color": INK, "figure.facecolor": PAPER, "savefig.facecolor": PAPER})


def canvas(height):
    """A figure whose one set of axes counts pixels from the top left."""
    fig = plt.figure(figsize=(WIDTH / 100, height / 100), dpi=100 * SHARP)
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, WIDTH), ylim=(height, 0))
    ax.axis("off")
    return fig, ax


def text(ax, x, y, s, size=BODY, color=INK, bold=False, ha="left", va="center", **k):
    return ax.text(x, y, s, fontsize=size * .72, color=color, weight="bold" if bold else "normal", ha=ha, va=va, **k)


def header(ax, title, sub):
    """Title and subtitle, each a list of lines. Returns the height they use."""
    y = 22
    for t in title:
        text(ax, MARGIN, y, t, TITLE, bold=True, va="top")
        y += 29
    y += 6
    for t in sub:
        text(ax, MARGIN, y, t, SUB, SOFT, va="top")
        y += 21
    return y


def face(ax, name, x, y, side, faded=False, zorder=3):
    """The character's portrait with its middle at x, y."""
    lim = ax.get_xlim(), ax.get_ylim()
    p = portrait(name)[1:102, 1:102, :3] / 255
    if faded:
        p = .45 * p.mean(2, keepdims=True).repeat(3, 2) + .13
    ax.imshow(np.clip(p, 0, 1), extent=(x - side / 2, x + side / 2, y + side / 2, y - side / 2), interpolation="antialiased", zorder=zorder, aspect="auto")
    ax.set(xlim=lim[0], ylim=lim[1])


def dot(ax, x, y, color, side=12, hollow=False, zorder=5, **k):
    s = (side * .72) ** 2 * (1 if MARK[color] == "o" else .82 if MARK[color] == "s" else .62)
    ax.scatter([x], [y], s=s, marker=MARK[color], facecolor=PAPER if hollow else color, edgecolor=color if hollow else PAPER, linewidth=1.6 if hollow else 1.1, zorder=zorder, **k)


def save(fig, name):
    fig.savefig(OUT / name)
    plt.close(fig)
