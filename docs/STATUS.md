# Status

**Resume command:** `cd ~/melee-objective-tiers && claude --continue` and say "Read docs/STATUS.md and carry on".

Last updated: 2026-12-25 04:10

**Games:** playing as the user service `melee-objective` (`make games-status`, `games-stop`, `games-start`). Set E (Faynt Expert, 5,160 games) is first and takes about 27 hours. Set S (slippi-ai) then plays until 48 hours are used. Both survive a closed session, but not a shutdown: after one, run `make games-start`.

## Tasks

- [x] Start checks
- [x] **Phase 1: research**
- [x] **Phase 2: design**, private repo created and pushed
- [ ] **Phase 3: build and run**
  - [x] Reproduce Kasumovic (`out/h0_reproduction.csv`)
  - [x] Count switchers (`out/switchers.csv`): 22 characters identified; Kirby, Zelda, Ness and Bowser are not
  - [x] Steps H1 to H6 scored (`out/steps.json`): random walk and matchups kept (decision D15)
  - [x] Smoke tests of both agents; slippi-ai passed its gate, 20 wins of 20
  - [x] Simulated worlds, first run: A, G and large D failed (`out/worlds_first.csv`, frozen)
  - [x] The one allowed revision: exact sampling (decision D17). No further revision is allowed.
  - [x] Second and last run (`out/worlds_second.csv`): coverage passes everywhere. Small A fails on rank correlation, so **no tier lines**. Large D fails on all games and passes on game 1, so **game 1 of each set is the headline** (decision D19)
  - [ ] In progress: steps H1 to H6 on game-1 data (`python -m mot.steps`), and game-1 fits for every world (`MOT_WORKERS=4 MOT_CPU=1 OMP_NUM_THREADS=1 python -m mot.worlds run small second`, then `run large second`, then `report second`). All resume where they stopped. Commit their results before the next line
  - [ ] One-time score on January to June 2024 (`mot.predict`), only after the worlds and any revision
  - [ ] Final fit, checks and bootstrap (`mot.final`), then claims (`mot.claims`)
  - [ ] Backtests (`mot.backtest`), viability (`mot.viability form`, then without `form`)
  - [ ] AI (H7, `mot.ai`): needs `make games-export` after the games
- [ ] **Phase 4: results** (tier list, ranks.csv, charts, README, findings)
- [ ] Final ranking committed and pushed, then the sealed 14th list opened
- [ ] **Phase 5: publish** (clean-clone rebuild, history check, private repo confirmed)
- [ ] Final goldfish: code and claims against the design

## Rules a new session must keep
- Do not search for or open the 14th official list until the final ranking is committed and pushed.
- Do not read character estimates from real data until the worlds and any revision are committed. The model is not revised afterwards.
- `out/worlds_first.csv` and `out/predict.json` are written once and never replaced.
- `~/melee-tiers` is read only. Downloads are in `~/melee-local/downloads-mot`, fits in `~/melee-local/mot-cache`.
- Commits use the owner's identity only, with no co-author line.
