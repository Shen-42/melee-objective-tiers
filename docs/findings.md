# Findings

This page holds the full results, and its numbers come from the files in `out/`. The rules were fixed in the [design](designs/design.md) before any code was written, and [decisions.md](decisions.md) records what happened along the way.

## 1. The ranking

Strength is the win rate to expect from a character when both players are equally good. It is set at top-64 level, offline, for a player on their main, against the mix of characters seen in large offline tournaments. Top-64 level is the average rating of top-64 finishers at those tournaments, which is higher than 99.6% of rated players.

The estimate uses the first game of each set, and only games that name both characters. That gives 456,589 games between 9,260 players who have at least 20 of them. The 24,140 players with fewer are left out, and 122,990 of 579,579 named first games go with them. In forecasts such players count as average.

**The data are mostly online.** Only 53,533 of the fitted games (11.7%) were played offline. The model allows each character to be stronger or weaker online, but for rare characters there is so little offline play that the offline estimate is mostly the online one. In first games at top-64 level the data hold 403 offline games with Ice Climbers, 7 with Roy, and none with Zelda, Ness or Pichu. † marks characters that fail the evidence tests on offline games alone, so their offline rank is carried over from online play.

The 95% interval is the range of ranks that fits the evidence, so a wide one means an uncertain rank. "Checks" is the lowest and highest rank over all 48 checks, which change the data or the assumptions (section 9). Ice Climbers, Jigglypuff and Peach stay in the top four in all 48 checks, Roy stays 23rd to 25th, and Fox 7th to 11th. "Experts" is the rank from the average of 24 top players (section 7). "Switchers" counts players with at least 10 named games on the character and 10 on another one.

| Rank | Character | Win rate | 95% interval | Checks | Switchers | Experts | AI: Arena | AI: Expert | AI: slippi-ai | Simulated major win |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | Ice Climbers | 67.1% | 1 to 3 | 1 to 3 | 295 | 8 | 4 | 3 | 3 | 42% |
| 2 | Jigglypuff | 66.3% | 1 to 3 | 1 to 4 | 785 | 4 | 5 | 9 | 7 | 44% |
| 3 | Peach | 58.2% | 2 to 6 | 1 to 4 | 615 | 7 | 10 | 7 | 9 | 24% |
| 4 | Zelda*† | 56.8% | 1 to 14 | 3 to 12 | 133 | 23 | 21 | 20 | 20 | 31% |
| 5 | Luigi | 54.9% | 3 to 11 | 3 to 10 | 343 | 11 | 8 | 11 | 10 | 24% |
| 6 | Sheik | 53.5% | 3 to 10 | 4 to 6 | 1547 | 5 | 3 | 1 | 2 | 23% |
| 7 | Donkey Kong | 50.0% | 3 to 18 | 6 to 15 | 245 | 14 | 12 | 12 | 13 | 26% |
| 8 | Fox | 48.7% | 6 to 13 | 7 to 11 | 3143 | 1 | 1 | 2 | 1 | 17% |
| 9 | Pikachu | 48.0% | 4 to 20 | 5 to 13 | 247 | 10 | 15 | 13 | 15 | 20% |
| 10 | Marth | 47.1% | 6 to 16 | 5 to 13 | 1706 | 2 | 7 | 6 | 6 | 15% |
| 11 | Mr. Game & Watch† | 43.8% | 5 to 22 | 7 to 20 | 178 | 19 | 20 | 16 | 22 | 17% |
| 12 | Samus | 43.8% | 6 to 21 | 6 to 20 | 265 | 13 | 13 | 14 | 14 | 10% |
| 13 | Captain Falcon | 43.5% | 9 to 20 | 9 to 17 | 1279 | 6 | 6 | 4 | 4 | 13% |
| 14 | Ganondorf | 43.1% | 6 to 21 | 6 to 19 | 416 | 15 | 14 | 8 | 16 | 10% |
| 15 | Falco | 42.4% | 11 to 20 | 10 to 16 | 2399 | 3 | 2 | 5 | 5 | 11% |
| 16 | Dr. Mario | 42.2% | 6 to 22 | 11 to 18 | 326 | 12 | 9 | 10 | 8 | 12% |
| 17 | Yoshi† | 40.9% | 7 to 23 | 13 to 22 | 186 | 9 | 16 | 15 | 12 | 12% |
| 18 | Link | 40.4% | 6 to 23 | 16 to 21 | 155 | 16 | 23 | 17 | 18 | 10% |
| 19 | Mario | 39.8% | 7 to 23 | 13 to 21 | 236 | 17 | 11 | 19 | 11 | 11% |
| 20 | Young Link† | 38.0% | 7 to 24 | 15 to 21 | 147 | 18 | 18 | 21 | 17 | 10% |
| 21 | Kirby*† | 36.9% | 6 to 25 | 17 to 23 | 133 | 25 | 17 | 23 | 23 | 10% |
| 22 | Pichu*† | 32.1% | 11 to 26 | 21 to 25 | 92 | 22 | 19 | 26 | 24 | 8% |
| 23 | Mewtwo*† | 31.2% | 11 to 26 | 21 to 24 | 94 | 21 | 26 | 25 | 25 | 7% |
| 24 | Ness*† | 26.1% | 18 to 26 | 22 to 26 | 126 | 24 | 24 | 24 | 21 | 3% |
| 25 | Roy† | 24.6% | 20 to 26 | 23 to 25 | 216 | 20 | 22 | 18 | 19 | 3% |
| 26 | Bowser*† | 21.2% | 21 to 26 | 20 to 26 | 111 | 26 | 25 | 22 | 26 | 2% |

