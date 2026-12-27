"""Incidents sur données pédagogiques. Aucune commande externe ni injection réelle."""
import argparse
import json
from pathlib import Path
import random


def observe(q, fixed=False):
    """Les deux états sont des jeux de paramètres, pas des mesures de production."""
    def variant(before, after):
        return after if fixed else before

    if q == 1:
        pending, match, maximum, current = 1, variant(False, True), 2, 1
        slots = min(pending, maximum-current) if match else 0
        return {'pending': pending, 'pool_can_fit': match, 'nodes_possible': slots}, slots == pending
    if q == 2:
        batch, accum, world = variant(16, 8), variant(1, 2), 2
        # Unités pédagogiques : borne d'activation, aucun cudaMalloc.
        peak = 8 + batch * 0.6
        ranks = [120, 115]
        step = min(ranks) // 10 * 10
        return {'peak_GiB_est': peak, 'budget_GiB': 15, 'rank_steps': ranks, 'save_every': 10, 'last_common_step': step,
                'global_batch': batch * world * accum}, peak <= 15 and batch * world * accum == 32
    if q == 3:
        taint = ('sku', 'gpu', 'NoSchedule')
        toleration = ('sku', variant('cuda', 'gpu'), 'NoSchedule')
        return {'taint': taint, 'toleration_equal': toleration, 'free_devices': 1}, taint == toleration
    if q == 4:
        ready, drain, demand = variant(1, 2), 1, 8
        remaining = max(0, ready-drain) * 10
        return {'ready': ready, 'demand_rps': demand, 'good_rps_after_drain': remaining}, remaining >= demand
    if q == 5:
        # Intervalle décision KEDA -> prêt de la séance historique. Pic et avance fictifs.
        lead, burst, ready = variant(0, 480), 240, 411
        late = max(0, ready-lead)
        return {'lead_s': lead, 'ready_offset_s': ready-lead, 'burst_s': burst,
                'covered_s': max(0, burst-late)}, late == 0
    if q == 6:
        expected = {'A', 'B'}
        kube = variant({'A'}, expected)
        dcgm = variant({'A'}, expected)
        return {'planned': sorted(expected), 'kube': sorted(kube), 'dcgm': sorted(dcgm),
                'up': 1, 'missing': sorted(expected - (dcgm & kube))}, expected == kube == dcgm
    if q == 7:
        pod, samples = 'chat-b', {'chat-a': (0, 0), 'chat-b': variant((0, 0), (43, 92))}
        deltas = {'train-a': (82, 0), **samples}
        util, tokens = deltas[pod]
        return {'target': pod, 'reserved': 1, 'queue': 5, 'activity_pct_and_tokens_delta': deltas}, util > 0 and tokens > 0
    if q == 8:
        # Horloges relatives dans le simulateur seulement.
        arrival = [40, variant(870, 60)]
        wait = max(arrival)-min(arrival)
        return {'arrival_ms': arrival, 'collective': 21, 'arrival_deadline_ms': 500, 'waiting_ms': wait}, wait < 500
    if q == 9:
        data, compute = variant(180, 18), 45
        return {'read_ms': data, 'compute_ms': compute, 'sequential_steps_s': round(1000/(data+compute), 2)}, data < compute
    if q == 10:
        blocks = variant([32, 32, 32], [64, 32])
        return {'free_blocks_MiB': blocks, 'total_free_MiB': sum(blocks), 'request_MiB': 64}, max(blocks) >= 64
    if q == 11:
        samples = variant([1, 2, 3, 4], [1, 1, 1, 1])
        return {'reserved_each_hour': samples, 'required': 1, 'unexplained_gpu_h': sum(samples)-4}, max(samples) <= 1
    if q == 12:
        runs = variant([90, 150, None, 130], [90, 100, 120, 110])
        good = sum(x is not None and x <= 120 for x in runs)
        return {'minutes_to_valid_checkpoint': runs, 'good': good, 'submitted': len(runs),
                'target': 0.75}, good/len(runs) >= 0.75
    if q == 13:
        # Critères d'admission plus stricts que la seule santé HTTP.
        origins = [('A', False, True, 10), ('B', True, variant(False, True), 10)]
        chosen = next((name for name, healthy, loaded, rps in origins if healthy and loaded and rps >= 8), None)
        return {'origins_name_http_model_capacity': origins, 'stable_host': 'chat.example.invalid',
                'policy_choice': chosen}, chosen == 'B'
    if q == 14:
        # Pas de prix commercial. Le résultat est exprimé en fraction du tarif VM horaire.
        lead, avoided = 8, variant(0, 16)
        cost_units = lead/60
        return {'vm_minutes': lead, 'avoided_late': avoided,
                'hourly_price_fraction_per_avoided': cost_units/avoided if avoided else None}, avoided > 0
    raise ValueError(q)


