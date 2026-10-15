"""Execute predeclared authored counterexamples, save actual evidence, no model."""
from copy import deepcopy
from pathlib import Path
import argparse
import json
import platform
import subprocess
import sys
import traceback

from authored_fixtures import cases, make_fixture
from evidence_eval import (HERE, ROOT, ContractError, fresh_output, identity,
    load_materials, parse_answer, payload_digest, project_request, score_packages,
    strict_json, write_json)


def expect_rejection(function):
    try:
        function()
    except ContractError as exc:
        return str(exc)
    raise AssertionError('Expected ContractError, but input was accepted')


def projection_case(name, materials):
    rows = {r['id']:r for r in materials['rows']}
    assets, directory = materials['assets'], materials['root']
    def public(key):
        return {k:rows[key][k] for k in ('question','image_order')}
    def payload(key):
        return project_request(public(key),assets,directory)
    if name=='ordinary':
        value = payload('S01-Q1-base')
        assert set(value)=={'text','images'} and len(value['images'])==1
        assert not value['images'][0].info and not getattr(value['images'][0],'filename','')
        assert value['text']==rows['S01-Q1-base']['question']
        expected = next(x for x in materials['registry'] if x['id']=='S01-Q1-base')
        assert payload_digest(value)==expected['request_sha256']
        return dict(model_keys=list(value),image_info=value['images'][0].info,request_sha256=payload_digest(value))
    if name=='no_image':
        value = payload('S04-Q1-no_image')
        assert value['images']==[]
        return dict(images=0,request_sha256=payload_digest(value))
    if name=='byte_alias':
        a,b = payload('S01-Q1-base'),payload('S01-Q1-bytes')
        assert payload_digest(a)==payload_digest(b) and b['images'][0].info=={}
        return dict(equal_request_digest=payload_digest(a))
    if name=='swap':
        a,b = payload('S06-Q1-base'),payload('S06-Q1-change')
        assert payload_digest(a)!=payload_digest(b)
        assert a['images'][0].tobytes()==b['images'][1].tobytes() and a['images'][1].tobytes()==b['images'][0].tobytes()
        return dict(base=payload_digest(a),swapped=payload_digest(b))
    if name=='duplicate':
        value = payload('S06-Q1-repeat');a,b = value['images']
        assert a is not b and a.tobytes()==b.tobytes()
        return dict(occurrences=2,independent_image_objects=True)
    value = public('S01-Q1-base')
    changed_assets = deepcopy(assets)
    if name=='extra_gold': value['gold']='yes'
    elif name=='hidden_asset': value['image_order']=['S01-witness']
    elif name=='question_type': value['question']=None
    elif name=='outside_path': changed_assets['S01-base']['path']='../author-spec-v1.json'
    elif name=='wrong_pixel_hash': changed_assets['S01-base']['decoded_rgb_sha256']='0'*64
    elif name=='unknown_asset': value['image_order']=['NO_SUCH_ASSET']
    else: raise AssertionError(name)
    return dict(rejection=expect_rejection(lambda:project_request(value,changed_assets,directory)))


def invalid_package(mutation, materials):
    if mutation=='duplicate_json_key':
        return expect_rejection(lambda:strict_json('{"a":1,"a":2}'))
    if mutation=='nonfinite_json':
        return [expect_rejection(lambda text=text:strict_json(text)) for text in ('{"a":NaN}','{"a":1e999}')]
    if mutation=='wrong_root_type':
        return expect_rejection(lambda:score_packages([[]],materials))
    shard_mutations = {'different_run_headers','wrong_shard_assignment','duplicate_shard','missing_shard','shard_count_mismatch'}
    packages = make_fixture('oracle',materials,shards=3 if mutation in shard_mutations else 1)
    p = packages[0];row = p['predictions'][0]
    if mutation=='duplicate_id': p['predictions'].append(deepcopy(row))
    elif mutation=='unknown_id': row['id']='unknown-id'
    elif mutation=='wrong_request_hash': row['request_sha256']='0'*64
    elif mutation=='wrong_material': p['header']['material_sha256']='0'*64
    elif mutation=='wrong_protocol': p['header']['protocol_sha256']='0'*64
    elif mutation=='wrong_registry': p['header']['registry_sha256']='0'*64
    elif mutation=='different_run_headers': packages[1]['header']['run_id']='different-run'
    elif mutation=='extra_record_field': row['gold']='yes'
    elif mutation=='bool_attempt': row['attempt']=True
    elif mutation=='attempt_two': row['attempt']=2
    elif mutation=='ok_bad_finish': row['finish_reason']='length'
    elif mutation=='length_bad_finish': row['status']='length';row['finish_reason']='stop'
    elif mutation=='error_without_detail': row.update(status='error',finish_reason=None,error=None)
    elif mutation=='ok_with_error': row['error']={'type':'author_fixture','message':'not an actual error'}
    elif mutation=='raw_not_string': row['raw_text']=True
    elif mutation=='wrong_shard_assignment': packages[1]['predictions'].append(p['predictions'].pop(0))
    elif mutation=='duplicate_shard': packages.append(deepcopy(p))
    elif mutation=='missing_shard': packages.pop()
    elif mutation=='shard_count_mismatch': packages[1]['shard']['count']=2
    elif mutation=='bool_shard': p['shard']['index']=False
    elif mutation=='predictions_not_list': p['predictions']={}
    else: raise AssertionError(mutation)
    return expect_rejection(lambda:score_packages(packages,materials))


