"""Redraws every chart from the summaries in out/. No fitting.

    python -m mot.report
"""
import json

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from matplotlib.colors import LinearSegmentedColormap  # noqa: E402

from .common import CHARS, DATA, OUT  # noqa: E402

INK, SOFT, GRID, PAPER = "#191919", "#666666", "#e4e4e4", "#ffffff"
BLUE, ORANGE, AQUA = "#257de0", "#f47230", "#00b894"
TIERS = ["#1757ac", "#2370cd", "#338ced", "#6aabf1", "#84b9f3", "#9dc8f7", "#b6d5f8", "#cce3fd"]
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 10, "text.color": INK, "axes.labelcolor": SOFT, "xtick.color": SOFT,
                     "ytick.color": INK, "axes.edgecolor": GRID, "axes.spines.top": False, "axes.spines.right": False, "axes.spines.left": False,
                     "xtick.bottom": False, "ytick.left": False, "grid.color": GRID, "grid.linewidth": .8, "axes.axisbelow": True,
                     "figure.facecolor": PAPER, "axes.facecolor": PAPER, "savefig.dpi": 150})


def title(fig, head, sub, x=.02, top=.98, gap=.045):
    fig.text(x, top, head, size=15, weight="bold", va="top")
    fig.text(x, top - gap, sub, size=9.5, color=SOFT, va="top", linespacing=1.4)


def save(fig, name):
    fig.savefig(OUT / name, facecolor=PAPER)
    plt.close(fig)


