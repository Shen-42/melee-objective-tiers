PY = .venv/bin/python
RUNS = $(or $(MELEE_LOCAL),$(HOME)/melee-local)/runs
export OMP_NUM_THREADS ?= 6
.PHONY: setup fetch test analysis report games-start games-stop games-status games-export

setup:
	python3.12 -m venv .venv
	.venv/bin/pip install -q -r requirements.lock

fetch:
	bash scripts/fetch.sh

test:
	$(PY) -m pytest -q tests

# Everything from the raw downloads. Fits are kept in $$MOT_CACHE, so a stopped run carries on where it was.
analysis:
	$(PY) -m mot.reproduce
	$(PY) -m mot.switchers
	$(PY) -m mot.popularity
	$(PY) -m mot.steps
	$(PY) -m mot.worlds run small first
	$(PY) -m mot.worlds run large first
	$(PY) -m mot.worlds report first
	$(PY) -m mot.worlds run small second
	$(PY) -m mot.worlds run large second
	$(PY) -m mot.worlds report second
	$(PY) -m mot.experts
	$(PY) -m mot.predict
	$(PY) -m mot.predict_all
	$(PY) -m mot.final
	$(PY) -m mot.ai
	$(PY) -m mot.ai agents
	$(PY) -m mot.claims $$($(PY) -c "import json; print('ai' if json.load(open('out/ai.json'))['used'] else '')")
	$(PY) -m mot.backtest
	$(PY) -m mot.viability form
	$(PY) -m mot.viability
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
