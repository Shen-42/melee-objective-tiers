# Decisions

Each entry: what was decided, why, and how to undo it. Newest at the bottom.

## Start checks, 2026-12-24

| Check | Result | Fallback |
|---|---|---|
| Disk | 927 GB free | not needed |
| Memory | WSL2 sees 11 GB, not 16 | the first project ran 8 emulators in this |
| GPU | RTX 4070 laptop, 8 GB, idle | none |
| Disc image | present at `$MELEE_ISO`, 1,459,978,240 bytes | none |
| Models | Faynt 10M Base, Expert, Arena; slippi-ai `gm` and `super-gm` | none |
| Other emulator jobs | none running | check again before every start |
| GitHub | signed in as Shen-42, scope `repo` | not needed |
| Git identity | no global identity; copied from the local settings of `~/melee-tiers` | none |
| `STARTGG_TOKEN` | not set | use the June 2024 SQLite file only |
| Data sources | all 20 links answered | see below |

## D1. Repo and data locations
Downloads live in `~/melee-local/downloads-mot`, outside the repo. Reason: they are large and some have no licence. Scripts will fetch them again.

## D2. Elephant-Goldfish by hand
The plugin's skills are marked so that only a person can start them. The same process is run with fresh subagents that are given the plugin's reviewer prompts.

## D3. Sealed list
The wiki page was checked for the 14th list with a script that prints counts only. The page has 13 lists and no 14th. Its one mention of "14th" is in the 2005 section, and that paragraph was removed from the working copy before reading. Not seen as of 2026-12-24 17:10.

## D4. Replay metadata came from an older revision
The dataset card describes `metadata/*.json`, but the current version has none. The files are public in the dataset's own history (revision of 2026-06-14, MIT licence). They were used. No replay was downloaded. They merge Zelda and Sheik, so shard sizes in the current version split the two.

## D5. Repeated game rows are kept
11% of game rows repeat another row in the same set. In 99.8% of sampled sets the row count and winner split equal the recorded set score, so the repeats are real games on the same stage.

## D6. Corrections to PROMPT.md
- The first list has Yoshi at 19-20, Pikachu at 13-14 and Zelda tied at 6-8. "22nd" and "18th" are their lowest later ranks (Yoshi in 2008, Pikachu in 2006).

## D7. The replay metadata is mislabelled and must be corrected
In archives 1, 2, 4, 5 and 6 the `p1` and `p2` names are wrong. The game's external character ids were looked up in libmelee's internal id table. Fox (external 2) appears as Captain Falcon (internal 2), Falco as Young Link, Marth as Peach. Archive 3 is right. Evidence: Captain Falcon has 22-24% of player slots in the five bad archives and 8.6% in archive 3, while the shard sizes, which were rebuilt in June 2026, give Fox 20-22% and Captain Falcon 6-8% in all six. The metadata was deleted in the same June clean-up.
Fix: undo the mapping. Two labels merge two characters each (Zelda_Sheik holds Luigi and Sheik; Ice_Climbers holds Mewtwo and Ness), so shard sizes split those. The uncorrected counts are not used.

## D8. A second human source
The Codsi and Vetta repo holds 1,225,276 online games with both characters and player codes. The repo has no licence, and codes identify people, so neither the file nor any code is republished. It may be used as a sensitivity check, not in the headline.

## D9. Sealed list: one title seen
On 2026-12-24, shortly before 17:12, a research subagent searching for a Zain video got a result titled "THE NEW OFFICIAL MELEE TIER LIST (React)" (YouTube nK72RRB34o4). It saw the title only, no placements, and stopped searching for tier lists. The search tool's own summary said that several November 2026 lists put Fox, Marth, Falco and Jigglypuff near the top, and named individual ballots as its examples. The list may already be out. The test is still treated as blind. From here on no session searches for Melee tier lists.

## D10. Expert lists used
Thirteen lists, two more than PROMPT.md named for Hungrybox and one more for Zain. A Mang0 list exists after all (video uploaded 2026-12-03); Mang0 says they had never made one before. Axe's list sits on X, which answered 403; it was not pursued. For Mang0's public video one format returned 403 and a second format that YouTube lists for the same video was used, with no login.
A ballot address with an invite code is visible in one image. Nobody opens it, and the image is not committed.

