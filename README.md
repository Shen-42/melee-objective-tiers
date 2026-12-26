# Melee characters, ranked from evidence

Which Super Smash Bros. Melee characters win when the two players are equally good? This estimates it for all 26 NTSC characters by comparing players with themselves on different characters, in 456,589 first games of sets up to June 2024.

![Strength list](out/tierlist.png)

Each rank is followed by its 95% interval: 1 Ice Climbers (1-3), 2 Jigglypuff (1-3), 3 Peach (2-6), 4 Zelda* (1-14), 5 Luigi (3-11), 6 Sheik (3-10), 7 Donkey Kong (3-18), 8 Fox (6-13), 9 Pikachu (4-20), 10 Marth (6-16), 11 Mr. Game & Watch (5-22), 12 Samus (6-21), 13 Captain Falcon (9-20), 14 Ganondorf (6-21), 15 Falco (11-20), 16 Dr. Mario (6-22), 17 Yoshi (7-23), 18 Link (6-23), 19 Mario (7-23), 20 Young Link (7-24), 21 Kirby* (6-25), 22 Pichu* (11-26), 23 Mewtwo* (11-26), 24 Ness* (18-26), 25 Roy (20-26), 26 Bowser* (21-26).

\* Not enough evidence to place.

**Main finding: the data do not support a tier list.** The method failed two of its own tests on simulated data, so claims that one character is above another are not supported and no tier lines are drawn. The order also differs a lot from expert opinion.

## What failed

- **Simulated data with known answers.** Intervals held the truth often enough, but in small data sets the order was too loose (rank correlation 0.84 on all games and 0.62 on first games, needed 0.90). With all games, players who switch during a set biased the result. The design's fallback was to use only the first game of each set. That passed, but one large test then failed narrowly (bias of 2.09 standard deviations, limit 2).
- **Forecasts.** On January to June 2024, knowing the characters improved the forecasts. Gradient boosting still beat this model (log loss 0.547 against 0.623), mostly on players it had little data for.
- **Backtests.** The ranks did not help predict later tier lists.
- **Viability.** Simulated majors did no better than usage shares at predicting the winner's character. Treat the viability column as a guess.
- **The 14th official list.** It was kept sealed for a final comparison. No public release was found on 26 December 2026, so that test was not run.

## What is solid and what is not

Ice Climbers, Jigglypuff and Peach stay in the top four in all 48 checks. Roy stays in the bottom four. Fox stays between 7th and 11th. The middle is close to a tie: most characters from 7th to 20th have intervals more than ten places wide.

Two estimates rest on few people. One player supplies 44% of the games from Kirby switchers, and Zelda's 4th place comes from outside top level.

## Where this disagrees with top players

The average of six experts' lists puts Fox 1st, Marth 2nd and Falco 3rd. Here they are 8th, 10th and 15th. A simpler model that shares no fitting code also puts them 7th to 10th, so a bug is unlikely. Possible reasons, none proven:

- Experts judge what a character can do at its best. This measures what it wins at the skill people reach. Hard characters lose out.
- Players choose their characters. If people pick up Ice Climbers only when it suits them, Ice Climbers look too strong. The model tries to correct for this and cannot prove it did.
- Expert rank follows popularity closely (correlation 0.92). The estimate here follows it less (0.58).

## What AI adds

Three AI agents played themselves with every character, 21,102 games in all. Their rankings agree with experts (0.89 to 0.93) far more than the human results do (0.64). They learned from human games and rate popular characters higher than human results explain. They did not predict human results better than popularity did, so they are left out of the ranking.

![AI, humans and experts](out/ai_human_expert.png)

## What was known, and what is new

[Kasumovic](https://www.ijesports.org/publication/152/galley/download/157) separated player from character on Australian and New Zealand matches. That result is reproduced here. This project adds far more games, a count of the players who switch, skill that may depend on character choice, tests on simulated data, held-out forecasts and AI games.

## What would change the answer

More players using two characters seriously, above all for the starred ones. Ordinary players assigned characters at random would settle more than any model. Neither exists yet.

## More

- [Findings](docs/findings.md), [design](docs/designs/design.md), [decisions](docs/decisions.md), [research](docs/research.md)
- [Ranks, viability and expert average](out/ranks.csv), [matchups](out/matchups.png), [intervals](out/rank_intervals.png), [history since 2002](out/tier_history.png)

To rebuild: `make setup fetch test analysis`. It takes about 10 hours with a graphics card and 12 GB of memory. The emulator games are included as results and need not be replayed.