\* Not enough evidence. For Kirby, Ness, Zelda and Bowser, one player supplies more than 25% of the games from switchers (44%, 37%, 29% and 26%), which is the limit set in the design. Zelda, Kirby, Pichu and Mewtwo also have too few games at top-64 level.

**Labels on first games only.** The rules for having enough evidence were fixed on all named games, which gives more characters a firm rank than the first games alone would. On the first games that the ranking uses, 16 characters would have a firm rank and not 20: Link, Mario, Young Link and Mr. Game & Watch would lose it. On offline first games alone only 7 characters pass the tests for switchers: Fox, Falco, Marth, Sheik, Captain Falcon, Jigglypuff and Peach (`out/first_game_labels.csv`). Of Zelda's games, 7.0% come from Sheik mains.

**Failure: too few pairs can be ordered.** Among characters with enough evidence, the design asked for at least half of the pairs to have a clear order. Only 40% do (76 of 190), which counts as a failure. One pair sits on the line: in a rebuild, Sheik over Samus came out at 95.04% and not 94.96%, which makes 77.

**What the tier rule would have given.** The simulated worlds failed, so this is not a supported claim. `out/tierlist_human.png` shows this grouping with letters S to C, and its caption says that it failed (decision D33). The rule puts one character above another only with 95% probability, when every veto check and 90% of the other checks agree. That orders 76 of the 190 pairs of firmly ranked characters (40%).

1. Ice Climbers, Jigglypuff, Peach
2. Luigi, Sheik, Donkey Kong, Fox, Pikachu, Marth, Mr. Game & Watch, Samus
3. Captain Falcon, Ganondorf, Falco, Dr. Mario, Yoshi, Link, Mario, Young Link
4. Roy

By the same rule Fox is above Falco and Roy, and below Ice Climbers, Jigglypuff and Peach. All pairs are in `out/pairs.csv`.

## 2. Tests on simulated data

To see whether the model can find the right answer, it was run on made-up data in the shape of the real data, where the true strengths are known. Each kind of made-up data is called a world, and each world adds a different difficulty. World A is the base case. In B strong players favour strong characters, and in C one very strong specialist plays 80% of a character's games. In D, players do better than the model expects when they switch to certain characters during a set. In F the cost of leaving a main differs by character, and in G strength depends on level and on playing online. Small worlds have 20 repeats and large worlds three.

