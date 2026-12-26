# Melee characters, ranked from evidence

**Which Melee characters win when both players are equally good?** This project estimates an answer for all 26 from 456,589 games played up to June 2024, by comparing players with themselves on different characters. It sets that answer beside expert opinion and AI play.

**[Read the findings](docs/findings.md)**

> The human ranking is uncertain, and its tiers failed this project's own checks. It is an estimate, not proof that one character is better than another.

## The tier lists

**Human play.** The number is a character's estimated win rate when both players are as good as a top-64 finisher at a large offline tournament. The average is below 50% because the most common opponents are stronger than average. A `?` means not enough evidence.

![Tier list from human results](out/tierlist_human.png)

**Experts.** The number is the average place given by 24 players, each ranked in the world top 100 at some point, so lower is better. This is opinion.

![Tier list from 24 experts](out/tierlist_experts.png)

**AI play.** The number is the average place across three AI programs, so lower is better. Two of them are related and share one vote.

![Tier list from AI play](out/tierlist_ai.png)

**All three compared.** The blue line is each character's human rank. Marks to its left mean that experts or AI rank the character higher. Right means lower.

![The three lists compared, character by character](out/tierlists_compared.png)

All three lists put Sheik in the top six and Bowser in the bottom two. They differ most on Zelda, who is 4th in human results on thin evidence, 23rd with experts and 21st in AI play. Falco is 15th, 3rd and 4th.

## Why this exists

Most tier lists are votes, and a vote can't separate a strong character from one that strong players happen to pick.

## What you can see

- **How sure each rank is.** [Ice Climbers, Jigglypuff and Peach are near the top](out/rank_intervals.png), but most in the middle have a range more than ten places wide.
- **Who beats whom.** [The higher-ranked character usually wins](out/matchups.png), and Peach beating Ice Climbers is the biggest exception. Rare matchups are part guesswork.
- **How opinion has changed.** [Every official list from 2002 to 2021](out/tier_history.png), with the 24 experts and this project beside it.
- **Where the three lists disagree.** [AI play agrees with experts more than with human results](out/tierlists_compared.png). That does not prove the experts right, because the AIs learned from human games.

## How the research was done

**Human play.** The games come from a public database of tournament sets played since 2015. 88% of the games were online, so the offline estimates lean on online play. A win can come from the player or the character, so the model compares people with themselves. A made-up example: Sam wins 60% of games with Fox and 50% with Roy against equal opponents. Sam is the same person in both, so the gap points to the characters, after allowing for Sam having practiced Fox more.

**Experts.** Anyone who had been in a published world top 100 qualified. The target was 50 players, but a search for 271 by name found only 24 with a complete, readable list from 2021 or later. Each list was read twice. The average drops each character's highest and lowest placement.

**AI play.** Faynt Arena, Faynt Expert and slippi-ai each played against themselves with every character, 21,102 games in all. An AI can be better with some characters than others, so its results mix a character's strength with its own skill.

**Checks.** The rules were fixed before the results were seen. The model was tested on made-up data with known answers, and the ranking was redone under 48 different choices of data or assumptions. It did not pass every test, as "What failed" shows. The [findings](docs/findings.md) and [design](docs/designs/design.md) have the details.

## What failed

- **Tests on made-up data.** In small data sets, the model did not recover the known order well enough, so the tiers are not supported.
- **Too few clear pairs.** Only 40% of the character pairs with enough evidence could be put in order. The target was half.
- **Forecasts.** On games from 2024, a general-purpose method and a model that ignores characters both predicted winners better.
- **Later tier lists.** The ranks did not help predict them.
- **Players choose their characters.** If people pick up Ice Climbers only when it suits them, Ice Climbers look too strong. The model tries to correct for this but can't prove that it did.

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

NVIDIA's packages don't install on a Mac, so replace `make setup` with:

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
