from types import SimpleNamespace as NS
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import json
import campagne as gpu
import experience as ex
import sonde_cuda as sonde


class Missing(Exception):
    status = 404


class Cluster:
    def __init__(self):
        self.pod = None
        self.deleted = None

    def read_namespace(self, *a, **k):
        return NS(metadata=NS(uid="ns"))

    def read_node(self,*a,**k):
        return NS(metadata=NS(uid="node",labels={"nvidia.com/gpu.product":"Tesla-T4","kubernetes.io/hostname":"host"}),
                  spec=NS(unschedulable=False),
                  status=NS(conditions=[NS(type="Ready",status="True")],allocatable={"nvidia.com/gpu":"1"}))

    def create_namespaced_pod(self,ns,body,**k):
        self.pod = NS(metadata=NS(uid="test",**body["metadata"]),status=NS(phase="Succeeded"),
                      spec=NS(containers=[NS(image=gpu.IMAGE)],node_name="host"))
        return self.pod

    def read_namespaced_pod(self,*a,**k):
        if self.pod is None:
            raise Missing()
        return self.pod

    def read_namespaced_pod_log(self,*a,**k):
        return "\n".join("LAB1 "+json.dumps(dict(r, noeud="host",pod_uid="test", uuid="GPU-aa00",
                         torch="fictif",cuda="fictif",pilote="fictif",modele="T4",debut_utc="test",echantillon_utc="test",uuid_cuda_verifie=True,
                         intervalle_cuda_ms=4,tenseurs_octets=2048))
                         for r in ex.fixture())

    def delete_namespaced_pod(self,name,ns,body,**k):
        self.deleted = body["preconditions"]["uid"]
        self.pod = None


def args():
    return NS(context="ctx",namespace="lab",node="host",ns_uid="ns",node_uid="node",autorisation="ctx/lab/host")


class Proof(unittest.TestCase):
    def setUp(self):
        display=patch("builtins.print")
        display.start()
        self.addCleanup(display.stop)
    def test_device_uuid(self):
        x="00000000-0000-0000-0000-000000000001"
        self.assertTrue(sonde.same_card(x,"GPU-"+x))
        with self.assertRaises(ValueError):
            sonde.same_card(x,"GPU-"+x[:-1]+"2")
        with self.assertRaises(ValueError):
            ex.analyser(ex.fixture(),{"dimension":2048,"synthetique":False})

    def test_disk_failure(self):
        c=Cluster()
        save=gpu.lab.dump
        def faulty(f,data):
            if c.pod is not None:
                raise OSError("disque simulé")
            save(f,data)
        with tempfile.TemporaryDirectory() as t, patch.object(gpu.lab,"data_dir",return_value=Path(t).resolve()),patch.object(gpu.time,"sleep"),patch.object(gpu.lab,"dump",side_effect=faulty):
            with self.assertRaises(OSError):
                gpu.campaign(c,args())
            self.assertEqual(c.deleted,"test")

    def test_uncertain_create(self):
        c=Cluster()
        create=c.create_namespaced_pod
        def lost(*a,**kw):
            create(*a,**kw)
            raise TimeoutError
        c.create_namespaced_pod=lost
        with tempfile.TemporaryDirectory() as t, patch.object(gpu.lab,"data_dir",return_value=Path(t).resolve()):
            with self.assertRaises(TimeoutError):
                gpu.campaign(c,args())
            self.assertIsNone(c.deleted)
            self.assertIn("uid_a_verifier",next(Path(t).glob("*/etat.json")).read_text(encoding="utf-8"))

    def test_idle_active_idle(self):
        r = ex.run(None)
        self.assertIn("Simulation",r["type"])
        self.assertEqual(len(r["observations"]),12)
        self.assertEqual(r["comparaisons"][0]["apres"],102)
        self.assertEqual(r["comparaisons"][3]["apres"],0)

    def test_corrupt_rows(self):
        for key, bad in (("uuid","x"),("noeud","x"),("pod_uid","x"),("operations",0),("controle",1),
                         ("sync",False),("duree_s",0),("mem_mio",None),("gpu_pct",101),("duree_s",float("nan"))):
            rows=ex.fixture()
            rows[2][key]=bad
            with self.subTest(field=key),self.assertRaises(ValueError):
                ex.analyser(rows, {"dimension":2048,"synthetique":True})

    def test_pid_inaccessible(self):
        rows=ex.fixture()
        for row in rows:
            row["pids"]=None
        self.assertIn("0 présentent",ex.analyser(rows,{"dimension":2048,"synthetique":True})["conclusion"])

    def test_smi_parser(self):
        with patch.object(sonde,"query",side_effect=[[["GPU-a","Tesla T4","580","123","66"]],[["GPU-a","5"],["GPU-b","12"]]]):
            self.assertEqual(sonde.capture()["pids"],[5])

    def test_bounded(self):
        pod = gpu.manifest("lab","host","abc")["spec"]
        self.assertEqual(pod["activeDeadlineSeconds"],240)
        self.assertFalse(pod["automountServiceAccountToken"])
        self.assertEqual(pod["containers"][0]["resources"]["limits"]["nvidia.com/gpu"],"1")

    def test_target_mismatch(self):
        for key in ("namespace","node_uid","ns_uid","context","autorisation"):
            a=args()
            setattr(a,key,"wrong")
            with self.assertRaises(ValueError):
                gpu.guard(Cluster(),a,True)

    def test_replacement(self):
        c=Cluster()
        c.create_namespaced_pod("lab",gpu.manifest("lab","host","abc"))
        with self.assertRaises(ValueError):
            gpu.withdraw(c,args(),"previous","abc")
        self.assertIsNone(c.deleted)

    def test_mock_campaign(self):
        for error in (True,False):
            c=Cluster()
            with tempfile.TemporaryDirectory() as t, patch.object(gpu.lab,"data_dir",return_value=Path(t).resolve()),patch.object(gpu.time,"sleep"):
                if error:
                    c.read_namespaced_pod_log=lambda *a,**kw:"aucune observation"
                    with self.assertRaises(ValueError):
                        gpu.campaign(c,args())
                else:
                    gpu.campaign(c,args())
                    self.assertTrue(list(Path(t).glob("*/rapport.md")))
                self.assertEqual(c.deleted,"test")
                self.assertIn("404",next(Path(t).glob("*/etat.json")).read_text(encoding="utf-8"))
