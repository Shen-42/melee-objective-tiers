# Status

**Resume command:** `cd ~/melee-objective-tiers && claude --continue` and say "Read docs/STATUS.md and carry on". No games are running yet.

Last updated: 2026-12-24, during design review round 2

## Tasks

- [x] Start checks (docs/decisions.md)
- [x] **Phase 1: research** (docs/research.md, docs/research_notes/, data/)
- [ ] **Phase 2: design**
  - [x] docs/designs/design.md, with switcher minimums set before counting
  - [x] Goldfish round 1: four "revise", design rewritten (docs/reviews/round1.md)
  - [ ] Goldfish round 2 (statistician-skeptic, engineer, Melee expert)
  - [ ] Up to two more rounds, then approve and commit
  - [ ] Private repo created and pushed
- [ ] **Phase 3: build and run**
  - [ ] Simulation tests
  - [ ] Reproduce Kasumovic
  - [ ] Count switchers (`out/switchers.csv`)
  - [ ] Kasumovic's model on the larger data
  - [ ] Add skill over time, comfort, skill level, online/offline, matchups, AI, one at a time
  - [ ] Smoke test, then Expert games (5,160), then the second game set
  - [ ] Viability and average expert view
  - [ ] Backtest, sensitivity, machine learning comparison
- [ ] **Phase 4: results** (tier list, ranks.csv, charts, README, findings)
- [ ] Final ranking committed, then the sealed 14th list opened
- [ ] **Phase 5: publish** (clean-clone rebuild, history check, private repo confirmed)
- [ ] Final goldfish: code and claims against the design

## Rules a new session must keep
- Do not count switchers until the design is committed.
- Do not search for or open the 14th official list until the final ranking is committed.
- `~/melee-tiers` is read only. Downloads are in `~/melee-local/downloads-mot`.
- No mention of Claude in commits, and no Co-Authored-By line.
