# Design: how close can we get to an objective Melee tier list?

Status: **approved 2026-12-24** after four review rounds. Later changes are logged in decisions.md. Review log: [reviews](../reviews/). Sources: [research.md](../research.md), [decisions.md](../decisions.md), [PROMPT.md](../../PROMPT.md).

## 1. The questions

"Objective" means four things here. The question is exact. The rules are fixed before the answer is seen. Anyone can rerun it. It predicts data it was not fitted to. It does not mean the one true list.

Three questions are answered separately and never blended.

| Question | Quantity |
|---|---|
| **Strength** (headline) | Expected chance that character c wins one offline game between two equally skilled players at the level of the top 64 of a large tournament, each on a character they main, against the opponent mix in section 3 |
| **Viability** | Chance that a top-ten player who uses only c wins a major; also with one second character |
| **Average expert view** | Mean position over six experts' 2025-26 lists, with and without an adjustment for their own main |

All 26 characters are ranked. Sheik and Zelda are separate and are treated as solo characters.

Strength is measured at the mastery players typically reach, not at perfect play. Nobody has assigned characters to players at random, so it rests on the assumptions in section 5.4. If the data cannot support "offline" or "top-64 level" for a character, the output says so. The question is not redefined.

**Formula.** All terms are in log-odds and come from the model in section 5.

```
s[c] = char[c] + slope[c] * R64                      (offline, on main, no skill term)
S[c] = sum over d of w[d] * sigmoid(s[c] - s[d] + m[c,d]),   with S = 0.5 for d = c
```

`R64` is the mean rating of the top 64 at large offline tournaments, `w` the opponent mix, `m` the matchup effect (0 if step H6 is dropped). Every draw, bootstrap refit, claim and tier uses `S`. Average skill of a character's mains (`mu`) and player-character effects are not part of strength.

**What "top 64" means.** At a 256-player event the top 64 is the best quarter; at the largest events it is about the best 4%. The output prints the mean rating of this group and its percentile among all rated players. A second readout gives `S` at `R8`, the mean rating of top-eight finishers, from the same model and mix. It has its own "extrapolated" label and enters no claim. Expert lists are compared with both.

## 2. Ruleset

The rules shared by six 2026 majors' rulebooks ([history, section 3](../research_notes/history.md)): singles, four stocks, eight minutes, no items. Starters are Battlefield, Dream Land, Final Destination, Fountain of Dreams and Yoshi's Story. Pokemon Stadium with transformations is the counterpick. **Wobbling is banned.**

*Mismatches, stated and not corrected:*
- Frozen Pokemon Stadium was common offline for some years after 2020, and Slippi's ranked mode used it until August 2025. Most of the human data is from that time.
- We did not test whether the agents wobble. Ice Climbers' AI results could include it.
- AI games use the six stages equally. Real sets use strikes and counterpicks.

*Other wobbling rule.* Wobbling was legal nearly everywhere until May 2019. Give Ice Climbers a separate effect in offline games before 1 May 2019 and report the rank it implies. About 12,000 named games fall in that period, so the interval will be wide.

## 3. Opponent mix

Offline tournaments from January 2022 to June 2024 with at least 256 entrants are "large". For each player in the top 64 places, take their most used character in offline named games in that window, or in all named games there if they have fewer than 10 offline. Count appearances. Add 0.5 to every character. The shares are `w`.

Finishers with no named game in the window are left out of `w`, and their number is reported. Ties for "most used" always go to the most recently played character. Backtests compute `w`, `R64` and ratings from the 30 months before their own cut-off.

Two other mixes are checks: all 26 equally, and the eight most common characters equally.

## 4. Data

