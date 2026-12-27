# Parcours local. Toutes les cibles restent hors cluster.
PYTHON ?= python3
Q ?= random
export PYTHONDONTWRITEBYTECODE := 1
export OMP_NUM_THREADS := 1
.DEFAULT_GOAL := help
.PHONY: help preflight replay-t4 install-observability lab-observability lab-cuda lab-ddp lab-nccl lab-rdma lab-scheduling lab-inference lab-finops lab-confidential lab-storage lab-sre interview answer benchmark validate validate-core cleanup

help:
	@echo "make preflight | replay-t4 | interview Q=1 | answer Q=1 | benchmark | validate"
	@echo "make lab-{observability,cuda,ddp,rdma,scheduling,inference,sre,finops,confidential,storage}"
	@echo "Lectures, rendus et calculs locaux. Aucun apply, aucune VM créée."

preflight:
	$(PYTHON) labs/preflight.py

replay-t4:
	$(PYTHON) labs/replay_t4.py

install-observability:
	$(PYTHON) labs/render_observability.py

lab-observability:
	$(PYTHON) labs/01-observability/signals.py

lab-cuda:
	@echo "CPU seulement. Les commandes CUDA sont dans labs/02-cuda/README.md"
	$(PYTHON) labs/02-cuda/memory.py --device cpu

lab-ddp lab-nccl:
	@echo "Gloo sur CPU. NCCL GPU = NOT TESTED. Voir labs/03-distributed/README.md"
	GLOO_SOCKET_IFNAME=lo $(PYTHON) -m torch.distributed.run --nnodes=1 --nproc-per-node=2 --rdzv-backend=c10d --rdzv-endpoint=127.0.0.1:0 labs/03-distributed/train.py --device cpu --steps 4

lab-rdma:
	$(PYTHON) labs/04-rdma/fabric.py inspect
	$(PYTHON) labs/04-rdma/fabric.py replay

lab-scheduling:
	$(PYTHON) labs/05-scheduling/scheduling.py demo

benchmark lab-inference:
	$(PYTHON) labs/06-inference/replay.py

lab-sre interview:
	$(PYTHON) labs/07-interview/drills.py "$(Q)"

answer:
	$(PYTHON) labs/07-interview/drills.py "$(Q)" --answer

lab-finops:
	$(PYTHON) labs/08-finops/finops.py

lab-confidential:
	$(PYTHON) labs/09-confidential/confidential.py demo

lab-storage:
	$(PYTHON) labs/10-storage/storage.py run

validate-core:
	$(PYTHON) -m unittest discover -s labs -p 'test_*.py'
	@set -e; for dir in $(sort $(dir $(wildcard labs/*/test_*.py))); do echo "$$dir"; $(PYTHON) -m unittest discover -s "$$dir" -p 'test_*.py'; done
	$(PYTHON) labs/07-interview/export_cases.py --check
	$(PYTHON) tests/check_links.py
	$(PYTHON) tests/check_dcgm_fields.py

validate: validate-core
	$(PYTHON) -m unittest discover -s tests -p 'test_*.py'
	$(PYTHON) tests/gen_resultats.py --check
	$(PYTHON) tests/gen_doc_boxes.py --check
	$(PYTHON) tests/check_dashboard_promql.py
	$(PYTHON) labs/check_manifests.py

cleanup:
	$(PYTHON) labs/render_observability.py --cleanup