## D11. Two more near misses on the sealed list
On 2026-12-24, between 17:00 and 17:20, the history subagent saw (1) a search summary with tier letters for three top characters from a "2026" ranking, probably a generic page on rankedboost.com, and (2) Pikachu's general tier band on SmashWiki's Axe page, with no number. Neither was followed up. A link to the sealed list cannot be ruled out for the first. Neither affects any rule here. The test is still called blind, and these three sightings will be stated beside its result.

## D12. Site access
The history subagent made one API search each on SmashWiki and Liquipedia before reading their robots files, which disallow it. It then used only permitted pages and dropped Liquipedia. CEO's site and Smashboards returned 403 and were left alone.

## D13. Second agent: slippi-ai `gm`
Chosen before any of its games were seen. Reason: it acts with a 21-frame delay and balanced characters in training. Its bias (reinforcement learning on 18 of 26 characters) is known in advance and written into the model.

## D14. Implementation choices the design leaves open
- Spreads are learned with MacKay's fixed point, which has the same solution as EM and needs fewer steps.
- The wobbling effect has a prior standard deviation of 1.0. Forecasts average over uncertainty with the probit approximation.
- The solver runs on the graphics card when there is one and on the processor otherwise. The engine tests pass on both.
- The game service is stopped through an append-only control file.
- The slippi-ai agent sends neutral input for the first 21 frames of a game, because its delay queue still holds inputs from the game before.
- Two agents' packages needed pinning: jax 0.11.2 is the newest that both flax and the model code accept.

## D15. Kept model form
The rule kept the random walk (H2, log loss change -0.0239, 95% interval -0.0252 to -0.0225) and the matchup effects (H6, -0.0017, -0.0021 to -0.0014). H4 (level slopes, +0.00004) and H5 (online effects, +0.0001) did not improve forecasts. They stay, because the design keeps them whatever they score. Only scores and spreads had been printed when this was fixed.

## D16. Forecasts are overconfident, and why
Found on July to December 2023, before any character estimate was read. Two causes, both checked with `checks/forecast_slope.py`:
- **Players change more than the random walk allows.** The calibration slope for H3, where 1 is perfect, was 0.99 on random held-out sets, 0.95 on random held-out tournaments and 0.82 on the next three months (both players with 100 or more games). So the model does not overfit within its period, and the strengths are not inflated by overfitting. It is overconfident about the future.
- **Unseen players are treated as average.** A player with 100 or more games was forecast to win 53% of games against a newcomer and won 73%.
The model form is unchanged. The one allowed revision is for the simulated worlds. Both faults go in the findings, and they weigh most on the viability simulation, which forecasts events.
Wrong winner labels were ruled out as a cause: game and set winners agree in every quarter, and no tournament has a slope near zero.

