# Review round 1, 2026-12-24

Four fresh subagents saw only the design and its sources. All four said "revise". Reviewers: S statistician, M Melee expert, E engineer, K skeptic.

## Accepted

| Finding | From | Change |
|---|---|---|
| Comfort used later games, and "main" used test data | S1, E4 | Experience counts earlier tournaments only; mains come from the data being fitted |
| The headline could fall back to all-skill online play | M1, K9, S5 | "Offline, top-64 level" is in the question; H4 and H5 are always kept |
| Strength had no formula | E2 | Section 1 |
| Fitting plan took hundreds of CPU hours | E1 | One row per set and pair, sparse factor, fixed variances in refits, 50 bootstraps, smaller worlds |
| Off-main cost differs by character | S2, M4, K7 | A cost per character is now in the model, and world F has a pass mark |
| A failed simulation could disappear | K1 | First results frozen and published; one revision allowed |
| The claim rule could outvote the key checks | K2, S15 | Veto list |
| "Fixed effects" used two different values | K3 | Standard deviation 10 everywhere |
| Test period reused | K4, S6 | Choose on 2023, score once on 2024 |
| Good prediction does not prove character effects | K5, S16 | Main test on off-main games |
| Small simulations hide bias | K6, S9 | Full-size repeats; bias over standard deviation |
| Low tiers extrapolated to the top level | M2, S7 | A label and no firm rank |
| Online identification used for an offline claim | S8 | A second label |
| Arena's Fox result could still raise Fox | S11 | Left out |
| Arena-Expert fallback is confounded | S12, K14 | Replaced by the remaining Expert matchups |
| AI panel left out the common top characters | M5 | Panel is the eight most common in the field |
| Ready-made slippi-ai adapter does not match | E5 | Own environment and process |
| Backtest shares a term and overlaps the ballots | S14, K11 | New rank from old rank plus model; shuffled control; relabelled |
| Viability one-sided, unseeded, leaking, unscored | M7, S13, E10, K12 | Section 8.1 |
| "Consensus" of six people | M9 | Renamed and simplified |
| Only four named players tested | M8 | Largest contributor removed for every character |
| Sheik players' Zelda games | M6 | Rule in section 6 |
| Random walk not covered by the engine; random or fixed characters; boosting features; test list; seeds; pinned downloads; runner details | E, S19 | Written out |

## Rejected

| Finding | From | Reason |
|---|---|---|
| Give "`mu` spread zero" a veto | K2 | World B is built to show that this model is biased. A model known to be wrong should not block claims |
| Reweight AI games by stage | M12 | Stage effects were small in the first project and no source gives the true weights. The mismatch is stated |
| Count pummel chains in AI replays | M11 | Most replays are deleted to save disk. The point is stated as untested |
| Average over a grid of `mu` spreads | S3 | Two spread checks (O2, O3) show the effect more plainly. Exact traces for small groups were accepted |
| Drop the first backtest | S14 | PROMPT.md asks for a backtest. Kept, with an honest label |
| Drop the Codsi file | E9 | Kept as a side check outside the claim rule |
