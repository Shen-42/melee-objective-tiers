# Status

**Resume command:** `cd ~/melee-objective-tiers && claude --continue` and say "Read docs/STATUS.md and carry on".

Last updated: 2026-12-25 20:00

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
  - [x] Steps on game-1 data: walk and matchups kept. Simulation factor 1.35 (decision D20)
  - [x] One-time score on January to June 2024 (`out/predict.json`, decision D21): characters matter; gradient boosting forecasts better
  - [x] Final fit, 34 veto and other refits, 50 bootstrap refits (cached in `~/melee-local/mot-cache/final`)
  - [x] Backtests: all three failed. Viability check: did not beat usage shares (decision D22)
  - [x] Clean clone, empty cache: `make human` finished and every pass and fail matched. `make rest` still has to be run there once the games are in (clone and cache are in the session scratchpad and may be gone; if so, repeat `make human` with `MOT_CACHE` set to an empty folder, about 10 hours)
  - [x] Set E finished and exported (5,160 games). World E passed (decision D24). Set S is playing until the 48-hour limit, about 18:00 on 2026-12-26
  - [ ] When Set E and Set S are done: `make games-export`, then `python -m mot.ai` (prints errors only), **commit that decision**, then `python -m mot.ai agents`, `python -m mot.claims` (add `ai` only if `out/ai.json` says `used: true`), `python -m mot.viability`, `make report`
- [ ] **Phase 4: results** (tier list, ranks.csv, charts, README, findings)
- [ ] Final ranking committed and pushed, then the sealed 14th list opened
- [ ] **Phase 5: publish** (clean-clone rebuild, history check, private repo confirmed)
- [ ] Final goldfish: code and claims against the design

## Rules a new session must keep
- Character estimates stay unread until the AI decision (H7) is committed. Dry runs write to a scratch folder with `MOT_OUT`.
- Do not search for or open the 14th official list until the final ranking is committed and pushed.
- Do not read character estimates from real data until the worlds and any revision are committed. The model is not revised afterwards.
- `out/worlds_first.csv` and `out/predict.json` are written once and never replaced.
- `~/melee-tiers` is read only. Downloads are in `~/melee-local/downloads-mot`, fits in `~/melee-local/mot-cache`.
- Commits use the owner's identity only, with no co-author line.
