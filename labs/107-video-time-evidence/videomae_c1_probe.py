"""Run frozen C1 fixtures once; preserve actual outputs, errors and source identities."""
from pathlib import Path
from datetime import datetime, timezone
from fractions import Fraction
import argparse
import copy
import hashlib
import importlib.util
import json
import math
import platform
import shutil
import sys
import traceback

LAB = Path(__file__).resolve().parent
ROOT = LAB.parents[1]
FREEZE = ROOT/'research/video-videomae-freeze-acceptance-v1.json'


def identity(path):
    raw = path.read_bytes()
    return {'path': path.relative_to(ROOT).as_posix(), 'bytes': len(raw),
            'sha256': hashlib.sha256(raw).hexdigest()}


def check(condition, message):
    if not condition:
        raise AssertionError(message)


def save(path, value):
    path.write_bytes((json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n').encode('utf8'))


def compare(actual, expected, atol, rtol, where='result'):
    if isinstance(expected, dict):
        check(isinstance(actual, dict), where+': expected an object')
        for key, value in expected.items():
            check(key in actual, where+': missing '+key)
            compare(actual[key], value, atol, rtol, where+'.'+key)
    elif isinstance(expected, list):
        check(isinstance(actual, list) and len(actual)==len(expected), where+': list shape differs')
        for index, (found, wanted) in enumerate(zip(actual, expected)):
            compare(found, wanted, atol, rtol, f'{where}[{index}]')
    elif isinstance(expected, bool):
        check(type(actual) is bool and actual==expected, f'{where}: {actual!r} != {expected!r}')
    elif isinstance(expected, int):
        check(type(actual) in (int, float) and actual==expected, f'{where}: {actual!r} != {expected!r}')
    elif isinstance(expected, float):
        check(type(actual) in (int, float) and math.isfinite(actual)
              and math.isclose(actual, expected, abs_tol=atol, rel_tol=rtol),
              f'{where}: {actual!r} != {expected!r}')
    else:
        check(actual==expected, f'{where}: {actual!r} != {expected!r}')


def make_payload(material, case):
    payload = copy.deepcopy(case)
    coordinate_ops = {'pack_coordinates', 'mask_order', 'masked_mse', 'wrong_label_order'}
    if case['operation'] in coordinate_ops:
        settings = next(c for c in material['cases'] if c['operation']=='pack_coordinates')
        payload['coordinate_tensor'] = copy.deepcopy(material['coordinate_tensor'])
        payload.setdefault('tubelet', settings['tubelet'])
        payload.setdefault('patch', settings['patch'])
    if 'mask_ref' in case:
        payload['masks'] = copy.deepcopy(material[case['mask_ref']])
    if 'samples_ref' in case:
        payload['samples'] = copy.deepcopy(material[case['samples_ref']])
    return payload


def coordinate_reference(material):
    """Independent coordinate loops, without reshape/permute or NumPy/Torch."""
    values = material['coordinate_tensor']
    bsize, channels, frames, height, width = material['coordinate_tensor_shape']
    settings = next(c for c in material['cases'] if c['operation']=='pack_coordinates')
    dt, patch = settings['tubelet'], settings['patch']
    return [[[values[b][c][t+i][h+j][w+k]
              for i in range(dt) for j in range(patch) for k in range(patch) for c in range(channels)]
             for t in range(0,frames,dt) for h in range(0,height,patch) for w in range(0,width,patch)]
            for b in range(bsize)]


def validate_output(material, case, output, expected, policy):
    atol, rtol = policy['atol'], policy['rtol']
    summary = copy.deepcopy(output)
    wanted = copy.deepcopy(expected)
    operation = case['operation']
    checks = ['frozen_expected_fields']
    if operation == 'upstream_tube_mask':
        mask = output['mask']
        frames, height, width = case['grid']
        per_frame = height*width
        check(len(mask)==frames*per_frame, 'full mask length')
        check(all(type(v) in (int,float) and v in (0,1) for v in mask), 'mask values must be exactly zero/one')
        rows = [mask[i*per_frame:(i+1)*per_frame] for i in range(frames)]
        compare([sum(row) for row in rows], [expected['masked_per_time']]*frames, atol, rtol, 'per-time counts')
        check(all(row==rows[0] for row in rows), 'tube pattern must repeat across all times')
        compare(output['unique_values'], [0,1], atol, rtol, 'mask values present')
        check(sum(mask)==expected['masked'], 'complete mask sum')
        checks.extend(['every_mask_value','every_time_slice_count','full_tube_repetition'])
    elif operation in {'pack_coordinates','mask_order','masked_mse','wrong_label_order'}:
        reference = coordinate_reference(material)
        if operation == 'pack_coordinates':
            compare(output['packed'], reference, atol, rtol, 'all192 coordinate values')
            checks.append('full_independent_coordinate_reference')
        else:
            labels = [[reference[b][i] for i,v in enumerate(row) if v] for b,row in enumerate(material['fixed_masks'])]
            compare(output['labels'], labels, atol, rtol, 'all masked labels')
            if operation == 'mask_order':
                checks.append('all_masked_labels_and_original_indices')
            elif operation == 'masked_mse':
                pred = [[[v+case['prediction_delta'] for v in block] for block in row] for row in labels]
                error = [[[(p-t)**2 for p,t in zip(pb,tb)] for pb,tb in zip(pr,tr)] for pr,tr in zip(pred,labels)]
                compare(output['predictions'], pred, atol, rtol, 'constructed prediction')
                compare(output['squared_errors'], error, atol, rtol, 'all squared errors')
                checks.append('all_constructed_predictions_and_errors')
            else:
                compare(output['predictions'], labels, atol, rtol, 'perfect constructed prediction')
                compare(output['wrong_order_labels'], [list(reversed(row)) for row in labels], atol, rtol, 'permuted labels')
                checks.append('complete_wrong_order_control')
    elif operation == 'channel_normalization':
        means = [float(Fraction(v)) for v in expected['mean']]
        variance = [float(Fraction(v)) for v in expected['unbiased_variance']]
        epsilon = float(Fraction(expected['epsilon']))
        denominator = [math.sqrt(v)+epsilon for v in variance]
        normalized = [[(x-means[c])/denominator[c] for c,x in enumerate(row)] for row in material['normalization_samples']]
        compare(output['raw_samples'], material['normalization_samples'], atol, rtol, 'normalization input')
        compare(output['denominator'], denominator, atol, rtol, 'sqrt outside epsilon')
        compare(output['normalized'], normalized, atol, rtol, 'every normalized channel value')
        wanted['mean'], wanted['unbiased_variance'] = means, variance
        summary['epsilon'] = str(Fraction(str(output['epsilon'])))
        summary['constant_channel_all_zero'] = all(math.isclose(row[1],0,abs_tol=atol,rel_tol=rtol) for row in output['normalized'])
        checks.extend(['independent_fraction_moments','all_normalized_values','epsilon_placement'])
    elif operation == 'display_statistics':
        raw = [[rgb[:] for _ in range(case['samples_per_patch'])] for rgb in case['constant_rgb']]
        zeros = [[[0.0]*3 for _ in range(case['samples_per_patch'])] for _ in case['constant_rgb']]
        compare(output['raw'], raw, atol, rtol, 'constant source patches')
        compare(output['mean'], case['constant_rgb'], atol, rtol, 'original channel means')
        compare(output['unbiased_variance'], [[0.0]*3 for _ in raw], atol, rtol, 'constant patch variance')
        compare(output['denominator'], [[case['epsilon']]*3 for _ in raw], atol, rtol, 'constant patch denominator')
        compare(output['normalized_targets'], zeros, atol, rtol, 'normalized constants')
        compare(output['predictions'], zeros, atol, rtol, 'same zero prediction')
        compare(output['reconstructed'], raw, atol, rtol, 'inverse display with original moments')
        summary['both_normalized_targets_all_zero'] = all(abs(v)<=atol for row in output['normalized_targets'] for pixel in row for v in pixel)
        summary['display_uses_original_patch_statistics'] = output['inverse_statistics_source']=='original_authored_patch_values'
        checks.extend(['all_constant_targets','same_prediction_different_display','complete_inverse_trace'])
    compare(summary, wanted, atol, rtol)
    if operation != 'upstream_tube_mask' and 'device' in output:
        check(output['device']=='cpu', 'tensor device must be CPU')
        check(output['dtype']=='torch.float64', 'tensor dtype must be float64')
    return {'passed':True,'checks':checks,'compared_fields':list(expected)}


def verified_sources(material):
    for record in material['sources']:
        p = (ROOT/record['path']).resolve()
        check(p.is_relative_to((ROOT/'.references').resolve()), 'upstream snapshot escaped references')
        actual = identity(p)
        check(actual['bytes']==record['bytes'] and actual['sha256']==record['sha256'], 'source identity differs: '+record['path'])
    record = next(x for x in material['sources'] if x['upstream_path']=='masking_generator.py')
    return (ROOT/record['path']).resolve()


def run(output, freeze, material, expected, mask_source):
    output.mkdir(parents=True, exist_ok=False)
    for record in freeze['frozen_C1_files']:
        shutil.copyfile(ROOT/record['path'], output/Path(record['path']).name)
    for name in ['videomae_c1.py','videomae_c1_probe.py']:
        shutil.copyfile(LAB/name, output/name)
    shutil.copyfile(FREEZE, output/'freeze-receipt.json')
    save(output/'sources.json', {'executed_upstream_file':identity(mask_source),
                                'other_sources_read_and_hash_checked_only':[
                                    x for x in material['sources'] if x['upstream_path']!='masking_generator.py'],
                                'upstream_code_copied_into_results':False})
    report = {'scope':'Actual pinned upstream mask generator plus project CPU tensor contracts; no full model',
              'started_at':datetime.now(timezone.utc).isoformat(),'python':platform.python_version(),
              'freeze_receipt':identity(FREEZE),'frozen_files':freeze['frozen_C1_files'],
              'processor':identity(LAB/'videomae_c1.py'),'runner':identity(LAB/'videomae_c1_probe.py'),
              'runtime':None,'cases':[],'rejections':[],'passed':False,'fatal_error':None,
              'models_or_weights_or_optimizer_or_GPU_or_media_executed':False}
    results = []
    save(output/'report.json', report)
    save(output/'results.json', results)
    try:
        sys.dont_write_bytecode = True
        import numpy as np
        import torch
        from videomae_c1 import execute, C1InputError
        torch.set_num_threads(1)
        report['runtime'] = {'numpy':np.__version__,'torch':torch.__version__,
                             'tensor_dtype':'torch.float64','tensor_device':'cpu','torch_threads':torch.get_num_threads()}
        spec = importlib.util.spec_from_file_location('_lab107_verified_videomae_mask', mask_source)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        for case in material['cases']:
            payload = make_payload(material, case)
            original = copy.deepcopy(payload)
            result = {'id':case['id'],'operation':case['operation'],'input':original,'output':None,'passed':False}
            status = {'id':case['id'],'passed':False}
            try:
                before = np.random.get_state()
                result['output'] = execute(payload, module.TubeMaskingGenerator)
                check(payload==original, 'processor mutated its input')
                after = np.random.get_state()
                check(before[0]==after[0] and np.array_equal(before[1],after[1]) and before[2:]==after[2:], 'global NumPy RNG state not restored')
                result['verification'] = validate_output(material,case,result['output'],expected['expected'][case['id']],expected['numeric_policy'])
                result['passed'] = status['passed'] = True
                status['scope'] = result['output']['scope']
            except Exception as exc:
                result['error'] = status['error'] = {'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
            results.append(result);report['cases'].append(status)
            save(output/'results.json', results);save(output/'report.json', report)
        for case in material['rejections']:
            codes = {'R01':'ratio_range','R02':'ratio_range','R03':'ratio_finite',
                     'R04':'positive_dimension','R05':'integer_type','R06':'empty_mask_or_visible',
                     'R07':'unequal_mask_counts','R08':'mask_shape'}
            row = {'id':case['id'],'input':case,'passed':False,'expected_error_code':codes[case['id']],
                   'scope':'project_adapter_rejection_not_upstream_validation'}
            try:
                execute(copy.deepcopy(case), module.TubeMaskingGenerator)
                row['error'] = 'Input was unexpectedly accepted'
            except C1InputError as exc:
                row.update({'passed':exc.code==codes[case['id']],'exception_type':type(exc).__name__,'error_code':exc.code,
                            'message':str(exc),'traceback':traceback.format_exc()})
            except Exception as exc:
                row['error'] = {'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
            report['rejections'].append(row);save(output/'report.json', report)
        check([x['id'] for x in report['rejections']]==expected['rejection_ids'], 'rejection inventory mismatch')
        report['passed'] = all(x['passed'] for x in report['cases']+report['rejections'])
    except Exception as exc:
        report['fatal_error'] = {'type':type(exc).__name__,'message':str(exc),'traceback':traceback.format_exc()}
    report['finished_at'] = datetime.now(timezone.utc).isoformat()
    report['positive_passed'] = sum(x['passed'] for x in report['cases'])
    report['rejections_passed'] = sum(x['passed'] for x in report['rejections'])
    report['artifacts_except_report_and_parent_command_capture'] = [
        identity(p) for p in sorted(output.rglob('*')) if p.is_file() and p.name!='report.json']
    save(output/'report.json', report)
    print(json.dumps({'passed':report['passed'],'positive':report['positive_passed'],
                      'rejections':report['rejections_passed'],'output':output.relative_to(ROOT).as_posix()}))
    return 0 if report['passed'] else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',required=True)
    args = parser.parse_args()
    if not __debug__:
        parser.error('python -O is not supported; preserve checks')
    output = Path(args.output).resolve()
    allowed = (LAB/'results').resolve()
    if output==allowed or not output.is_relative_to(allowed):
        parser.error('output must be a new directory strictly inside this Lab results directory')
    if output.exists():
        parser.error('output already exists; preserve the first result')
    freeze = json.loads(FREEZE.read_bytes())
    check(len(freeze['frozen_C1_files'])==4, 'four frozen files required')
    for record in freeze['frozen_C1_files']:
        actual = identity(ROOT/record['path'])
        check(actual['bytes']==record['bytes'] and actual['sha256']==record['sha256'], 'frozen file changed: '+record['path'])
    material = json.loads((LAB/'videomae-c1-inputs-v1.json').read_bytes())
    expected = json.loads((LAB/'videomae-c1-expected-v1.json').read_bytes())
    check(material['actual_results'] is None and expected['actual_results'] is None, 'frozen states must remain null')
    check(len(material['cases'])==10 and len(material['rejections'])==8, 'frozen scope changed')
    mask_source = verified_sources(material)
    return run(output, freeze, material, expected, mask_source)


if __name__=='__main__':
    raise SystemExit(main())
