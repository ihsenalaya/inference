#!/usr/bin/env python3
"""Compare deux mesures à batch global fixé, avec le même système de calcul."""
import argparse
import json
import math
from pathlib import Path


def compare(one, two):
    if (one["strategy"], two["strategy"]) not in [("single", "ddp"), ("single", "fsdp")]:
        raise ValueError("Ordre attendu : single, puis ddp ou fsdp")
    for run, count in [(one, 1), (two, 2)]:
        if (run["status"] != "PASSED" or run["world_size"] != count or
                run["batch_per_rank"] * count != run["global_batch"] or
                run["resumed_from"] or run["simulated_slow_rank"] is not None or
                not math.isfinite(run["examples_s"]) or run["examples_s"] <= 0):
            raise ValueError("Mesure interrompue, ralentie ou incohérente")
    for field in ("model", "seed", "steps", "global_batch", "device", "gpu", "backend", "torch_version"):
        if one[field] != two[field]:
            raise ValueError(f"Comparaison biaisée, {field} différent")
    speedup = two["examples_s"] / one["examples_s"]
    return {"device": one["device"], "global_batch": one["global_batch"],
            "examples_s": [one["examples_s"], two["examples_s"]],
            "speedup": speedup, "scaling_efficiency_pct": 100 * speedup / 2,
            "loss_delta": two["loss"] - one["loss"],
            "checkpoint_ms": [one["checkpoint_ms"], two["checkpoint_ms"]]}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("single", type=Path)
    p.add_argument("parallel", type=Path)
    a = p.parse_args()
    try:
        print(json.dumps(compare(*[json.loads(f.read_text(encoding="utf-8"))
                                  for f in (a.single, a.parallel)]), indent=2))
    except (ValueError, KeyError, TypeError, OSError) as exc:
        p.error(str(exc))