Coverage is how often a 95% interval holds the true value, so it should be close to 0.95. Rank correlation compares two orders: 1 means the same order and 0 means no relation. Bias in SDs is the average error for a character, measured in units of the model's own uncertainty.

The first run used a quick approximate fit, and A and G failed on coverage. It treated the spreads it had learned as known, so its intervals were too narrow. The design allows one revision, which replaced the approximation with exact sampling.

| Size | World | Data | Coverage of 95% intervals | Rank correlation | Worst bias in SDs | Result |
|---|---|---|---|---|---|---|
| small | A | all games | 0.848 | 0.819 | 1.535 | FAIL |
| small | B | all games | 0.94 | 0.869 | 1.02 | pass |
| small | B | baseline | 0.673 | 0.922 | 2.271 |  |
| small | C | all games | 0.9 | 0.806 | 1.447 | pass |
| small | D | all games | 0.842 | 0.763 | 1.361 | pass |
| small | D | first games | 0.842 | 0.582 | 1.388 |  |
| small | F | all games | 0.863 | 0.812 | 1.278 | pass |
| small | G | all games | 0.844 | 0.722 | 1.17 | FAIL |
| large | B | all games | 0.987 | 0.993 | 1.524 | pass |
| large | B | baseline | 0.872 | 0.995 | 1.971 |  |
| large | D | all games | 0.782 | 0.979 | 2.306 | FAIL |
| large | D | first games | 0.974 | 0.979 | 1.176 |  |
| large | F | all games | 0.962 | 0.982 | 1.398 | pass |

Second and last run, on new random seeds:

| Size | World | Data | Coverage of 95% intervals | Rank correlation | Worst bias in SDs | Result |
|---|---|---|---|---|---|---|
| small | A | all games | 0.935 | 0.842 | 1.191 | FAIL |
| small | A | first games | 0.902 | 0.615 | 0.569 | FAIL |
| small | B | all games | 0.954 | 0.833 | 0.749 | pass |
| small | B | baseline | 0.69 | 0.908 | 2.798 |  |
| small | B | first games | 0.973 | 0.695 | 0.367 | pass |
| small | C | all games | 0.85 | 0.796 | 1.244 | pass |
| small | C | first games | 0.9 | 0.528 | 0.804 | pass |
| small | D | all games | 0.923 | 0.818 | 1.368 | pass |
| small | D | first games | 0.89 | 0.513 | 0.837 | pass |
| small | F | all games | 0.923 | 0.801 | 1.156 | pass |
| small | F | first games | 0.902 | 0.553 | 0.501 | pass |
| small | G | all games | 0.873 | 0.697 | 1.202 | pass |
| small | G | first games | 0.885 | 0.498 | 0.742 | pass |
| large | B | all games | 0.974 | 0.99 | 1.172 | pass |
| large | B | baseline | 0.718 | 0.99 | 2.488 |  |
| large | B | first games | 0.936 | 0.972 | 2.09 | FAIL |
| large | D | all games | 0.769 | 0.986 | 2.101 | FAIL |
| large | D | first games | 0.987 | 0.98 | 1.134 | pass |
| large | F | all games | 0.974 | 0.991 | 1.215 | pass |
| large | F | first games | 0.962 | 0.967 | 1.811 | pass |

- Small A fails on rank correlation, so the tiers are not supported.
- Large D fails on all games and passes on first games, so the ranking uses first games.
- Large B then fails narrowly on first games.
- In the large worlds, which have the size of the real data, rank correlation is 0.97 to 0.98 on first games.
- Intervals are widened by the largest factor any world asked for on first games: 1.35.
- The first attempt at the second run stopped early because of a numerical fault, after ten partial results had been seen. Everything was rerun on the same seeds (decision D18).
- The code first computed the widening factor as 2.60 by covering all 20 repeats of world C where the design asks for 95%. The correction narrows the intervals, and it was made before any character estimate was read (decision D20).

