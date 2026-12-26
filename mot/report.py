"""Redraws every image from the summaries in out/. No fitting.

    python -m mot.report
"""
import json

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from . import tierlist
from .common import CHARS, DATA, OUT
from .style import (AI, BODY, EXPERT, GRID, HUMAN, INK, LINE, MARGIN, PANEL, PAPER, SMALL, SOFT, WIDTH, canvas, dot, face, header, save, text)

LETTERS = ["S", "A", "B+", "B-", "C+", "C-", "D", "F"]


# ---------------------------------------------------------------- tier lists
def human_list(r, c):
    s = r.set_index("character")
    names = [*zip(("S", "A", "B", "C"), ("S", "A", "B+", "C+"), c["tiers"]), ("?", "F", c["unplaced"])]
    tiers = [(label, style, [(str(s["rank"][x]), x, f"{100 * s.strength[x]:.1f}") for x in sorted(members, key=lambda x: s["rank"][x])]) for label, style, members in names]
    caption = ("Human play. The number is the estimated win rate (%) when both players are as good as a top-64 finisher at a large tournament. The letters are a visual "
               "grouping that failed this project's own checks, so they do not show that one character is better than another. ? means not enough evidence.")
    tierlist.draw(tiers, caption).save(OUT / "tierlist_human.png", optimize=True)


def grouped(t, rank, value):
    """Eight tiers from average places."""
    rows, tiers = iter(t.to_dict("records")), []
    for name, n in zip(LETTERS, tierlist.split(t[value], len(LETTERS))):
        tiers.append((name, name, [(str(x[rank]), x["character"], f"{x[value]:.2f}") for x in (next(rows) for _ in range(n))]))
    return tiers


def expert_list(e, p):
    caption = (f"Experts. The number is the average place given by {p['voters']} players who have each been ranked in the world top 100, so lower is better. "
               f"Their lists date from {p['first_year']} to {p['last_year']}. This is opinion.")
    tierlist.draw(grouped(e, "expert_rank", "average_place"), caption).save(OUT / "tierlist_experts.png", optimize=True)


def ai_list(a):
    caption = ("AI play. The number is the average place across three AI agents playing themselves, so lower is better. Two are related and share one vote. The result mixes a character's strength with how well "
               "the AI plays it, and the AIs learned from human games.")
    tierlist.draw(grouped(a, "ai_rank", "average_place"), caption).save(OUT / "tierlist_ai.png", optimize=True)


# ---------------------------------------------------------------- charts
def name(ax, x, y, row, size=BODY, **k):
    """A character's name. Those without enough evidence are gray and carry a question mark."""
    text(ax, x, y, row.character + ("" if row.firm_rank else " ?"), size, INK if row.firm_rank else SOFT, **k)


def intervals(r):
    """How sure is each rank?"""
    top, step = 178, 31
    fig, ax = canvas(top + 26 * step + 62)
    header(ax, ["Three characters are near the top.", "The order of the middle is mostly unknown."],
           ["Each bar covers the ranks a character could have (the 95% interval from human results),", "and the dot is the best estimate. The shorter the bar, the surer the rank."])
    X = lambda k: 262 + (k - 1) * 18.4
    end = top + 26 * step
    for k in (1, 5, 10, 15, 20, 26):
        ax.plot([X(k)] * 2, [top - 8, end - 8], color=GRID, lw=.8, zorder=0)
        text(ax, X(k), top - 20, str(k), SMALL, SOFT, ha="center")
    text(ax, X(1) - 14, top - 20, "Rank", SMALL, SOFT, ha="right")
    text(ax, 806, top - 20, "Range", SMALL, SOFT, ha="right")
    for i, x in enumerate(r.sort_values("rank").itertuples()):
        y = top + (i + .3) * step
        face(ax, x.character, MARGIN + 13, y, 26, faded=not x.firm_rank)
        name(ax, MARGIN + 36, y, x)
        if x.firm_rank:
            ax.plot([X(x.rank_low), X(x.rank_high)], [y, y], color=HUMAN, alpha=.5, lw=8 * .72, solid_capstyle="butt", zorder=2)
        else:
            ax.plot([X(x.rank_low), X(x.rank_high)], [y, y], color=LINE, lw=2 * .72, ls=(0, (3, 2)), zorder=2)
        dot(ax, X(x.rank), y, HUMAN, 14, hollow=not x.firm_rank)
        text(ax, 806, y, f"{x.rank_low} to {x.rank_high}", SMALL, SOFT, ha="right")
    y = end + 20
    ax.plot([MARGIN, MARGIN + 36], [y, y], color=LINE, lw=2 * .72, ls=(0, (3, 2)))
    dot(ax, MARGIN + 18, y, HUMAN, 14, hollow=True)
    text(ax, MARGIN + 46, y, "A gray name, dashed line and \"?\" mean not enough evidence to place this character.", SMALL, SOFT)
    save(fig, "rank_intervals.png")


