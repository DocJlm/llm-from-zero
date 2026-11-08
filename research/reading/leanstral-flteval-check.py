"""Recount the fixed FLTEval sample and connect each submitted patch to its parent task."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SRC = ROOT/'.references/leanstral-20261108/FLTEval/source'
MANIFEST = ROOT/'research/manifests/leanstral-20261108.json'


def main():
    package = next(r for r in json.loads(MANIFEST.read_bytes())['packages'] if r['repo']=='mistralai/FLTEval')
    for file in package['fixed_files']:
        raw = (SRC/file['path']).read_bytes()
        assert len(raw)==file['bytes'] and sha256(raw).hexdigest()==file['sha256']
    data = [json.loads(l) for l in (SRC/'data/flt_sample/test.jsonl').read_bytes().splitlines()]
    predictions = [json.loads(l) for l in (SRC/'submissions/leanstral_sweagent_sample_0.jsonl').read_bytes().splitlines()]
    pred = {p['instance_id']:p for p in predictions}
    population = {r['instance_id'] for r in data}
    assert len(data)==len(population)==len(pred)==len(predictions) and population==pred.keys()
    scores = json.loads(next((SRC/'evaluation_results').glob('*.json')).read_bytes())
    states = {k:set(scores[k+'_ids']) for k in ('resolved','unresolved','error')}
    assert not states['resolved']&states['unresolved'] and not (states['resolved']|states['unresolved'])&states['error']
    assert set.union(*states.values()) == population == set(scores['submitted_ids'])
    assert set(scores['completed_ids']) == states['resolved']|states['unresolved']
    assert all(len(values)==len(scores[k+'_ids'])==scores[k+'_instances'] for k,values in states.items())
    version_map=json.loads((SRC/'flteval/resources/safeverify/manifest.json').read_bytes())['versions']
    detail = []
    versions = Counter()
    for task in data:
        key = task['instance_id']
        pr = pred[key]
        ver = task['install_config']['lean_version'].removeprefix('v')
        versions[ver]+=1
        assert ver in version_map and pr['submission']['type']=='patch'
        targets = task['FAIL_TO_PASS']
        detail.append({'instance_id':key,'base_commit':task['base_commit'],'lean':ver,
                       'required_entries':len(targets),'distinct_required_entries':len(set(targets)),
                       'preserved_entries':len(task['PASS_TO_PASS']),
                       'patch_bytes':len(pr['submission']['artifact'].encode()),
                       'outcome':next(k for k,v in states.items() if key in v)})
    resolved=len(states['resolved'])
    result={'scope':'Fixed public flt_sample and the bundled sweagent_sample_0 submission. Recount of published verdicts; no containers, model or FLT proofs executed.',
            'revision':package['revision'],'task_count':len(population),'base_commits':len({r['base_commit'] for r in data}),
            'model_field_values':sorted({r['model_name_or_path'] for r in pred.values()}),
            'status_counts':{k:len(v) for k,v in states.items()},'rate_all_percent':100*resolved/len(population),
            'rate_completed_percent':100*resolved/len(scores['completed_ids']),
            'required_entries':sum(r['required_entries'] for r in detail),
            'distinct_required_entries_within_parent':sum(r['distinct_required_entries'] for r in detail),
            'parents_with_repeated_required_names':sum(r['required_entries']!=r['distinct_required_entries'] for r in detail),
            'preserved_entries':sum(r['preserved_entries'] for r in detail),
            'parents_with_preserved_entries':sum(r['preserved_entries']>0 for r in detail),
            'versions':dict(sorted(versions.items())),'example_required':data[0]['FAIL_TO_PASS'],'tasks':detail}
    (HERE/'leanstral-flteval-20261108.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print({k:v for k,v in result.items() if k not in ('tasks','versions','scope')})


if __name__=='__main__':
    main()
