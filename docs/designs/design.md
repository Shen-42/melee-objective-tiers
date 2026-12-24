# Design: how close can we get to an objective Melee tier list?

Status: draft 1, not yet reviewed. Sources: [research.md](../research.md), [decisions.md](../decisions.md), [PROMPT.md](../../PROMPT.md).

## 1. What is being asked

"Objective" means four things here. The question is exact. The rules are fixed before the answer is seen. Anyone can rerun it. It predicts data it was not fitted to. It does not mean the one true list.

There are three questions. They are answered separately and never blended into one score.

| Question | Quantity reported |
|---|---|
| **Strength** (headline) | Expected chance of winning one game with character c, between two equally skilled players who are both at home on their character, against the opponent mix in section 3 |
| **Viability** | Chance that a top-ten player who uses only c wins a major. Also the chance if they may add one second character |
| **Consensus** | What experts believe, after removing each expert's bias toward their own character |

All 26 characters of the NTSC game are ranked. Sheik and Zelda are separate.

**What cannot be answered.** Nobody has assigned characters to players at random. Strength is therefore an estimate that rests on the assumptions in section 5.4. Where those assumptions carry the result, the output says so.

## 2. Ruleset

The rules shared by six 2026 majors' rulebooks ([history notes, section 3](../research_notes/history.md)):

- singles, four stocks, eight minutes, no items;
- starters Battlefield, Dream Land, Final Destination, Fountain of Dreams and Yoshi's Story; counterpick Pokemon Stadium with transformations on;
- a player may not return to a stage they won on in the set;
- **wobbling banned**;
- best of five in the viability simulation.

*Other wobbling rule.* Wobbling was legal at nearly all events until May 2019. The check gives Ice Climbers a separate effect in offline games before 1 May 2019 and reports where that would rank them. Named offline games from that period number about 12,000 in all, so the interval will be wide. The new AI games do not contain deliberate wobbling as far as we know; this is not tested.

*Known mismatch.* Slippi's ranked mode used a frozen Pokemon Stadium until 12 August 2025. Online tournaments may have done the same.

## 3. Opponent mix

The headline mix is the share of each character among entrants of large offline tournaments. Take offline tournaments from 2022 to June 2024 with at least 256 entrants. For each player in the top 64 places with any named game in the data, count the character they used most in the two years to June 2024. The shares, with 0.5 added to every character, are the weights. A mirror counts as 0.5.

An additive model gives the same ranking under every mix. Only matchup effects make the mix matter. Two other mixes are run as sensitivity checks: all 26 equally, and the top eight of the 13th official list equally.

## 4. Data

| Source | Content | Use |
|---|---|---|
| Player Database, 23 June 2024 | 591,319 sets with game data; 1.58 million games that name both characters, 235,000 of them offline | Headline human data |
| Kasumovic repo | 49,141 matches, 3,673 with characters | Reproduction only |
| Codsi and Vetta repo | 1.2 million online games with player codes, no dates | Sensitivity check only |
| First project | 9,750 Faynt 10M Arena games | AI measurement |
| New games | Faynt 10M Expert, then slippi-ai `gm` | AI measurement |
| Replay metadata | Characters of 850,005 ranked replays, labels corrected (decision D7) | Popularity only |
| Official lists 1 to 13, expert ballots | Ranks | Consensus, comparison and backtests only |

**Which human games count.** A game is used if both characters are named and neither is "random", both players have an id, and the number of games equals the recorded set score. Repeated rows are real games (decision D5). Tournaments dated before 2015 or without a date are dropped. Order within a set is the stored order.

**Reporting is not random.** Named games are mostly online and mostly from 2020 on. The output reports the share of sets with named characters by year, online or offline, and round. It also refits on tournaments where at least 80% of sets name characters, which weakens selective reporting.

**Personal data.** Player ids and codes stay on this machine. The repo names only the four public figures named in PROMPT.md, and prints counts for everyone else.

