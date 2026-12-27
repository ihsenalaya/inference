import json
import runpy
from pathlib import Path
from unittest import TestCase
from unittest.mock import patch

here = Path(__file__).parent
exp = runpy.run_path(str(here/"experience.py"))
hw = runpy.run_path(str(here/"t4.py"))


class CollectiveTests(TestCase):
    def test_reference(self):
        r = exp["run"](here)
        self.assertEqual(len(r["observations"]), 102)
        self.assertEqual(r["comparaisons"][1]["avant"], 3.015042)
        self.assertEqual(r["comparaisons"][1]["apres"], 37.667964)
        self.assertEqual(sum(row.get("statut") == "délai dépassé" for row in r["observations"]), 4)

    def test_incomplete(self):
        rows, _ = exp["replay"](json.loads((here/exp["SOURCE"]).read_text()))
        for bad in (rows[:-1], rows+[rows[-1]], [dict(rows[0],ns=0)]+rows[1:]):
            with self.assertRaises(ValueError):
                exp["series"](bad)

    def test_false_transport(self):
        source = json.loads((here/exp["SOURCE"]).read_text())
        source["transport"][0]["net_channels"] = []
        with self.assertRaises(ValueError):
            exp["replay"](source)

    def test_redaction(self):
        row = "8192 2048 float sum -1 65.2 0.1 0.1 0 64.9 0.1 0.1 0"
        out = hw["sanitise"]("host 192.0.2.1 NET/Socket nranks 2\n"+row+"\n# Out of bounds values : 0 OK")
        self.assertNotIn("192.0.2.1", json.dumps(out))
        self.assertTrue(out["two_ranks"] and out["network_socket"])
        self.assertEqual(out["rows"], [row])
        self.assertEqual(out["wrong"], [0])

    @patch("socket.gethostname", return_value="demo")
    @patch("socket.if_nameindex", return_value=[(1, "eth0")])
    def test_scope(self, *_):
        env = hw["environment"]
        self.assertEqual(env("demo","10.0.0.3",35000,1,"eth0",True)["NCCL_SOCKET_IFNAME"], "=labnoif987")
        for host, ip in [("other","10.0.0.3"),("demo","203.0.113.1")]:
            with self.assertRaises(ValueError):
                env(host,ip,35000,1,"eth0",False)