def matchups(r):
    """Who beats whom?"""
    s = r.sort_values("rank").reset_index(drop=True)
    order = s.character.tolist()
    m = pd.read_csv(OUT / "matchups.csv", index_col=0).loc[order, order].to_numpy() * 100
    low, side = 55, 24.6
    left, top = 184, 178
    fig, ax = canvas(top + 26 * side + 98)
    upsets = [(i, j) for i in range(26) for j in range(i) if m[i, j] >= low]
    best = max(upsets, key=lambda q: m[q])
    assert (order[best[0]], order[best[1]]) == ("Peach", "Ice Climbers")
    header(ax, ["The higher-ranked character usually wins.", "Peach beating Ice Climbers is the biggest exception."],
           ["Read along a row: green means the character on the left is favored, pink the one on top.", f"Numbered boxes are upsets: the lower-ranked character wins {low}% or more of games."])
    cm = LinearSegmentedColormap.from_list("d", ["#e0609f", "#8d4a6c", "#383838", "#5f7f36", "#a3cf4e"])
    lim = 38
    for i in range(26):
        y = top + (i + .5) * side
        face(ax, order[i], left - 16, y, 22, faded=not s.firm_rank[i])
        name(ax, left - 32, y, s.loc[i], SMALL, ha="right")
        face(ax, order[i], left + (i + .5) * side, top - 15, 22, faded=not s.firm_rank[i])
        for j in range(26):
            if i != j:
                ax.add_patch(plt.Rectangle((left + j * side + .7, top + i * side + .7), side - 1.4, side - 1.4, color=cm((m[i, j] - 50 + lim) / (2 * lim)), lw=0))
    for i, j in upsets:
        ax.add_patch(plt.Rectangle((left + j * side + 1.2, top + i * side + 1.2), side - 2.4, side - 2.4, fc="none", ec=INK, lw=1.2, zorder=4))
        text(ax, left + (j + .5) * side, top + (i + .5) * side + .5, f"{m[i, j]:.0f}", SMALL, INK, bold=True, ha="center", zorder=5)
    y = top + 26 * side + 26
    for k in range(120):
        ax.add_patch(plt.Rectangle((left + 118 + k * 2, y - 6), 2.2, 12, color=cm(k / 119), lw=0))
    text(ax, left + 108, y, f"wins {50 - lim}%", SMALL, SOFT, ha="right")
    text(ax, left + 118 + 250, y, f"wins {50 + lim}%", SMALL, SOFT)
    text(ax, left + 118 + 120, y + 18, "50%, even", SMALL, SOFT, ha="center")
    text(ax, MARGIN, y + 44, "Rows and columns are in rank order. Gray portraits mean not enough evidence. Rare matchups are partly guesses.", SMALL, SOFT)
    save(fig, "matchups.png")