World E tests adding biased AI agents. It passed: coverage 93.5%, needed 90%.

## 3. Which parts of the model earned a place

The model was built in steps, and each step was judged by how well it predicts games it has not seen. Each version was trained on first games before July 2023 and tested on July to December 2023. The score is log loss, which punishes confident wrong predictions, so lower is better. A coin flip scores 0.6931.

| Step | Adds | Log loss | Change (95% interval) |
|---|---|---|---|
| H1 | player and character | 0.6713 |  |
| H2 | skill changes over time | 0.6502 | -0.0210 (-0.0225 to -0.0196) |
| H3 | skill may depend on character, comfort, cost of switching | 0.6293 | -0.0209 (-0.0229 to -0.0189) |
| H4 | strength depends on level | 0.6292 | -0.0000 (-0.0004 to +0.0004) |
| H5 | strength differs online | 0.6295 | +0.0002 (-0.0002 to +0.0006) |
| H6 | matchups | 0.6275 | -0.0019 (-0.0026 to -0.0014) |

Skill over time and matchups had to improve the forecast to be kept, and both did. H3 to H5 are part of the design whatever they score, because they decide who can be compared with whom. H4 changed almost nothing, and H5 made offline forecasts slightly worse (+0.0011, 95% interval 0.0002 to 0.0019), and the design keeps it all the same.

How each part moves the ranks, on games before July 2023 (`checks/step_moves.py`):

| Step | Width of 95% rank interval | Average move | Largest move |
|---|---|---|---|
| H1 | 2.3 |  |  |
| H2 | 2.5 | 0.31 | Mario, 1 |
| H3 | 5.2 | 0.85 | Zelda, 3 |
| H4 | 9.2 | 2.31 | Donkey Kong, 9 |
| H5 | 10.4 | 1.38 | Pikachu, 6 |
| H6 | 11.4 | 0.69 | Marth, 5 |

The intervals grow fivefold from H1 to H6, because the simple model looks sure only by leaving out most reasons for doubt. The biggest single move comes from letting strength depend on level (H4).

## 4. The one-time forecast, January to June 2024

The games from January to June 2024 were kept aside and used once, to compare the finished model with other methods.

| Model | Log loss | Offline only | Calibration slope (1 is ideal) |
|---|---|---|---|
| final | 0.6225 | 0.6223 | 0.62 |
| coin | 0.6931 | 0.6931 |  |
| H1 | 0.6660 | 0.6492 | 0.50 |
| players only | 0.5935 | 0.5657 | 0.71 |
| final + cycle term | 0.6225 | 0.6223 | 0.62 |
| gradient boosting | 0.5474 | 0.5223 | 0.98 |

- **Characters matter.** On 12,274 games with a player off their main, characters improve the log loss by 0.0162 (95% interval 0.0129 to 0.0194). 19,198 games with an unknown main are left out.
- **The model is not the best forecaster.** Gradient boosting, a general-purpose prediction method, and a model of players alone both beat it. It loses on games with a player who had fewer than 20 first games. Where it knows both players it scores 0.528, against 0.535 for boosting and 0.570 for players alone (`out/why_boosting_wins.txt`).
- **It is too confident.** A calibration slope of 0.62 means its forecasts are too extreme and should be pulled towards 50%. This weighs most on the viability numbers in section 6.
- A cycle term, for rock-paper-scissors effects beyond matchups, changed nothing.

## 5. Backtests

Each asks whether adding the model's rank to the old rank predicts the new list better. Mean error in places:

| Test | Old rank only | With the model | Result |
|---|---|---|---|
| 12th to 13th list | 1.10 | 1.18 | FAIL |
| 13th list to 2025-26 experts (the older six) | 0.79 | 0.82 | FAIL |
| 13th list to 2025-26 experts (the older six), no Ice Climbers | 0.82 | 0.86 | FAIL |

Lists change little, so the old rank is hard to beat, and with 26 characters only a large improvement would show.

## 6. Viability