| Source | Content | Use |
|---|---|---|
| Player Database v2024.06.23 | about 1.58 million games naming both characters, 235,000 offline | Headline |
| Kasumovic repo | 49,141 matches | Reproduction |
| Codsi and Vetta repo | 1.1 million online games, player codes, no dates | Side check, outside the claim rule |
| First project | 9,750 Faynt Arena games; `games.csv` copied to `data/` | AI |
| New games | Faynt Expert, slippi-ai `gm` | AI |
| Replay metadata | 850,005 replays, labels corrected (decision D7) | Popularity |
| Official lists, expert lists | Ranks | Comparison only |

**Which games count.** Both characters named, neither "random"; numeric player ids; the number of games equals the recorded set score; tournament dated 2015 or later. Repeated rows are real games (decision D5). Players with fewer than 20 named games in the data being fitted are dropped, because they carry almost no information about characters and slow the fit. Test games are never used for this. The number dropped is reported.

**Rows.** Games are collapsed to one row per set and character pair: wins and games. Game-level rows are kept for the "game 1" and "no switch" checks.

**Reporting is not random.** Report the share of sets with named characters by year, by online or offline, and by character. One check uses only tournaments where at least 80% of sets are named.

**Personal data.** Player ids and codes stay on this machine. The repo names only the public figures in PROMPT.md. Others appear as counts.

## 5. Human model

### 5.1 Engine

A logistic mixed model with sparse columns: `logit P(p beats q) = x'u`, `u ~ Normal(0, Q^-1)`. Q is diagonal, apart from tridiagonal blocks for skill over time.

- **Fit:** Newton steps to the posterior mode. Each step solves one sparse system by preconditioned conjugate gradients (relative tolerance 1e-8). On a matrix of this size built from the real players, one solve took 0.13 seconds, against 172 seconds for a factorisation.
- **Draws:** 400 by perturb-and-solve: draw a right-hand side whose covariance equals the precision matrix, solve, add the mode.
- **Variances:** EM, at most 40 steps, warm start. Traces for groups with at most 100 members come from one solve per member; matchups use 100 perturb-and-solve draws, larger groups 20. Solves run in parallel. Stop when each standard deviation changes by less than 1% for three steps.
- **Priors.** Standard deviation 10 ("fixed") for: characters in H0; the common off-main cost, experience slope and short-history flag; and, in check V1 only, one effect per player with no walk and no `mu`. Everything else has a learned spread.

This is the PQL approximation that Kasumovic's R package uses. It shrinks variances when players have few games. Section 9 measures the damage.

**Check on uncertainty.** Resample players for the final model only: 50 refits, each player weighted by an exponential draw with mean 1, each row by the product of its two weights, variances held fixed. For each of the 325 differences `S[a] - S[b]`, take the larger of the bootstrap and posterior standard deviation. Then multiply by the simulation factor.

**Simulation factor.** The smallest number, at least 1, that brings pooled coverage of 95% intervals for centred `s` to at least 95% in every small world (A, B, C, D, F, G) and every large world (B, D, F), each taken separately. It comes from the final model form and data choice, after any revision, and is published. The pass marks in section 9 use unscaled intervals. Every claim, tier and rank interval uses it. P(A above B) = Phi(mean difference / that standard deviation). Rank intervals use draws whose spread around the mean is scaled up to match.

**Time budget.** Learn variances once per model. Each simulated world learns its own, exactly as the real fit does. Hold them fixed in the bootstrap and in every check except those about spreads. At most six CPU threads while games run. If a fit takes over 10 minutes, cut in this order: bootstrap to 25, small-world repeats to 10, matchups out of the checks.

### 5.2 Steps

**H0. Reproduce Kasumovic.** `character (fixed, Fox = 0) + player (random)` on the paper's 49,141 matches. Rows with "Random" count as unnamed. *Pass:* every character with at least 30 matches is within 0.10 of the paper's Table 1; correlation over 24 characters at least 0.99; player standard deviation within 0.10 of 2.333. A miss is explained before H1, or reported as not reproduced.

**Count the switchers** (section 6) and apply the four tests before any character model is fitted to the larger data. The player-only rating model of H4 may be fitted first, because it uses no characters. The "extrapolated" label comes from it.

