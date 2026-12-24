# Research notes: prior papers

Written 24 December 2026. Kasumovic's thesis is covered in separate notes, not here.

How to read this file:

- **Source** marks what the paper or repo says, with a page or section.
- **Own check** marks a number recomputed here from the authors' files.
- **Inference** marks our reading. The source does not say it.
- Page numbers are PDF pages unless stated otherwise.

The 14th official tier list was not searched for, opened or seen during this work.

## 1. Claims in PROMPT.md

| Claim | Verdict | Detail |
|---|---|---|
| Codsi: 1.3 million online games of mixed skill | Confirmed as the paper's figure | "over 1.3 million" ([paper](https://cdn.aaai.org/ojs/18884/18884-52-22650-1-2-20211004.pdf), p3). Own check: the [repo file](https://github.com/Codsilla/MeleeMetagame) has 1,225,276 rows, or 1,104,550 usable games after dropping quits and bad character codes. |
| Codsi: Peach beat every character | Confirmed for the unfiltered chart only | Source: p4. Own check: in the filtered games she wins 41.7% against Zelda, on only 24 games. |
| Codsi: Fox best on the expert chart | Confirmed | Source: the equilibrium is Fox alone, p4. Own check gives the same. |
| Codsi: does the repo include charts? | Yes | See section 2. No licence is given. |
| Banatt: about 22,000 sets from 2017 | Confirmed | "roughly 22,000 tournament set results" ([article](https://planetbanatt.net/articles/ambistats.html)). Only 5,799 matches were between players with a skill tier. |
| Banatt: compares players of similar skill | Confirmed, with a nuance | They fit a line of win rate on skill-tier gap and reads it at a gap of zero. They do not keep only equal players. |
| Banatt: Captain Falcon had the best average | Confirmed, but narrow | .538 against Peach's .523, among nine characters, with no intervals ([table](https://planetbanatt.net/images/ambistats/empirical_tier_list.PNG)). |
| Formula One is the same problem | Reasonable | Both papers separate two crossed effects through people who change teams. In F1 the car dominates. PROMPT.md says skill dominates in Melee. |
| Firm effects are identified by people who change jobs | Confirmed | [Bonhomme et al.](https://par.nsf.gov/servlets/purl/10380591), p2. |
| Firm effects are biased when few people move | Imprecise | In the linear model the estimated levels are unbiased but noisy. What is biased is their variance (too high) and the worker-firm covariance (too low), p12. In a logit model the levels can be biased too ([Dano et al.](https://arxiv.org/abs/2508.11556)). |

## 2. Codsi and Vetta (2021)

[Paper](https://cdn.aaai.org/ojs/18884/18884-52-22650-1-2-20211004.pdf). [Code](https://github.com/Codsilla/MeleeMetagame), read at commit 1038b9a.

**Model (source).**

- A matchup chart M is the payoff matrix of a symmetric constant-sum game. The first player's payoff is `x'My` (p2).
- Equilibrium by linear programme: maximise `a` with `sum(x) = 1`, `x >= 0`, and `sum_r M[r,c] x[r] >= a` for every column c (p2).
- Approximate version: fix a character's usage and call it stable if the value stays within 50% plus or minus 0.5% (p3).
- Learning version: `U1 = sum_i L_i(x) (My)_i`, with `L = 2*sigmoid(3xt) - 1`. Peach gets 6 in place of 3, an assumption (p5-6).

**Data (source).** Slippi Stats Online games, "over 1.3 million" (p3). A filter for good players leaves 150,000 (p4).

**Identification (source and inference).** There is no player effect. Skill is handled only by keeping players who win at least half their games (p4). Inference: character strength is therefore mixed with who picks the character.

**Checks (source).** They compare model usage with community usage. We found no held-out test and no uncertainty on the chart.

**Results (source).**

- Peach wins over 50% against every other character in the full data. After filtering she must still hold at least 88% of any approximate equilibrium (p4).
- The authors' reasons include her easy down smash, the low skill of the players, and good players beating bad ones whatever the character (p4).
- On the expert chart the equilibrium is Fox alone (p4). Usage is inside the stable range for 25 of 26 characters; Captain Falcon is the exception (p5).
- With learning, novices pick Peach and experts pick Fox (p6).

**Limits.** Learning curves are assumed, and experience is not observed.

**Own checks that differ from the paper.**

- The notebook's filter (win rate above .50 and below 1) gives 253,984 games, which matches the notebook's printed output. The paper says 150,000.
- `mcMeleeModel.csv` equals the chart from all players exactly. It is not the filtered chart.
- Cells in the filtered chart are thin: the smallest has 1 game and the median has 59.
- Page 6 says one figure uses the empirical chart. The notebook `multiple learning curves.ipynb` loads the shrunk expert chart instead.

### Files in the repo (own check)

| File | Content | Format |
|---|---|---|
| `mcMeleeModel.csv` | Empirical chart, all players | 26x26, comma, no header |
| `mcSmashWiki.csv` | Expert chart from SmashWiki | 26x26, **semicolon**, one decimal, no header |
| `mcSmashWiki2.csv` | Expert chart shrunk halfway to .5 | 26x26 |
| `communityDistribution.csv` | Usage shares | 26 values |
| `slippiStat2.csv` | One row per game, 43.8 MB | `lraStart, win, p1Code, p1Character, p2Code, p2Character, numFrames` |

- **Direction:** each cell is the probability that the row character beats the column character. Opposite cells sum to 1 and the diagonal is .5.
- **Coverage:** all 26 characters, with Zelda and Sheik separate.
- **Order:** Captain Falcon, Donkey Kong, Fox, Game & Watch, Kirby, Bowser, Link, Luigi, Mario, Marth, Mewtwo, Ness, Peach, Pikachu, Ice Climbers, Jigglypuff, Samus, Yoshi, Zelda, Sheik, Falco, Young Link, Dr. Mario, Roy, Pichu, Ganondorf. Files count from 0; the paper counts from 1.
- **Game file:** `win` is 1 or 2, the winning port. There is no date, stage or rank. It has 120,402 quit games and 30,186 exact duplicate rows.
- **Expert chart origin:** the class report in the repo (`MATH_553_Project.pdf`) links [SmashWiki](https://www.ssbwiki.com/Character_matchup_(SSBM)). The chart's date is unknown.
- **Licence:** none in the repo, and GitHub reports none. Inference: do not republish the files. Ship a download script. The SmashWiki terms were not checked. The game file also holds connect codes, which can identify people.

**Reuse.**

- Use the expert chart for comparison only. It is expert opinion, so it must stay out of the headline ranking.
- Use the empirical chart as the example of raw win rates misleading.
- `slippiStat2.csv` is a possible second human source for switchers. Own check: 55,692 connect codes, of which 31,538 used two or more characters and 2,433 have 20 or more games on each of at least two. Caveats: online, undated here, no rank, a code is not always one person, and secondaries may be played less seriously.
- Counts per character from this file were also seen. They are left out here on purpose, because PROMPT.md wants the switcher minimum set before counts are seen.

**What we add.** Player effects, uncertainty, held-out tests and tournament data.

## 3. Banatt (2018)

[Article](https://planetbanatt.net/articles/ambistats.html).

**Data (source).** Roughly 22,000 sets from 2017, scraped from smash.gg. Mains were inferred and applied to every match, with counterpicks guessed. Melee Stats skill tiers were extended to more players by machine learning.

**Model (source).** For each matchup, regress binned win rate on skill-tier gap and read the value at zero. Each bin counts the same however few games it has. They note this weakness.

**Identification (inference).** Skill is removed through an outside rating. If that rating partly reflects character strength, the adjustment removes some of what we want to measure.

**Checks.** We found no held-out test and no intervals.

**Results** ([table image](https://planetbanatt.net/images/ambistats/empirical_tier_list.PNG)). Averages include the mirror at .5:

| Falcon | Peach | Fox | Puff | Sheik | Ice Climbers | Samus | Marth | Falco |
|---|---|---|---|---|---|---|---|---|
| .538 | .523 | .503 | .500 | .497 | .497 | .492 | .489 | .460 |

- Falcon's average rests on .72 against Samus, .67 against Marth and .63 against Ice Climbers. He loses to Fox (.45), Falco (.41) and Sheik (.44).
- Banatt says simple averages "don't really tell you much".
- Leaving out Mew2King, Plup and Shroomed, who switch against Fox during sets, raises Fox's win rate from 54% to about 57%.

**Reuse.** The 54% to 57% shift is a direct Melee example of counterpick selection. Repeat it with our data. Report ranks under several opponent mixes.

**What we add.** Games with recorded characters, joint estimation of skill and character, all 26 characters where the data allow, and intervals.

## 4. Bell et al. (2016), Formula One

[Paper page](https://eprints.whiterose.ac.uk/id/eprint/96995/). Pages are those of the accepted manuscript.

**Model (source, p9-11).** `Rankit(points) = b0 + b1*drivers + b2*competitiveness + driver + team + team-year + error`. All random effects are Normal. Extensions let variances change with year, weather and track. Fitted by MCMC with 500,000 iterations.

**Data (source).** 905 races from 1950 to 2014. The variance analysis starts in 1979.

**Identification (source, p8-9).** Drivers change teams, and each team has at least two drivers.

**Checks (source).** DIC, prior sensitivity (p15), and other outcome scales (Table A1). Predictions for 2015 were "not particularly accurate" (p22).

**Results (source).**

- Teams account for about 86% of the driver-plus-team variance (p21).
- Shrinkage weight for a driver with n races: `s_u^2 / (s_u^2 + s_e^2/n)` (p16).
- Splitting Michael Schumacher into two careers moved their early career from 8th to 3rd. Teammate Nico Rosberg fell from 13th to 49th (p20; p23 says 46th).

**Limits (source, p25).** A driver who never changes team is hard to separate from the team. The model mostly compares teammates, and good drivers choose good teams.

**Reuse.** Partial pooling, a character-by-era effect, and the Schumacher test. The test shows one person's changing skill can move others' ranks, which supports leaving out top players one at a time.

**What we add.** Direct wins and losses, correlated skill and character choice, and formal predictive checks.

## 5. van Kesteren and Bergkamp (2023), Formula One

[Paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC10660124/), CC BY 4.0. [Code](https://doi.org/10.5281/zenodo.7632045).

**Model (source, 3.1).** Finishing order follows a rank-ordered logit. Each competitor's score is `driver + driver-season + team + team-season`, all Normal random effects. Fitted in Stan. Inference: with two competitors this is Bradley-Terry, so the structure carries over directly.

**Data (source, 2).** 160 races from 2014 to 2021 and 51 drivers. 590 of 3,267 rows are non-finishes and were removed.

**Identification (source).** Drivers change teams and teammates share a car. The model assumes no correlation and no interaction between driver and team (3.1).

**Checks (source).**

- Convergence: R-hat below 1.01.
- PSIS-LOO: adding weather and circuit gained 1.07 with a standard error of 6.35, so they kept the simpler model.
- Posterior predictive plots for whole seasons. The model misses some two-peaked results.
- Three forms of change over time (Appendix D): independent seasons and AR(1) tie; a straight line is much worse.
- Refit with non-finishes included (Appendix A): some driver ranks move.

**Results (source, 4.4-4.5).** Standard deviations: team 1.63, team-season .73, driver .54, driver-season .35. Teams explain 88% of the variance (89% interval .775 to .945).

**Limits (source).** Poor for forecasting (5). Giovinazzi's only teammate was Räikkönen, so the two are hard to place against others.

**Reuse.** Model structure, the LOO rule for keeping additions, season-level predictive plots, and the "driver A in car B" comparison, which is our headline question.

**What we add.** A model that allows skill and character to be correlated, and holdout by date in addition to LOO.

## 6. Limited mobility bias: Bonhomme et al. (2022)

[Paper](https://par.nsf.gov/servlets/purl/10380591), manuscript of March 2022. [Software](https://github.com/tlamadon/pytwoway). The original Abowd, Kramarz and Margolis paper was not read; its model is described here from this source.

**Model (source, p10).** `wage = X'b + worker + firm + error`. Mobility may depend on worker and firm effects, but not on the error.

**Data (source).** Linked employer-employee records from several countries, including the US and Sweden.

**Identification (source, p2).** Workers who move between firms inside a connected set.

**Results (source).**

- Keeping 20% of movers in a Swedish sample raised the firm share of variance from 6% to 13% (p14-15).
- In the US the firm share falls from 12% to 5-6% after correction, and sorting rises from 1% to 13-15% (p21-23).
- Random effects with no link between worker and firm gave a firm variance less than half that of the correlated version (p31).
- Restricting to large firms cuts the bias but adds selection. The authors prefer correcting to dropping (p27-28).

**Limits (inference).** The outcome is continuous and the effects add. Ours is win or lose with two players per game.

### Which corrections apply to us

| Correction | Applies? | Reason (inference unless linked) |
|---|---|---|
| FE-HO (one error variance) | Not directly | The formula needs a linear model |
| FE-HE (leave-one-out variances) | Not directly | Same, but its leave-one-out set is useful |
| Correlated random effects | Yes, in spirit | Let a player's mean skill depend on character choice. This is the fix PROMPT.md asks for |
| Conditional likelihood | As a check | Removes fixed effects from a binary logit ([Dano et al.](https://arxiv.org/abs/2508.11556), p1-14). It uses only some of the data |
| Shrinkage or Firth penalty | Yes | Keeps estimates finite for unbeaten or winless entries ([Varin and Firth](https://arxiv.org/abs/2406.09597), p1-2) |
| Simulation or parametric bootstrap | Yes | Measures bias on our own graph of players and characters |

### Which diagnostics carry over

1. **Connected set.** Characters linked by players who used both. Report the share of games inside the largest set.
2. **Leave-one-player-out set.** Remove each player and see which characters disconnect or change rank.
3. **Movers per character**, plus the share held by the top one and top three.
4. **Thinning.** Drop switchers at random, refit, and watch the spread of character effects. If it grows, limited mobility matters.
5. **Symmetry of moves.** Gains from switching A to B should mirror losses from B to A. A mismatch suggests selection or comfort.
6. **Connectivity number.** The second-smallest eigenvalue of the normalised graph Laplacian ([Jochmans and Weidner](https://arxiv.org/abs/1608.01532)). Their result is for linear models, so use it as a description only.

Two differences from wages (inference):

- Games link characters through opponents. This does not separate a one-character player from the character. With free player effects, only switching does.
- A counterpick after a loss, or because of the opponent, may break the rule that moves do not depend on the error. Compare planned mains with mid-set switches.

## 7. Nash averaging: Balduzzi et al. (2018)

[Paper](https://arxiv.org/abs/1806.02643).

**Model (source).**

- Take logits of the win matrix, A. Split it into a transitive part, built from row means, and a cyclic part (p4). Elo is exact only when the cyclic part is zero.
- mElo adds a cyclic term: `sigmoid(r_i - r_j + c_i' W c_j)` (p5).
- Nash averaging scores each entry against the maximum-entropy equilibrium (p6).

**Data and checks (source).** Small examples and results between AI agents. On eight Go programs, mElo log loss was 1.27 against Elo's 1.41. Inference: this is a fit, not a held-out test.

**Identification.** Not addressed. The matrix is taken as given.

**Limits (source, p7-8).** Equilibria can jump after small changes, and bad input gives bad output. In a transitive game all weight goes to the top entry.

**Reuse (inference).** Report the share of the matrix that is cyclic. Do not use Nash averaging for the headline: on Codsi's charts it collapses to Fox alone or, on the empirical chart, Peach alone. State an opponent mix instead.

## 8. Blade-chest

[Code](https://github.com/csinpi/blade_chest). Only the README was read, not the paper.

- **Source:** each entry gets a "blade" and a "chest" vector, so cycles can be fitted. With zero dimensions and a bias term it becomes Bradley-Terry. Example data include Street Fighter 4, StarCraft and tennis.
- **Licence (source):** free for research and education; commercial use needs permission.
- **Reuse (inference):** compare it with the additive model on held-out sets. A low-rank term in our own model does the same job without this code.

## 9. Newer or missed work

### Most relevant

**[Jaffe (2013), dissertation](https://digital.lib.washington.edu/bitstreams/9817c1be-4389-4a4d-8f6f-8a5077d78330/download).** Read: p89-98 and p133-144.

- Source: studies PlayStation All-Stars Battle Royale. Warns that ignoring character preference and experience is dangerous (p135).
- Source: one character's results at high skill kept rising until about 150 games of experience (p139).
- Source: proposes a Bradley-Terry extension with a skill vector per player and per character, and says it relies on players using several characters. It was not tested (p141-143).
- Reuse (inference): earlier support for the comfort term. We should not claim the idea of separating player and character is new.

**[Yun (2011), StarCraft II balance](https://arxiv.org/abs/1105.0755).** Main text read in full.

- Source: `logit(win) = player1 - player2 + map-by-race effect`, on 852 games and 136 players (p2-3). Players with few games were fixed at zero (p6).
- Source: test accuracy .706 in 10-fold cross-validation (p6). The bootstrap probability that Terran is favoured over Zerg was .948 (p8).
- Source: players rarely change race (p2).
- Inference: with so few switchers, race effects lean on setting weak players to zero. This is the mistake to avoid.

**[Lindner et al. (2026), Formula One](https://arxiv.org/abs/2608.04629).** Read to p27, preprint.

- Source: driver and team abilities both follow random walks, each forced to sum to zero at every race (p8, p11). Separation needs driver moves that connect the teams (p12).
- Source: understates how often the top pairing finishes at the very top (p22).
- Reuse: sum-to-zero constraints and the random walk for player skill. Inference: characters do not change, so their effect should stay fixed or move slowly.

### Methods

- **[Tang et al. (2025)](https://arxiv.org/abs/2502.10985).** Source: rejects Bradley-Terry on all eight real datasets (p6). Elo-like models still predict better than richer ones on several, mainly when data are sparse (p6-9). Supports keeping the simpler model unless a richer one wins.
- **[Hamilton et al. (2024)](https://arxiv.org/abs/2412.14427).** Read: p1-10 and the conclusion. Source: with cycles, final Elo scores depend on who plays whom. Supports a stated opponent mix.
- **[Bertrand et al. (2023)](https://arxiv.org/abs/2206.12301).** Read: p1-9. Source: a two-number score per player captures some cycles. StarCraft II looked less transitive than chess (p9).
- **[Varin and Firth (2024)](https://arxiv.org/abs/2406.09597).** Read: p1-9. Source: with few games, plain maximum likelihood can predict worse than a naive forecast. A tuned ridge penalty beat a bias-reducing penalty (p7-9). Supports partial pooling.
- **[Dano et al. (2025)](https://arxiv.org/abs/2508.11556).** Read: p1-14. Source: random effects unrelated to the regressors are implausible when people choose them; correlated random effects are one answer (p3-4).
- **[Do et al. (2021)](https://arxiv.org/abs/2108.02799).** Source: a player's experience with a League of Legends champion predicts results with about 75% accuracy on 5,000 matches. Inference: season win rates may include the predicted match, so treat the figure with care.

### Not found

A few searches found no 2022-2026 study, other than Kasumovic, that separates character from player in Melee or another fighting game. This does not show that none exists.

Downloaded but not read, so not used: arXiv 2409.19325, 2306.05366, 2408.17180, 2502.03998. A 2019 student project on SaltyBet fights was seen only in abstract.

## 10. What this means for the design

All inference.

1. Fit player and character jointly, with a version where skill can depend on character choice.
2. Reword the mobility warning: few switchers make single character effects noisy, and make the spread between characters look too large without shrinkage.
3. Shrinkage hides the problem as well as fixing it. A character with no switchers will sit near the average. Show its interval and the "not identified" mark, not only its rank.
4. Run the six diagnostics in section 6 before trusting any rank.
5. Fix the opponent mix in writing and vary it.
6. Decide whether to use `slippiStat2.csv` before seeing counts per character, and treat it as a separate source.
7. Keep a richer model only if it wins on tournaments held out by date.