Viability asks how often a character could win a major. The simulation gives the character to a top-ten player at a large major and counts wins. On 12 majors from July 2023 to June 2024 it scored -2.07 (mean log score) against -2.01 for plain usage shares. It did not beat them. The numbers follow strength, so Ice Climbers win 42% of simulated majors, which no history supports: Jigglypuff, Fox and Marth won 88 of the majors won with one character since 2015. Read the column as "what would follow if the strengths were right and players could move their skill".

## 7. Experts

The lists come from 24 players. Each has been ranked in the world top 100 by SSBMRank or MPGR, and each counts once, with their newest complete list. Twenty-one lists are from 2025 or 2026, one from each of 2021, 2022 and 2024. For each character the highest and the lowest place are dropped and the rest averaged. The target was 50 players. A search for 271 ranked players by name found no more complete lists that could be opened (`data/expert_panel_search.csv`, decisions D30 and D32).

- **The order is steady.** With 2025-26 lists only, no character moves more than two places. With only the 22 voters who reached the top 50, or with a plain average, none moves more than one.
- **How far experts differ.** On average two experts are 1.78 places apart on a character. They differ most on Donkey Kong (1st to 16th) and least on Bowser (24th to 26th).
- **Own mains.** Experts place their own main 2.0 places higher than the other voters do (95% interval 0.7 to 3.2). Six voters main Fox and four main Sheik. Fourteen characters have no main on the panel.
- **Against human results.** The rank correlation is 0.65, so the two orders agree only in part.
- **Not independent.** Most of these ballots were made in the same weeks of November 2026 and shown on streams, so voters could see each other's lists.

**From six experts to 24.** The older average used thirteen lists from six of these players. It stays in `out/experts.csv`, because the recorded tests in section 5 used it. The two orders have a rank correlation of 0.997. Donkey Kong falls from 12th to 14th; Zelda, Dr. Mario, Link and Samus rise one place; Mario and Ness fall one. The other nineteen stay where they were. With the six, own-main bias was not shown (0.87 places, 95% interval from 1.94 higher to 0.19 lower).

Biggest gaps:

| Character | Experts | Here |
|---|---|---|
| Zelda | 23 | 4 |
| Falco | 3 | 15 |
| Marth | 2 | 10 |
| Mr. Game & Watch | 19 | 11 |
| Yoshi | 9 | 17 |
| Ice Climbers | 8 | 1 |
| Captain Falcon | 6 | 13 |
| Fox | 1 | 8 |
| Donkey Kong | 14 | 7 |

What could explain them, none of it proven:

- **Typical against best.** Experts rate what a character can do in the best hands. The model measures what it wins at the skill people reach.
- **Choice.** Players are not assigned characters, so whoever takes up a rare character may suit it. The model lets skill depend on the character, and its answer hardly moves when that link is removed or doubled (O2, O3) or when each player gets a free skill (V1, rank correlation 0.98). None of these checks can rule out a kind of choice they all share.
- **The opponents.** Fox and Falco are 41% of the opponent mix. The model gives Ice Climbers 71% and 79% against them, Jigglypuff 65% and 79%.
- **Popularity.** Rank correlation with popularity is 0.93 for experts and 0.58 for this ranking. Popularity may follow strength, or opinion may follow popularity.

A plain ridge regression from scikit-learn, sharing no fitting code, has a rank correlation of 0.87 with this ranking, or 0.83 with a term for playing off the main. It puts Peach, Ice Climbers and Jigglypuff on top, Fox 7th and Falco 9th (`checks/simple_model.py`). It uses the same loaded data, so it cannot catch a loading error.

**Side check on other data.** The same kind of model on 707,068 online games published by Codsi and Vetta, loaded by separate code, gives Peach, Ice Climbers, Sheik, Samus and Jigglypuff on top, Fox 10th and Falco 11th. Its rank correlation is 0.81 with this ranking (0.67 for firm ranks) and 0.66 with the experts (`checks/codsi.py`, `out/codsi.csv`). The largest gap is Donkey Kong, 20th there and 7th here. It counts in no rule.

