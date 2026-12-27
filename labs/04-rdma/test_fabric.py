"""Essais de lecture et garde-fous du lab 04, sans ouvrir de connexion."""
import argparse
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import fabric


class TestFabric(unittest.TestCase):
    def test_not_a_proof(self):
        for log in ["Bootstrap : Using eth0", "NET/IB : Using mlx5_0", "via NET/IBfake"]:
            self.assertEqual(fabric.analyse([log])["transport_observé"], "INDÉTERMINÉ")

    def test_channel_routes(self):
        socket = "NCCL INFO Channel 00 : 1 -> 0 via NET/Socket/0"
        ib = "NCCL INFO Channel 00 : 1 -> 0 via NET/IB/0/GDRDMA"
        self.assertEqual(fabric.analyse([socket])["transport_observé"], "SOCKET")
        self.assertEqual(fabric.analyse([ib])["indices"]["gdrdma"], 1)
        self.assertEqual(fabric.analyse([socket, ib])["transport_observé"], "MIXTE")

    def test_ports(self):
        with tempfile.TemporaryDirectory() as work:
            port = Path(work) / "mlx5_1" / "ports" / "1"
            port.mkdir(parents=True)
            self.assertFalse(fabric.ports(Path(work))[0]["actif"])
            (port / "state").write_text("4: ACTIVE\n")
            self.assertTrue(fabric.ports(Path(work))[0]["actif"])

    @patch("fabric.shutil.which", return_value="/mock")
    def test_no_execution_implicit_or_public(self, _):
        args = argparse.Namespace(kind="tcp", execute=False, server=True, peer=None,
                                  bind=None, cuda_index=None)
        with self.assertRaises(ValueError):
            fabric.prepare(args)
        with self.assertRaises(argparse.ArgumentTypeError):
            fabric.private_ip("8.8.8.8")
        args.execute = True
        with self.assertRaises(ValueError):
            fabric.prepare(args)
        args.bind = fabric.private_ip("10.2.3.4")
        self.assertEqual(fabric.prepare(args), ["iperf3", "-J", "-B", "10.2.3.4", "-s", "-1"])

    @patch("fabric.shutil.which", return_value="/mock")
    @patch("fabric.ports", return_value=[])
    def test_absence_verb(self, *_):
        args = argparse.Namespace(kind="read", execute=True, server=True, peer=None,
                                  hca="mlx5_0", port=1, bind=None, cuda_index=None)
        with self.assertRaisesRegex(ValueError, "HCA"):
            fabric.prepare(args)

    @patch("fabric.shutil.which", return_value="/mock")
    @patch("fabric.ports", return_value=[
        {"hca": "mlx5_0", "port": 1, "actif": True, "link_layer": "InfiniBand"}])
    @patch("fabric.Path.glob", return_value=[Path("uverbs0")])
    @patch("fabric.probe", side_effect=[
        {"sortie": "--use_cuda=<gpu_index>"}, {"status": "PASSED", "sortie": "1"}])
    def test_device_buffer_is_explicit(self, *_):
        args = argparse.Namespace(kind="write", execute=True, server=False, peer="10.0.0.1",
                                  hca="mlx5_0", port=1, bind=None, cuda_index=None)
        self.assertNotIn("--use_cuda=0", fabric.prepare(args))
        args.cuda_index = 0
        self.assertEqual(fabric.prepare(args)[-2:], ["--use_cuda=0", "10.0.0.1"])


if __name__ == "__main__":
    unittest.main()
