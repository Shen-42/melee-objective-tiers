# Status

**Resume command:** `cd ~/melee-objective-tiers && claude --continue` and say "Read docs/STATUS.md and carry on". No games are running yet.

Last updated: 2026-12-24 17:15

## Tasks

- [x] Start checks (docs/decisions.md)
- [ ] **Phase 1: research**
  - [x] 13 official lists saved and checked against the wiki's own chart
  - [x] Kasumovic paper read; data and code found in his repo
  - [x] AsumSaus captions read
  - [x] Player database downloaded; coverage by year and character counted
  - [x] Replay metadata found and its labels corrected
  - [ ] Expert lists transcribed, then transcribed again independently
  - [ ] Other papers read; newer work searched
  - [ ] History, rules and major winners
  - [ ] docs/research.md
- [ ] **Phase 2: design**
  - [ ] docs/designs/design.md, with switcher minimums set before counting
  - [ ] Goldfish reviews, up to four rounds
  - [ ] Design committed; private repo created and pushed
- [ ] **Phase 3: build and run**
  - [ ] Simulation tests
  - [ ] Reproduce Kasumovic
  - [ ] Count switchers (`out/switchers.csv`)
  - [ ] Kasumovic's model on the larger data
  - [ ] Add skill over time, comfort, matchups, AI, one at a time
  - [ ] Smoke test, then Expert games (5,160), then the second game set
  - [ ] Viability and consensus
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
