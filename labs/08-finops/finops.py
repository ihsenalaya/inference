"""Modèle de coûts par VM homogène. Pas d'appel Azure, pas de prix implicite."""
import argparse
import json
import math
from pathlib import Path


def quantity(value, name, positive=False, integer=False):
    if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
            or (positive and value == 0) or (integer and type(value) is not int)):
        raise ValueError(f'{name} invalide : {value!r}')
    return value


def ratio(a, b):
    return a / b if b and a is not None else None


def pack(groups, slots):
    """First Fit Decreasing, un groupe indivisible par demande, approximation."""
    free = []
    for group in sorted(groups, reverse=True):
        quantity(group, 'gpu par groupe', True, True)
        if group > slots:
            raise ValueError('Un groupe exige plus de GPU que la VM')
        idx = next((i for i, n in enumerate(free) if n >= group), len(free))
        if idx == len(free):
            free.append(slots)
        free[idx] -= group
    return free


def calculate(d):
    def val(k, *params):
        return quantity(d[k], k, *params)
    slots, nodes = val('gpu_per_vm', True, True), val('vms', True, True)
    hours = val('hours', True)
    vmh, capacity = hours * nodes, hours * slots * nodes
    demand = val('target_good_rps')
    per = val('validated_good_rps_per_gpu', True)
    overhead = val('headroom_fraction')
    if overhead >= 1:
        raise ValueError('La marge doit rester inférieure à 1')
    needed = math.ceil(demand / (per * (1 - overhead)))
    cost = {}
    if d.get('on_demand_usd_h') is not None:
        cost['on_demand'] = vmh * val('on_demand_usd_h')
    if d.get('spot_usd_h') is not None:
        cost['spot_with_replay'] = (vmh + val('lost_vm_hours')) * val('spot_usd_h')
    if d.get('reservation_usd_for_period') is not None:
        cost['reservation_for_period'] = val('reservation_usd_for_period')
    rate = ratio(cost.get('on_demand'), capacity)
    accounts = {}
    total = used = 0
    for ns, row in d['namespaces'].items():
        alloc = quantity(row['allocated_gpu_h'], 'allocated_gpu_h')
        active = quantity(row['active_gpu_h'], 'active_gpu_h')
        if active > alloc:
            raise ValueError('activité > réservation pour ' + ns)
        total += alloc
        used += active
        usd = alloc * rate if rate is not None else None
        entry = dict(allocated_gpu_h=alloc, idle_gpu_h=alloc-active, attributed_usd=usd,
                     active_share=ratio(active, alloc))
        if row['type'] == 'inference':
            n = quantity(row['successes'], 'successes', False, True)
            good = quantity(row['good'], 'good', False, True)
            if good > n:
                raise ValueError('réponses à temps > succès')
            tokens = quantity(row['output_tokens'], 'output_tokens', False, True)
            entry.update(usd_success=ratio(usd, n), usd_good=ratio(usd, good),
                         usd_million_output_tokens=ratio(usd, tokens / 1e6))
            entry['managed_usd'] = None
            if all(d.get('managed_usd_million_' + k) is not None for k in ('input', 'output')):
                inp = quantity(row['input_tokens'], 'input_tokens', False, True)
                entry['managed_usd'] = (inp * val('managed_usd_million_input')
                                        + tokens * val('managed_usd_million_output')) / 1e6
        elif row['type'] == 'training':
            entry['usd_completed_job'] = ratio(usd, quantity(row['completed_jobs'], 'completed_jobs', False, True))
        else:
            raise ValueError('type du namespace inconnu')
        accounts[ns] = entry
    if total > capacity + 1e-9:
        raise ValueError('double comptage des GPU-heures')
    warm_hours = val('prewarm_vm_minutes') / 60
    avoided = val('avoided_late_responses', False, True)
    warm = warm_hours * val('on_demand_usd_h') if 'on_demand' in cost else None
    free = pack(d['concurrent_gpu_groups'], slots)
    return dict(status='PASSED', pricing='provided' if cost else 'NOT TESTED',
                vm_hours=vmh, allocated_fraction=total/capacity, active_fraction=used/capacity,
                unassigned_gpu_h=max(0, capacity-total), unassigned_usd=max(0, capacity-total)*rate if rate is not None else None,
                options_usd=cost, namespaces=accounts, target_gpu=needed,
                target_vms=math.ceil(needed/slots), packing_free_gpu_by_vm=free,
                extra_vms_for_groups=max(0, len(free)-nodes),
                prewarm_usd=warm, break_even_usd_per_avoided_delay=ratio(warm, avoided))


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--config', type=Path, default=Path(__file__).with_name('example.json'))
    p.add_argument('--vm-usd-hour', type=float)
    a = p.parse_args()
    try:
        config = json.loads(a.config.read_text(encoding='utf-8'))
        if a.vm_usd_hour is not None:
            config['on_demand_usd_h'] = a.vm_usd_hour
        print(json.dumps(calculate(config), ensure_ascii=False, indent=2, allow_nan=False))
    except (TypeError, KeyError, ValueError, OSError, AttributeError) as exc:
        p.error(str(exc))