**At top-eight level** the rank correlation with experts is 0.58, no closer than at top-64 level (0.65).

## 8. AI

Three agents, programs that play the game, each played against themselves with every character. The table compares each agent's ranking with the experts and with human results.

| Agent | Games | With experts | With human results | Effect of popularity (95% interval) |
|---|---|---|---|---|
| Faynt Arena | 9,750 | 0.88 | 0.66 | 0.51 (0.26 to 0.74) |
| Faynt Expert | 5,160 | 0.90 | 0.71 | 0.49 (0.36 to 0.63) |
| slippi-ai | 6,192 | 0.93 | 0.65 | 0.32 (0.15 to 0.48) |

The three agents played 21,102 games in all. Averaged into one order (decision D31, `out/ai_combined_ranks.csv`), they have a rank correlation of 0.92 with the experts and 0.67 with human results.

![Each character's rank in AI play, with experts and in human results](../out/ai_human_expert.png)

A simpler view of the same ranks, sorted by where the lists clash, is in [tierlists_compared.png](../out/tierlists_compared.png).

The last column asks whether agents do better with popular characters than human results explain. It is the effect of one unit of log popularity on an agent's strength with a character, and all three values are above zero.

An agent's result with a character is the character's strength plus the agent's skill with it. Self-play cannot separate them, so the model assumes that the agent's skill averages out to zero across characters once popularity is removed, with a size learned per agent. Changing that assumption moves characters by up to 7 places (no popularity term).

**Decision H7: AI is left out.** To test whether AI results help, the human estimate of each of 22 characters was hidden and predicted. Mean squared error, where lower is better, was 0.165 with AI and 0.146 with popularity alone, a difference of +0.019 (95% interval -0.071 to 0.103). Even a pass would not show that AI measures strength, because the agents learned from human replays.

It was not tested whether the agents wobble, so Ice Climbers' AI results could include it.

## 9. Checks

Each check changes the data or an assumption and redoes the ranking. A veto check can block a claim that one character is above another by itself, while the others count together. A rank correlation near 1 means that the ranking hardly moved.

| Check | Kind | Rank correlation with the headline | Largest move |
|---|---|---|---|
| O11 spreads halved | other | 0.98 | Mr. Game & Watch, 6 |
| O12 spreads doubled | other | 0.979 | Kirby, 4 |
| O14 online only | other | 0.973 | Samus, 4 |
| O1 baseline H1 | other | 0.88 | Donkey Kong, 8 |
| O2 no sorting | other | 0.995 | Mr. Game & Watch, 3 |
| O3 double sorting | other | 0.999 | Captain Falcon, 1 |
| O4 games from 2022 | other | 0.954 | Samus, 8 |
| O5 no switches inside a set | other | 0.975 | Captain Falcon, 4 |
| O6 tournaments with 80 of sets named | other | 0.986 | Mario, 4 |
| O7 similar prior ratings | other | 0.931 | Mr. Game & Watch, 9 |
| O8 off-main only against three or more characters | other | 0.983 | Yoshi, 4 |
| V1 player fixed effects | veto | 0.984 | Donkey Kong, 3 |
| V3 offline only | veto | 0.918 | Bowser, 6 |
| V4 players with 50 games on each of two characters | veto | 0.94 | Zelda, 7 |
| V5 without Axe | veto | 0.999 | Mario, 1 |
| V5 without Hungrybox | veto | 0.997 | Captain Falcon, 2 |
| V5 without Zain | veto | 0.995 | Captain Falcon, 2 |
| V5 without aMSa | veto | 0.999 | Captain Falcon, 1 |
| V6 without the largest Bowser contributor | veto | 0.996 | Captain Falcon, 2 |
| V6 without the largest Captain Falcon contributor | veto | 0.999 | Dr. Mario, 1 |
| V6 without the largest Donkey Kong contributor | veto | 0.995 | Donkey Kong, 2 |
| V6 without the largest Dr. Mario contributor | veto | 0.999 | Dr. Mario, 1 |
| V6 without the largest Falco contributor | veto | 0.997 | Mario, 2 |
| V6 without the largest Fox contributor | veto | 0.999 | Fox, 1 |
| V6 without the largest Ganondorf contributor | veto | 1.0 | Mario, 0 |
| V6 without the largest Ice Climbers contributor | veto | 0.997 | Dr. Mario, 2 |
| V6 without the largest Jigglypuff contributor | veto | 1.0 | Mario, 0 |
| V6 without the largest Kirby contributor | veto | 0.997 | Kirby, 2 |
| V6 without the largest Link contributor | veto | 0.999 | Captain Falcon, 1 |
| V6 without the largest Luigi contributor | veto | 0.997 | Mr. Game & Watch, 2 |
| V6 without the largest Mario contributor | veto | 0.999 | Mario, 1 |
| V6 without the largest Marth contributor | veto | 0.999 | Dr. Mario, 1 |
| V6 without the largest Mewtwo contributor | veto | 1.0 | Mario, 0 |
| V6 without the largest Mr. Game & Watch contributor | veto | 0.988 | Mr. Game & Watch, 5 |
| V6 without the largest Ness contributor | veto | 0.997 | Mr. Game & Watch, 2 |
| V6 without the largest Peach contributor | veto | 0.995 | Mr. Game & Watch, 3 |
| V6 without the largest Pichu contributor | veto | 0.999 | Samus, 1 |
| V6 without the largest Pikachu contributor | veto | 0.998 | Mario, 1 |
| V6 without the largest Roy contributor | veto | 0.996 | Mr. Game & Watch, 3 |
| V6 without the largest Samus contributor | veto | 0.999 | Mario, 1 |
| V6 without the largest Sheik contributor | veto | 0.999 | Samus, 1 |
| V6 without the largest Yoshi contributor | veto | 0.999 | Dr. Mario, 1 |
| V6 without the largest Young Link contributor | veto | 0.995 | Captain Falcon, 2 |
| V6 without the largest Zelda contributor | veto | 0.999 | Dr. Mario, 1 |
| V7 cost by main left | veto | 0.966 | Mr. Game & Watch, 6 |
| O9 equal mix | other | 0.983 | Samus, 3 |
| O10 top-eight mix | other | 0.993 | Link, 2 |
| O13 other wobbling rule | other | 1.0 | Mario, 0 |

On offline data alone (V3) Jigglypuff is 1st, Peach 2nd, Ice Climbers 3rd, Fox 9th, and Luigi falls from 5th to 10th. The baseline (O1), which ignores practice on a character and change over time, differs most.

## 10. The sealed 14th list: not run

The ranking was committed and pushed as `367f6ac` before the search began. parry.gg announced the list for December 2026. On 26 December no public release was found on parry.gg, meleestats.co, Melee Stats' YouTube channel, SmashWiki or in web searches. X was not opened, because it refuses automated reading. If the list appears, follow `scripts/unseal.md` and run `python -m mot.unseal`.

Near misses during the project (decisions D9, D11): one video title, which turned out to be about the 13th list of 2021; one search summary with tier letters for three characters, probably from an unrelated site; and one character's general tier on a wiki page. The searches made after the commit also showed general statements about top tiers from other lists.

## 11. Limits

- Characters were not assigned at random. The central assumptions in section 5.4 of the design cannot be proved.
- The list describes play up to June 2024 and does not see later changes.
- Player skill at the top is measured on few people for rare characters.
- The simulated worlds are simpler than the real model. They hold no change of skill over time, no player-with-character effects and no matchups, and they start from equal average skill among each character's mains. The coverage and the widening factor may therefore be too favourable. By how much was not measured.
- The checks and bootstrap refits use short chains (240 draws after 60) and their convergence was not recorded. Moves of one place in the check table may be sampling noise.
- Wobbling is modelled as a separate effect before May 2019 and left out of the ranking.

