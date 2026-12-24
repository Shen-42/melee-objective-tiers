PY = .venv/bin/python
RUNS = $(HOME)/melee-local/runs
export OMP_NUM_THREADS ?= 6
.PHONY: test games-start games-stop games-status

test:
	$(PY) -m pytest -q tests

games-start:
	bash games/run/start.sh

games-stop:
	echo stop >>$(RUNS)/mot_control
	systemctl --user stop melee-objective

games-status:
	@bash -c '. games/run/env.sh && cd games && $$PY status.py'
	@systemctl --user is-active melee-objective || true
