"""Run all selected NumPy routes before parsing frozen scalar/coordinate answers."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import json
import math
from pathlib import Path
import platform
import shutil
import struct
import sys
import time
import traceback

import numpy as np
from pipeline import FixtureError, Inputs, process, sha

HERE=Path(__file__).resolve().parent
REJECTION_STAGES={'N01':'boundary','N02':'geometry_parameters','N03':'input_layout','N04':'input_shape',
                  'N05':'input_values','N06':'input_shape','N07':'input_shape','N08':'boundary','N09':'boundary',
                  'N10':'encoder_parameters','N11':'attention','N12':'projection','N13':'positions','N14':'permutation',
                  'N15':'numeric_parameters','N16':'encoder_parameters','N17':'position_parameters','N18':'attention_parameters',
                  'N19':'input_values','N20':'position_bank'}


def write(path,value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def verify_inputs(inputs):
    for row in inputs.freeze['files']:inputs.bytes(row['path'])


def compare(actual,expected,atol):
    stats=dict(checks=0,numeric_checks=0,max_abs_error=0.0,failure_count=0,failures=[])
    def fail(path,wanted,got):
        stats['failure_count']+=1
        if len(stats['failures'])<100:stats['failures'].append(dict(path=path,expected=wanted,actual=got))
    def visit(got,wanted,path,rational=False):
        stats['checks']+=1
        if isinstance(wanted,dict):
            if not isinstance(got,dict):fail(path,'object',type(got).__name__);return
            for key,value in wanted.items():
                mapped=key.removesuffix('_rational') if key.endswith('_rational') else key
                if mapped not in got:fail(path+'.'+mapped,'field present','missing')
                else:visit(got[mapped],value,path+'.'+mapped,key.endswith('_rational'))
        elif isinstance(wanted,list):
            if not isinstance(got,list) or len(got)!=len(wanted):fail(path,dict(length=len(wanted)),dict(type=type(got).__name__,length=len(got) if isinstance(got,list) else None));return
            for i,(a,b) in enumerate(zip(got,wanted)):visit(a,b,path+f'[{i}]',rational)
        elif rational or type(wanted) is float:
            target=float(Fraction(wanted)) if rational else wanted
            if type(got) not in (int,float) or not math.isfinite(got):fail(path,target,got);return
            error=abs(got-target);stats['numeric_checks']+=1;stats['max_abs_error']=max(stats['max_abs_error'],error)
            if error>atol:fail(path,target,got)
        elif type(got) is not type(wanted) or got!=wanted:fail(path,wanted,got)
    visit(actual,expected,'$')
    return dict(passed=stats['failure_count']==0,**stats,detail_limit=100)


def save_arrays(folder,trace):
    if trace['status']!='completed':return []
    arrays=[]
    if trace['kind']=='vision':
        for i,record in enumerate(trace['images']):
            field=next(name for name in ['encoded','sequence','projection'] if name in record)
            arrays.append((f'image-{i}-{field}.f64le',['images',i,field],record[field]))
            if 'logits' in record:arrays.append((f'image-{i}-logits.f64le',['images',i,'logits'],record['logits']))
    elif trace['kind']=='position':arrays=[('grid.f64le',['grid'],trace['grid']),('cls.f64le',['cls'],trace['cls'])]
    else:arrays=[('values.f64le',['values'],trace['values']),('probabilities.f64le',['probabilities'],trace['probabilities'])]
    descriptors=[]
    for name,source,value in arrays:
        a=np.ascontiguousarray(value,dtype='<f8');raw=a.tobytes(order='C')
        with (folder/name).open('xb') as f:f.write(raw)
        descriptors.append(dict(path=name,source_field=source,shape=list(a.shape),dtype=a.dtype.str,bytes=len(raw),sha256=sha(raw)))
    return descriptors


def binary_check(folder,trace,descriptors):
    rows=[]
    for descriptor in descriptors:
        raw=(folder/descriptor['path']).read_bytes();value=trace
        for part in descriptor['source_field']:value=value[part]
        expected=np.asarray(value,dtype='<f8').ravel(order='C').tolist()
        got=list(struct.unpack('<'+'d'*(len(raw)//8),raw))
        rows.append(dict(path=descriptor['path'],passed=got==expected and sha(raw)==descriptor['sha256'] and len(raw)==descriptor['bytes']))
    return rows


def diagnostic_check(trace):
    stage=trace.get('stage');history=trace.get('stages_reached')
    expected='complete' if trace['status']=='completed' else REJECTION_STAGES.get(trace['case_id'])
    passed=(type(stage) is str and type(history) is list and len(history)>=2 and history[0]=='dispatch'
            and history[-1]==stage and stage==expected)
    return dict(passed=passed,stage=stage,expected_stage=expected,stages_reached=history)


def supplements(inputs,traces):
    checks=[];atol=inputs.config['atol']
    def check(name,passed,detail):checks.append(dict(name=name,passed=bool(passed),detail=detail))
    def vector(case,index=0):return np.asarray(traces[case]['images'][index]['logits'])
    def delta(a,b):return float(np.max(np.abs(np.asarray(a)-np.asarray(b))))
    for case,trace in traces.items():
        if trace['status']!='completed':continue
        if trace['kind']=='vision':
            for i,item in enumerate(trace['images']):
                error=delta(item['projection'],item['convolution_projection'])
                check(case+f'_image{i}_convolution',error<=atol,dict(max_abs_error=error))
                fields=[name for name in ['projection_dtype','sequence_dtype','encoded_dtype','logits_dtype'] if name in item]
                check(case+f'_image{i}_dtype',all(item[name]=='<f8' for name in fields),{name:item[name] for name in fields})
                if 'encoder' in item:
                    rows=0;valid=True
                    for layer in item['encoder']:
                        for head in layer['heads']:
                            for probabilities,allowed in zip(head['probabilities'],head['allowed']):
                                rows+=1;valid&=abs(math.fsum(probabilities)-1)<=atol
                                valid&=all(math.isfinite(p) and 0<=p<=1 and (yes or p==0) for p,yes in zip(probabilities,allowed))
                    check(case+f'_image{i}_attention_rows',valid,dict(rows=rows))
        else:check(case+'_dtype',trace['dtype']=='<f8',trace['dtype'])
    if {'P01','P02','P03'}<=traces.keys():
        check('layouts_keep_logical_projection',all(delta(traces['P01']['images'][0]['projection'],traces[key]['images'][0]['projection'])<=atol for key in ['P02','P03']),['P01','P02','P03'])
        check('strided_input_is_actually_noncontiguous',not traces['P03']['images'][0]['input_c_contiguous'],dict(strides=traces['P03']['images'][0]['input_strides']))
    if 'P01' in traces:
        raw=np.asarray(inputs.source('base')['images'][0],dtype=np.float64)
        wrong=raw.reshape(6,12);right=np.asarray(traces['P01']['images'][0]['patches'])
        check('whole_image_reshape_counterexample',wrong.shape==right.shape and not np.array_equal(wrong,right),dict(wrong_first=wrong[0].tolist(),right_first=right[0].tolist()))
        chw=np.stack([row.reshape(2,2,3).transpose(2,0,1).reshape(12) for row in right])
        projection=inputs.weights['projections']['p2x2'];wrong_projection=chw@np.asarray(projection['weight'])+projection['bias']
        check('CHW_block_order_with_HWC_weight_counterexample',not np.allclose(wrong_projection,traces['P01']['images'][0]['projection'],atol=atol,rtol=0),dict(wrong_first=wrong_projection[0].tolist()))
    if {'P01','P10'}<=traces.keys():check('different_pixels_same_projection',delta(traces['P01']['images'][0]['projection'],traces['P10']['images'][0]['projection'])<=atol and inputs.source('base')!=inputs.source('nullspace'),dict(cases=['P01','P10']))
    for a,b in [('E01','E06'),('E02','E05'),('E01','E07'),('E07','E09'),('E10','E11')]:
        if {a,b}<=traces.keys():
            error=delta(vector(a),vector(b));check(a+'_'+b+'_invariance',error<=atol,dict(max_abs_error=error))
    for a,b in [('E02','E04'),('E07','E08'),('E11','E12')]:
        if {a,b}<=traces.keys():
            error=delta(vector(a),vector(b));check(a+'_'+b+'_contrast',error>1e-8,dict(max_difference=error))
    if 'E14' in traces:check('causal_CLS_image_blindness',delta(vector('E14',0),vector('E14',1))<=atol,dict(logits=[vector('E14',i).tolist() for i in range(2)]))
    if 'E15' in traces:check('bidirectional_CLS_response',delta(vector('E15',0),vector('E15',1))>1e-8,dict(max_difference=delta(vector('E15',0),vector('E15',1))))
    from unittest.mock import patch
    case=next(c for c in inputs.cases if c['case_id']=='P01');source=inputs.source('base')
    with patch.object(Path,'read_bytes',side_effect=AssertionError('unexpected processor Path read')):
        actual=process(case,source,inputs.weights,inputs.positions,inputs.config)
    check('pure_processor_no_Path_reads',actual['status']=='completed',dict(scope='Path.read_bytes blocked; no expected values supplied; not all possible OS I/O interception'))
    with patch.object(np,'einsum',side_effect=RuntimeError('author-injected contraction failure')):
        failure=process(case,source,inputs.weights,inputs.positions,inputs.config)
    check('unexpected_failure_keeps_stage_and_is_not_rejection',failure['status']=='error' and failure['error_code']=='unexpected_exception'
          and failure['stage']=='projection' and failure['exception_type']=='RuntimeError',dict(control='intentional fault injection, not one of the63 frozen cases',trace=failure))
    if 'N11' in traces:
        from copy import deepcopy
        fake=deepcopy(traces['N11']);fake['stage']='complete';fake['stages_reached']=['dispatch','complete']
        check('rejection_wrong_stage_detected',not diagnostic_check(fake)['passed'],diagnostic_check(fake))
    return checks


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True,type=Path);parser.add_argument('--case',action='append',dest='cases')
    args=parser.parse_args();started=time.monotonic();inputs=Inputs(HERE)
    if np.__version__!='2.3.5':raise FixtureError('use_numpy_2.3.5')
    verify_inputs(inputs)
    selected=[c for c in inputs.cases if args.cases is None or c['case_id'] in args.cases]
    if not selected or (args.cases is not None and (len(set(args.cases))!=len(args.cases) or set(args.cases)!={c['case_id'] for c in selected})):raise FixtureError('case_selection')
    output=args.output.resolve();base=(HERE/'results').resolve()
    if output.exists() or output==base or not output.is_relative_to(base):raise FixtureError('fresh_results_subdirectory_required')
    output.mkdir(parents=True)
    for row in inputs.freeze['files']+[{'path':'input-freeze.json'}]:
        target=output/'input-copy'/row['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/row['path'],target)
    source_identity=[]
    for file in sorted(HERE.glob('*.py')):
        raw=file.read_bytes();target=output/'source-copy'/(file.name+'.txt');target.parent.mkdir(exist_ok=True);target.write_bytes(raw)
        source_identity.append(dict(path=file.name,bytes=len(raw),sha256=sha(raw)))
    traces={};binaries={}
    for case in selected:
        source=inputs.source(case['input_id']) if 'input_id' in case else None
        try:trace=process(case,source,inputs.weights,inputs.positions,inputs.config)
        except Exception as exc:
            trace=dict(case_id=case['case_id'],kind=case['kind'],status='error',error_code='unexpected_exception',exception_type=type(exc).__name__,traceback=traceback.format_exc())
        if 'input_id' in case:trace['input_identity']=inputs.sources[case['input_id']]
        folder=output/'cases'/case['case_id'];folder.mkdir(parents=True)
        descriptors=save_arrays(folder,trace);trace['arrays']=descriptors
        write(folder/'trace.json',trace);traces[case['case_id']]=trace;binaries[case['case_id']]=descriptors
        print(json.dumps(dict(case=case['case_id'],actual=trace['status'],error_code=trace['error_code'])),flush=True)
    # Only now parse the expected answers. Their byte hashes were checked above.
    expected={r['case_id']:r for r in json.loads(inputs.bytes('expectations.json'))['cases']}
    spatial={r['case_id']:r for r in json.loads(inputs.bytes('spatial-expectations.json'))['cases']}
    results=[]
    for case in selected:
        key=case['case_id'];trace=traces[key];folder=output/'cases'/key
        evaluation=compare(trace,expected[key],inputs.config['atol'])
        space=compare(trace,spatial[key],inputs.config['atol']) if key in spatial else None
        binary=binary_check(folder,trace,binaries[key])
        no_success_arrays=not binaries[key] if trace['status']!='completed' else bool(binaries[key])
        diagnostic=diagnostic_check(trace)
        passed=evaluation['passed'] and (space is None or space['passed']) and all(x['passed'] for x in binary) and no_success_arrays and diagnostic['passed']
        write(folder/'evaluation.json',dict(passed=passed,numeric=evaluation,spatial=space,binary=binary,status_array_contract=no_success_arrays,diagnostic=diagnostic))
        results.append(dict(case_id=key,passed=passed,numeric_failures=evaluation['failure_count'],spatial_failures=space['failure_count'] if space else 0,max_abs_error=evaluation['max_abs_error'],diagnostic_passed=diagnostic['passed']))
    try:extra=supplements(inputs,traces)
    except Exception:extra=[dict(name='supplemental_execution',passed=False,traceback=traceback.format_exc())]
    write(output/'supplementary.json',extra);verify_inputs(inputs)
    artifacts=[dict(path=p.relative_to(output).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(output.rglob('*')) if p.is_file()]
    report=dict(status='passed' if all(r['passed'] for r in results+extra) else 'failed',created_utc=datetime.now(timezone.utc).isoformat(),
                scope='63 declared original numeric routes, fixed untrained tiny encoder; not pretrained model evaluation',
                environment=dict(python=sys.version,numpy=np.__version__,platform=platform.platform()),case_count=len(results),cases_passed=sum(r['passed'] for r in results),
                full_matrix=len(selected)==len(inputs.cases),actual_completed=sum(t['status']=='completed' for t in traces.values()),actual_rejected=sum(t['status']=='rejected' for t in traces.values()),
                cases=results,supplementary=extra,elapsed_seconds=time.monotonic()-started,source_identity=source_identity,
                input_freeze_sha256=sha((HERE/'input-freeze.json').read_bytes()),original_inputs_unchanged=True,expected_values_parsed_after_processing=True,
                pretrained_models=0,training_runs=0,gpu_runs=0,independent_review='pending',artifacts=artifacts,artifact_scope='excludes top report self-hash')
    write(output/'report.json',report)
    print(json.dumps(dict(status=report['status'],cases_passed=report['cases_passed'],case_count=len(results),failed_cases=[r for r in results if not r['passed']],supplementary_passed=sum(r['passed'] for r in extra),supplementary_count=len(extra),artifacts=len(artifacts))),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
