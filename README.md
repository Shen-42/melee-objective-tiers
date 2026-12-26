# Melee characters, ranked from evidence

Which Super Smash Bros. Melee characters win when the two players are equally good? This estimates it for all 26 NTSC characters by comparing players with themselves on different characters, in 456,589 first games of sets up to June 2024. The estimates are for offline play, but 88% of the games were online.

![Strength list](out/tierlist.png)

Each rank is followed by its 95% interval: 1 Ice Climbers (1-3), 2 Jigglypuff (1-3), 3 Peach (2-6), 4 Zelda* (1-14), 5 Luigi (3-11), 6 Sheik (3-10), 7 Donkey Kong (3-18), 8 Fox (6-13), 9 Pikachu (4-20), 10 Marth (6-16), 11 Mr. Game & Watch† (5-22), 12 Samus (6-21), 13 Captain Falcon (9-20), 14 Ganondorf (6-21), 15 Falco (11-20), 16 Dr. Mario (6-22), 17 Yoshi† (7-23), 18 Link (6-23), 19 Mario (7-23), 20 Young Link† (7-24), 21 Kirby* (6-25), 22 Pichu* (11-26), 23 Mewtwo* (11-26), 24 Ness* (18-26), 25 Roy† (20-26), 26 Bowser* (21-26).

\* Not enough evidence to place. † Offline evidence is too thin, so the rank is carried over from online play.

**Main finding: the data do not support a tier list.** The method failed some of its own tests, so claims that one character is above another are not supported and no tier lines are drawn. The order also differs a lot from expert opinion.

## What failed

- **Simulated data with known answers.** In the first run, three of nine tests failed. After the one allowed revision, intervals held the truth often enough in small data sets. Two failures stayed: the order was too loose (rank correlation 0.84, needed 0.90), and players who switch during a set biased the result. The fallback, first games only, fixed the second. It then failed another test narrowly.
- **Ordering.** Only 40% of the pairs with enough evidence could be ordered. The design wanted half.
- **Forecasts.** On January to June 2024, adding characters to the model helped. Gradient boosting (log loss 0.547) and a model of players alone (0.594) still beat it (0.623), mostly on players it had little data for.
- **Backtests.** The ranks did not help predict later tier lists.
- **Viability.** Simulated majors predicted winners' characters no better than usage shares. Treat that column as a guess.
- **The 14th official list.** Kept sealed for a final comparison. No public release was found on 26 December 2026, so that test was not run.

## What stays stable

This is not a claim of order. Ice Climbers, Jigglypuff and Peach stay in the top four in all 48 checks, Roy stays 23rd to 25th, and Fox 7th to 11th. Most characters from 7th to 20th have intervals more than ten places wide.

## Where this disagrees with top players

Six experts' lists average to Fox 1st, Marth 2nd, Falco 3rd. Here they are 8th, 10th and 15th. A simpler model puts them 7th to 10th. On a separate set of online games it puts Fox 10th and Peach and Ice Climbers on top. So a coding error is an unlikely cause. Possible reasons, none proven:

- Experts judge what a character can do at its best. This measures what it wins at the skill people reach.
- Players choose their characters. If people pick up Ice Climbers only when it suits them, Ice Climbers look too strong. The model tries to correct for this and cannot prove it did.
- Expert rank follows popularity closely (correlation 0.92). This ranking follows it less (0.58).

## What AI adds

Three AI agents played themselves with every character, 21,102 games in all. Their rankings agree with experts (0.89 to 0.93) far more than the human results do (0.64). They learned from human games and rate popular characters higher than human results explain. They predicted human results no better than popularity did, so they are left out.

![AI, humans and experts](out/ai_human_expert.png)

## What was known, and what is new

[Kasumovic](https://www.ijesports.org/publication/152/galley/download/157) separated player from character on Australian and New Zealand matches. That result is reproduced here. This adds far more games, a count of players who switch, skill that may depend on character choice, simulated tests, held-out forecasts and AI games.

## What would change the answer

More players using two characters seriously, above all for the starred ones. Ordinary players assigned characters at random would settle more than any model. Neither exists yet.

## More

- [Findings](docs/findings.md), [design](docs/designs/design.md), [decisions](docs/decisions.md), [research](docs/research.md)
- [Ranks, viability and expert average](out/ranks.csv), [matchups](out/matchups.png), [intervals](out/rank_intervals.png), [history since 2002](out/tier_history.png)

To rebuild: `make setup fetch test analysis`. It takes about 10 hours with a graphics card and 12 GB of memory. The emulator games are included as results and need not be replayed.