NAMES = {
    1: {'pending': 'Pods en attente',
        'pool_can_fit': 'Nœud compatible (pool_can_fit)',
        'nodes_possible': 'Nœuds ajoutables'},
    2: {'peak_GiB_est': 'Pic estimé en Gio',
        'budget_GiB': 'Budget en Gio',
        'rank_steps': 'Pas atteint par rang',
        'save_every': 'Intervalle entre sauvegardes',
        'last_common_step': 'Dernier pas commun possible',
        'global_batch': 'Batch global'},
    3: {'taint': 'Taint du nœud',
        'toleration_equal': 'Tolérance du pod (Equal)',
        'free_devices': 'Cartes libres'},
    4: {'ready': 'Copies prêtes',
        'demand_rps': 'Demandes par seconde',
        'good_rps_after_drain': 'Réponses utiles/s après retrait'},
    5: {'lead_s': 'Avance sur le pic, en s',
        'ready_offset_s': 'Copie prête par rapport au début, en s',
        'burst_s': 'Durée du pic, en s',
        'covered_s': 'Durée couverte, en s'},
    6: {'planned': 'Nœuds attendus',
        'kube': 'Inventaire Kubernetes',
        'dcgm': 'Inventaire DCGM',
        'up': 'Cible visible (up)',
        'missing': 'Nœuds manquants'},
    7: {'target': 'Pod visé',
        'reserved': 'GPU réservés',
        'queue': 'Questions en attente',
        'activity_pct_and_tokens_delta': 'Par pod, activité (%) et nouveaux tokens'},
    8: {'arrival_ms': 'Arrivées par rang, en ms',
        'collective': 'N° de la collective',
        'arrival_deadline_ms': 'Écart maximal, en ms',
        'waiting_ms': 'Attente, en ms'},
    9: {'read_ms': 'Lecture, en ms',
        'compute_ms': 'Calcul, en ms',
        'sequential_steps_s': 'Pas par seconde sans recouvrement'},
    10: {'free_blocks_MiB': 'Blocs libres, en Mio',
        'total_free_MiB': 'Total libre, en Mio',
        'request_MiB': 'Allocation demandée, en Mio'},
    11: {'reserved_each_hour': 'GPU réservés à chaque heure',
        'required': 'GPU nécessaires',
        'unexplained_gpu_h': 'GPU-heures inexpliquées'},
    12: {'minutes_to_valid_checkpoint': 'Minutes avant une sauvegarde valide',
        'good': 'Jobs dans les délais',
        'submitted': 'Jobs soumis',
        'target': 'Fraction cible'},
    13: {'origins_name_http_model_capacity': 'Région, HTTP sain, modèle prêt, capacité/s',
        'stable_host': 'Adresse stable',
        'policy_choice': 'Origine retenue'},
    14: {'vm_minutes': 'Minutes de VM en plus',
        'avoided_late': 'Retards évités',
        'hourly_price_fraction_per_avoided': 'Part du tarif horaire par retard évité'},
}


def display(q, fixed=False):
    return {NAMES[q][key]: value for key, value in observe(q, fixed)[0].items()}


def card(q):
    text = Path(__file__).with_name('CASES.md').read_text(encoding='utf-8')
    return text.split(f'## Q{q:02d} ', 1)[1].split('\n## ', 1)[0].split('<details>')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('case', nargs='?', default='random', choices=['random'] + list(map(str, range(1, 15))))
    p.add_argument('--answer', action='store_true', help='Afficher la seconde observation et la correction')
    a = p.parse_args()
    q = random.randint(1, 14) if a.case == 'random' else int(a.case)
    question, answer = card(q)
    print(f'Q{q:02d} {question.strip()}\n\nObservation simulée')
    print(json.dumps(display(q), indent=2, ensure_ascii=False))
    if a.answer:
        print('\nContre-épreuve simulée')
        print(json.dumps(display(q, True), indent=2, ensure_ascii=False))
        print(answer.split('</summary>')[1].split('</details>')[0].strip())
    else:
        print(f'\nRépondez en 90 secondes puis lancez make answer Q={q}')
