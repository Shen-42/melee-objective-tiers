PY = .venv/bin/python
RUNS = $(or $(MELEE_LOCAL),$(HOME)/melee-local)/runs
export OMP_NUM_THREADS ?= 6
.PHONY: setup fetch test analysis human rest report games-start games-stop games-status games-export

setup:
	python3.12 -m venv .venv
	.venv/bin/pip install -q -r requirements.lock

fetch:
	bash scripts/fetch.sh

test:
	$(PY) -m pytest -q tests

# Everything from the raw downloads. Fits are kept in $$MOT_CACHE, so a stopped run carries on where it was.
# "human" needs no emulator games; "rest" reads them from data/.
analysis: human
	$(MAKE) rest

SMALL = MOT_CPU=1 MOT_WORKERS=4 OMP_NUM_THREADS=1 $(PY) -m mot.worlds run small
human:
	$(PY) -m mot.reproduce
	$(PY) -m mot.switchers
	$(PY) -m mot.popularity
	$(PY) -m mot.experts
	$(PY) -m mot.steps
	$(PY) -c "from mot import data, worlds; worlds.h1_skill(data.load())"
	$(SMALL) first & p=$$!; $(PY) -m mot.worlds run large first && wait $$p
	$(PY) -m mot.worlds report first
	$(SMALL) second & p=$$!; $(PY) -m mot.worlds run large second && wait $$p
	$(PY) -m mot.worlds report second
	$(PY) -m mot.predict
	$(PY) -m mot.predict_all
	$(PY) -m checks.why_boosting_wins
	$(PY) -m mot.final
	$(PY) -m mot.backtest
	$(PY) -m mot.viability form

rest:
	$(PY) -m mot.ai
	$(PY) -m mot.ai agents
	$(PY) -m mot.claims $$($(PY) -c "import json; print('ai' if json.load(open('out/ai.json'))['used'] else '')")
	$(PY) -m checks.simple_model
	$(PY) -m checks.step_moves
	$(PY) -m checks.first_game_labels
	$(PY) -m checks.codsi
	$(PY) -m mot.viability
	$(PY) -m mot.ai_combined
	$(PY) -m mot.expert_panel
	$(MAKE) report

report:
	$(PY) -m mot.report

games-start:
	bash games/run/start.sh

games-stop:
	echo stop >>$(RUNS)/mot_control
	systemctl --user stop melee-objective

games-status:
	@bash -c '. games/run/env.sh && cd games && $$PY status.py'
	@systemctl --user is-active melee-objective || true

games-export:
	bash -c '. games/run/env.sh && cd games && $$PY export.py E && $$PY export.py S'
