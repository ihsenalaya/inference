from datetime import date
import unittest
from unittest.mock import patch
from pathlib import Path
import tempfile
import re
import csv
import json
import xml.etree.ElementTree as ET
import lab
from calendrier import calendrier


class TestsCommuns(unittest.TestCase):
    def test_numeric(self):
        item=dict(nom="temps",unite="s",source="lignes",interpretation="x",alternative="y",test="z",avant=0,apres=2)
        self.assertIsNone(lab.ecart(item)["relatif_pct"])
        self.assertEqual(lab.ecart(item|dict(avant=4))["relatif_pct"],-50)
        self.assertEqual(lab.ecart(item|dict(avant=4))["ecart_absolu"],2)
        for x in (None,True,float("nan"),float("inf"),""):
            with self.assertRaises(ValueError):
                lab.ecart(item|dict(apres=x))
        with self.assertRaises(ValueError):
            lab.ecart(item|dict(unite=""))

    def test_defence(self):
        for rid in ("",None,".","..","../S08","/","***","20261227T000000Z-00000000000","20261227T000000Z-000000000000/.."):
            with self.assertRaises(ValueError):
                lab.clean("S01",rid)
        with self.assertRaises(ValueError):
            lab.data_dir("../S01")

    def test_independent_reports_and_cleanup(self):
        with tempfile.TemporaryDirectory() as t,patch.object(lab,"data_dir",return_value=Path(t).resolve()):
            a,b=(lab.run("S01").parent for _ in range(2))
            self.assertNotEqual(a,b)
            raw=(a/"brut.json").read_bytes()
            test=a/"travail"/"note.txt"
            test.write_text("ne pas toucher",encoding="utf-8")
            with self.assertRaises(ValueError):
                lab.clean("S01",a.name)
            self.assertTrue(test.exists())
            lab.clean("S01",b.name)
            self.assertFalse((b/"travail").exists())
            self.assertTrue((b/"brut.json").exists())
            lab.report("S01",a.name)
            self.assertEqual(raw,(a/"brut.json").read_bytes())
            ET.parse(a/"comparaisons.svg")
            with self.assertRaises(ValueError):
                lab.clean("S11",b.name)

    def test_corrupt_raw(self):
        with tempfile.TemporaryDirectory() as t,patch.object(lab,"data_dir",return_value=Path(t).resolve()):
            a=lab.run("S01").parent
            raw=lab.load(a/"brut.json")
            raw["observations"].pop()
            lab.dump(a/"brut.json",raw)
            with self.assertRaises(ValueError):
                lab.report("S01",a.name)

    def test_calendrier(self):
        rows=list(calendrier(date(2026,12,27)))
        self.assertEqual(len(rows),12)
        self.assertEqual(rows[0][3],"2027-01-03")
        self.assertEqual(rows[-1][-1],"2027-04-04")

    def test_matrix(self):
        text=(lab.ROOT/"PARCOURS.md").read_text(encoding="utf-8")
        self.assertEqual([int(x) for x in re.findall(r"^\| Q(\d+) \|",text,re.M)],list(range(1,15)))
        for s in lab.LABS:
            for f in ("README.md","plan.md","experience.py","vocab.csv"):
                self.assertTrue((lab.source(s)/f).is_file())
            self.assertTrue((lab.ROOT/"formateur"/s/"README.md").is_file())
            with (lab.source(s)/"vocab.csv").open(encoding="utf-8-sig",newline="") as f:
                rows=list(csv.DictReader(f,delimiter=";"))
            self.assertTrue(6<=len(rows)<=10 and all(None not in r and all(r.values()) for r in rows))

    def test_links(self):
        broken=[]
        for path in lab.ROOT.rglob("*.md"):
            if any(part in (".venv","prive","__pycache__") for part in path.parts):
                continue
            for ref in re.findall(r"\]\(([^)]+)\)",path.read_text(encoding="utf-8")):
                if ref.startswith(("https://","http://","#","mailto:")):
                    continue
                target=path.parent/ref.split("#")[0]
                if not target.exists():
                    broken.append((path.relative_to(lab.ROOT).as_posix(),ref))
        self.assertEqual(broken,[])