## D17. First run of the simulated worlds, and the one revision
**First run** (`out/worlds_first.csv`). Failed: small A (coverage 0.848, needs 0.90; rank correlation 0.82, needs 0.90), small G (coverage 0.844, needs 0.85), large D on all games (one character's bias was 2.3 standard deviations, limit 2; game-1 data passed). These stay published.

**A label corrected.** The frozen file first marked large B as failed because the code also compared its bias with H1's. Section 9 gives large worlds one test only, bias under two standard deviations, and B's was 1.52. The numbers are unchanged; only that label is. The correction favours the model, so it is stated here. By the H1 comparison large B would have failed (mean absolute bias 0.022 against 0.017, from three repeats).

**Cause.** My first explanation was that the approximation shrinks the player spread. That was wrong: exact sampling learns about the same spread (1.2 against a true 1.9 in the small worlds). Players mostly meet others near their own level, and the model assumes skills are independent, so part of the spread cannot be seen. What the approximation does get wrong is treating the learned spreads as known. With 26 characters they are not.

**The revision.** The same model, priors on the spreads added (half-Normal, scales in `mot/human.py`), and exact posterior sampling (Polya-Gamma data augmentation) in place of the approximation. The design had rejected full sampling as too slow; on the graphics card a full fit takes minutes. It was developed on separate trial seeds, where mean coverage rose from 0.87 to 0.96 in A (10 worlds), 0.82 to 0.90 in G (5) and 0.80 to 0.88 in D (4).

**What it will not fix.** Rank correlation in small world A stayed near 0.85 in the trials. An oracle that knows every true spread and keeps every player reaches 0.905 (`checks/oracle_world_a.py`). Keeping players with fewer than 20 games would raise it to about 0.89, but lowers coverage, so the 20-game rule stays. If A fails again, the rule in section 10 applies: no tier breaks, and the README says that "A is above B" claims are not supported.

The second run uses new seeds, once, with every world. Steps H1 to H6 are then rerun with exact sampling under the same rule for keeping H2 and H6.

## D18. The second run was restarted
It stopped after 4 of 120 small and 6 of 9 large worlds. When a spread was drawn close to zero, the linear solver gave up instead of rebuilding its preconditioner. The fix is numerical and changes no part of the model. I had seen a table of the ten partial results (large D failing on all games and passing on game 1, the other large worlds passing), so this is stated here. Everything is rerun from the start on the same seeds.

Convergence is now judged on the shared effects (characters, matchups, costs): R-hat under 1.05. The first rule also covered the learned spreads, and the spread of player-with-character effects mixes too slowly to meet it (R-hat 1.4 in one trial, while the character strengths had 1.01 and about 300 effective draws). The worst R-hat of any spread is reported beside each real fit.

## D19. Second run of the worlds: final verdict on the model
`out/worlds_second.csv`. Coverage passes in every small world. Two failures remain, and the design sets what follows.
- **Small A: rank correlation 0.842, needs 0.90.** Section 10 applies: "A is above B" claims are not supported and no tier breaks are drawn. What the rule would have given is kept in `out/pairs.csv` and the findings, labelled as unsupported.
- **Large D: bias of 2.10 standard deviations on all games, limit 2; game-1 data pass** (1.13, and coverage 0.89 in small D). Section 9 applies: the first game of each set becomes the headline data.

Choices the design leaves open, made before any character estimate was read:
- Steps H1 to H6, the one-time score, the backtests and viability all use game 1 of each set, for training and for scoring. The one-time score is also shown on all games.
- Mains and experience come from the games being fitted, as in the simulated worlds. So does the 20-game minimum.
- The simulation factor must match "the final model form and data choice", so every world also gets a game-1 fit, on the same simulated data.
- Check V2 (game 1 only) is now the headline itself and drops out. A fit to all games is reported for information and counts in no rule.
- The tests for a firm rank stay as committed, on all named games.

## D20. Simulation factor, and large world B on game-1 data
- **An error in the factor, fixed.** The design defines it as the smallest number that brings coverage to at least 95%. For world C, with one value from each of 20 repeats, that means covering 19 of 20. The code asked for all 20, so one outlier set the factor at 2.60. The fix follows the wording and narrows the intervals. It was made before any character estimate was read. The factor is now the one in `out/claims.json`.
- **Large world B fails on game-1 data:** one character's mean bias is 2.09 standard deviations (limit 2) over three repeats. It passes on all games (1.17). So on the headline data, worlds A and B both have a failure. No tier lines were going to be drawn in any case. The README lists it.
- On game-1 data the rank correlation in small worlds is 0.50 to 0.70. In the large worlds, which are the size of the real data, it is 0.97 to 0.98.
- One of the three large B fits on game-1 data missed the convergence rule.

## D21. The one-time score on January to June 2024
`out/predict.json`. Scored once, on game 1 of each set, before any character estimate was read.
- **Main test of character effects: passed.** On 12,274 off-main games the final model beats the same model without characters by 0.0162 in log loss (95% interval 0.0129 to 0.0194). 19,198 games have a player whose main is unknown and are left out.
- **The final model is not the best forecaster.** Gradient boosting scored 0.547, players alone 0.594, the final model 0.623. Both intervals exclude zero, so by the design's own test it lost.
- **Why** (`checks/why_boosting_wins.py`, done after the score): 28,451 of the 58,729 games have a player with fewer than 20 first games in training. The final model drops those players and treats them as average. The other two do not. Where it knows both players it scores 0.528, against 0.535 for boosting and 0.570 for players alone.
- **What follows.** Boosting gives no strength for a character between equal players, so it cannot replace the model as the answer to the question. The model form stays, as no revision is left. The loss is reported in the README.
- The cycle term changed nothing.

## D22. Backtests and the viability check
- **All three backtests failed** (`out/backtest.json`). Adding the model's rank made the prediction of the next official list, and of the 2025-26 expert average, slightly worse (mean error 1.18 against 1.10 places, 0.82 against 0.79, and 0.86 against 0.82 without Ice Climbers). The lists barely move, so the old rank alone is hard to beat, but the design's pass mark was missed.
- **The viability simulation did not beat usage shares** on 12 majors from July 2023 to June 2024 (mean log score -2.07 against -2.01). Its label says so. The random form that fits majors before July 2023 best has a standard deviation of 0.5.
- The field and the ten test players come from large offline tournaments in the last 12 months of data. V6 leaves out the player with the most named games on each character.

## D23. Rebuilding the first worlds
After the revision, a rebuild would have used exact sampling for the first run of the worlds and for the player skills that all worlds start from. Both were made with the quick fit. The code now uses it there again. Three of the first small worlds, rebuilt with an empty cache, match the originals to rounding error. No result changed.

## D24. AI: world E and the Expert fit
- World E passed: the combined 95% intervals covered the truth 93.5% of the time (mark 90%) with three simulated agents whose bias has a standard deviation of 0.5. So a failure of world E does not rule AI out. H7 decides, once Set S is complete.
- The Expert set is complete: 5,160 games, 30 for each of 172 matchups, none invalid.
- The first fit of the Expert games had an R-hat of 1.020. The chains now get longer until it is under 1.01, for every agent. No AI ranking was seen.

## D25. H7: AI is left out of the headline
Set S finished: 6,192 games, 36 for each of 172 matchups, none invalid. All games together took 44.6 of the 48 hours. The remaining 3.4 hours were not used, because every game in the schedule had been played.

For 22 identified characters, the human estimate was hidden and predicted (`out/ai.json`). Mean squared error was 0.165 with AI and 0.146 with popularity alone. The difference is +0.019 (95% interval -0.071 to 0.103). The rule needed a fall whose interval excludes zero, so AI is not used. World E had passed. Committed before any character estimate was read.

How strong each AI agent finds a character goes up with how much people play that character, beyond what the human estimate explains: 0.51, 0.49 and 0.32 per unit of log popularity, all with intervals above zero.

## D26. The final ranking, and a look for bugs before committing it
The headline differs a lot from expert opinion: Ice Climbers, Jigglypuff and Peach lead, Fox is 8th and Falco 15th. The rank correlation with the expert average is 0.64. Before committing it I looked for a bug, not for a better answer.

`checks/simple_model.py` fits a plain ridge regression from scikit-learn that shares no fitting code. With player-in-year and character effects only, its rank correlation with the headline is 0.87. Its top three are Peach, Ice Climbers and Jigglypuff, with Fox 7th and Falco 9th. So the order comes from the data and from comparing players with themselves. Nothing in the model was changed.

## D27. The sealed list was not found, so the test was not run
The ranking was pushed as `367f6ac` on 2026-12-26 at 14:33. The search came after. Places tried: four web searches, parry.gg, meleestats.co, Melee Stats' YouTube channel and SmashWiki's page of tier lists. All that turned up was the November announcement of a release "coming December 2026". X was not opened, because it refuses automated reading. As the design says, the test is reported as not run. The ranking stays frozen, so anyone can still run it later with `scripts/unseal.md`.

Correction to D9: the video title seen on 2026-12-24 (nK72RRB34o4) belongs to a video from 29 March 2021 about the 13th list. It said nothing about the 14th.

## D28. Final review by a fresh reader, and what was done
A reviewer who had seen none of the work compared code, outputs and claims with the design. No bug was found that changes the ranking, an interval or a verdict. All 19 findings were accepted.

**Claims corrected in the README, findings and chart.** The README left out the failures of the first simulated run, the 40% ordering failure, the defeat by a model of players alone, and the fact that 88% of the games are online. Characters whose offline rank is carried over from online play are now marked. Two sentences about which games are used were wrong. "A bug is unlikely" leaned on a check that uses the same loaded data.

**Code corrected.**
- V7 put the cost on the player's most used character over all time. The design means the main at that moment. Rerun: its rank correlation goes from 0.966 to 0.968, and no pair changes.
- `supported()` now judges every world on first games as well. The answer was and is no.

**Drift that had not been explained.**
- D19 kept the evidence tests on all named games. That favours more firm ranks: 20, against 16 on first games.
- The simulated worlds have no skill change over time, no player-with-character effects and no matchups, and each character's mains start with the same average skill. This may make coverage and the widening factor too favourable. It was not measured, and is now listed as a limit.
- The checks and the bootstrap refits do not record convergence. Also a limit.

**Work that was missing.** Rank moves and interval widths after each step (`checks/step_moves.py`), labels on first games (`checks/first_game_labels.py`), the side check on Codsi and Vetta's games (`checks/codsi.py`), the top-eight comparison, and tests for complete lists, a balanced schedule and unique clocks. A test that resumes an interrupted game run was not written, because the runs are over. Set E was stopped and resumed once for real, with no duplicate or missing game. Of the per-game data only the 26 ranks and counts from Codsi and Vetta are kept, because their file has no licence.

## D29. What the clean clone caught
- `scripts/fetch.sh` did not download Codsi and Vetta's file, so the new side check stopped the build. Added, at a pinned version.
- The rebuilt ranking has the same 26 ranks and strengths. Interval ends move by at most one place. One pair of 325 crosses the 95% line (Sheik over Samus, 94.96% and 95.04%). The README test now allows for that.

## D30. The expert panel: rules fixed before any list was collected
The six-expert average stays in `out/experts.csv`, because the recorded tests used it. A larger panel gets its own files. These rules were committed before any new list was read and before any average was computed.

**Who counts.** A person who was ranked 1st to 100th in a published global ranking, SSBMRank or MPGR, in any year. Honorable mentions, regional ranks, online ladder ranks and a player's own claim do not count. A ranking of past years made by others, such as RetroSSBMRank, does not count by itself. People are matched by tag and main character.

**Which lists count.** The person's own list, all 26 NTSC characters once, made in 2021 or later, public, with a link. One vote per person: the newest complete list. Community votes, site rankings and AI-written lists do not count. A partial list is left out and nothing is filled in. In a list with tiers but no order inside them, tied characters share the average of the places they cover, and the list is marked as unordered. If the source does not say whether the order inside a tier is meant, the list is marked as ordered only when the author, the article or the tool's printed numbers say so.

**How they are combined.** Everyone has equal weight. For each character the k highest and k lowest places are dropped and the rest are averaged, where k is 5% of the number of voters, rounded to the nearest whole vote, with halves rounded up. The 13th official list also dropped 5% at each end. Under ten voters k is 0. Characters are ordered by this average. Equal averages share a rank.

**What is reported beside it.** The ranks from a plain average, from 2025-26 lists only, and from people whose best global rank is 1 to 50. The spread between experts for each character, and how many voters main it.

**Fewer than 50.** Fifty is a target. If the sources run out first, the real number is used everywhere.

To undo: delete `mot/expert_panel.py`, the `expert_panel` files in `data/` and `out/`, and point the charts back at `out/experts.csv`.

## D31. One AI order from three agents
Faynt Arena and Faynt Expert come from the same project, so they are averaged first. That average and slippi-ai then count equally. A plain average of the three would give the related pair two thirds of the weight. Arena trained on Fox alone, so its Fox result is left out; the other 25 characters keep the ranks they have in `out/ai_ranks.csv`. Ties are broken by slippi-ai's rank.

With equal weight for all three agents no character moves by more than one place. Both orders are in `out/ai_combined_ranks.csv`.

To undo: delete `mot/ai_combined.py` and `out/ai_combined_ranks.csv`.

## D32. Rulings made while collecting the expert lists
Each was made from what the source says, before any panel average was computed.

- **S2J, February 2021: left out.** The list ranks characters for online rollback play, and S2J says the offline order differs. It answers another question.
- **OG Kid, April 2025: left out.** The list was made together with the host of the video, and OG Kid says at the end that a list of their own will follow.
- **Mew2King, 2026: used, with ties.** The tier labels say where the order is not meant ("no order", "can be in ANY order"). Those characters share the average place. The list also shows a combined Sheik and Zelda icon beside the separate ones; its label leaves no place for it, so it is ignored.
- **lloD, November 2026: used.** The post calls it a rough draft, calculated from lloD's own matchup chart. It is complete and lloD published it as their list. Spark's is a "current stance" and is used for the same reason.
- **Nicki, November 2026: left out.** A tool turns Nicki's matchup scores into two orders that disagree (Sheik is 8th in one and 11th in the other), and Nicki names neither as the list.
- **Tafokints, 2023: left out.** The list ranks the chance to win a super major, and the video does not say whose list it is.
- **Hax$, 2023: left out.** It has 25 entries. Zelda has no separate place.
- **HugS, April 2021: used, from 8:23 in the video.** The board at the end of the same video is a prediction of a community vote and is not used.
- **Kuro and Gooms: left out.** Neither appears in a world top 100.
- **Order inside tiers.** Most ballots print a number on every character. moky and Leffen say in the video that they are ordering them. Wizzrobe, RapMonster and HugS do not say, so characters in the same tier share a place.

The search covered the 271 names in the world rankings from 2018 to 2026, plus a few older ones. "No list found" means that a search on YouTube, and on Twitch where the channel was known, found none. A list posted only on X, Reddit or Discord would be missed.

**Result: 24 voters, not 50.** Each list was read twice, separately, from the image. The two readings agreed on every place.

**A later audit.** A separate automated reader read ten lists, drawn at random, from their sources before opening the data, and checked those ten players' world rankings. All 260 places and all 20 ranks were right. For moky, five places were settled from later frames after seeing the data, because the cited time showed the list before its last change. Two links opened at the wrong moment of the video (aMSa and moky) and one a second early (Spark). The times are corrected. The frame at the cited time was then compared with the data for these three and the other 14 lists, and all matched.

Three dates are not proven by the source: Aklo, Fiction and lloD. Their posts are shown without a date in a video of 4 December 2026, so the lists are no later than that. This changes no rank, since all three count as 2025-26 either way.

## D33. Three tier lists and four redrawn charts
**The tier lists now show tier letters.** Before this, no image drew tiers, because the tiers failed the project's own tests. The finding stands: `tiers_supported` is false in `out/claims.json`. The letters on the human list are the grouping that the tier rule would have given. The caption under the image says that it failed and does not show that one character is better than another. The six characters without enough evidence stand in a `?` group at the end and keep their own ranks.

The expert and AI lists have eight tiers, cut where the squared distance to each tier's average place is smallest (exact one-dimensional k-means). Eight is the number of colors in the target image. It is a way to draw the averages, not a finding. The three lists are never combined.

**Same look everywhere.** `mot/style.py` holds one font, one set of text sizes, one background and one color and marker shape each for human results, experts and AI. Dark and light versions were compared beside the tier lists on both GitHub themes. Dark was chosen: it matches the tier lists, and a white chart glares on a dark page.

**Changes of form.** `rank_intervals.png` has one bar per character in place of two overlaid ranges; the range over checks is in the findings table. `matchups.png` prints only the matchups that the lower-ranked character wins, in place of 650 numbers. `tier_history.png` shows the nine characters that experts and this project place seven or more places apart large, and the other 17 small, in place of 26 equal panels. `ai_human_expert.png` is one set of linked columns in place of three dot plots, one per agent.

To undo: `git revert` the commit. `mot/report.py` only draws; no CSV or JSON depends on it.

## D34. One chart that compares the three lists
`out/tierlists_compared.png` shows each character's rank in human results, with experts and in AI play as three numbered boxes. It is written for a player who knows no statistics, so it has no axis, intervals or averages. Uncertainty by character is in `out/rank_intervals.png`, and this chart says in one line that results ranks are estimates.

The characters are in four groups, computed from the ranks by `groups` in `mot/report.py`:

- **Rated higher than their results:** experts and AI both put the character 5 or more places higher.
- **Rated lower than their results:** both put the character 5 or more places lower.
- **All three lists are close:** the three ranks are within 4 places of each other.
- **Everyone else:** in the current data, two of the lists are within 4 places of each other and the third is not. The chart says so, and a test checks it.

The cutoffs of 5 and 4 places are only for display. They are not a test, and nothing in the findings depends on them. "Rated higher than their results" does not mean overrated, because the data do not show which list is right.

The box colors split ranks into 1-8, 9-17 and 18-26 and go from light to dark, so they also work in grayscale. A results rank without enough evidence is an outlined box with a "?".

An earlier version measured each list's distance from the human rank on an axis, with intervals. It took too much explaining and was replaced. `ai_human_expert.png` is in section 8 of the findings.

To undo: remove `groups` and `compared` from `mot/report.py`, `tests/test_compared.py` and the image, and put `ai_human_expert.png` back in the README.
