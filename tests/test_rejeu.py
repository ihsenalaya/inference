#!/usr/bin/env python3
"""Vérifications locales, sans connexion au cluster ni accès au GPU."""
import csv
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import analyse_rejeu as analyse
from rejeu import client, pilote


class ReplayTest(unittest.TestCase):
    def test_fixed_inputs(self):
        plan = list(client.workload("warmup", 60)) + list(client.workload("measure", 300))
        self.assertEqual(len(set(row["sha256"] for row, _ in plan)), 360)
        for row, body in plan:
            obj = json.loads(body)
            self.assertEqual(len(obj["prompt"]), row["input_tokens"])
            self.assertEqual(obj["max_tokens"], row["max_tokens"])
            self.assertEqual(row["sha256"], hashlib.sha256(body).hexdigest())
            self.assertTrue(obj["ignore_eos"])
        self.assertEqual(plan[60:], list(client.workload("measure", 300)))

    def test_order_and_interpolation(self):
        self.assertEqual(len(set(pilote.PLAN)), 20)
        self.assertEqual(pilote.PLAN[:4], ["b01", "c01", "c02", "b02"])
        self.assertAlmostEqual(analyse.percentile([4, 2, 1, 3], .95), 3.85)

    def test_short_session(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            grid = [row for phase, n in [("warmup", 60), ("measure", 300)]
                    for row, _ in client.workload(phase, n)]
            with (folder/"grille.csv").open("w", newline="") as fp:
                w = csv.DictWriter(fp, client.PARAMS)
                w.writeheader()
                w.writerows(grid)
            session = folder/"seance.json"
            session.write_text(json.dumps({"passages": pilote.PLAN[:7]}))
            for label in pilote.PLAN[:7]:
                self.write_run(folder, label, grid)
            result = analyse.analyse(folder)
            self.assertTrue(result["session"]["valid"])
            self.assertFalse(result["paired"]["valid"])
            self.assertEqual(result["session"]["unpaired"], ["c04"])
            self.assertEqual(result["paired"]["valid_blocks"], 3)
            self.assertIsNone(result["paired"]["ci95_s"])
            self.assertEqual(result["C"]["summary"]["ttft_p95_s"]["n"], 4)
            self.assertEqual(result["paired"]["summary"]["C"]["ttft_p95_s"]["n"], 3)
            self.assertEqual(result["C"]["runs"]["c01"]["ttft_over_1s"], 0)
            self.assertEqual(result["B"]["runs"]["b01"]["ttft_over_1s"], 300)
            (folder/"c04.csv").unlink()
            partial = analyse.analyse(folder)
            self.assertFalse(partial["session"]["valid"])
            self.assertIsNone(partial["paired"]["mean_delta_s"])
            self.write_run(folder, "b04", grid)
            with self.assertRaises(ValueError):
                analyse.analyse(folder)
            session.write_text(json.dumps({"passages": ["b01", "c02"]}))
            with self.assertRaises(ValueError):
                analyse.analyse(folder)

    def test_t4_evidence(self):
        folder = analyse.ROOT / "results/2026-12-30-aks-t4-rejeu-bc"
        result = analyse.analyse(folder)
        self.assertTrue(result["session"]["valid"])
        self.assertEqual(result["paired"]["valid_blocks"], 3)
        self.assertEqual(result["session"]["unpaired"], ["c04"])
        self.assertAlmostEqual(result["paired"]["mean_delta_s"], .003628317, places=8)
        for v in "BC":
            paired = [result[v]["runs"][f"{v.lower()}{i:02}"] for i in range(1, 4)]
            self.assertEqual(sum(r["ttft_over_1s"] for r in paired), 12)
            self.assertEqual(sum(r["successes"] for r in paired), 900)
        self.assertEqual([p["measure"]["output_content_changes"] for p in result["paired"]["blocks"]],
                         [25, 25, 20])

    def test_missing_and_changed_payload(self):
        with tempfile.TemporaryDirectory() as name:
            folder = Path(name)
            grid = [row for phase, n in [("warmup", 60), ("measure", 300)]
                    for row, _ in client.workload(phase, n)]
            with (folder/"grille.csv").open("w", newline="") as fp:
                w = csv.DictWriter(fp, client.PARAMS)
                w.writeheader()
                w.writerows(grid)
            report = analyse.analyse(folder)
            self.assertFalse(report["paired"]["valid"])
            for label in pilote.PLAN:
                self.write_run(folder, label, grid)
            report = analyse.analyse(folder)
            self.assertTrue(report["paired"]["valid"])
            self.assertAlmostEqual(report["paired"]["mean_delta_s"], -0.5)
            self.assertEqual(report["paired"]["c_wins"], 10)
            grid[65]["sha256"] = "0"*64
            self.write_run(folder, "c03", grid)
            report = analyse.analyse(folder)
            self.assertFalse(report["paired"]["valid"])
            self.assertIsNone(report["paired"]["ci95_s"])

    @staticmethod
    def write_run(folder, label, grid):
        with (folder/(label+".csv")).open("w", newline="") as fp:
            writer = csv.DictWriter(fp, client.MEASURE)
            writer.writeheader()
            for row in grid:
                ttft = 1.5 if label.startswith("b") else 1.0
                if row["phase"] == "warmup":
                    ttft = 8.0
                writer.writerow(dict(row, lag_s=.001, ttft_s=ttft, total_s=12, status=200, error="",
                                     prompt_tokens=row["input_tokens"], output_tokens=row["max_tokens"],
                                     output_sha256="1"*64))


if __name__ == "__main__":
    unittest.main()
