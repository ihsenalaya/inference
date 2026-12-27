"""Contrats transverses. Les tests de matériel ne s'exécutent pas dans cette suite."""
import importlib.util
import json
from pathlib import Path
import re
import shutil
import unittest

import yaml


DIR = Path(__file__).resolve().parent


def module(path):
    spec = importlib.util.spec_from_file_location(Path(path).stem, DIR / path)
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


signals = module('01-observability/signals.py')
replay = module('06-inference/replay.py')
render = module('06-inference/render.py')
transfer = module('06-inference/transfer.py')
drills = module('07-interview/drills.py')
finops = module('08-finops/finops.py')


class Parcours(unittest.TestCase):
    def test_inventaire(self):
        node = {'metadata': {'name': 'n1', 'labels': {'nvidia.com/gpu.sharing-strategy': 'time-slicing'}},
                'spec': {'unschedulable': True}, 'status': {'allocatable': {'nvidia.com/gpu': '4'}}}
        report = module('preflight.py').inspect_nodes({'items': [node]})[0]
        self.assertEqual(report['sharing'], 'time-slicing')
        self.assertFalse(report['ready'])
        self.assertTrue(report['cordon'])

    def test_monitoring(self):
        raw = signals.ARCHIVE.read_text(encoding='utf-8')
        cards = signals.read(raw + '\n' + raw)
        self.assertEqual(len(cards), 1)
        self.assertEqual(cards[0]['metrics']['pcie_rx_Bps'], 17868091)
        self.assertIn('nvlink_tx_Bps', cards[0]['absent'])
        self.assertEqual(len(signals.rule(cards)['spec']['groups'][0]['rules']), 1)
        for temp in ['NaN', '9223372036854775792', '-1']:
            with self.assertRaises(ValueError):
                signals.rule(signals.read('DCGM_FI_DEV_GPU_TEMP{hostname="h",gpu="0",UUID="u"} ' + temp))

    def test_no_second_derivative(self):
        base = DIR.parent / 'gitops'
        fields = yaml.safe_load((base / 'platform/gpu-operator/values.yaml').read_text(encoding='utf-8'))
        for direction in ('RX', 'TX'):
            self.assertIn(f'PCIE_{direction}_BYTES, gauge', fields['dcgmExporter']['config']['data'])
        for path in (base / 'observability/config/dashboards/Lab').glob('*.json'):
            self.assertNotRegex(path.read_text(encoding='utf-8'), r'rate\(DCGM_FI_PROF_(?:PCIE|NVLINK)_\w+_BYTES\[')

    def test_rejeu(self):
        series = [replay.summarize(replay.ROOT / 'results' / (replay.PREFIX + level))
                  for level in ('0.5', '1.5', '2.5')]
        self.assertEqual([x['good'] for x in series], [90, 212, 33])
        self.assertEqual([x['sent'] for x in series], [90, 270, 450])
        self.assertIsNone(series[-1]['usd_per_million_output_tokens'])
        self.assertEqual([x['server']['fb_used_mib'] for x in series], [12835.5, 13171.5, 13190])
        self.assertEqual(series[-1]['server']['trace_mean'], 31.875)
        self.assertEqual(series[-1]['server']['waiting'], 38.125)
        self.assertFalse(series[-1]['server']['trace_agrees'])
        self.assertGreater(series[-1]['latency_s']['itl']['p95'], 1.7)
        self.assertLess(series[-1]['goodput_rps'], series[1]['goodput_rps'])

    def test_topologie(self):
        for profile in ('tp', 'pp'):
            with self.assertRaises(ValueError):
                render.render(profile, 'two-hosts')
        with self.assertRaises(ValueError):
            render.render('dp', 'single')
        self.assertEqual(transfer.estimate(1024, 28, 4, 128, 2, 10, 0)['kv_bytes'], 58720256)
        with self.assertRaises(ValueError):
            transfer.estimate(1024, 28, 4, 128, 2, 0, 0)

    @unittest.skipUnless(shutil.which('helm'), 'Helm requis')
    def test_profils(self):
        for p in render.PROFILES:
            with self.subTest(p=p):
                all_docs = list(yaml.safe_load_all(render.render(p, 'two-local' if p in ('tp','pp') else 'two-hosts')))
                self.assertEqual(len(all_docs), 2 if p == 'quant-ab' else 1)
                spec = all_docs[0]['spec']
                pod = spec['template']['containers'][0]
                self.assertEqual(str(pod['resources']['limits']['nvidia.com/gpu']), '2' if p in ('tp','pp') else '1')
                if p in ('dp', 'load-only'):
                    self.assertEqual(spec['replicas'], 2)
                if p == 'keda':
                    self.assertEqual(spec['scaling']['maxReplicas'], 2)
                if p == 'no-prefix':
                    self.assertIn('--no-enable-prefix-caching', pod['args'])

    def test_14_incidents(self):
        for n in range(1, 15):
            with self.subTest(q=n):
                question, answer = drills.card(n)
                self.assertIn('Architecture et prérequis', question)
                for key in ('Première mesure', 'Diagnostic et cause', 'Correction et validation',
                            'Retour arrière', 'Prévention', 'Réponse orale possible', 'bash'):
                    self.assertIn(key, answer)
                self.assertFalse(drills.observe(n)[1])
                self.assertTrue(drills.observe(n, True)[1])

    def test_service_local(self):
        self.assertEqual(module('07-interview/failover.py').experiment(),
                         [(200, 'A'), (200, 'B'), (503, 'aucune origine prête'), (200, 'A')])

    def test_prix(self):
        d = json.loads((DIR/'08-finops/example.json').read_text())
        self.assertIsNone(finops.calculate(d)['prewarm_usd'])
        # Unités arbitraires de tests, sans rapport avec un prix Azure.
        calc = finops.calculate(dict(d, on_demand_usd_h=1, spot_usd_h=0.5, reservation_usd_for_period=3,
                                     managed_usd_million_input=1, managed_usd_million_output=2))
        self.assertEqual(calc['options_usd']['spot_with_replay'], 2.125)
        self.assertEqual(calc['target_vms'], 2)
        self.assertEqual(calc['extra_vms_for_groups'], 1)
        self.assertEqual(sum(r['attributed_usd'] for r in calc['namespaces'].values()) + calc['unassigned_usd'], 4)
        self.assertEqual(calc['namespaces']['training']['usd_completed_job'], .5)
        self.assertAlmostEqual(calc['namespaces']['chat']['managed_usd'], .192)
        for key in ('managed_usd_million_input', 'managed_usd_million_output'):
            partial = finops.calculate(dict(d, **{key: 1}))
            self.assertIsNone(partial['namespaces']['chat']['managed_usd'])
        self.assertAlmostEqual(calc['break_even_usd_per_avoided_delay'], 1/120)
        for change in (dict(vms=0), dict(vms=1), dict(headroom_fraction=1),
                       dict(concurrent_gpu_groups=[2]), dict(spot_usd_h=-1), dict(spot_usd_h=float('nan'))):
            with self.assertRaises(ValueError):
                finops.calculate(dict(d, **change))

    def test_guides(self):
        guides = sorted(DIR.glob('[0-9][0-9]-*/README.md'))
        self.assertEqual(len(guides), 10)
        for i, guide in enumerate(guides, 1):
            with self.subTest(guide=guide.name, lab=i):
                content = guide.read_text(encoding='utf-8')
                self.assertEqual(re.findall(r'^## (\d+)\.', content, re.M), [str(n) for n in range(1, 17)])
                self.assertIn('```mermaid', content)
                self.assertIn('https://', content)
