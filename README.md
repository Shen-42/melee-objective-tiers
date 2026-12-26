# Melee characters, ranked from evidence

**Which Melee characters win when both players are equally good?** This project estimates it for all 26 by comparing players with themselves on different characters, in 456,589 games up to June 2024. It sets that answer beside expert opinion and AI play.

**[Read the findings](docs/findings.md)**

> The human ranking is uncertain, and its tiers failed this project's own checks. The order is an estimate, not proof that one character is better than another.

## The tier lists

**Human play.** The estimated win rate between equal players at the level of a top-64 finisher at a large offline tournament. Common opponents are strong characters, so the average is below 50%. A `?` means not enough evidence.

![Tier list from human results](out/tierlist_human.png)

**Experts.** The average place given by 24 players, each ranked in the world top 100 at some point. Lower is better. This is opinion.

![Tier list from 24 experts](out/tierlist_experts.png)

**AI play.** The average place across three AI agents that each played against themselves. Two are related and share one vote. Lower is better. It mixes a character's strength with how well the AI plays it.

![Tier list from AI play](out/tierlist_ai.png)

**All three compared.** Each row starts at a character's human rank. Marks to the left are higher, marks to the right lower.

![The three lists compared, character by character](out/tierlists_compared.png)

All three put Sheik in the top six and Bowser in the bottom two. They differ most on Zelda, who is 4th in human results on thin evidence, 23rd with experts and 21st in AI play. Falco is 15th, 3rd and 4th.

## Why this exists

Tier lists are votes. A vote can't separate a strong character from one that strong players happen to pick. Someone who plays two characters gives a fairer test, because the player stays the same.

## What you can see

- **How sure each rank is.** [Ice Climbers, Jigglypuff and Peach are near the top](out/rank_intervals.png). Most in the middle have a range more than ten places wide.
- **Who beats whom.** [The higher-ranked character usually wins](out/matchups.png). Peach beating Ice Climbers is the biggest exception. Rare matchups are part guesswork.
- **How opinion has changed.** [Every official list from 2002 to 2021](out/tier_history.png), with the 24 experts and this project beside it.
- **Where the three lists disagree.** [AI play agrees with experts more than with human results](out/tierlists_compared.png). The AIs learned from human games, so this does not prove the experts right.

## How it works

A statistical model gives every player a skill and every character a strength. It allows for matchups, for playing online, and for being less practiced on a second character. 88% of the games were online, so the offline estimates lean on online play. The rules were written down before the results were seen.

The full story is in the [findings](docs/findings.md) and the [design](docs/designs/design.md).

## What failed

- **Tests on made-up data.** On small simulated data sets with known answers, the model did not recover the order well enough.
- **Too few clear pairs.** Only 40% of the character pairs with enough evidence could be put in order. The target was half.
- **Forecasts.** On games from 2024, a general-purpose prediction method and a model that ignores characters both beat this one.
- **Later tier lists.** The ranks did not help predict them.
- **Players choose their characters.** If people pick up Ice Climbers only when it suits them, Ice Climbers look too strong. The model tries to correct for this.

## Run it locally

You need Python 3.12.

```bash
# Redraw all eight images from out/ (under a minute)
make setup
make report

# Rebuild everything from the raw games
# (10 hours, a graphics card and 12 GB of memory)
make fetch test analysis
```

On a Mac, NVIDIA's packages don't install. Replace `make setup` with:

```bash
python3.12 -m venv .venv
grep -vE "cuda|cupy|nvidia|nvmath" requirements.lock > /tmp/mac.txt
.venv/bin/pip install -r /tmp/mac.txt
```

## Links

| | |
| --- | --- |
| Findings | [docs/findings.md](docs/findings.md) |
| Guide to the data files | [out/README.md](out/README.md) |
| All 26 ranks | [out/ranks.csv](out/ranks.csv) |
| The 24 experts and their rankings | [data/expert_panel_people.csv](data/expert_panel_people.csv) |
| Design | [docs/designs/design.md](docs/designs/design.md) |
| Decisions, research | [decisions](docs/decisions.md), [research](docs/research.md) |

## Built with

Python, NumPy, SciPy, pandas, CuPy, Matplotlib and Pillow, with Dolphin for the AI games.

## Data and credits

- Match results from [The Player Database](https://github.com/smashdata/ThePlayerDatabase), release v2024.06.23.
- AI agents: [Faynt Arena](https://huggingface.co/frisson-labs/Faynt-10M-Arena), [Faynt Expert](https://huggingface.co/frisson-labs/Faynt-10M-Expert) and [slippi-ai](https://github.com/vladfi1/slippi-ai).
- Expert lists by the 24 players in [this table](data/expert_panel_people.csv), each with a link. Many were read from videos by [Zain](https://www.youtube.com/watch?v=YhqihLLUDcE) and [The Wild Chicken](https://www.youtube.com/watch?v=7F--eEbb77Y).
- World rankings and official tier lists from [SmashWiki](https://www.ssbwiki.com/).
- Character portraits are Nintendo's and come from SmashWiki.
- The method builds on [Kasumovic](https://www.ijesports.org/publication/152/galley/download/157), who separated player from character in Australian and New Zealand matches.
- Text in the images is set in [Arimo](https://github.com/googlefonts/arimo), under the [SIL Open Font License](assets/fonts/OFL.txt).
