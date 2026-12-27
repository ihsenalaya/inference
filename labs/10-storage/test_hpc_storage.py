"""Tests sur données synthétiques en répertoire privé."""
import contextlib
import io
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import storage


class TestStorage(unittest.TestCase):
    def test_partial_never_exposed(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            storage.write_checkpoint(root, 1, b"abc")
            storage.write_checkpoint(root, 2, b"def", interrupt=True)
            self.assertFalse((root / "2.json").exists())
            self.assertEqual(storage.recover(root)["étape_reprise"], 1)

    def test_corruption_and_no_valid_generation(self):
        with tempfile.TemporaryDirectory() as t:
            root = Path(t)
            storage.write_checkpoint(root, 1, b"abc")
            storage.write_checkpoint(root, 2, b"def")
            (root / "2.bin").write_bytes(b"xyz")
            report = storage.recover(root)
            self.assertEqual(report["étape_reprise"], 1)
            self.assertEqual(report["générations_rejetées"], [2])
            (root / "1.json").write_text("{")
            with self.assertRaisesRegex(ValueError, "aucune génération"):
                storage.recover(root)

    def test_cleanup_and_invariants(self):
        with tempfile.TemporaryDirectory() as root:
            marker = Path(root) / "keep"
            marker.write_text("test")
            argv = ["storage.py", "run", "--mib", "1", "--root", root, "--cache", root]
            with patch.object(sys, "argv", argv), contextlib.redirect_stdout(io.StringIO()) as out:
                storage.main()
            result = json.loads(out.getvalue())
            self.assertEqual(result["étape_reprise"], 2)
            self.assertEqual(result["prélecture"]["blocs"], 4)
            self.assertEqual(result["cache_sans_délai"]["blocs"], 4)
            meta = result["métadonnées"]
            self.assertEqual(meta["archive"]["octets"], meta["petits_fichiers"]["octets"])
            self.assertEqual(list(Path(root).iterdir()), [marker])
            self.assertEqual(marker.read_text(), "test")

    def test_limits(self):
        for args in (["run", "--mib", "17"], ["run", "--delay-ms", "51"],
                     ["run", "--cuda"], ["external", "--tool", "fio"]):
            with patch.object(sys, "argv", ["storage.py", *args]), self.assertRaises(SystemExit), \
                    contextlib.redirect_stderr(io.StringIO()):
                storage.main()


if __name__ == "__main__":
    unittest.main()
