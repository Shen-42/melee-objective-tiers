# Melee characters, ranked from evidence

**Which Melee characters win when both players are equally good?** This project estimates it from 456,589 tournament games up to June 2024, then compares the answer with two others: what top players think, and what happens when AI plays every character.

The three lists don't agree on who is best. Tournament results point to Ice Climbers, Jigglypuff and Peach, while experts and AI both put Fox first. Falco is near the top for experts and AI but only 15th in results. All three have Sheik near the top and Bowser last or next to last.

**[Read the findings](docs/findings.md)**

> The ranking from results is uncertain, and its tiers failed this project's own checks. It is an estimate, not proof that one character is better than another.

## The tier lists

**Human play.** The number is the percentage of games a character is expected to win when both players are equally good. Ice Climbers have 67.1, so they should win about 67 of 100 such games. "Equally good" here means both play at the level of a top-64 finisher at a large offline tournament. Most numbers are below 50 because the characters people face in tournaments lean toward strong ones. A `?` means not enough evidence.

![Tier list from human results](out/tierlist_human.png)

**Experts.** The number is the average place given by 24 players, each ranked in the world top 100 at some point, so lower is better. Fox has 1.25, close to a perfect 1, because most of them put Fox 1st. This is opinion.

![Tier list from 24 experts](out/tierlist_experts.png)

**AI play.** The number is again an average place, this time across three AI programs that each played against itself. Two of the programs, both called Faynt, are related, so together they count as one. Sheik has 2.00 because the two Faynts average 2nd place for Sheik and the third program also has Sheik 2nd.

![Tier list from AI play](out/tierlist_ai.png)

The letters only group nearby characters and don't mean the same thing on each list. On the human list they shouldn't be trusted at all, as "What failed" explains.

**All three compared.** This chart puts each character's three ranks side by side. The clashes come first, where experts and AI both rank a character well above or below its results. Marth and Yoshi aren't there because only the experts put them far higher, by 8 places each.

![The ranks from results, experts and AI for all 26 characters](out/tierlists_compared.png)

**Falco** is 15th in results, 3rd with experts and 4th in AI play. Results ranks are uncertain, so each one comes with a likely range. Falco's goes no higher than 11th, still well below the other two lists. One possible reason is that experts judge what a character can do in the best hands, while results show what it wins at the skill people reach. Another is popularity. Falco is one of the most played characters, and both experts and AI tend to rate popular characters highly. Neither is proven.

**Zelda** is 4th in results, 23rd with experts and 21st in AI play. This is the biggest gap of all, but Zelda's 4th place shouldn't be trusted. Few people play Zelda at a high level. The method learns the most from people who play both Zelda and another character, and one player supplies 29% of the games from that group. The likely range is anywhere from 1st to 14th.

**Sheik** is 6th in results, 5th with experts and 2nd in AI play. Here the lists nearly agree. That makes a high rank easier to believe, though the AI learned from human games and is not a fully separate opinion.

## Why this exists

Most tier lists are votes, and a vote can't separate a strong character from one that strong players happen to pick. This project tries to pull the two apart using match results.

## What you can see

- **How sure each rank is.** [This chart](out/rank_intervals.png) shows the range of ranks each character could really have. Ice Climbers, Jigglypuff and Peach are near the top, but most in the middle have a range more than ten places wide.
- **Who beats whom.** [The matchup chart](out/matchups.png) shows how often each character is expected to beat each other one. These are estimates, not a count of real wins, and rare matchups are part guesswork. The higher-ranked character is usually favored, and Peach against Ice Climbers is the biggest exception.
- **How opinion has changed.** [This chart](out/tier_history.png) follows every official community tier list from 2002 to 2021, with the 24 experts and this project's ranks beside it.
- **Where the three lists disagree.** [The comparison](out/tierlists_compared.png) shows that AI agrees with experts more than with results, which doesn't prove the experts right.

## How the research was done

**Setting the rules first.** The rules for ranking characters, and for what would count as a failure, were written down before anyone saw the results. Otherwise it would be easy to keep adjusting until the list looked right.

**Human play.** The games come from a public database of tournament sets played since 2015. A win can come from the player or from the character, so counting wins isn't enough. The method looks at people who play more than one character. Here is a made-up example: Sam wins 60% of games with Fox and 50% with Roy, against equally good opponents. Sam is the same person in both, so the gap says something about Fox and Roy, though the method also allows for Sam having practiced one of them more. Many such comparisons together give each character an estimated strength.

Only the first game of each set is used, because using every game skewed one character's result in testing. The 456,589 games are what's left. The list is meant for offline play, but 88% of those games were online, and rare characters have so few offline games that their rank comes mostly from online play.

**Testing the method.** To see whether the method can find the right answer, it was also run on made-up tournaments where the true strength of each character was known. The real ranking was then checked 48 more ways, for example by leaving out one top player or using only offline games. This shows whether the list depends on one choice or one person. Ice Climbers, Jigglypuff and Peach stayed in the top four in all 48, though the likely range, which also counts luck in the games, says Peach could be as low as 6th. The method failed some of its other tests, listed below.

**AI play.** Faynt Arena, Faynt Expert and slippi-ai each played against itself with every character, 21,102 games in all. This takes human players out of the question, but an AI plays some characters better than others, so a high rank can mean a strong character or one the AI plays well.

**Experts.** Anyone who had been in a published world top 100 qualified. The target was 50 people, but a search for 271 ranked players by name found only 24 with a complete, readable list from 2021 or later. Each list was read twice to catch mistakes. Each character's highest and lowest votes were dropped so that one unusual vote can't move the average much.

The [findings](docs/findings.md) and the [design](docs/designs/design.md) have the full details.

## What failed

- **Finding a known order.** On small made-up tournaments, the method's order was further from the true one than the target allowed, and one full-size test failed narrowly too. So the letters on the human tier list are not supported. Treat them as decoration.
- **Too few clear pairs.** Take any two characters with enough evidence. The method could say with confidence which is stronger for only 40% of such pairs, and the target was half. If two characters are close on the human list, don't assume the higher one is better.
- **Predicting games.** On games from 2024, a general prediction program, not built for Melee, did better than this method, and so did one that ignores characters and looks only at the players. Don't use the list to guess who wins a set.
- **Predicting later tier lists.** Adding these ranks to an older tier list did not help predict a newer one. Don't read the list as a sign of where opinion is heading.
- **Ruling out player choice.** People choose their characters. If players pick up Ice Climbers only when it suits them, Ice Climbers look too strong. The method tries to correct for this but can't prove that it did, so even the top of the list could be wrong.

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
- AI programs: [Faynt Arena](https://huggingface.co/frisson-labs/Faynt-10M-Arena), [Faynt Expert](https://huggingface.co/frisson-labs/Faynt-10M-Expert) and [slippi-ai](https://github.com/vladfi1/slippi-ai).
- Expert lists by the 24 players in [this table](data/expert_panel_people.csv), each with a link. Many were read from videos by [Zain](https://www.youtube.com/watch?v=YhqihLLUDcE) and [The Wild Chicken](https://www.youtube.com/watch?v=7F--eEbb77Y).
- World rankings and official tier lists from [SmashWiki](https://www.ssbwiki.com/).
- Character portraits are Nintendo's and come from SmashWiki.
- The method builds on [Kasumovic](https://www.ijesports.org/publication/152/galley/download/157), who separated player from character in Australian and New Zealand matches.
- Text in the images is set in [Arimo](https://github.com/googlefonts/arimo), under the [SIL Open Font License](assets/fonts/OFL.txt).
