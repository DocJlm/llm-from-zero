"""Independent exercise arithmetic against saved Lab106 evidence; no lab reruns."""
from collections import Counter, defaultdict
from datetime import datetime, timezone
from fractions import Fraction as Q
import hashlib
import json
import math
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
INPUT = ROOT / 'research/speech-generation-exercises-inputs-v1.json'
OUTPUT = ROOT / 'research/speech-generation-exercises-check-v1.json'


def identity(path):
    b = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(b),
            'sha256': hashlib.sha256(b).hexdigest()}


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def plain(value):
    if isinstance(value, Q):
        return str(value)
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (tuple, list)):
        return [plain(v) for v in value]
    return value


def close(a, b):
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(close(x, y) for x, y in zip(a, b))
    return abs(float(a) - float(b)) <= 1e-12


def report_observations(folder):
    path = ROOT / 'labs/106-speech-generation/results' / folder / 'report.json'
    return {x['id']: x['observed'] for x in json.loads(path.read_text(encoding='utf-8'))['checks']}


def main():
    if sys.flags.optimize or OUTPUT.exists():
        raise ValueError('normal Python and a fresh check receipt are required')
    raw = INPUT.read_bytes()
    require(hashlib.sha256(raw).hexdigest() ==
            '7c5a6cee6d713bbeecca616715ce04f56be995ffd079cb149773fcf0f0f74b68', 'exercise input drift')
    data = json.loads(raw)
    for source in data['sources']:
        require(identity(ROOT / source['path']) == source, 'saved source changed')
    a1 = report_observations('condition-duration-v1')
    a2 = report_observations('codec-schedule-v1')
    b = report_observations('playback-events-v1')
    c = report_observations('quality-coverage-v1')
    checks = []

    def record(name, observed, match):
        require(match, name)
        checks.append({'name': name, 'passed': True, 'observed': plain(observed)})

    q = data['Q1']
    targets, weights = q['targets'], list(map(Q, q['weights']))

    def mse(pred, target):
        return sum((Q(x) - y) ** 2 for x, y in zip(pred, target)) / len(target)

    mean = [sum(w * t[d] for w, t in zip(weights, targets)) for d in range(2)]
    loss_mean = sum(w * mse(mean, t) for w, t in zip(weights, targets))
    loss_fixed = sum(w * mse(targets[0], t) for w, t in zip(weights, targets))
    independent_draw = sum(wx * wy * mse(x, y) for wx, x in zip(weights, targets)
                           for wy, y in zip(weights, targets))
    record('Q1_squared_error', {'mean': mean, 'mean_loss': loss_mean, 'fixed_loss': loss_fixed,
                               'independent_correct_distribution_loss': independent_draw},
           loss_mean == 1 and loss_fixed == independent_draw == 2
           and close(loss_mean, a1['G01']['mean_case']['weighted_loss'])
           and close(loss_fixed, a1['G01']['fixed_first_target_case']['weighted_loss']))
    sigma = float(Q(q['gaussian_std']))
    density = [sum(float(w) * math.exp(-0.5 * ((x - mu) / sigma) ** 2)
                   / (sigma * math.sqrt(2 * math.pi))
                   for w, mu in zip(weights, q['gaussian_means'])) for x in [0, 1]]
    record('Q1_density_comparison', density,
           density[1] > density[0] and close(density, a1['G02']['direct_density'][:2]))

    q = data['Q2']
    h, durations = q['features'], q['durations']
    frame_ids = [i for i, count in enumerate(durations) for _ in range(count)]
    expanded = [h[i] for i in frame_ids]
    repeat = [[int(i == j) for j in range(len(h))] for i in frame_ids]
    squared = sum(x*x for row in expanded for x in row)
    denominator = len(expanded) * len(h[0])
    gradient = [[Q(2 * durations[i] * x, denominator) for x in row] for i, row in enumerate(h)]
    record('Q2_expansion_and_gradient', {'R': repeat, 'expanded': expanded, 'frame_ids': frame_ids,
                                       'loss': Q(squared, denominator), 'gradient': gradient},
           repeat == a1['G03']['repeat_matrix'] and expanded == a1['G03']['expanded']
           and frame_ids == a1['G03']['frame_ids'] and close(gradient, a1['G05']['torch_gradient']))
    second = [row for row, n in zip(q['second_features'], q['second_durations']) for _ in range(n)]
    squared2 = sum(x*x for row in second for x in row)
    denominator2 = len(second) * 2
    micro = Q(squared+squared2, denominator+denominator2)
    macro = (Q(squared, denominator)+Q(squared2, denominator2))/2
    wrong = Q(squared+squared2, 2*q['storage_frames']*2)
    record('Q2_three_denominators', {'micro': micro, 'macro': macro, 'wrong_storage': wrong,
                                   'padding_elements': 2*q['storage_frames']*2-denominator-denominator2},
           micro == Q(23,18) and macro == Q(5,4) and wrong == Q(23,32)
           and close([micro,macro,wrong],[a1['G06']['loss'],a1['G06']['macro_nonempty'],a1['G06']['masked_numerator_over_storage']]))

    q = data['Q3'];increment = Q(q['increment'])
    teacher_in = [q['initial'], *q['targets'][:-1]]
    teacher = [Q(x)+increment for x in teacher_in]
    generated, current = [], Q(q['initial'])
    for _ in q['targets']:
        current += increment
        generated.append(current)
    teacher_loss, free_loss = mse(teacher,q['targets']), mse(generated,q['targets'])
    stop = next(i for i,p in enumerate(map(Q,q['stop_probabilities'])) if p > Q(1,2))
    record('Q3_history_and_stop', {'teacher_inputs':teacher_in,'teacher_outputs':teacher,'free_outputs':generated,
                                 'teacher_mse':teacher_loss,'free_mse':free_loss,'stop_index':stop,'consumed':stop+1},
           teacher_loss==Q(1,25) and free_loss==Q(14,75) and stop==2
           and close(teacher,a1['G10']['teacher_forcing']['outputs'])
           and close(generated,a1['G10']['free_running']['outputs'])
           and close([teacher_loss,free_loss],[a1['G10']['teacher_forcing']['mse'],a1['G10']['free_running']['mse']]))

    q = data['Q4'];table=q['table'];t,k=len(table),len(table[0]);schedules={}
    for pattern,delay in q['delays'].items():
        cells=sorted((i+delay[j],j,i,value) for i,row in enumerate(table) for j,value in enumerate(row))
        grid=[[None]*k for _ in range(t+max(delay))]
        for row,col,original,value in cells:grid[row][col]=value
        target=next((row,col) for row,col,original,value in cells if [original,col]==q['target'])
        history=[[original,col] for row,col,original,value in cells if (row,col)<target]
        missing=sorted([[original,col] for row,col,original,value in cells if row>=t])
        ready=[(i+max(delay)+1)*q['nominal_row_ms'] for i in range(t)]
        schedules[pattern]={'grid':grid,'valid':len(cells),'stored':len(grid)*k,'history':history,
                            'missing_after_T':missing,'nominal_ready_ms':ready}
        old=a2[{'plain':'H02','one':'H03','ramp':'H04'}[pattern]]['schedule']
        old_history=next(x['history'] for x in a2['H05']['histories'] if x['pattern']==pattern)
        record('Q4_'+pattern,schedules[pattern],grid==old['grid'] and ready==old['nominal_ready_ms']
               and history==old_history and (pattern=='plain' or missing==a2[{'one':'H03','ramp':'H04'}[pattern]]['missing_after_T']))
    rate=q['rate_example'];frames=Q(rate['seconds'])*Q(rate['frames_per_second']);ids=frames*rate['codebooks']
    bits=ids*(rate['vocabulary'].bit_length()-1)
    record('Q4_nominal_rate',{'frames':frames,'ids':ids,'bits':bits,'bytes':bits/8,'bits_per_second':bits/rate['seconds']},
           frames==125 and ids==1000 and bits==11000 and bits/8==1375)

    scenarios={x['id']:x for x in data['Q5']['scenarios']}
    saved={s['id']:s['actual'] for item in b.values() if 'scenarios' in item for s in item['scenarios']}
    for pid in ['P01','P02','P03']:
        item=scenarios[pid];config=item['config'];sr=Q(config['sample_rate'],1000);quantum=config['quantum_ms']
        unique={};duplicates=0
        for event in item['events']:
            if event['kind']!='pcm':continue
            key=(event['generation'],event['seq'])
            if key in unique:
                duplicates+=1
            else:unique[key]=event
        chunks=sorted(unique.values(),key=lambda x:x['seq'])
        available=0;prefix=[]
        for chunk in chunks:
            prefix.append(chunk['at_ms']);available+=chunk['end_sample']-chunk['start_sample']
            if available>=config['prefill_samples']:break
        start=math.ceil(max(prefix)/quantum)*quantum;now=start;intervals=[]
        for chunk in chunks:
            begin=max(now,math.ceil(chunk['at_ms']/quantum)*quantum)
            end=begin+Q(chunk['end_sample']-chunk['start_sample'],sr)
            intervals.append((begin,end));now=end
        stall=sum(intervals[i][0]-intervals[i-1][1] for i in range(1,len(intervals)))
        record('Q5_'+pid,{'first':start,'last':now,'stall':stall,'duplicates':duplicates,'chunk_playback':intervals},
               close([start,now,stall,duplicates],[saved[pid][0]['first_valid_start_ms'],saved[pid][0]['last_valid_end_ms'],
                                                 saved[pid][0]['closed_stall_ms'],saved[pid][0]['duplicate_events']]))
    item=scenarios['P01'];ref=item['reference'][0];duration=Q(ref['planned_samples'],24)
    production=sum(end-start for start,end in ref['producer_intervals_ms'])
    ready=max(e['at_ms'] for e in item['events'] if e['kind']=='pcm')
    record('Q5_production_vs_ready',{'content_ms':duration,'production_ms':production,
                                    'compute_RTF':Q(production,duration),'all_ready_ratio':Q(ready,duration)},
           Q(production,duration)==Q(1,4) and Q(ready,duration)==Q(7,8)
           and close([Q(production,duration),Q(ready,duration)],[b['B01']['metrics']['compute_RTF'],b['B01']['metrics']['all_PCM_ready_ratio']]))
    events=scenarios['P05']['events'];cancel=next(e['at_ms'] for e in events if e['kind']=='cancel')
    first=min(e['at_ms'] for e in events if e['kind']=='pcm' and e['generation']==0)
    device_end=math.ceil(cancel/20)*20;before=(cancel-first)*24;residual=(device_end-cancel)*24
    accepted=sum(e['end_sample']-e['start_sample'] for e in events if e['kind']=='pcm' and e['generation']==0 and e['at_ms']<cancel)
    discarded=accepted-before-residual
    late=[e for e in events if e['kind'] in ['pcm','close'] and e['generation']==0 and e['at_ms']>=cancel]
    new_request=next(e['at_ms'] for e in events if e['kind']=='request' and e['generation']==1)
    new_first=next(e['at_ms'] for e in events if e['kind']=='pcm' and e['generation']==1)
    old,new=saved['P05']
    record('Q5_cancel_identity',{'before':before,'residual':residual,'discarded':discarded,'planned_not_accepted':7680-accepted,
                                 'stale_events':len(late),'new_ttfa':new_first-new_request},
           [before,residual,discarded,len(late),new_first-new_request]==[old['played_before_cancel_samples'],old['residual_after_cancel_samples'],old['discarded_application_samples'],old['stale_events'],new['ttfa_ms']]
           and before+residual+discarded+7680-accepted==7680)

    q=data['Q6'];materials={x['id']:x for x in q['materials']};runs={(x['material_id'],x['system'],x['attempt']):x for x in q['runs']}
    slots=[(mid,system) for mid,m in materials.items() if m['task']=='tts' for system in q['systems']]
    primary=sum(runs.get((*key,1),{}).get('status')=='complete' for key in slots)
    retry=sum(any(runs.get((*key,n),{}).get('status')=='complete' for n in [1,2]) for key in slots)
    record('Q6_coverage',{'planned':len(slots),'first_complete':primary,'policy_complete':retry,
                          'first_ratio':Q(primary,len(slots)),'policy_ratio':Q(retry,len(slots))},
           len(slots)==c['C02']['planned'] and primary==c['C02']['complete'] and retry==c['C03']['complete'])
    plans={x['slot_id']:x for x in q['rating_plan']};scores=defaultdict(list);per_item=defaultdict(lambda:defaultdict(list));paired={}
    for rating in q['ratings']:
        slot=plans[rating['slot_id']];score=rating['score'];system=slot['system'];mid=slot['material_id']
        scores[system].append(score);per_item[system][mid].append(score)
        key=(mid,slot['listener_id'],slot['question_id'],slot['attempt'])
        paired.setdefault(key,{})[system]=score
    means={system:{'row':Q(sum(values),len(values)),
                   'item':sum(Q(sum(v),len(v)) for v in per_item[system].values())/len(per_item[system])}
           for system,values in scores.items()}
    record('Q6_weighting',means,all(str(means[s]['row'])==c['C04'][s]['row_mean']
                                   and str(means[s]['item'])==c['C04'][s]['item_mean'] for s in ['A','B']))
    pairs=[(key,value['B']-value['A']) for key,value in sorted(paired.items()) if set(value)=={'A','B'}]
    by_material=defaultdict(list)
    for key,diff in pairs:by_material[key[0]].append(diff)
    pair_mean=Q(sum(d for _,d in pairs),len(pairs))
    item_mean=sum(Q(sum(v),len(v)) for v in by_material.values())/len(by_material)
    record('Q6_pairing',{'pairs':pairs,'pair_mean':pair_mean,'item_mean':item_mean},
           [v for _,v in pairs]==c['C05']['differences'] and str(pair_mean)==c['C05']['pair_mean']
           and str(item_mean)==c['C05']['item_mean'])
    bounds={}
    for system in ['A','B']:
        count=sum(slot['system']==system for slot in plans.values());missing=count-len(scores[system]);total=sum(scores[system])
        bounds[system]=[Q(total+missing,count),Q(total+5*missing,count)]
    difference=[bounds['B'][0]-bounds['A'][1],bounds['B'][1]-bounds['A'][0]]
    record('Q6_missing_bounds',{'systems':bounds,'B_minus_A':difference},
           all(list(map(str,bounds[s]))==c['C06']['per_system'][s]['bounds'] for s in ['A','B'])
           and list(map(str,difference))==c['C06']['difference_B_minus_A_bounds'])
    audible=sorted(x['ttfa_ms'] for x in q['latency_cases'] if x['ttfa_ms'] is not None)
    complete=sorted(x['ttfa_ms'] for x in q['latency_cases'] if x['status']=='complete')
    quantiles=lambda xs:[xs[math.ceil(frac*len(xs))-1] for frac in [Q(1,2),Q(19,20)]]
    record('Q6_first_audio',{'values':audible,'coverage':Q(len(audible),len(q['latency_cases'])),
                             'all_quantiles':quantiles(audible),'complete_quantiles':quantiles(complete)},
           quantiles(audible)==[c['C09']['all_audible_p50_ms'],c['C09']['all_audible_p95_ms']]
           and quantiles(complete)==[c['C09']['complete_p50_ms'],c['C09']['complete_p95_ms']])
    result={'scope':'Independent finite arithmetic and read-only comparisons to saved author Lab106 reports; no simulation rerun, model, audio or listener execution',
            'created_at':datetime.now(timezone.utc).isoformat(),'input':identity(INPUT),'checker':identity(Path(__file__)),
            'verified_source_identities':data['sources'],'checks':checks,'passed':True,'count':len(checks)}
    OUTPUT.write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(checks),'receipt':identity(OUTPUT)},ensure_ascii=False))


if __name__=='__main__':
    main()
