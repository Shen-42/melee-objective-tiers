# Research

Written 2026-12-24, before the design. "Source" means the link says it. "Checked" means it was recomputed here. "Inference" means it is our reading.

Longer notes: [papers](research_notes/papers.md), [experts](research_notes/experts.md), [history and rules](research_notes/history.md). Decisions and access problems: [decisions.md](decisions.md).

## 1. Official lists, 2002 to 2021

Source: [SmashWiki, NTSC tier lists](https://www.ssbwiki.com/List_of_SSBM_tier_lists_(NTSC)). All 13 are in `data/official_lists.csv` with dates, tiers and published vote averages. An April Fools list and a withdrawn tenth list are left out, as in the wiki's own chart. Checked: all 338 ranks agree with that chart.

- Source: lists 1 to 12 came from votes in the Smashboards back room. List 13 was made by PGstats from the lists of 63 players ranked in 2019, plus Armada. Voters were told to assume Ice Climbers could wobble.
- Checked: neighbouring lists have rank correlations of 0.93 to 0.99.
- Checked: each list against the 2021 list: 0.65, 0.77, 0.83, 0.84, 0.82, 0.84, 0.83, 0.86, 0.89, 0.91, 0.94, 0.99.
- Correction to PROMPT.md: the first list has Yoshi tied at 19-20 and Pikachu at 13-14. 22nd and 18th are the lowest ranks they reached later (2008 and 2006).

| Character | Ranks on lists 1 to 13 |
|---|---|
| Sheik | 1, 1, 1, 1, 1, 1, 1, 3, 3, 4, 3, 4, 5 |
| Jigglypuff | 17.5, 10.5, 10, 9, 11, 8, 8, 10, 6.5, 3, 5, 5, 3 |
| Yoshi | 19.5, 18.5, 14, 14, 13, 19, 21, 19, 22, 21, 18, 12, 10 |
| Pikachu | 13.5, 17, 16, 13, 16, 14, 17, 18, 16, 12, 10, 9, 9 |
| Zelda | 7, 15, 20, 16, 19, 17, 18, 20, 19, 18, 19, 22, 24 |

Why they moved, the current ruleset, and who has won majors: section 8.

## 2. Kasumovic: skill against character

Source: [paper](https://www.ijesports.org/publication/152/galley/download/157), [data and code](https://github.com/InvisiAU/masters-thesis-2022). Read in full.

- **Model (p4-5):** `logit P(i beats j) = ability i - ability j`, with `ability = character effect (fixed) + player (random, Normal)`. Fitted with the R package BradleyTerry2.
- **Data (p5):** 49,141 matches from Australia and New Zealand. 3,673 name a single character for both players. The rest inform skill only.
- **Result (p7-8):** player standard deviation 2.333 on the log-odds scale. Characters run from Sheik +0.361 to Kirby -2.646, with Fox at 0. Only Sheik and Kirby differ from Fox at the 5% level.
- **Link (p8, p14):** 2nd, from 43 matches. 12 of his 16 wins came from one player.
- **Matchups (p10-14):** 17 of 21 matchups follow the character order. The paper calls the evidence for cycles equivocal.
- Checked: the author's repo has the match files, the R code and a saved result. A true reproduction is possible.
- Inference: the random player effect assumes skill is unrelated to character. The paper itself finds that players rarely switch (p6) and suggests Fox ranks 9th because he is hard to play (p14).

**Reused:** the model, as the baseline. **Added:** about 400 times more games with characters, switcher counts, skill that can depend on character choice, comfort, change over time, held-out tests.

## 3. Other earlier work

Details, page numbers and links are in the [paper notes](research_notes/papers.md).

- **[Codsi and Vetta (2021)](https://cdn.aaai.org/ojs/18884/18884-52-22650-1-2-20211004.pdf).** In 1.3 million online games Peach beats every character. On an expert chart Fox is best. Their model has no player effect. Reused: the warning, and the game file as a sensitivity check.
- **[Banatt (2018)](https://planetbanatt.net/articles/ambistats.html).** About 22,000 sets from 2017. Captain Falcon has the best average, among nine characters and with no intervals. Leaving out three players who switch raises one Fox win rate from 54% to about 57%. Reused: the concern about counterpicks.
- **[Bell et al. (2016)](https://eprints.whiterose.ac.uk/id/eprint/96995/)** and **[van Kesteren and Bergkamp (2023)](https://pmc.ncbi.nlm.nih.gov/articles/PMC10660124/).** Drivers and teams are separated by drivers who change teams. Teams explain 86 to 88% of the variance. Reused: partial pooling, change by season, and dropping additions that do not predict.
- **[Bonhomme et al. (2022)](https://par.nsf.gov/servlets/purl/10380591).** With few movers, the spread of firm effects is overstated and sorting understated. Reused: player skill that may depend on character, and the switcher checks.
- **[Balduzzi et al. (2018)](https://arxiv.org/abs/1806.02643).** Nash averaging. Not used for the headline, because on both Codsi charts it puts all weight on one character.
- **[Jaffe (2013)](https://digital.lib.washington.edu/bitstreams/9817c1be-4389-4a4d-8f6f-8a5077d78330/download)** proposed separating player and character in a fighting game with players who use several characters. The idea is not new here.
- No study from 2022 to 2026 besides Kasumovic was found that separates character from player in a fighting game. A few searches cannot show that none exists.

## 4. What AsumSaus calls viable

Source: ["How Many Characters Are Viable in Melee?"](https://www.youtube.com/watch?v=YqZ0dsFFGfA), 1 March 2020. Read from YouTube's automatic captions, which contain errors, and from the preview frames.

- **First definition (1:02 to 2:28):** to work in a tournament is to win a major. Seven characters had won a "relatively recent" major without a secondary. AsumSaus calls this "an almost objective minimum".
- **Defence of Pikachu (2:28 to 6:02):** Axe won Smash Summit 8 without facing Pikachu's worst matchups. Other winners also missed theirs, so a win is a win. A character with one great player still gives that player the tools.
- **Second definition (6:08 to 7:55):** a character is viable if they have "already won a major" or have "shown demonstrable potential to given an exceptionally skilled character specialist". Potential counts, not only past wins.
- **Test (7:55 to 9:20):** has the character reached the top eight of a major, and beaten top players? Sheik had never won a major solo.
- **Final grouping (9:20 to 11:10), read from the video's preview frames.** The first seven: Fox, Jigglypuff, Marth, Falco, Peach, Captain Falcon, Pikachu. Four more: Sheik, Ice Climbers, Yoshi, Samus. That makes 11. The line is drawn there. Dr. Mario is "on the fringe" but outside, followed by Luigi and Ganondorf as "okay characters". The video says the 11 do not all have equal chances.
- The pinned comment was not read: the page data that was fetched does not include comments.

**Used here:** the second definition in spirit. Viability is reported as a probability of winning a major solo, not as yes or no.

## 5. How top players rank

Full notes, criteria and timestamps: [experts](research_notes/experts.md). Readings: `data/expert_lists.csv`. Two independent transcriptions (`transcriber1`, `transcriber2`) agree on the order of all 13 lists. Zain's late-2026 image hides his top three; Mang0 reads them aloud in his own video.

| Expert | Lists | Own main, and where they put it |
|---|---|---|
| Hungrybox | Jul 2022, Feb 2023, Jan 2024, Jul 2024, Mar 2025, May 2026, Nov 2026 | Jigglypuff: 5, 5, 5, 5, 5, 3, 4 |
| Zain | Nov 2025, late 2026 | Marth: 2, 2 |
| moky | Jan 2025 | Fox: 1 |
| Mang0 | Dec 2026 | Falco: 2 (also plays Fox, 1) |
| aMSa | Nov 2026 | Yoshi: 8 |
| Smash Papi (says they are a top-50 player; not checked) | Nov 2026 | Bowser: 24 |

- Correction to PROMPT.md: a [Mang0 list](https://www.youtube.com/watch?v=uAqjc2yAwq4) does exist, uploaded 3 December 2026.
- They do not answer the same question. Hungrybox weighs major wins. Mang0 weighs options and matchups and rejects results. moky weighs consistent results today, including ease of use. No stated criteria were found for aMSa. Inference: some of their disagreement is about the question, not the characters.
- The lists are not independent. Mang0 made theirs after watching Zain's.
- Axe's November 2026 list is on X, which blocked access.

## 6. Human game data

Source: [The Player Database](https://github.com/smashdata/ThePlayerDatabase), release v2024.06.23. All numbers checked.

- 1,795,681 sets in 39,675 tournaments. 591,319 sets have game data.
- About 1.58 million games name both characters. PROMPT.md feared this would be very low.

| Year | Offline sets | Offline games naming both | Online sets | Online games naming both |
|---|---|---|---|---|
| 2015 | 11,737 | 3,758 | | |
| 2016 | 30,863 | 1,841 | | |
| 2017 | 53,856 | 3,976 | | |
| 2018 | 28,113 | 2,073 | | |
| 2019 | 21,655 | 877 | 35 | 0 |
| 2020 | 21,278 | 1,110 | 69,877 | 118,338 |
| 2021 | 93,170 | 5,502 | 210,833 | 432,203 |
| 2022 | 279,550 | 43,723 | 207,678 | 437,192 |
| 2023 | 402,443 | 106,390 | 116,580 | 256,968 |
| 2024 to June | 203,666 | 71,655 | 44,333 | 100,432 |

- Offline, fewer than 13% of sets have game data in any year but 2015. Online it is 75 to 81%. Inference: who reports characters offline is a choice, so it is probably not random.
- Player slots by character: Fox 666,000; Falco 527,000; Marth 378,000; Sheik 325,000; Captain Falcon 270,000; Jigglypuff 197,000; Peach 179,000; Luigi 93,000; Samus 88,000; Ganondorf 63,000; Ice Climbers 55,000; Dr. Mario 48,000; Yoshi 38,000; Pikachu 38,000; Link 23,000; Mr. Game & Watch 23,000; Donkey Kong 21,000; Mario 21,000; Zelda 19,000; Roy 19,000; Young Link 15,000; Kirby 15,000; Ness 15,000; Bowser 11,000; Pichu 9,500; Mewtwo 8,500.
- **Switchers were deliberately not counted.** The design sets the minimum first.

## 7. AI agents and their training data

- **Faynt 10M Expert** ([card](https://huggingface.co/frisson-labs/Faynt-10M-Expert)): trained on 839,942 ranked replays, then favouring wins by Master and Diamond players. No added delay.
- **Faynt 10M Arena** ([card](https://huggingface.co/frisson-labs/Faynt-10M-Arena)): starts from Expert. Its reinforcement learning used Fox against Fox only.
- **slippi-ai `gm`** ([code](https://github.com/vladfi1/slippi-ai)). Checked in the model file's own settings: 21 frames of delay, characters balanced in training, then reinforcement learning on mirrors of 18 characters. Kirby, Bowser, Pikachu, Mewtwo, Zelda, Pichu, Mr. Game & Watch and Roy were left out of that stage. Inference: it is a more useful second witness than another Faynt.
- **Replay counts** ([dataset](https://huggingface.co/datasets/erickfm/melee-ranked-replays)): the metadata names 850,005 replays, but five of its six parts carry wrong character names. The game's external ids were read as internal ones. Shard sizes confirm the correction (decision D7).

## 8. Why characters moved, rules and majors

Full notes with a link for each claim: [history](research_notes/history.md).

- **13th list, method (source).** A trimmed mean: PGstats dropped three ballots at each end for each character and drew tiers with k-means. Ballots were collected from early 2020 to early 2021. No standard deviations were published.
- **The wobbling ban explains none of the 2021 moves (inference).** Voters were told to assume it was legal.
- **Most of the big moves came before 2015.** From 2015 to 2021 the five moved by 0 to 2 places.

| Move | Best explanation (inference) |
|---|---|
| Sheik, 1st to 5th | New counterplay, above all crouch cancelling |
| Jigglypuff, 17th to 3rd | Techniques, then Mango and Hungrybox, and early stage bans |
| Yoshi, 19-20th to 10th | One player, aMSa |
| Pikachu, 13-14th to 9th | One player, Axe |
| Zelda, 6-8th to 24th | Probably an artefact: some 2002 voters seem to have counted her together with Sheik |

No source measures how much each cause moved a vote.

- **Rules in 2026 (source).** Six majors' rulebooks agree on the stage list, four stocks, eight minutes and a wobbling ban in singles.
- **Majors (source).** `data/majors.csv` has 142 majors from 2015 to November 2026 with winners and characters, all from SmashWiki. Won with one character only: Jigglypuff 36, Fox 27, Marth 25, Sheik 4, Peach, Falco, Captain Falcon and Yoshi 3 each, Pikachu 1.
- **Player and character are tied together here (inference).** Hungrybox won all of Jigglypuff's and Zain all of Marth's. iBDW and Cody Schwab are one player and are merged in the analysis.