**H1. The same model on the larger data.** The baseline.

**Ice Climbers and wobbling.** Every model from H2 on has a separate Ice Climbers effect for offline games before 1 May 2019. It is left out of the headline `s`. Check O13 adds it.

**H2. Skill over time.** Skill is a random walk over half-years. First half-year standard deviation and step size are learned. A gap of k half-years has k steps of variance.

**H3. Comfort and sorting.** People change mains and some have two, so a main is defined at a point in time.

A player's **mains at a given tournament** are the characters with at least 30% of their named games in earlier tournaments of the past 12 months, or the most used one if none reaches 30%. For held-out games the window is the last 12 months of the training data. With no earlier named games in the window, the main is unknown: no off-main cost, and a "short history" flag. A game is **off-main** if the player's main is known and the character is not one.

Four parts:
- `k * experience`, for off-main games only: log(1 + earlier named games on this character) minus the same for the most used main;
- `h[c]`, for off-main games only: the cost of playing c. Each character has its own cost, drawn around a common mean with a learned spread;
- a random effect for each player-character pair;
- `mu[c]`: the average skill of players whose most used character in the fitted data is c, with a learned spread. This index is fixed per player. Players with no games in the fitted data get the average of `mu`.

If the spread of `mu` is 0, skill is unrelated to choice (Kasumovic's assumption). If it is very large, only switchers inform us about characters. The data choose.

**H4. Skill level.** Each character has a slope on the mean rating of the two players in the game. Ratings come from a player-only model: one static effect per player, set winner as the outcome, all sets from earlier half-years, named or not. One variance is learned on data before July 2023 and then fixed; backtests learn it before their own cut-off. Each half-year's ratings are shifted so that top-64 finishers at large offline tournaments in the previous 12 months average 0. If that window holds fewer than three large offline tournaments, use the most recent earlier 12 months that have three, or failing that the first such window. Those players are rated with the current ratings. Games in the first half-year of data have no rating, and their slope term is 0. So `R64` is 0 by construction, `R8` is the mean on the same scale, and `char[c]` is strength at top-64 level. New players get the mean of all players.

**H5. Online or offline.** Each character has a random online deviation.

H4 and H5 are added to PROMPT.md's list. **H3, H4 and H5 are always kept**, because the question asks for offline play, on a main, at a stated level. Shrinkage takes useless parts to zero. Their change in log loss is still reported.

**H6. Matchups.** A random effect for each of the 325 pairs.

**H7. AI results** (section 7).

### 5.3 Rule for keeping H2 and H6

- **Choose** on July to December 2023, trained on everything before July 2023.
- **Score once** on January to June 2024, trained on everything before January 2024. The final model and all comparison models are scored there one time.

The measure is log loss per game, with an interval from 1,000 resamples of tournaments. Offline games are also reported alone.

Keep H2 or H6 only if the interval for its change in log loss is below zero on July to December 2023. The 2024 score never changes that. After scoring, the final model is refitted to all data to June 2024 for the headline.

After each step report rank moves, interval widths, log loss, and calibration by decile.

**Order of seeing results.** From H2 on, the code prints only log loss, calibration, variances and convergence for real data. Character estimates and rank moves stay hidden until the simulated worlds, any revision and the kept steps are committed. The decision on AI (H7) also prints only errors and is committed before they are shown. The model is not revised afterwards.

### 5.4 What separates character from player

A one-character player shows only the sum of skill and character. The separation comes from players with games on two or more characters. The assumptions:

1. The cost of leaving one's main is the same for every main character. It may differ by the character moved *to*.
2. People do not switch for reasons the model misses. In practice they do. They pick a counter for a known opponent, react to a loss, or bring out a low tier for fun against someone they expect to beat.
3. The skill of each character's mains varies around a common average.

These cannot be proved. Assumption 1 matters most: from switchers alone, a cost for the character left and a cost for the character picked up cannot be told apart. Check V7 puts the cost on the character left instead. If H6 is dropped, a pocket pick's good matchup is credited to the character; the output says so.

## 6. When human results identify a character

Set before any switcher was counted. (One research subagent saw per-character counts in the Codsi file, which is not used here. It did not pass them on.)

A **switcher** for c is a player with at least 10 named games on c and at least 10 on one other character. Character c is **identified** if:

1. it has at least 30 switchers;
2. its top switcher has at most 25% of the switchers' games on c;
3. its top three have at most 50%;
4. it stays in the largest group of characters when its top switcher is removed. Two characters are joined if at least 5 players are switchers for both.

Two labels are added:
- **"Carried over from online":** fails the same four tests on offline games alone.
- **"Extrapolated to top level":** fewer than 200 named games on c, or fewer than 5 different players on c, in games at that level. A game is at that level if the mean rating of its two players is at least the 25th percentile of top-64 finishers' ratings, counted by appearance.

A character that is not identified, or is extrapolated, keeps its estimate and interval but gets no firm rank, starts no tier, and enters no "A is above B" claim.

**Zelda.** Report the share of her games by players who main Sheik. If leaving those games out moves her 3 or more places, she counts as not identified.

`out/switchers.csv` has, per character: players, switchers, games on c, shares of the top one and three, connection, the offline versions, both labels, and the verdict.

## 7. AI measurements

### 7.1 Games

At most 48 hours of emulator time, tests included.

**Set E.** Faynt 10M Expert against itself. All 26 characters against a panel of 8, 30 games per matchup: 172 matchups, 5,160 games, 20 to 24 hours. Settings match the first project: temperature 1.0, no added delay, six stages five times each, ports balanced, four stocks, eight minutes, transformation blocked for Sheik and Zelda.

**Panel rule.** The eight largest weights in the opponent mix (section 3), computed before any game is played. Ties go to the character with more named games. Reason: the headline is about that field.

**Set S.** slippi-ai `gm` against itself on the same 172 matchups. It acts 21 frames after it sees, near human reaction time. Training balanced characters, but its reinforcement learning used mirrors of 18 characters. Kirby, Bowser, Pikachu, Mewtwo, Zelda, Pichu, Mr. Game & Watch and Roy had none.
- One round is one game per matchup. Round r uses stage `(r + matchup) mod 6` and swaps ports every round, so 6 rounds balance stages and 12 balance both.
- Its own environment (`~/melee-local/venv-mot-jax`, locked versions, slippi-ai commit 4344e9d), its own process, its class `DelayedAgent`, no console delay, `XLA_PYTHON_CLIENT_PREALLOCATE=false`. It never runs beside Faynt.
- *Gate:* it runs within three hours of work, beats the level 9 CPU in at least 16 of 20 games (five mirrors each as Fox, Marth, Sheik and Jigglypuff), and is fast enough for 6 whole rounds in the hours left. Play whole rounds until the hours run out.
- *Fallback:* the remaining 153 Expert matchups, whole rounds only. PROMPT.md also suggests Arena against Expert. It is not used: Arena won 257 of 260 same-character games, and giving it weaker characters would tie agent skill to character rank.

**Runner.** Copy `tiers/play.py`, `games.py`, `pipeline.py`, the probe helpers and `run/` from `~/melee-tiers` into `games/`. Keep the resume logic, retry limit, memory pause, seed check and halts. Change: the schedule; run folders `~/melee-local/runs/mot_E` and `mot_S`; service name `melee-objective`; console clocks from 3,200,000,000, below 2^32 and above every clock the first project could use; no Windows start-up entry, only a keep-awake request that ends with the run. Halt if a character transforms. Refuse to start if another emulator runs. Never connect to Slippi Online. A 20-game smoke test comes first. Log the sampling seed.

### 7.2 What an agent's result means

`agent's strength with c = strength of c + that agent's skill with c`. Self-play cannot separate the two. The assumption:

`y[agent, c] = a[agent] + b * s[c] + d[agent] * logpop[c] + e * trained[agent, c] + r[agent, c]`

- `y` is the log-odds strength from the first project's Bayesian model, fitted to each agent, with its covariance.
- `logpop` is the centred log of the corrected replay count.
- `trained` exists for slippi-ai only (the 18 characters).
- **Fox's Arena result is left out**, because Arena trained on Fox alone.
- `r` is leftover bias with a learned size per agent. Arena's and Expert's are allowed to be correlated.
- Human estimates enter as 25 differences from the mean, with their covariance.

Priors: `b ~ Normal(1, 0.5)`, `d ~ Normal(0, 0.3)`, `e ~ Normal(0, 1)`, spreads `~ HalfNormal(0.5)`, correlation uniform. Fitted by NUTS in numpyro, four chains, R-hat under 1.01.

**Keeping AI (H7).** Hide each identified character's human estimate in turn. Predict it from AI results and the other characters. Compare with popularity alone. Keep AI in the headline only if squared error falls and the 95% bootstrap interval over characters excludes zero. Passing would not prove that AI measures strength: the agents learned from human replays and may share human bias. That sentence goes beside the result, and the list without AI is always shown too.

If AI is kept, combined draws of `s` replace the human draws in the formula for `S`; `m` and `w` do not change. Bootstrap and check refits repeat the combination.

**Vary the assumption:** `r` at half and double size, `d = 0`, each agent removed.

**Popularity test.** Report `d` for each agent.

## 8. The other two questions

### 8.1 Viability

A 64-player double-elimination bracket, best of five, seeded by rating.

- **Field.** 63 entrants drawn from top-64 finishers at large offline tournaments, weighted by appearances, with their skill and main from a posterior draw. Players with a second character of at least 20 games may switch to it after losing a game, if the model gives it the better chance.
- **Test player.** The skill, in the last fitted half-year, of a random one of the ten most skilled players who reached the top 64 of a large offline tournament in the previous 12 months. Character c counts as their main: no off-main cost, and a player-character effect drawn from its learned spread.
- **Form.** Each player gets a random form for the event. Its standard deviation is chosen by the likelihood of winners' characters at open majors before July 2023.
- The test player is removed from the pool before the field is drawn, without replacement.
- 10,000 brackets per character over 200 draws.
- **Second character.** Try the five characters with the best model result beside c, at the usual off-main cost. The switching rule is the same as for the field: after a loss, if the model prefers it.

*Validation:* simulate open majors (256 or more entrants) from July 2023 to June 2024 with the model fitted before July 2023, using each event's real top 64, and score the winners' characters by log score against the entrants' usage shares. A win with two characters counts half to each. There are only about 12 such events, won by four or so players, so this has little power and tests the field, not the change of character. Viability is therefore always labelled "a model simulation". If it does not beat usage shares, the label says that too.

Viability is given as a probability. "Above 1%" is marked, as our label.

### 8.2 Average expert view

Lists from 2025 and 2026 by Hungrybox (3), Zain (2), moky, Mang0, aMSa and Smash Papi. Average each expert's lists first, so each counts once. Report the plain mean position and an adjusted one:

`position[v, c] = q[c] + own * (c is v's main) + noise[v, c]`

Mang0 has two mains, Falco and Fox. Their places 16 to 26 get half weight, because Mang0 said they were rushed. Smash Papi's top-50 claim is unchecked, so the average is also shown without that list. The experts used different criteria. Six people cannot support more than this, and the output calls it "the average of six experts", not a consensus. Report `own` with its interval, and Hungrybox's changes over seven lists.

## 9. Checks fixed before fitting

**Simulated data with a known answer.** Real players, characters and pairings; simulated winners. True character strengths have standard deviation 0.4 in log-odds; player skill as estimated in H1. **Coverage** is for each character's centred offline `s` at `R64`, using posterior intervals without the bootstrap widening, pooled over characters and repeats. World C is scored on its one character. B, D and F must pass in both small and large worlds; the large worlds have few repeats, so there the pass is that no character's mean bias exceeds two posterior standard deviations.

| World | Built-in problem | Pass, for the final model form |
|---|---|---|
| A | None | 95% intervals cover at least 90%; mean rank correlation at least 0.90 |
| B | Stronger players pick stronger characters (correlation 0.5) | Coverage at least 85%; mean absolute bias over characters smaller than H1's |
| C | One specialist (skill two player standard deviations above average) plays 80% of a character's games | Coverage for that character at least 85%, whatever its label |
| D | Mid-set switches to 13 randomly chosen characters are favoured by 0.5 | Coverage at least 80% on all games. If that fails and game-1 data pass, game-1 data become the headline. If both fail after the revision, section 10 applies |
| E | Biased agents: `r` with standard deviation 0.5 | Combined intervals cover at least 90% |
| F | Off-main cost varies by character (standard deviation 0.3) | Coverage at least 85% |
| G | Level slopes and online effects (standard deviation 0.2) | Coverage of offline top-64 strength at least 85% |

Small worlds: about 60,000 games by sampling tournaments, 20 repeats. Large worlds: B, D, F at full size, 3 repeats each, because bias does not shrink with more data while intervals do. Report bias divided by posterior standard deviation for each character.

**First results are frozen** in `out/worlds_first.csv` and always published. The file is then a committed input: a rebuild writes to `out/worlds.csv` and never overwrites it. One logged revision of the model is allowed, tested on new seeds. Moving to game-1 data in world D is a pre-set fallback, not that revision: if game-1 data pass, D counts as passed in section 10, and its first failure is still published. Any first failure goes in the README even if it is later fixed.

**Prediction.** On January to June 2024, once: coin flip, player-only Bradley-Terry, H1, the final model, the final model with a two-dimensional cycle term on the 26 characters (blade-chest style), and gradient boosting (scikit-learn defaults) on eight pre-match features: rating gap, mean rating, character strength gap, matchup effect, experience of each side, online, best-of. Report log loss, Brier score and calibration slope. The simpler model stays unless another wins with an interval below zero.

**The main test of character effects.** Score only held-out games where at least one player is off-main. Compare the final model with a refit that has no `char`, slope, online, matchup or `mu` terms and one common off-main cost. This tests whether characters matter once the player is known. It tests `char` and `h` together, not `char` alone. Report how many games have an unknown main and are left out.

**Backtests.** (1) Games before 1 January 2021 against the 12th to 13th list. Ballots for the 13th were collected from early 2020, so this is a same-period comparison, not a forecast. (2) Games before 1 July 2021 against moves from the 13th list to the 2025-26 expert average, with and without Ice Climbers, because the 13th list assumed wobbling. In both, predict the new rank from the old rank, then add the model's rank, leaving one character out. *Pass:* mean absolute error is lower with the model's rank, and lower than in 95% of runs with shuffled model ranks. With 26 characters the power is low.

**Sealed test.** The 14th official list is opened only after the final ranking is committed and pushed. Nothing in the ranking changes afterwards. Report rank correlation, the largest differences, and the near misses in decisions D9 and D11. If the list cannot be found, report the test as not run.

## 10. Claims and tiers

**Checks that can veto a claim** (each a refit):
V1 player fixed effects; V2 game 1 of each set only; V3 offline only; V4 players with 50 or more games on each of two characters; V5 without aMSa, Hungrybox, Axe or Zain, one at a time; V6 for each character, without its largest contributor; V7 the off-main cost depends on the main being left, not the character picked up.

**Other checks:** O1 H1 baseline; O2 `mu` spread zero; O3 `mu` spread doubled; O4 games from 2022; O5 no mid-set switches; O6 tournaments with 80% of sets named; O7 players of similar prior rating (gap under the median); O8 off-main games only where the player used that character against three or more characters at that tournament; O9 equal mix; O10 top-eight mix; O11 all learned spreads halved; O12 doubled; O13 other wobbling rule; O14 online only; O15 without AI, and O16-17 AI bias halved and doubled, if H7 is kept.

**"A is above B"** needs all of: both have firm ranks; probability at least 95% in the final model; A above B in every veto check; A above B in at least 90% of the other checks that can differ from the final model. The count is every O check that was run, except O9 and O10 if H6 is dropped; O15 to O17 are run only if H7 is kept. Every V5 and V6 refit applies to every pair.

`mu` spread zero has no veto, because world B is built to show that it is wrong.

**Tiers.** Go down the list by mean strength. The first character with a firm rank starts a tier. Each next one joins unless the tier's first character is above it by the rule; then it starts a new tier. Characters without a firm rank go in a separate band below the tiers, "Not enough evidence to place", with their rank intervals. Their estimates stay in `ranks.csv`. Neighbours that cannot be ordered are marked ≈.

**What would show failure.** Any of these goes at the top of the README:
- fewer than 13 characters have firm ranks;
- any of worlds A to G fails on its first run;
- the main test of character effects fails: the 95% interval for the change in log loss on off-main games is not entirely below zero;
- fixed effects and the final model have rank correlation below 0.8 among characters with firm ranks;
- fewer than half of the pairs among characters with firm ranks can be ordered.

If world A, B, C, D, F or G still fails after the one allowed revision, the README says that "A is above B" claims are not supported, and no tier breaks are drawn. If world E fails, AI is left out of the headline.

Even if every check passes, three things stay unproved: that switchers stand for everyone, that the data to June 2024 describe 2026, and that strength at typical mastery equals strength at perfect play.

## 11. Code layout

```
mot/      data.py engine.py human.py switchers.py worlds.py ai.py viability.py experts.py
          predict.py backtest.py claims.py report.py
games/    schedule.py play.py play_slippi.py pipeline.py probes/ run/
scripts/  fetch.sh (pinned releases, revisions and checksums), unseal.md
tests/
data/     committed inputs, including the results of every AI game (no replay paths)
out/      committed outputs
Makefile  fetch  test  analysis  report  games-start  games-stop  games-status
```

- `make analysis` runs everything from raw downloads and writes non-personal summaries to `out/`. `make report` redraws charts and README numbers from those summaries in minutes.
- Raw files are never edited. **Count of fits:** about 12 for the steps and scoring, 45 for checks (26 of them V6), 50 for the bootstrap, 280 small worlds, 12 large (B also fits H1), plus game-1 fits for world D. Fits are cached in `$MOT_CACHE`, keyed by a hash of code and inputs. V6 refits start from the final mode. The Phase 5 rebuild uses an empty cache.
- Python 3.12, `requirements.lock`. Base seed 20261224; each job uses a hash of the seed and its name.
- **Tests:** engine against a dense solve on a tiny problem; swapping the two players flips the sign; no feature uses later games; schedule balance and unique clocks; an interrupted run resumes; tier rule on worked examples; expert and official lists hold 26 characters each.

**Outputs:**
- `out/tierlist.png`;
- `out/ranks.csv`: rank, 95% interval, range across checks, viability, average expert view, switchers, verdict and labels;
- `out/switchers.csv`, `out/worlds_first.csv`;
- charts for rank intervals, the matchup matrix, tier history from 2002, and AI against human against expert ranks;
- `README.md` under 800 words, and `docs/findings.md` with full results and every failed check.

## 12. Rejected

- One blended score: the weights would be invented.
- Raw win rates or usage: they mix player and character. Codsi and Vetta's Peach shows it.
- Nash averaging for the headline: on both published charts it puts all weight on one character.
- Full MCMC for the human model: too slow here at this size. Simulation checks the approximation.
- Adding delay to Faynt: it loses to the level 9 CPU at every delay tested from 6 frames up.
