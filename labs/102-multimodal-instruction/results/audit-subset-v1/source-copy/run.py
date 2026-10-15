"""Exercise the frozen data contract on in-memory mutations, retaining every outcome."""
import argparse
import copy
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import shutil
import sys
import traceback

import PIL

from audit import AuditError, PixelCache, audit_dataset, load_bundle, strict_json

LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[1]
DATA=LAB/'inputs-v1'


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest())


def save(path,value):
    path.write_text(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')


def verify_freeze():
    freeze=strict_json((DATA/'freeze.json').read_text(encoding='utf-8'),'freeze')
    checked=[]
    for expected in freeze['files']+freeze['authoring_files']+[freeze['author_review']]:
        path=(ROOT/expected['path']).resolve()
        if not path.is_relative_to(ROOT) or identity(path)!=expected:
            raise RuntimeError('Frozen input identity changed: '+expected['path'])
        checked.append(expected)
    return dict(freeze=identity(DATA/'freeze.json'),checked_files=checked)


def row_at(bundle,collection,key):
    matches=[r for r in bundle[collection] if r['id']==key]
    if len(matches)!=1:raise ValueError(f'Case selector must resolve once: {collection}/{key}')
    return matches[0]


def replace_asset(record,old,new):
    for message in record['messages']:
        if message['role']=='user':
            for item in message['content']:
                if item['type']=='image' and item['asset_id']==old:item['asset_id']=new
    record['image_order']=[new if value==old else value for value in record['image_order']]


def mutate(bundle,case):
    op=case['operation']
    if op in ['baseline','raw_json','select_preference']:return
    if op in ['set','remove']:
        target=row_at(bundle,case['collection'],case['id_selector'])
        parts=case['path'].split('/')
        for part in parts[:-1]:target=target[int(part)] if isinstance(target,list) else target[part]
        key=int(parts[-1]) if isinstance(target,list) else parts[-1]
        if op=='set':target[key]=copy.deepcopy(case['value'])
        else:del target[key]
    elif op=='append_edge':bundle['relations']['edges'].append(copy.deepcopy(case['value']))
    elif op=='replace_record_asset':
        replace_asset(row_at(bundle,'records',case['id_selector']),case['from'],case['to'])
    elif op=='copy_record':
        row=copy.deepcopy(row_at(bundle,'records',case['id_selector']));row['id']=case['new_id']
        for old,new in case['replace_assets'].items():replace_asset(row,old,new)
        if 'override_final_answer' in case:row['messages'][-1]['content']=case['override_final_answer']
        bundle['records'].append(row)
    elif op=='select_records':
        selected=set(case['ids'])
        bundle['records']=[r for r in bundle['records'] if r['id'] in selected]
        if len(bundle['records'])!=len(selected):raise ValueError('Unknown selected record')
    else:raise ValueError('Unknown mutation operation: '+op)


def compare(actual,expected):
    differences=[]
    for key,value in expected.items():
        # Counts in summary deliberately share names with detail arrays at the top level.
        observed=actual['summary'][key] if key in actual.get('summary',{}) else actual.get(key)
        if observed!=value:differences.append(dict(field=key,expected=value,actual=observed))
    return differences


def compare_hand_reference(actual,reference):
    s=actual['summary']
    counts=dict(sources=s['sources'],image_assets=s['assets'],records=s['records'],
                visual_records=s['distinct_questions_kept'],text_records=s['pure_text_kept'],
                image_occurrences=s['image_occurrences'],assistant_turns=s['assistant_turns'],
                messages_including_system=s['messages_including_system'],connected_components=s['connected_components'],
                graph_nodes_including_text_sources=s['graph_nodes'],
                preference_candidates=s['preferences_accepted']+s['preferences_withheld'],
                directional_preferences=s['preferences_accepted'],needs_review_preferences=s['preferences_withheld'])
    checks=[dict(name='hand_counts',passed=counts==reference['counts'],actual=counts,expected=reference['counts']),
            dict(name='hand_split_counts',passed=s['split_counts']==reference['split_counts'],actual=s['split_counts'],expected=reference['split_counts'])]
    comparison={}
    unknowns=[]
    for record in actual['records']:
        for evidence in record['evidence']:
            if evidence['kind']=='comparison':
                comparison[record['group']]=dict(values=[f['value'] for f in evidence['fields']],**evidence['detail'])
            elif evidence['kind']=='unknown':unknowns.append(evidence['detail'])
    checks.append(dict(name='hand_comparisons',passed=comparison==reference['comparison_references'],actual=comparison,expected=reference['comparison_references']))
    observed_pairs=[u['originals'] for u in unknowns]
    checks.append(dict(name='different_hidden_values_same_observation',
        passed=observed_pairs==reference['unknown_pairs'] and all(u['same_visible_pixels'] and u['hidden_values'][0]!=u['hidden_values'][1] for u in unknowns),
        actual=unknowns,expected_pairs=reference['unknown_pairs']))
    checks.append(dict(name='independent_crop_coordinates',
        passed=all(box==reference['crop_reference']['source_box'] for u in unknowns for box in u['source_boxes']),
        actual=[u['source_boxes'] for u in unknowns],expected=reference['crop_reference']['source_box']))
    byte_pair=reference['duplicate_examples']['byte_equal']
    pixel_pair=reference['duplicate_examples']['pixel_equal_byte_different']
    byte_groups=actual['asset_duplicate_groups']['byte'];pixel_groups=actual['asset_duplicate_groups']['pixel']
    checks.append(dict(name='byte_and_pixel_duplicate_distinction',passed=
        any(set(byte_pair)<=set(g['assets']) and g['same_component'] for g in byte_groups)
        and any(set(pixel_pair)<=set(g['assets']) and g['same_component'] for g in pixel_groups)
        and not any(set(pixel_pair)<=set(g['assets']) for g in byte_groups),
        byte_groups=byte_groups,pixel_groups=pixel_groups))
    return dict(executed=True,passed=all(c['passed'] for c in checks),checks=checks)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',required=True,help='A new directory within this Lab results folder.')
    parser.add_argument('--cases',default='all',help='all or comma-separated frozen case IDs.')
    args=parser.parse_args()
    output=(LAB/args.out).resolve();allowed=(LAB/'results').resolve()
    if not output.is_relative_to(allowed) or output==allowed or output.exists():
        parser.error('--out must name a NEW child directory under this Lab results')
    case_file=LAB/'audit-cases.json'
    case_data=strict_json(case_file.read_text(encoding='utf-8'),'audit-cases')
    cases=case_data['cases'];all_ids=[c['id'] for c in cases]
    requested=all_ids if args.cases=='all' else args.cases.split(',')
    if len(requested)!=len(set(requested)) or not set(requested)<=set(all_ids) or not requested:
        parser.error('Unknown, empty or repeated case IDs')
    selected=[c for c in cases if c['id'] in requested]
    precheck=verify_freeze()
    output.mkdir(parents=True)
    shutil.copytree(DATA,output/'input-copy')
    source_dir=output/'source-copy';source_dir.mkdir()
    for name in ['audit.py','run.py','requirements.txt']:
        shutil.copy2(LAB/name,source_dir/name)
    reference_dir=output/'reference-copy';reference_dir.mkdir()
    for name in ['audit-cases.json','author-reference.json','model-audit-cases.json']:
        shutil.copy2(LAB/name,reference_dir/name)
    save(output/'freeze-check-before.json',precheck)
    base=load_bundle(output/'input-copy');cache=PixelCache();results=[]
    for case in selected:
        changed=copy.deepcopy(base)
        try:
            mutate(changed,case)
            if case['operation']=='raw_json':
                parsed=strict_json(case['text'],case['id'])
                actual=dict(status='accepted',parsed=parsed)
            else:
                actual=audit_dataset(changed,output/'input-copy',cache)
                if case['operation']=='select_preference':
                    actual=next(p for p in actual['preferences'] if p['id']==case['id_selector'])
            differences=compare(actual,case['expected'])
        except AuditError as error:
            actual=dict(status='rejected',code=error.code,where=error.where,details=error.details,trace=error.trace)
            differences=compare(actual,case['expected'])
        except Exception as error:
            actual=dict(status='internal_error',error=repr(error),traceback=traceback.format_exc())
            differences=[dict(field='exception',expected=case['expected'],actual=repr(error))]
        result=dict(id=case['id'],operation=case['operation'],case=case,actual=actual,
                    passed=not differences,differences=differences)
        results.append(result)
        # Append immediately; a later interruption cannot turn unexecuted cases into passes.
        with (output/'case-results.jsonl').open('a',encoding='utf-8') as stream:
            stream.write(json.dumps(result,ensure_ascii=False,allow_nan=False)+'\n')
        print(json.dumps(dict(case=case['id'],passed=result['passed'],status=actual['status'],code=actual.get('code')),ensure_ascii=True),flush=True)
        if case['id']=='A01':save(output/'baseline.json',actual)
    try:
        postcheck=verify_freeze();freeze_unchanged=postcheck==precheck
        save(output/'freeze-check-after.json',postcheck)
    except Exception as error:
        freeze_unchanged=False
        save(output/'freeze-check-after.json',dict(status='failed',error=repr(error)))
    failed=[r['id'] for r in results if not r['passed']]
    baseline=next((r['actual'] for r in results if r['id']=='A01' and r['actual']['status']=='accepted'),None)
    if baseline is not None:
        reference_result=compare_hand_reference(baseline,strict_json((LAB/'author-reference.json').read_text(encoding='utf-8')))
    else:reference_result=dict(executed=False,reason='Accepted baseline case not included.')
    save(output/'baseline-reference.json',reference_result)
    reference_ok=not reference_result['executed'] or reference_result['passed']
    report=dict(created_utc=datetime.now(timezone.utc).isoformat(),
                status='passed' if not failed and freeze_unchanged and reference_ok else 'failed',
                full_matrix=len(selected)==len(cases),requested_ids=requested,executed=len(results),
                passed=len(results)-len(failed),failed_ids=failed,frozen_inputs_unchanged=freeze_unchanged,
                environment=dict(python=platform.python_version(),pillow=PIL.__version__),
                case_definition=identity(case_file),reference_identity=identity(LAB/'author-reference.json'),
                implementation=[identity(LAB/name) for name in ['audit.py','run.py']],
                result_files=[identity(output/name) for name in ['case-results.jsonl','freeze-check-before.json','freeze-check-after.json','baseline-reference.json']],
                hand_reference_result=reference_result,
                unexecuted=dict(model_cases=len(strict_json((LAB/'model-audit-cases.json').read_text(encoding='utf-8'))['cases']),
                                tokenizer=False,model_forward=False,gpu=False,paid_api=False),
                limits='Data fault-injection results only. Author annotations/reviews are trusted frozen input, not automatic visual understanding or independent review.')
    save(output/'report.json',report)
    manifest=dict(created_utc=datetime.now(timezone.utc).isoformat(),files=[identity(p) for p in sorted(output.rglob('*')) if p.is_file()])
    save(output/'manifest.json',manifest)
    print(json.dumps(dict(report=identity(output/'report.json'),executed=len(results),failed=failed,freeze_unchanged=freeze_unchanged)),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    raise SystemExit(main())
