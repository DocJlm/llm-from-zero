"""Fixed-denominator evaluation and comparison metadata; never imported by inference."""
from collections import Counter,defaultdict
from pathlib import Path
import hashlib,json,math
from reservation_io import read_jsonl
from reservation_score import score_dataset,summarize,group_bootstrap

HERE=Path(__file__).resolve().parent
SOURCES=['reservation_report.py','report_cli.py','reservation_score.py','protocol_contract.py']
def digest(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()
def sealed(path):
    record=json.loads(Path(path).read_text('utf8'))
    encoded=json.dumps(record['payload'],ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False).encode()
    if hashlib.sha256(encoded).hexdigest()!=record['sha256']:raise ValueError('queue manifest digest mismatch')
    return record['payload']
def grouped(rows,field):
    groups=defaultdict(list)
    for row in rows:groups[row[field]].append(row)
    return {key:{'summary':summarize(group),'bootstrap':group_bootstrap(group)} for key,group in sorted(groups.items())}

def paired_report(graded,truth,pairs):
    by={(r['id'],r['instruction_lang']):r for r in graded};truth_by={(r['id'],r['instruction_lang']):r for r in truth}
    used=set();names=set();results=[]
    for pair in pairs:
        if pair['pair_id'] in names:raise ValueError('duplicate intervention pair id')
        names.add(pair['pair_id']);keys=[(pair[arm]['id'],pair[arm]['instruction_lang']) for arm in ['before','after']]
        if len(set(keys))!=2 or used.intersection(keys) or any(k not in by for k in keys):raise ValueError('pair input missing, reused or duplicated')
        used.update(keys);a,b=[by[k] for k in keys];ta,tb=[truth_by[k] for k in keys];field=pair['changed_slot']
        if [k for k in ta['slots'] if ta['slots'][k]!=tb['slots'][k]]!=[field] or ta['semantic_group']!=tb['semantic_group'] or ta['semantic_group']!=pair['semantic_group']:raise ValueError('invalid single-slot intervention truth')
        known=a['semantic_known'] and b['semantic_known'];other=[k for k in ta['slots'] if k!=field]
        results.append({'pair_id':pair['pair_id'],'changed_slot':field,'semantic_group':pair['semantic_group'],
                        'both_parsed':known,'joint_pass':a['joint_pass'] and b['joint_pass'],
                        'changed_slot_correct_both':known and a['slots'][field] and b['slots'][field],
                        'unchanged_slots_correct_both':known and all(a['slots'][k] and b['slots'][k] for k in other),
                        'unchanged_prediction_slots_equal':known and all(a['parsed'][k]==b['parsed'][k] for k in other)})
    if used!=set(by):raise ValueError('intervention file must cover the evaluated input list exactly')
    n=len(results)
    return {'pairs':n,'both_parsed':sum(r['both_parsed'] for r in results),
            'both_joint_rate':sum(r['joint_pass'] for r in results)/n if n else None,
            'changed_slot_correct_both_rate':sum(r['changed_slot_correct_both'] for r in results)/n if n else None,
            'unchanged_slots_correct_both_rate':sum(r['unchanged_slots_correct_both'] for r in results)/n if n else None,
            'unchanged_prediction_slots_equal_rate':sum(r['unchanged_prediction_slots_equal'] for r in results)/n if n else None,
            'bootstrap':group_bootstrap(results),'details':results}

def build_report(input_path,truth_path,response_path,queue_path=None,pairs_path=None):
    inputs=read_jsonl(input_path);truth=read_jsonl(truth_path);responses=read_jsonl(response_path)
    if not inputs:raise ValueError('evaluation requires registered inputs')
    by={}
    for row in responses:
        status=row.get('generation_status','unspecified')
        if status not in {'eos','budget_exhausted','error','unspecified'}:raise ValueError('unknown execution status')
        if status in {'budget_exhausted','error'} and row['response']!='':raise ValueError('unfinished output submitted as completed translation')
        by[(row['id'],row['instruction_lang'])]=row
    graded=score_dataset(inputs,truth,responses)
    for row in graded:
        response=by.get((row['id'],row['instruction_lang']))
        row['execution_status']=('missing' if response is None else 'empty_eos' if response.get('generation_status')=='eos' and not response['response'] else response.get('generation_status','unspecified'))
    metadata=None
    if queue_path:
        manifest=sealed(Path(queue_path)/'manifest.json')
        if manifest['signature']['input_sha256']!=digest(input_path):raise ValueError('report input differs from queue')
        if Path(response_path).resolve()!=(Path(queue_path)/'responses.jsonl').resolve():raise ValueError('report responses must come from selected queue')
        # Verify the merged response file against immutable committed shards, including partial queues.
        shards=sorted((Path(queue_path)/'shards').glob('*.json'));committed=[]
        for p in shards:
            shard=sealed(p)
            if shard['fingerprint']!=manifest['fingerprint']:raise ValueError('shard belongs to another queue')
            committed.extend(shard['responses'])
        if responses!=committed:raise ValueError('responses differ from committed queue records')
        metadata={'queue_signature':manifest['signature'],'queue_fingerprint':manifest['fingerprint'],'model':manifest['model_metadata']}
    report={'summary':summarize(graded),'bootstrap':group_bootstrap(graded),'execution_counts':dict(Counter(r['execution_status'] for r in graded)),
            'by_direction':grouped(graded,'direction'),'by_mode':grouped(graded,'mode'),'by_ood_slice':grouped(graded,'ood_slice'),
            'input_sha256':digest(input_path),'truth_sha256':digest(truth_path),'responses_sha256':digest(response_path),
            'scorer_sources':{name:digest(HERE/name) for name in SOURCES},'metadata':metadata,'pairs':paired_report(graded,truth,read_jsonl(pairs_path)) if pairs_path else None,
            'scope':'fixed registered-input denominator; unknown grammar and operational failures separated','details':graded}
    return report

def aggregate_seeds(reports,expected=(17,29,43)):
    records={};contract=None
    for report in reports:
        meta=report.get('metadata')
        if not meta or not meta['model']:raise ValueError('seed comparison requires model-linked queue metadata')
        if meta['queue_signature'].get('version')!='reservation-queue-1':raise ValueError('use backend report aggregation for backend queues')
        training=meta['model']['training_signature'];seed=training['seed'];signature=meta['queue_signature']
        if seed not in expected or seed in records:raise ValueError('unexpected or duplicate seed')
        candidate={'mode':training['mode'],'steps':training['total_steps'],'training_files':training['files'],
                   'architecture':training['architecture'],'vocabulary':training['vocabulary_sha256'],'diagnostic_teacher':training['diagnostic_teacher'],
                   'training_batch':training['batch_size'],'microbatch':training['microbatch'],'learning_rate':training['learning_rate'],
                   'warmup':training['warmup'],'rollout_tokens':training['rollout_tokens'],'input':report['input_sha256'],'truth':report['truth_sha256'],
                   'decode_tokens':signature['max_new_tokens'],'decode_batch':signature['batch_size'],'scorer_sources':report['scorer_sources']}
        if contract is None:contract=candidate
        elif candidate!=contract:raise ValueError('incomparable seed experiments')
        records[seed]=report['summary']['joint_rate']
    missing=[s for s in expected if s not in records]
    return {'expected_seeds':list(expected),'available':records,'missing':missing,'complete':not missing,
            'mean_joint_rate':math.fsum(records.values())/len(expected) if not missing else None,
            'scope':'no complete-three-seed average until every preregistered seed is present','comparison_contract':contract}