def assert_aggregate(report, expected):
    s = report['summary']
    assert s['rows']['denominator']==expected['registered']
    assert s['rows']['numerator']==expected['success']
    assert s['groups']['numerator']==expected['groups'] and s['groups']['denominator']==18
    assert s['edges']['numerator']==expected['edges'] and s['edges']['denominator']==72
    for key in ('ok','invalid','length','error','missing'):
        if key in expected: assert s['states'][key]==expected[key],(key,s['states'],expected[key])
    for key in ('TP','FP','TN','FN'):
        assert s['known_binary'][key]==expected['binary'][key]
    assert s['known_binary']['covered']==expected['binary']['coverage']
    f1 = s['known_binary']['f1'];num,den = expected['f1']
    assert [f1['numerator'],f1['denominator']]==[num,den]
    assert f1['value']==(num/den if den else None)
    assert f1['reason']==(None if den else 'zero_denominator')
    if 'diagnostic_relation_matches' in expected:
        assert s['diagnostic_relation']['matches']==expected['diagnostic_relation_matches']


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args = parser.parse_args()
    materials = load_materials()
    declarations = cases()
    output = fresh_output(args.output)
    results, reports = [], {}
    try:
        for case in declarations['parser']:
            actual = parse_answer(case['raw'],case['kind'])
            assert type(actual) is type(case['expected']) and actual==case['expected'],case
            results.append(dict(id=case['id'],passed=True,actual=actual))
        for case in declarations['projection']:
            results.append(dict(id=case['id'],passed=True,actual=projection_case(case['case'],materials)))
        for case in declarations['aggregate']:
            name = case['fixture'];shards = 3 if '_shards3' in name else 1
            base = name.split('_shards3')[0]
            packages = make_fixture(base,materials,shards,reverse=shards==3)
            for package in packages:
                write_json(output/(case['id']+'-shard-'+str(package['shard']['index'])+'.json'),package)
            report = score_packages(packages,materials)
            expected = case['expected']
            if 'same_report_as' in expected:
                prior = reports[expected['same_report_as']]
                for key in ('summary','rows','groups','edges'): assert report[key]==prior[key],key
            else:
                assert_aggregate(report,expected)
            reports[case['id']] = report
            write_json(output/(case['id']+'-scores.json'),report)
            results.append(dict(id=case['id'],passed=True,actual=report['summary']))
        for case in declarations['rejection']:
            results.append(dict(id=case['id'],passed=True,rejection=invalid_package(case['mutation'],materials)))
        for case in declarations['cli_guards']:
            destination = output if case['case']=='existing_output' else HERE/'rejected-output-v1'
            if case['case']=='outside_results': assert not destination.exists()
            before = {p.name:p.read_bytes() for p in output.iterdir() if p.is_file()}
            guard_results = []
            for script in ('prepare_requests.py','score_predictions.py'):
                command = [sys.executable,'-X','utf8',str(HERE/script),'--output',str(destination)]
                if script=='score_predictions.py': command += ['--predictions',str(output/'A01-shard-0.json')]
                process = subprocess.run(command,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
                assert process.returncode==2,(script,process.stdout,process.stderr)
                assert not destination.exists() if case['case']=='outside_results' else {p.name:p.read_bytes() for p in output.iterdir() if p.is_file()}==before
                guard_results.append(dict(script=script,exit_code=process.returncode,stdout=process.stdout,stderr=process.stderr))
            results.append(dict(id=case['id'],passed=True,actual=guard_results))
        report = dict(status='authored_cpu_contract_checks_passed_not_model_run',python=platform.python_version(),passed=len(results),total=sum(len(declarations[k]) for k in ('parser','projection','aggregate','rejection','cli_guards')),prior_cases=identity(HERE/'evaluation-cases-v1.json'),protocol=identity(HERE/'evaluation-spec-v1.json'),results=results,sources=[identity(HERE/name) for name in ('evidence_eval.py','authored_fixtures.py','prepare_requests.py','score_predictions.py','verify_evaluation.py')],outputs=[identity(p) for p in sorted(output.iterdir()) if p.is_file()])
        assert report['passed']==report['total']
        write_json(output/'report.json',report)
        print(json.dumps(dict(status=report['status'],passed=report['passed'],total=report['total'],report=identity(output/'report.json')),ensure_ascii=False))
    except Exception as exc:
        write_json(output/'failure.json',dict(completed=results,error_type=type(exc).__name__,error=str(exc),traceback=traceback.format_exc()))
        raise


if __name__ == '__main__':
    main()