## 5. Human model

### 5.1 One engine for every step

Every human model here is a logistic regression with sparse columns and grouped random effects:

`logit P(p beats q) = x'u`, with `u_k ~ Normal(0, variance of its group)`.

- **Fit.** Find the posterior mode by Newton steps. Solve each step by preconditioned conjugate gradients.
- **Uncertainty.** Use the Gaussian approximation at the mode. Draw samples by perturbing the right-hand side and solving again, which gives exact draws from that Gaussian without storing a covariance matrix. 400 draws.
- **Variances.** Update each group's variance by EM: mean square of the mode plus the average posterior variance, estimated from 40 draws. Stop when every standard deviation changes by less than 1%.
- **Fixed effects** are a group with a very large fixed variance (standard deviation 10).

This is the same approximation as the PQL method in the BradleyTerry2 package that Kasumovic used, so one engine can reproduce his result and scale to 1.5 million games. It is known to shrink variances when each player has few games. The simulations in section 9 measure how much that matters.

**Games in a set are not independent.** Each posterior is checked with a bootstrap that resamples players: each player gets a weight from an exponential distribution with mean 1, and each game gets the product of its two players' weights. 100 refits. If the bootstrap standard deviation of a character's strength is larger than the posterior one, that character's draws are widened to match.

### 5.2 Steps

Each step must pass its check before the next one starts.

**H0. Reproduce Kasumovic.** His files are complete. Fit `character (fixed, Fox = 0) + player (random)` on his 49,141 matches. Matches without characters inform skill only. *Pass:* for characters with at least 30 matches, every estimate is within 0.10 of his Table 1; correlation over 24 characters is at least 0.99; the player standard deviation is within 0.10 of 2.333. If it fails, find out why and report it. H1 needs H0 to pass or the difference to be explained.

**Count the switchers** (section 6). No model on the larger data is fitted before `out/switchers.csv` exists.

**H1. Kasumovic's model on the larger data.** `character + player`, all named games. This is the baseline.

**H2. Skill over time.** Each player's skill moves in half-year steps as a random walk with a learned step size.

**H3. Comfort.** Add three parts:
- a fixed slope on experience: the log of 1 plus the player's named games on this character in *other* tournaments, minus the same for their most used character. It is 0 for a main and negative for a secondary;
- a random effect for each player-character pair;
- an average skill for each group of mains: a player's skill has mean `mu[main character]`, and the `mu` have a learned spread.

The last part lets strong players prefer strong characters. If its spread is 0, the model is Kasumovic's assumption that skill and choice are unrelated. If it is large, only players who switch tell us about characters. The data choose, and both extremes are refitted as checks.

