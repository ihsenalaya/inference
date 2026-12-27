# Interface pour GNU Make sous Linux et WSL. Aucune cible distante.
PYTHON ?= python3
LAB ?= S01
RUN_ID ?=
export LAB RUN_ID
export PYTHONDONTWRITEBYTECODE=1
.PHONY: doctor test plan run report clean vocab
doctor vocab:
	@$(PYTHON) lab.py $@
test:
	@$(PYTHON) lab.py test
plan run:
	@$(PYTHON) lab.py $@ --lab "$$LAB"
report:
	@if [ -n "$$RUN_ID" ]; then $(PYTHON) lab.py report --lab "$$LAB" --run-id "$$RUN_ID"; else $(PYTHON) lab.py report --lab "$$LAB"; fi
clean:
	@$(PYTHON) lab.py clean --lab "$$LAB" --run-id "$$RUN_ID"