def history(r, e, p):
    """How has opinion of each character changed, and where does this project disagree?"""
    o = pd.read_csv(DATA / "official_lists.csv", parse_dates=["date"])
    s = r.set_index("character")
    s["expert"] = e.set_index("character").expert_rank
    s["gap"] = (s["rank"] - s.expert).abs()
    s = s.sort_values(["gap", "rank"], ascending=[False, True]).reset_index()
    far = 7
    big, small = s[s.gap >= far], s[s.gap < far]
    assert len(big) == 9
    worst = big.iloc[0]
    fig, ax = canvas(1286)
    header(ax, [f"Players have rated {worst.character} low since 2003.", f"This project puts {worst.character} {worst['rank']}th, but on thin evidence."] if worst.character == "Zelda" else ["", ""],
           [f"The light line is the rank on the {o.list.nunique()} official lists from 2002 to 2021, with 1st at the top.", f"Characters that experts and this project place {far} or more places apart come first."])
    y = 164
    for x, c, t in ((MARGIN + 6, EXPERT, f"Average of {p['voters']} experts"), (MARGIN + 220, HUMAN, "This project (bar: possible ranks)"), (MARGIN + 486, None, "This project, not enough evidence")):
        dot(ax, x, y, c or HUMAN, 13, hollow=c is None)
        text(ax, x + 14, y, t, SMALL, INK)
    year = lambda d: d.year + d.day_of_year / 366
    def panel(x, x0, y0, w, h, large):
        ax.add_patch(plt.Rectangle((x0, y0), w, h, color=PANEL, lw=0))
        side = 32 if large else 24
        face(ax, x.character, x0 + 8 + side / 2, y0 + 8 + side / 2, side, faded=not x.firm_rank)
        name(ax, x0 + side + 16, y0 + 8 + side / 2 + .5, x, (17 if len(x.character) < 15 else BODY) if large else SMALL if len(x.character) < 13 else 13, bold=large)
        a, b = x0 + (30 if large else 12), x0 + w - (52 if large else 38)
        t0, t1 = y0 + side + 24, y0 + h - (28 if large else 12)
        X, Y = (lambda v: a + (v - 2002) / 19.3 * (b - a)), (lambda v: t0 + (v - 1) / 25 * (t1 - t0))
        for k in (1, 26):
            ax.plot([a, x0 + w - 8], [Y(k)] * 2, color="#454545", lw=.7, zorder=1)
            if large:
                text(ax, a - 7, Y(k), str(k), SMALL, SOFT, ha="right")
        t = o[o.character == x.character].sort_values("date")
        ax.plot([X(year(d)) for d in t.date], [Y(v) for v in t["rank"]], color="#d0d0d0", lw=1.6 if large else 1.3, zorder=2, solid_joinstyle="round")
        q = b + (16 if large else 12)
        dot(ax, q - 6, Y(x.expert), EXPERT, 13 if large else 11)
        ax.plot([q + 9] * 2, [Y(x.rank_low), Y(x.rank_high)], color=HUMAN, alpha=.45, lw=4 if x.firm_rank else 1.6, ls="-" if x.firm_rank else (0, (2, 1.2)), solid_capstyle="butt", zorder=3)
        dot(ax, q + 9, Y(x["rank"]), HUMAN, 13 if large else 11, hollow=not x.firm_rank)
        if large:
            for v, z in ((2002, "2002"), (2021, "2021")):
                text(ax, X(v), t1 + 16, z, SMALL, SOFT, ha="left" if v == 2002 else "right")
            text(ax, x0 + w - 10, y0 + 8 + side / 2, f"{x.gap:.0f} apart", SMALL, SOFT, ha="right")
    w, h, g = 250, 200, 16
    for i, x in big.iterrows():
        panel(x, MARGIN + i % 3 * (w + g), 190 + i // 3 * (h + 12), w, h, True)
    text(ax, MARGIN, 190 + 3 * (h + 12) + 14, f"The other {len(small)}, on the same axes, from most to least disagreement", BODY, INK, bold=True)
    w2, h2, g2 = 122, 128, 10
    for i, (_, x) in enumerate(small.iterrows()):
        panel(x, MARGIN + i % 6 * (w2 + g2), 190 + 3 * (h + 12) + 34 + i // 6 * (h2 + 9), w2, h2, False)
    save(fig, "tier_history.png")


def three_views(r, e, a, p):
    """Where do the three tier lists agree and disagree?"""
    s = r.set_index("character")
    ranks = pd.DataFrame(dict(AI=a.set_index("character").ai_rank, Experts=e.set_index("character").expert_rank.rank(method="first").astype(int), Human=s["rank"])).loc[s.index]
    top, step, side = 196, 30, 27
    fig, ax = canvas(top + 26 * step + 86)
    apart = lambda x: (ranks.AI - ranks[x]).abs().mean()
    assert apart("Experts") < apart("Human")
    header(ax, ["AI play agrees with experts more than", "it agrees with human results."],
           ["Each line follows one character through the three lists, so a flat line means agreement.", f"On average, AI is {apart('Experts'):.1f} places from experts and {apart('Human'):.1f} from human results."])
    xs = dict(AI=196, Experts=415, Human=634)
    Y = lambda k: top + (k - .5) * step
    for k, col, t in (("AI", AI, "AI play"), ("Experts", EXPERT, f"{p['voters']} experts"), ("Human", HUMAN, "Human results")):
        dot(ax, xs[k] - 44, top - 22, col, 13)
        text(ax, xs[k] - 32, top - 22, t, BODY, bold=True)
    for ch, v in ranks.iterrows():
        loud = abs(v.Experts - v.Human) >= 8
        for u, w in (("AI", "Experts"), ("Experts", "Human")):
            ax.plot([xs[u] + side / 2 + 2, xs[w] - side / 2 - 2], [Y(v[u]), Y(v[w])], color=(HUMAN if v.Human < v.Experts else EXPERT) if loud else "#5a5a5a",
                    lw=2.6 if loud else 1.1, zorder=2 if loud else 1, ls="-" if s.firm_rank[ch] or not loud else (0, (3, 1.6)), solid_capstyle="round")
        for k, x in xs.items():
            face(ax, ch, x, Y(v[k]), side, faded=k == "Human" and not s.firm_rank[ch])
        text(ax, xs["AI"] - 22, Y(v.AI), f"{ch}  {v.AI}", SMALL, INK, ha="right")
        text(ax, xs["Human"] + 22, Y(v.Human), f"{v.Human}  {ch}" + ("" if s.firm_rank[ch] else " ?"), SMALL, INK if s.firm_rank[ch] else SOFT)
    text(ax, MARGIN, top + 26 * step + 18, "Bold lines mark characters that experts and human results place 8 or more places apart.", SMALL, SOFT)
    text(ax, MARGIN, top + 26 * step + 40, "Blue is higher in human results, orange higher with experts. \"?\" and dashes mean not enough evidence.", SMALL, SOFT)
    text(ax, MARGIN, top + 26 * step + 62, "Human ranks are uncertain, often by five places or more in either direction.", SMALL, SOFT)
    save(fig, "ai_human_expert.png")


def compared(r, e, a):
    """Where do human results, experts and AI play agree, and where do they clash?"""
    s = r[["character", "rank", "rank_low", "rank_high", "firm_rank"]].rename(columns={"rank": "human"})
    s["expert"], s["ai"] = (s.character.map(t.set_index("character")[k]).astype(int) for t, k in ((e, "expert_rank"), (a, "ai_rank")))
    s["gap"] = s.expert - s.human
    s = s.assign(ai_gap=s.ai - s.human).sort_values(["gap", "ai_gap"]).reset_index(drop=True)
    apart = lambda x, y: (s[x] - s[y]).abs().mean()
    first, last = s.iloc[0], s.iloc[-1]
    assert (first.character, last.character) == ("Falco", "Zelda") and ((s.expert - s.ai).abs() <= 3).mean() > .7
    assert s.ai_gap.idxmin() == 0 and s.ai_gap.idxmax() == len(s) - 1
    top, step, far = 288, 30, 8
    fig, ax = canvas(top + 26 * step + 102)
    header(ax, ["Experts and AI mostly agree with each other.", "Both clash with human results on Falco and Zelda."],
           ["The blue line is each character's rank in human results. Rows run from rated higher by experts to rated lower.", f"On average, experts are {apart('expert', 'human'):.1f} places from that line, AI {apart('ai', 'human'):.1f}, and the two are {apart('expert', 'ai'):.1f} from each other."])
    X = lambda k: 364 + k * 15.6

    def expert(name_, x, y, side):
        ax.add_patch(plt.Rectangle((x - side / 2 - 1.6, y - side / 2 - 1.6), side + 3.2, side + 3.2, color=EXPERT, lw=0, zorder=4))
        face(ax, name_, x, y, side, zorder=5)

    # A worked example, which is also the key.
    ax.add_patch(plt.Rectangle((MARGIN - 8, 144), WIDTH - 2 * MARGIN + 16, 62, color=PANEL, lw=0))
    text(ax, MARGIN, 165, "Example:", SMALL, SOFT)
    text(ax, MARGIN, 185, first.character, SMALL, bold=True)
    dot(ax, 120, 175, HUMAN, 14)
    expert(first.character, 350, 175, 26)
    dot(ax, 592, 175, AI, 17)
    for x, one, two in ((136, f"Human results: {first.human}th", "Pale bar: possible ranks"), (374, f"Experts: {first.expert}rd", f"{-first.gap} higher: left of the line"),
                        (608, f"AI play: {first.ai}th", f"{-first.ai_gap} higher: left of the line")):
        text(ax, x, 165, one, SMALL)
        text(ax, x, 185, two, SMALL, SOFT)

    end = top + 26 * step
    text(ax, X(0) - 12, top - 48, "places higher", SMALL, ha="right")
    text(ax, X(0) + 12, top - 48, "places lower", SMALL)
    for k in (-10, -5, 5, 10, 15):
        ax.plot([X(k)] * 2, [top - 12, end], color=GRID, lw=.8, zorder=0)
        text(ax, X(k), top - 24, str(abs(k)), SMALL, SOFT, ha="center")
    ax.plot([X(0)] * 2, [top - 36, end], color=HUMAN, lw=2.2, zorder=1)
    cols = (("human", HUMAN, 708, "Human"), ("expert", EXPERT, 758, "Expert"), ("ai", AI, 800, "AI"))
    for _, c, x, t in cols:
        dot(ax, x, top - 45, c, 12)
        text(ax, x, top - 24, t, SMALL, SOFT, ha="center")
    for i, x in enumerate(s.itertuples()):
        y, loud, at = top + (i + .5) * step, abs(x.gap) >= far, lambda v: X(v - x.human)
        band = "#272727" if i % 2 == 0 else PAPER
        ax.add_patch(plt.Rectangle((MARGIN - 8, y - step / 2), WIDTH - 2 * MARGIN + 16, step, color=band, lw=0, zorder=-1))
        ax.plot([at(x.rank_low), at(x.rank_high)], [y, y], color=HUMAN, alpha=.3, lw=7, ls="-" if x.firm_rank else (0, (.7, .35)), solid_capstyle="butt", zorder=.5)
        name(ax, MARGIN, y, x, bold=loud)
        near, hidden = abs(x.expert - x.ai) <= 1, x.expert == x.human      # a mark drops below a portrait that would hide it
        v = (x.human, x.expert) if near else (x.human, x.expert, x.ai)
        ax.plot([at(min(v)), at(max(v))], [y, y], color=EXPERT if loud else LINE, lw=2.4 if loud else 1.1, ls="-" if x.firm_rank else (0, (3, 1.6)), zorder=2)
        dot(ax, X(0), y + (8 if hidden else 0), HUMAN, 11, hollow=not x.firm_rank, zorder=6 if hidden else 3)
        expert(x.character, at(x.expert), y - (3 if near or hidden else 0), 20)
        dot(ax, at(x.ai), y + (8 if near else 0), AI, 14, zorder=6)
        if loud:
            note = f"{x.gap} lower with experts, thin evidence" if not x.firm_rank else f"{x.gap} lower with experts" if x.gap > 0 else f"{-x.gap} higher with experts"
            left = not x.firm_rank
            text(ax, at(x.rank_low) - 10 if left else max(at(x.rank_high), at(x.ai)) + 12, y, note, SMALL,
                 ha="right" if left else "left", zorder=3, bbox=dict(fc=band, ec="none", pad=1))
        for k, _, xx, _ in cols:
            text(ax, xx, y, str(getattr(x, k)), SMALL, INK if loud else SOFT, bold=loud, ha="center")
    text(ax, MARGIN, end + 26, "Human ranks are uncertain. The pale bar covers the ranks a character could have (95% interval).", SMALL, SOFT)
    text(ax, MARGIN, end + 48, "A \"?\", gray name, hollow dot and dashed line mean not enough evidence for a human rank.", SMALL, SOFT)
    text(ax, MARGIN, end + 70, f"Orange lines: experts are {far} or more places from human results. A mark drops where a portrait would hide it.", SMALL, SOFT)
    save(fig, "tierlists_compared.png")


def complete():
    """ranks.csv with the answers to the other two questions beside each rank. Its expert column is the average of six used by the recorded tests."""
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
    c, p = (json.loads((OUT / f).read_text()) for f in ("claims.json", "expert_panel.json"))
    e, a = pd.read_csv(OUT / "expert_panel.csv"), pd.read_csv(OUT / "ai_combined_ranks.csv")
    assert set(r.character) == set(e.character) == set(a.character) == set(CHARS)
    human_list(r, c), expert_list(e, p), ai_list(a)
    intervals(r), matchups(r), history(r, e, p), three_views(r, e, a, p), compared(r, e, a)
    print("images drawn in", OUT)


if __name__ == "__main__":
    main()
