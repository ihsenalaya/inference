"""Tests hors ligne. Les événements générés ici ne sont jamais des mesures GPU."""
import json
from contextlib import redirect_stdout
from io import StringIO
import os
from pathlib import Path
import runpy
from subprocess import CompletedProcess
import unittest
from unittest.mock import patch

root = Path(__file__).parent
pair = runpy.run_path(str(root / "paire.py"))
probe = runpy.run_path(str(root / "torch_pair.py"))


def synthetic():
    records = []
    def add(case, kind, **kw):
        records.append(dict(rank=r, case=case, kind=kind, at="2026-01-01T00:00:00+00:00", **kw))
    for r in (0,1):
        value = (8,15)[r]
        add("session","local",gpu="Tesla T4",result=value,visible=1,torch="fixture",cuda="fixture",nccl=[])
        for case in pair["CASES"]:
            fault = case == "defaut"
            add(case,"status",local=value,output=None if fault else 23,code=1 if fault else 0,
                forced_missing=fault,error="interface_absente" if fault else None,ok=True,socket=not fault)
            if not fault:
                for size in pair["SIZES"]:
                    add(case,"measurement",block_B=size,op="all_reduce",value=3,dtype="float32",
                        checks=18, warmup_ns=[9]*3, ns=[(1+r)*size]*15)
        add("session","finish",status="PASSED")
    return records


class PairTests(unittest.TestCase):
    def test_isolated_fault_and_log_contract(self):
        events = []
        launched = []

        def fake_process(command, env, **kw):
            rank = int(env["RANK"])
            case = env["PAIR_CASE"]
            launched.append((case, env.get("NCCL_SOCKET_IFNAME")))
            self.assertEqual(kw["timeout"], 140 if case == "temoin" else 75)
            lines = ["NET/Socket : Using [0]eth0:10.0.0.1<1>"]
            for record in synthetic():
                if record.pop("rank") != rank:
                    continue
                phase = record.pop("case")
                if record["kind"] == "local" or (phase == case and record["kind"] == "measurement"):
                    lines.append("PAIR_JSON " + json.dumps(record))
            if case == "defaut":
                lines.append("no socket interface found" if rank == 0 else "Connection reset by peer")
            else:
                lines.append('PAIR_JSON {"kind":"sum","output":23}')
            return CompletedProcess(command, int(case == "defaut"), "\n".join(lines).encode())

        for rank in (0, 1):
            output = StringIO()
            with patch.dict(os.environ, {"MASTER_ADDR":"10.0.0.1", "RANK":str(rank)}), \
                    patch("socket.if_nameindex", return_value=[(1, "eth0")]), \
                    patch("subprocess.run", side_effect=fake_process), redirect_stdout(output):
                self.assertEqual(probe["main"](), 0)
            self.assertNotIn("10.0.0.1", output.getvalue())
            events.extend(pair["read_lines"](output.getvalue().splitlines()))
        self.assertEqual(len(events), 22)
        self.assertEqual(launched, [("temoin", None), ("defaut", "=lababsent987"), ("retour", None)]*2)
        self.assertIn("empêché", pair["analyser"](events, {})["conclusion"])

    def test_validate(self):
        observations = synthetic()
        lines = ["OBS " + json.dumps(row) for row in observations]
        report = pair["analyser"](pair["read_lines"](lines),{})
        self.assertEqual(report["parametres"]["profil"],"paire_nccl")
        self.assertEqual(report["comparaisons"][0]["avant"],0.016384)
        self.assertIn("empêché",report["conclusion"])

    def test_reject(self):
        observations = synthetic()
        for bad in (observations[1:],observations+[observations[0]]):
            with self.assertRaises(ValueError):
                pair["analyser"](bad,{})
        observations[2]["ns"][2] = 0
        with self.assertRaises(ValueError):
            pair["analyser"](observations,{})

    def test_unknown(self):
        records = synthetic()
        for item in records:
            if item["case"] == "defaut":
                item["error"] = "expiration"
        self.assertIn("indéterminé",pair["analyser"](records,{})["conclusion"])

    def test_probe_contract(self):
        compile(probe["CHILD"],"child","exec")
        self.assertEqual(probe["classify"]("Bootstrap : no socket interface found"),"interface_absente")
        self.assertEqual(probe["classify"]("Failed to recv, got 0 bytes. Connection was likely closed."),"pair_interrompu")
        self.assertEqual(probe["classify"]("unavailable"),"non_classe")
        with patch.dict("os.environ",{"MASTER_ADDR":"192.0.2.1","RANK":"0"}):
            with self.assertRaises(ValueError):
                probe["config"]()
