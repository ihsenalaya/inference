import runpy
import tempfile
from pathlib import Path
from unittest import TestCase

here = Path(__file__).parent
exp = runpy.run_path(str(here/"experience.py"))
compare = runpy.run_path(str(here/"distant.py"))["compare"]


class ReadingTests(TestCase):
    def test_components(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = exp["run"](Path(tmp))
            observations = report["observations"]
            self.assertEqual(len(observations), 20)
            self.assertGreater(report["comparaisons"][1]["apres"], 200)
            for bad in (observations[1:], [dict(observations[0],lecture_ms=-1)] + observations[1:]):
                with self.assertRaises(ValueError):
                    exp["analyser"](bad, {})

    def test_mount_emulated_with_two_local_files(self):
        with tempfile.TemporaryDirectory() as tmp:
            a,b = Path(tmp)/"a", Path(tmp)/"b"
            a.write_bytes(bytes(exp["SIZE"]))
            b.write_bytes(bytes(exp["SIZE"]))
            report = compare(a,b)
            self.assertEqual(len(report["observations"]),14)
            self.assertNotIn(str(a), str(report))
            with self.assertRaises(ValueError):
                compare(a,a)
            for other in (b"short", b"b"*exp["SIZE"]):
                b.write_bytes(other)
                with self.assertRaises(ValueError):
                    compare(a,b)