def tierlist(r, c):
    """One row per tier; without supported tiers, one row of ranks."""
    placed = r[r.firm_rank]
    if c["tiers_supported"]:
        rows = [(str(i + 1), [r[r.character == x].iloc[0] for x in t]) for i, t in enumerate(c["tiers"])]
    else:
        rows = [("", [x for _, x in placed.iterrows()])]
    rows.append(("?", [r[r.character == x].iloc[0] for x in c["unplaced"]]))
    per, W, H = 6, 1.72, .82
    lines = [max(1, -(-len(x) // per)) for _, x in rows]
    h = sum(n * H + .16 for n in lines) + 2.35
    fig = plt.figure(figsize=(12, h))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set(xlim=(0, 12), ylim=(0, h))
    ax.axis("off")
    ax.text(.3, h - .3, "Super Smash Bros. Melee: which characters win between equal players", size=17, weight="bold", va="top")
    sub = (f"Expected offline win rate at top-64 level, from {c['games'] / 1e6:.2f} million games to June 2024, 88% of them online. "
           + ("A new tier starts only where the evidence\nputs the tier's first character above the next one. " if c["tiers_supported"]
              else "The checks do not support\n\"A is above B\" claims, so no tier lines are drawn. ")
           + "Small print: win rate, then the 95% rank interval.")
    ax.text(.3, h - .72, sub, size=9.5, color=SOFT, va="top", linespacing=1.45)
    y = h - 1.5
    for k, ((name, chars), n) in enumerate(zip(rows, lines)):
        top, height = y, n * H
        last = name == "?"
        col = "#d9d9d9" if last else TIERS[min(k, len(TIERS) - 1)]
        ax.add_patch(plt.Rectangle((.3, top - height), .95, height, color=col, lw=0))
        ax.text(.775, top - height / 2, name or "All", size=20 if not last else 18, weight="bold", ha="center", va="center",
                color=PAPER if not last and k < 3 else INK)
        for j, x in enumerate(chars):
            a, b = 1.35 + (j % per) * W, top - (j // per) * H
            ax.add_patch(plt.Rectangle((a, b - H + .05), W - .07, H - .05, color="#f3f3f3", lw=0))
            ax.text(a + .09, b - .27, f"{x['rank']}. {x.character}" + ("†" if x.carried_over_from_online else ""), size=8.2 if len(x.character) > 14 else 9.5, weight="bold", va="center")
            ax.text(a + .09, b - .56, f"{100 * x.strength:.1f}%   {x.rank_low} to {x.rank_high}", size=8.5, color=SOFT, va="center")
        y -= height + .16
    ax.text(.3, y - .12, "\"?\" means not enough evidence to place: one player supplies too much of it, or too few play the character at this level.\n"
            "The order is the estimate, not a claim that one is above the next. † Too few offline games: carried over from online play.", size=9, color=SOFT, va="top", linespacing=1.6)
    save(fig, "tierlist.png")


def intervals(r):
    r = r.sort_values("rank", ascending=False)
    y = np.arange(len(r))
    fig = plt.figure(figsize=(9, 9.6))
    ax = fig.add_axes([.2, .07, .76, .8])
    ax.hlines(y, r.rank_best_in_checks, r.rank_worst_in_checks, color="#cfcfcf", lw=7, label="Range over all check refits")
    ax.hlines(y, r.rank_low, r.rank_high, color=BLUE, lw=2, label="95% interval")
    f = r.firm_rank.to_numpy()
    ax.scatter(r["rank"][f], y[f], s=60, color=BLUE, edgecolor=PAPER, lw=1.5, zorder=3, label="Estimate, firm rank")
    ax.scatter(r["rank"][~f], y[~f], s=48, facecolor=PAPER, edgecolor=BLUE, lw=1.8, zorder=3, label="Estimate, not enough evidence")
    ax.set_yticks(y, r.character)
    ax.set(xlim=(.3, 26.7), ylim=(-.7, len(r) - .3), xlabel="Rank (1 is best)")
    ax.set_xticks([1, 5, 10, 15, 20, 26])
    ax.grid(axis="x")
    ax.legend(loc="upper right", frameon=False, fontsize=9)
    title(fig, "How sure each rank is", "Strength at top-64 level, offline. Wide bars mean the data cannot tell.", gap=.035)
    save(fig, "rank_intervals.png")


def matchups(r):
    order = r.sort_values("rank").character.tolist()
    m = pd.read_csv(OUT / "matchups.csv", index_col=0).loc[order, order].to_numpy() * 100
    np.fill_diagonal(m, np.nan)
    cm = LinearSegmentedColormap.from_list("d", ["#dc3c3d", "#f3a9a4", "#efefef", "#9dc8f7", "#1757ac"])
    cm.set_bad(PAPER)
    fig = plt.figure(figsize=(12, 12.2))
    ax = fig.add_axes([.125, .02, .845, .775])
    lim = max(10, np.ceil(np.nanmax(abs(m - 50))))
    im = ax.pcolormesh(m, cmap=cm, vmin=50 - lim, vmax=50 + lim, edgecolor=PAPER, lw=1.2)
    for i in range(26):
        for j in range(26):
            if i != j:
                ax.text(j + .5, i + .5, f"{m[i, j]:.0f}", ha="center", va="center", size=7.5, color=PAPER if abs(m[i, j] - 50) > .72 * lim else INK)
    ax.set_xticks(np.arange(26) + .5, order, rotation=55, ha="left", size=9)
    ax.set_yticks(np.arange(26) + .5, order, size=9)
    ax.xaxis.tick_top()
    ax.invert_yaxis()
    ax.spines[:].set_visible(False)
    c = fig.add_axes([.71, .955, .26, .012])
    b = fig.colorbar(im, cax=c, orientation="horizontal")
    b.outline.set_visible(False)
    b.ax.tick_params(labelsize=8)
    title(fig, "Estimated matchups between equal players", "The row character's chance to win a game, in percent. Offline, on mains. Rare matchups are pulled\n"
          "towards what the two characters' overall strengths predict.", gap=.03)
    save(fig, "matchups.png")


def history(r):
    o = pd.read_csv(DATA / "official_lists.csv", parse_dates=["date"])
    e = pd.read_csv(OUT / "experts.csv").set_index("character")
    now = pd.read_csv(DATA / "expert_lists.csv", parse_dates=["date"]).date.max()
    order = r.sort_values("rank").character.tolist()
    fig, axes = plt.subplots(5, 6, figsize=(12, 10.4), sharex=True, sharey=True)
    fig.subplots_adjust(left=.05, right=.985, top=.86, bottom=.05, hspace=.38, wspace=.12)
    for ax, c in zip(axes.ravel(), order + [None] * 4):
        if c is None:
            ax.axis("off")
            continue
        t = o[o.character == c].sort_values("date")
        ax.plot(t.date, t["rank"], color=BLUE, lw=2, solid_capstyle="round", label="Official list")
        ax.scatter([now], [e.expert_rank[c]], s=46, color=ORANGE, edgecolor=PAPER, lw=1.2, zorder=3, label="Average of six experts, 2025-26")
        ax.scatter([pd.Timestamp("2024-06-23")], [r.set_index("character")["rank"][c]], s=46, color=AQUA, marker="D", edgecolor=PAPER, lw=1.2, zorder=3,
                   label="This project's strength rank")
        ax.set_title(c, size=9.5, loc="left", pad=3, color=INK)
        ax.set(ylim=(27, 0), xlim=(pd.Timestamp("2002-01-01"), pd.Timestamp("2028-01-01")))
        ax.set_yticks([1, 13, 26])
        ax.set_xticks([pd.Timestamp(f"{y}-01-01") for y in (2005, 2015, 2025)], ["2005", "2015", "2025"])
        ax.tick_params(labelsize=8, labelcolor=SOFT)
        ax.grid(axis="y")
    h, l = axes[0, 0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower right", bbox_to_anchor=(.985, .06), frameon=False, fontsize=9.5)
    title(fig, "Where each character has been ranked since 2002", f"Rank on the {o.list.nunique()} official community lists, with today's expert average and this project's estimate. 1 is best.", gap=.032)
    save(fig, "tier_history.png")


def three_views(r):
    """Each agent, the human estimate and the experts, one row per character."""
    e = pd.read_csv(OUT / "experts.csv").set_index("character").expert_rank
    a = pd.read_csv(OUT / "ai_ranks.csv").set_index("character")
    r = r.sort_values("rank", ascending=False)
    y = np.arange(len(r))
    fig, axes = plt.subplots(1, len(a.columns), figsize=(4.1 * len(a.columns) + 1, 9.6), sharey=True)
    axes = np.atleast_1d(axes)
    fig.subplots_adjust(left=.145, right=.985, top=.83, bottom=.06, wspace=.08)
    for ax, k in zip(axes, a.columns):
        v = np.c_[r.rank_without_ai, e[r.character], a[k][r.character]]
        ax.hlines(y, v.min(1), v.max(1), color="#d4d4d4", lw=2)
        for i, col, mk, lab in ((2, AQUA, "D", "AI self-play"), (1, ORANGE, "s", "Average of six experts"), (0, BLUE, "o", "Human results")):
            near = (np.abs(v - v[:, [i]]) < .6).sum(1) > 1    # markers that would hide each other sit above and below the line
            x, off = v[:, i], np.where(near, (i - 1) * .24, 0)
            ax.scatter(x, y + off, s=50, color=col, marker=mk, edgecolor=PAPER, lw=1.2, zorder=3, label=lab)
        ax.set_title(k, size=11, loc="left", color=INK)
        ax.set(xlim=(.2, 26.8), ylim=(-.7, len(r) - .3), xlabel="Rank (1 is best)")
        ax.set_xticks([1, 10, 20, 26])
        ax.grid(axis="x")
    axes[0].set_yticks(y, r.character)
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="upper left", bbox_to_anchor=(.01, .915), ncol=3, frameon=False, fontsize=9.5)
    title(fig, "AI, human results and experts", "AI ranks come from an agent playing itself, so they mix a character's strength with the agent's skill at it.", gap=.033)
    save(fig, "ai_human_expert.png")


def complete():
    """ranks.csv with the answers to the other two questions beside each rank."""
    r = pd.read_csv(OUT / "ranks.csv")
    e = pd.read_csv(OUT / "experts.csv").set_index("character")
    r["expert_average_position"] = r.character.map(e.average_position)
    if (OUT / "viability.csv").exists():
        v = pd.read_csv(OUT / "viability.csv").set_index("character")
        r["simulated_major_win"], r["with_second_character"] = r.character.map(v.win_a_major), r.character.map(v.with_second)
    r.to_csv(OUT / "ranks.csv", index=False)
    return r


def main():
    r = complete()
    c = json.loads((OUT / "claims.json").read_text())
    assert set(r.character) == set(CHARS)
    tierlist(r, c), intervals(r), matchups(r), history(r)
    if (OUT / "ai_ranks.csv").exists():
        three_views(r)
    print("charts drawn in", OUT)


if __name__ == "__main__":
    main()
