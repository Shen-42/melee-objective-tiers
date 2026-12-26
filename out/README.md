# Guide to the data files

Start with these:

| File | What it answers | One row is |
| --- | --- | --- |
| [ranks.csv](ranks.csv) | How strong is each character in human play, and how sure is that? | one character |
| [expert_panel.csv](expert_panel.csv) | Where do 24 top players place each character? | one character |
| [ai_combined_ranks.csv](ai_combined_ranks.csv) | How do the AI agents rank the characters? | one character |
| [matchups.csv](matchups.csv) | How often does one character beat another between equal players? | one character. Each column is an opponent, and each value is the chance from 0 to 1 that the row's character wins |

The three tier lists are `tierlist_human.png`, `tierlist_experts.png` and `tierlist_ai.png`. They answer different questions, so don't average them. To see where they disagree, open `tierlists_compared.png`. It puts the three ranks of each character side by side, starting with the characters that experts and AI both rank well above or below their results.

Places and ranks run from 1 (best) to 26.

## ranks.csv

**Use `rank` and `strength` for the main result.** `log_odds` sorts the characters in a slightly different order, because only `strength` counts matchups. A 95% interval is the range that the true value should fall in about 95 times out of 100.

| Column | Unit | Meaning |
| --- | --- | --- |
| `rank` | place | Order by `strength`. |
| `character` | name | |
| `unsupported_tier` | 1 to 4, or empty | The group that the tier rule would have given. The tiers failed the project's checks, so don't rely on them. Empty means not enough evidence. |
| `strength` | chance, 0 to 1 | Expected share of games won on this character against an equally good player, offline, when both are as good as a top-64 finisher at a large tournament. Matchups count, and common opponents count more, by `mix_share`. The human tier list shows this number times 100. |
| `log_odds` | log-odds, average character = 0 | The character's general strength before matchups are added. A gap of 1 between two characters means odds of about 2.7 to 1 for the higher one. |
| `rank_low`, `rank_high` | place | Best and worst end of the 95% interval of the rank. |
| `rank_best_in_checks`, `rank_worst_in_checks` | place | Best and worst rank over the 48 checks, which change the data or the assumptions. |
| `firm_rank` | true or false | True if there is enough evidence to place the character: `identified` is true and `extrapolated_top64` is false. |
| `identified` | true or false | True if enough players switch between this character and others, and no one to three players supply too much of that evidence. |
| `extrapolated_top64` | true or false | True if there are fewer than 200 games or 5 players on the character at top-64 level, so the estimate leans on lower levels. |
| `carried_over_from_online` | true or false | True if the offline games alone fail the `identified` test, so the rank leans on online play. |
| `rank_top8_level` | place | The same rank for players at top-eight level. |
| `extrapolated_top8` | true or false | As `extrapolated_top64`, at top-eight level. |
| `switchers` | players | Players with at least 10 named games on this character and 10 on another one. |
| `games_at_level` | games | Named games on the character in which the two players average top-64 level or higher. |
| `players_at_level` | players | Different players on the character in those games. |
| `rank_without_ai` | place | The rank from human games only. Equal to `rank`, because AI results were left out. |
| `mix_share` | share, 0 to 1 | How common the character is at large offline tournaments. Used as the weight of each opponent in `strength`. |
| `expert_average_position` | average place | Average of an older set of six experts, used by the recorded tests. For the current panel use `expert_panel.csv`. |
| `simulated_major_win` | chance, 0 to 1 | How often a top-ten player on this character won a simulated large tournament. It predicted real winners no better than counting how often characters are used, so treat it as a guess. |
| `with_second_character` | chance, 0 to 1 | The same with the best second character to switch to. |

## expert_panel.csv

This file averages the lists of 24 voters. The voters are in [../data/expert_panel_people.csv](../data/expert_panel_people.csv), with their world rankings and links, and their lists are in [../data/expert_panel_lists.csv](../data/expert_panel_lists.csv).

| Column | Unit | Meaning |
| --- | --- | --- |
| `expert_rank` | place | Order by `average_place`. |
| `character` | name | |
| `average_place` | average place | Average after dropping the highest and the lowest vote. This is the number on the expert tier list. |
| `plain_average` | average place | Average of all votes. |
| `median_place` | place | The middle vote. |
| `sd` | places | Standard deviation of the votes. Larger means the experts disagree more. |
| `best_place`, `worst_place` | place | The highest and the lowest vote. A half means that a voter tied characters. |
| `voters_maining` | voters | How many of the voters main this character. |
| `rank_plain_average` | place | Rank by `plain_average`. |
| `rank_2025_26_lists` | place | Rank from lists made in 2025 or 2026 only. |
| `rank_top_50_voters` | place | Rank from voters whose best world rank is 1 to 50 only. |

[expert_panel.json](expert_panel.json) holds the number of voters and how closely the panel agrees with other lists.

## ai_combined_ranks.csv

An agent is a program that plays the game. Each one played against itself with every character, so the result mixes a character's strength with how well the agent plays it.

| Column | Unit | Meaning |
| --- | --- | --- |
| `ai_rank` | place | Order by `average_place`. Ties are broken by `slippi_ai`. |
| `character` | name | |
| `average_place` | average place | Average of `faynt_average` and `slippi_ai`. This is the number on the AI tier list. |
| `faynt_average` | average place | Average rank from the two related Faynt agents. For Fox it is Faynt Expert alone, because Faynt Arena's last stage of training used only Fox. |
| `slippi_ai` | place | Rank from the slippi-ai agent. |
| `equal_weight_average` | average place | Average with the same weight for all three agents. |
| `equal_weight_rank` | place | Rank by `equal_weight_average`. |

The rank from each agent is in [ai_ranks.csv](ai_ranks.csv).

## Everything else

| File | What it answers |
| --- | --- |
| `claims.json`, `pairs.csv` | Which characters can be placed above which others? |
| `checks.csv` | How does the ranking move when the data or the assumptions change? |
| `switchers.csv`, `first_game_labels.csv` | How much evidence does each character have? |
| `worlds_*.csv`, `world_e_first.csv` | Does the model find the right answer on made-up data? |
| `steps.json`, `step_moves.csv`, `step_ranks.csv` | What does each part of the model add? |
| `predict*.json`, `why_boosting_wins.txt` | How well does the model forecast games? |
| `backtest.json` | Do the ranks help predict later tier lists? |
| `viability.csv`, `viability_check.json` | Which characters could win a large tournament? |
| `experts.csv`, `experts.json` | What did the older set of six experts say? |
| `ai.json` | Do AI results help predict human results? |
| `codsi.csv`, `simple_model.csv`, `h0_reproduction.csv` | Do other data, a simpler model and an earlier paper agree? |
| `data_shares.json`, `zelda.json` | How much of the data is offline? What happens when Zelda is handled differently? |
