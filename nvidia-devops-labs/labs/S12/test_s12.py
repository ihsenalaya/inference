from pathlib import Path
import runpy
import unittest
import csv
from experience import run, check

ROOT=Path(__file__).resolve().parents[2]
engine=runpy.run_path(str(ROOT/"entretiens"/"oral.py"))
metric=runpy.run_path(str(ROOT/"formateur"/"S12"/"solution.py"))["gpu_hours_per_delivery"]


class Interview(unittest.TestCase):
    def test_rounds(self):
        rows=run(None)["observations"]
        self.assertTrue(check(rows))
        self.assertFalse(check(rows[1:]+[rows[-1]]))
        for i,n in enumerate((6,5,3),1):
            self.assertEqual(len(engine["play"](i,"b",reader=lambda prompt:"I need a baseline")),n)

    def test_branch(self):
        self.assertNotEqual(engine["branch"]("I will restart",{}),engine["branch"]("budget",{}))
        prompts=[]
        engine["play"](2,start=11,reader=lambda prompt:prompts.append(prompt) or "cost")
        self.assertEqual(len(prompts),4)
        self.assertNotIn("retry",prompts[0].lower())

    def test_grid(self):
        with (ROOT/"entretiens"/"grille.csv").open(encoding="utf-8-sig",newline="") as f:
            grid=list(csv.DictReader(f,delimiter=";"))
        self.assertEqual(len(grid),28)
        self.assertTrue(all(None not in x and x["etat"] for x in grid))

    def test_retry(self):
        a=dict(job_id="a",gpu_count=2,duration_s=450,status="failed")
        b=dict(job_id="a",gpu_count=1,duration_s=1800,status="success")
        self.assertEqual(metric([a,b,b]),1.25)
        self.assertEqual(metric([a,b,b|dict(job_id="b")]),.625)
        self.assertIsNone(metric([a]))
        self.assertIsNone(metric([]))
        self.assertEqual(metric([b|dict(duration_s=0)]),0)

    def test_invalid(self):
        b=dict(job_id="a",gpu_count=1,duration_s=1800,status="success")
        for bad in (None, {},b|dict(job_id=" "),b|dict(status="error"),b|dict(gpu_count=True),
                    b|dict(duration_s=-1),b|dict(duration_s=float("nan")),b|dict(duration_s=float("inf"))):
            with self.assertRaises(ValueError):
                metric([b,bad])