**H4. Skill level.** A character may be good among weak players and poor among strong ones (Codsi and Vetta's Peach). Give each character a slope on the average rating of the two players in the game. The rating comes from a player-only model fitted to earlier games. Report strength at the average rating of the top 64 at large offline tournaments. This step is added to PROMPT.md's list because it fixes a known bias.

**H5. Online or offline.** Each character gets a random online deviation. Strength is reported for offline play.

**H6. Matchups.** A random effect for each of the 325 pairs.

**H7. AI results** (section 7).

### 5.3 Rule for keeping a step

Train on tournaments before 1 July 2023. Test on tournaments from 1 July 2023 to June 2024. Score games by log loss, using only what was known before the test tournament's half-year. Compare a step with the model before it by the mean difference in log loss, with an interval from 1,000 resamples of tournaments.

- **Keep** if the interval is below zero.
- **Keep** if it fixes a known bias, the held-out loss is not worse (the interval does not lie above zero), and the simulations show that the bias is real and the step reduces it. This can apply only to H3, H4 and H5.
- **Drop** otherwise.

After each step report: rank moves, change in interval width, held-out log loss, and calibration by decile.

### 5.4 What separates character from player

One-character players do not separate the two. A Fox player who only plays Fox shows the sum of skill and Fox. The separation comes from players with games on two or more characters. The assumptions are:

1. **Comfort costs the same for every character on average**, given experience. If Sheik is easier to pick up than Fox, Sheik will look better than she is at full mastery.
2. **Switching is not driven by things the model misses.** Players often switch because they are losing or because of the opponent.
3. **Skill groups vary smoothly.** The spread of `mu` is learned from switchers and applied to all characters.

Tests:

- Refit on game 1 of each set only. Those are planned picks, not reactions.
- Refit without any game where a player used a different character from their previous game in the set.
- Refit on players with at least 50 games on each of two characters, where comfort matters least.
- **Symmetry of moves.** For each pair of characters with at least 10 switchers in each direction, compare mains of A who play B with mains of B who play A. After the comfort term, the two should give the same A-B difference. Report the standard deviation of the mismatch; it is a direct measure of failure of assumption 1.
- Refit with player fixed effects (variance fixed at 10) and with `mu` spread fixed at 0.
- Refit without aMSa, Hungrybox, Axe and Zain, one at a time. Report each character whose rank moves by 3 or more.

## 6. When human results identify a character

These numbers were set before any switcher was counted. (One research subagent saw per-character counts in the Codsi file. It did not pass them on, and that file is not used here.)

A **switcher** for character c is a player with at least 10 named games on c and at least 10 on one other character.

Character c is **identified** if all four hold:

1. it has at least 30 switchers;
2. its top switcher has at most 25% of switchers' games on c;
3. its top three have at most 50%;
4. it stays joined to the largest group of characters when its top switcher is removed. Two characters are joined if at least 5 players are switchers for both.

A character that fails keeps its estimate and wide interval. It is marked "not identified from human results" and gets no firm rank from human data. `out/switchers.csv` lists, for each character: players, switchers, their games on c, the shares of the top one and three, connection, and the verdict. The same counts for offline games only are reported beside them.

## 7. AI measurements

### 7.1 Games

Total budget: 48 hours of emulator time, smoke tests included.

**Set E.** Faynt 10M Expert against itself. All 26 characters against a panel of 8, 30 games per matchup. That is 26 x 8 minus 8 mirrors and 28 repeats: 172 matchups, 5,160 games, about 24 hours. Settings match the first project: temperature 1.0, no added delay, six stages five times each, ports balanced, four stocks, eight minutes, no Sheik or Zelda transformation.

**Panel rule.** Sort the 26 characters by the 13th official list. Cut the list into eight equal parts and take the middle of each: positions 2, 5, 9, 12, 15, 18, 22 and 25. The panel is **Marth, Sheik, Pikachu, Luigi, Mario, Link, Pichu and Kirby**. It spans the range, and no result of ours chose it.

**Set S.** slippi-ai `gm` against itself, on the same 172 matchups, in rounds, until the hours run out. This agent acts 21 frames after it sees, close to human reaction time. It balanced characters in training. Its reinforcement learning used mirrors of 18 characters. Kirby, Bowser, Pikachu, Mewtwo, Zelda, Pichu, Mr. Game & Watch and Roy had none, which is a known bias. Use whole rounds only (one round is one game of each matchup). Need at least 10 rounds.

*Gate for Set S:* within three hours of work it must run on this laptop, beat the level 9 CPU in at least 16 of 20 games with random characters, and reach at least 75 games an hour. *Fallback:* Faynt Arena against Expert with different characters. Arena won 257 of 260 same-character games, so equal pairings carry little information. Arena takes the lower-ranked character of each pair by the 13th list, and a 40-game pilot must give Arena between 10% and 90% wins. If that fails too, spend the hours on the remaining 153 Expert matchups.

**Halts.** Stop if Sheik or Zelda transforms, if a seed repeats, or if another emulator job is running. Never connect to Slippi Online.

### 7.2 What an agent's result means

`agent's strength with c = strength of c + that agent's skill with c`

Self-play cannot separate the two. The assumption used here:

`y[agent, c] = a + b * s[c] + d * log(popularity of c) + e * trained[agent, c] + r[agent, c]`

- `s[c]` is true strength.
- `y` and its covariance come from the first project's Bayesian model, fitted to each agent.
- `popularity` is the corrected replay count.
- `trained` is 1 if the agent's reinforcement learning used c. For Arena that is Fox alone, so Fox's Arena result says almost nothing.
- `r` is the leftover bias, with a learned size per agent. Arena's and Expert's leftovers may be correlated, because Arena started from Expert. They are never counted as independent.

Human estimates enter as another measurement of `s` with their own covariance. `s ~ Normal(0, learned spread)`. Priors: `b ~ Normal(1, 0.5)`, `d ~ Normal(0, 0.3)`, `e ~ Normal(0, 1)`, spreads `~ HalfNormal(0.5)`. The model has about 60 unknowns and is fitted by NUTS with four chains.

**Varying the assumption.** Refit with `r` fixed at half and at double its learned size, with `d = 0`, and with each agent removed. Show how ranks move.

**Keeping AI (step H7).** Take each identified character in turn, hide its human estimate, and predict it from the AI results and the other characters. Compare squared error with a model that has popularity but no AI. Keep AI in the headline only if the error falls and the 95% bootstrap interval over characters excludes zero. Otherwise AI results are reported beside the list, not in it. Characters not identified from human results are still shown with the AI estimate, clearly labelled.

**Popularity test.** Report the posterior of `d` for each agent: does popularity predict AI rank beyond human strength?

## 8. The other two questions

### 8.1 Viability

Simulate a 64-player double-elimination bracket. Sets are best of five. A counterpick rule applies to the player with a second character.

1. **Field.** Draw 63 entrants from players who reached the top 64 of large offline tournaments from 2022 to June 2024, weighted by appearances. Use their skill and main from the final human model, with posterior draws and a random form term for each event.
2. **Test player.** Give them the skill (without character) of a random member of the ten most skilled, and character c only.
3. Repeat 20,000 times per character over at least 200 posterior draws. The share won is viability.
4. **With a secondary.** The player may use one other character at the comfort cost the model finds for a typical secondary. Before each set they choose the better character for the opponent's main. Report the best partner and the gain.

*Validation:* leave the test player out, simulate majors from July 2023 on, and compare the simulated winners' characters with [majors.csv](../../data/majors.csv). The form term is tuned on majors before that date only.

"Viable" has no natural line. The report gives the probability, and marks characters above 1% (about once in 100 majors) as our label, not a fact.

### 8.2 Consensus

Experts' lists from 2025 and 2026. Convert each list to average positions, with ties shared, then to normal scores.

`score[v, c] = q[c] + own * (c is v's main) + quirk[v, c] + noise[v]`

Several lists by one expert share the same quirk. `own` is the average boost for one's own main. Report its interval, and Hungrybox's movement from list to list. Strength is compared with `q`; `q` never feeds strength.

## 9. Checks fixed before fitting

**Simulated data with a known answer.** Use the real graph of who played whom and with which character, and simulate the winners. Twenty repeats per world, on a sample of about 150,000 games so that all worlds run quickly.

| World | Built-in problem | Pass |
|---|---|---|
| A | None: skill unrelated to choice | 95% intervals cover the truth for at least 90% of character-repeats; mean rank correlation at least 0.90 |
| B | Stronger players pick stronger characters | Coverage at least 90% for the H3 model. The baseline H1 is expected to fail |
| C | One specialist holds most of a character's games | That character is marked "not identified", or its interval covers the truth in at least 90% of repeats |
| D | Players switch when losing | Report the bias. Coverage at least 85% for H3 on game-1 data |
| E | Two agents with biases on some characters | The combined model's intervals cover the truth at least 90% of the time |
| F | Comfort cost differs by character | No pass mark. Measures how wrong strength gets when assumption 1 fails |

If a world fails, the model is changed and the change is logged, before the headline is computed.

**Prediction.** On the test period in 5.3, compare: a coin flip, player-only Bradley-Terry, H1, the final model, a version with cycles (blade-chest style, two dimensions) and gradient boosting for sets. Report log loss, Brier score and calibration slope. The simpler model stays unless the other wins on log loss with an interval below zero and is no worse calibrated.

**Backtests.** Two, both against "no change":
1. Fit on games before 1 January 2021. Predict each character's move from the 12th list (2015) to the 13th (2021).
2. Fit on games before 1 July 2021. Predict moves from the 13th list to the 2025-26 consensus.

The predictor is the character's model rank minus its old list rank. Report the correlation with the actual move and the change in mean absolute rank error for the best single slope, chosen by leaving one character out. With 26 characters, power is low, and the report will say so.

**Sealed test.** The 14th official list is opened only after the final ranking is committed and pushed. Report rank correlation and the largest differences. Agreement is a comparison, not proof.

## 10. Claims and tiers

**Sensitivity set.** Ranks are recomputed under each of these:

1. baseline H1; 2. player fixed effects; 3. `mu` spread zero; 4. offline games only; 5. online games only; 6. games from 2022 on; 7. game 1 only; 8. no mid-set switches; 9. players with 50+ games on two characters; 10. tournaments with at least 80% of sets named; 11 to 14. without aMSa, Hungrybox, Axe or Zain; 15. equal opponent mix; 16. top-eight opponent mix; 17. learned spreads halved; 18. learned spreads doubled; 19. the other wobbling rule; 20. no AI results; 21. AI bias halved; 22. AI bias doubled; 23. the Codsi games instead.

**"A is above B"** is written only if the probability is at least 95% in the final model and A is above B in at least 90% of the sensitivity set.

**Tiers.** Go down the list in order of mean strength. The first character starts a tier. Each next character joins the tier unless the tier's first character is above it by the rule just given; then it starts a new tier. Neighbours that cannot be ordered are marked ≈.

**What would show that the project failed.** Any of these goes at the top of the README:
- fewer than 13 characters are identified from human results;
- world B or C fails;
- the final model predicts held-out games no better than player-only Bradley-Terry, so character adds nothing measurable;
- fixed effects and the final model have rank correlation below 0.8;
- fewer than half of all 325 pairs can be ordered.

## 11. Code layout

```
mot/            package
  data.py       build tables from the database, metadata and lists
  engine.py     sparse logistic mixed model (section 5.1)
  human.py      steps H0 to H6 and their design matrices
  switchers.py  section 6
  ai.py         agent strengths and the combined model
  viability.py  consensus.py  predict.py  backtest.py  simulate.py
  tiers.py      claims and tiers
  report.py     every output file and chart
games/          schedule, player and service for new games
scripts/        fetch.sh (downloads with checksums), unseal.sh
tests/          unit tests and the simulated worlds
Makefile        fetch, test, analysis, report, games
```

Raw downloads are never edited. Fits are cached under `~/melee-local/mot-cache`, keyed by a hash of code and inputs. New game results are committed as `data/games_*.csv`. Every number in the README is written by `report.py`. Seeds are fixed. Python 3.12 with pinned versions.

**Outputs:** `out/tierlist.png`, `out/ranks.csv`, `out/switchers.csv`, charts for rank intervals, the matchup matrix, tier history from 2002, and AI against human against expert ranks.

## 12. Alternatives rejected

- **One blended score** of strength, viability and opinion. The weights would be invented.
- **Raw win rates or usage.** They mix player and character. Codsi and Vetta's Peach shows the result.
- **Nash averaging for the headline.** On both published charts it puts all weight on one character.
- **Full MCMC for the human model.** Tens of thousands of players and 1.5 million games make it slow here. The approximation is checked by simulation instead.
- **Adding delay to Faynt.** It loses to the level 9 CPU at every delay tested from 6 frames up.
