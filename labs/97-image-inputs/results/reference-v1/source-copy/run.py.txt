"""Run frozen authored cases, then compare independent pixel/rational expectations."""
import argparse
from datetime import datetime, timezone
from fractions import Fraction
import io
import json
from pathlib import Path
import platform
import shutil
import struct
import sys
import time
import traceback

import numpy as np
import PIL
from PIL import Image, ImageOps
from pipeline import Inputs, FixtureError, canonical, process, sha

HERE=Path(__file__).resolve().parent
AMENDMENT_SHA='0dab7f4f76a222088a0cfca489d8de9f176175babb2c60dc81efd0b57dd73098'


def write(path, value):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f: f.write((json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8'))


def verify_all(inputs):
    for row in inputs.freeze['files']: inputs.bytes(row['path'])


def contiguous_strides_check(shape, strides, itemsize):
    """Nonempty arrays: only non-singleton axes constrain C-order strides.

    A singleton axis is never advanced, so its stride can be arbitrary. This
    checks the trace claim; binary values and the actual C flag are also checked.
    """
    canonical_strides=[0]*len(shape);step=itemsize
    for axis in range(len(shape)-1,-1,-1):
        canonical_strides[axis]=step;step*=shape[axis]
    constrained=[i for i,n in enumerate(shape) if n>1]
    valid=(len(strides)==len(shape) and all(n>=1 for n in shape)
           and all(strides[i]==canonical_strides[i] for i in constrained))
    return dict(passed=valid,actual=strides,canonical_strides=canonical_strides,
                constrained_axes=constrained,unconstrained_singleton_axes=[i for i,n in enumerate(shape) if n==1])


def load_expectations(inputs, revision, amendment_raw):
    base=inputs.bytes('expectations.json')
    expected={e['case_id']:e for e in json.loads(base)['cases']}
    identity=dict(revision=revision,base_sha256=sha(base),amendment=None)
    if revision=='v2':
        if amendment_raw is None or sha(amendment_raw)!=AMENDMENT_SHA:raise FixtureError('amendment_identity')
        amendment=json.loads(amendment_raw)
        if (amendment['base_expectations_sha256']!=sha(base)
            or amendment['base_freeze_sha256']!=sha((HERE/'input-freeze.json').read_bytes())
            or [e['case_id'] for e in amendment['replacements']]!=['G09']):raise FixtureError('amendment_base')
        for row in amendment['replacements']:
            expected[row['case_id']]=row
        identity['amendment']=dict(path='expectations-amendment-v2.json',bytes=len(amendment_raw),sha256=AMENDMENT_SHA)
    return expected,identity


def compare(trace, artifacts, expected, atol):
    checks={}
    def check(name, actual, wanted): checks[name]=dict(passed=actual==wanted,actual=actual,expected=wanted)
    check('status',trace['status'],expected['status']);check('error_code',trace['error_code'],expected['error_code'])
    if expected['status']=='rejected':
        check('no_success_artifacts',list(artifacts),[]);check('no_tensor',trace.get('tensor'),None)
    elif trace['status']=='completed':
        pixels=next(s['samples'] for s in trace['stages'] if s['stage']=='geometry')
        check('exact_rgb_pixels',pixels,expected['rgb_pixels'])
        for key in ['rgb_size','raw_rgb_bytes_sha256','rgb_identity_sha256','output_edge_to_input_edge','valid_output_box']:
            check(key,trace[key],expected[key])
        tensor=trace['tensor']
        for key in ['shape','dtype','nbytes','channel_order']: check('tensor_'+key,tensor[key],expected['tensor_'+key])
        check('tensor_c_contiguous',tensor['c_contiguous'],True)
        checks['tensor_strides']=contiguous_strides_check(expected['tensor_shape'],tensor['strides'],4)
        raw=artifacts['tensor.f32le'];decoded=struct.unpack('<'+'f'*(len(raw)//4),raw)
        flat=[x for channel in tensor['values'] for row in channel for x in row]
        check('tensor_binary_matches_values',list(decoded),flat)
        check('tensor_binary_sha256',sha(raw),tensor['sha256']);check('tensor_binary_bytes',len(raw),tensor['nbytes'])
        wanted=[float(Fraction(x)) for channel in expected['tensor_values_rational'] for row in channel for x in row]
        error=max(abs(a-b) for a,b in zip(decoded,wanted)) if len(decoded)==len(wanted) else None
        checks['tensor_rational_values']=dict(passed=error is not None and error<=atol,max_abs_error=error,atol=atol)
        with Image.open(io.BytesIO(artifacts['final-rgb.png'])) as im:
            im.load();check('PNG_matches_numeric_RGB',np.asarray(im).tolist(),pixels)
            check('PNG_no_direction_tag',im.getexif().get(274),None)
    else: checks['success_output_available']=dict(passed=False,actual=trace['status'],expected='completed')
    return dict(passed=all(x['passed'] for x in checks.values()),checks=checks)


def supplementary(inputs, traces):
    checks=[]
    def check(name, predicate, details): checks.append(dict(name=name,passed=bool(predicate),details=details))
    def stage(case,name): return next(x for x in traces[case]['stages'] if x['stage']==name)
    if {'I01','I02','I03'} <= set(traces):
        vals=[traces[k] for k in ['I01','I02','I03']]
        files=[v['input_file']['sha256'] for v in vals]; rgb=[v.get('rgb_identity_sha256') for v in vals]
        check('file_identity_vs_decoded_RGB',files[0]==files[2] and files[0]!=files[1] and len(set(rgb))==1 and rgb[0] is not None,dict(file_sha256=files,rgb_sha256=rgb))
    if {'C02','C03'} <= set(traces):
        check('palette_indices_not_colors',stage('C02','decoded')['samples']==stage('C03','decoded')['samples']
              and stage('C02','decoded')['palette_rgb']!=stage('C03','decoded')['palette_rgb']
              and stage('C02','rgb')['samples']!=stage('C03','rgb')['samples'],dict(index_bytes=[stage(k,'decoded')['sample_bytes_sha256'] for k in ['C02','C03']],rgb=[traces[k].get('rgb_identity_sha256') for k in ['C02','C03']]))
    if {'A01','A02','A03'} <= set(traces):
        raw=stage('A01','decoded')['samples'][0]; white=stage('A01','rgb')['samples'][0];black=stage('A02','rgb')['samples'][0];discard=stage('A03','rgb')['samples'][0]
        check('transparent_colors_and_background',raw[0]!=raw[1] and white[0]==white[1]==[255,255,255]
              and black[0]==black[1]==[0,0,0] and discard[0]!=discard[1],dict(original_RGBA=raw,white=white,black=black,discard=discard))
    if 'O06' in traces:
        raw=inputs.image('orientation-6')
        with Image.open(io.BytesIO(raw)) as original:
            original.load();first=ImageOps.exif_transpose(original);second=ImageOps.exif_transpose(first)
            try:
                same=first.size==second.size and first.tobytes()==second.tobytes()
                check('EXIF_normalization_idempotent',same and first.getexif().get(274) is None and second.getexif().get(274) is None,
                      dict(first_size=list(first.size),second_size=list(second.size),first_sha256=sha(first.tobytes()),second_sha256=sha(second.tobytes())))
            finally:first.close();second.close()
    if {'I01','T02'} <= set(traces):
        a,b=traces['I01'],traces['T02']
        check('same_RGB_different_tensor_channels',a.get('rgb_identity_sha256')==b.get('rgb_identity_sha256')
              and a['tensor']['values'][0]==b['tensor']['values'][2] and a['tensor']['values'][2]==b['tensor']['values'][0]
              and a['tensor']['sha256']!=b['tensor']['sha256'],dict(RGB_tensor=a['tensor']['sha256'],BGR_tensor=b['tensor']['sha256']))
    if 'I01' in traces:
        a=np.asarray(stage('I01','geometry')['samples'],dtype=np.float32)/np.float32(255)
        wrong=a.reshape(3,a.shape[0],a.shape[1]);right=np.asarray(traces['I01']['tensor']['values'],dtype=np.float32)
        check('reshape_is_not_axis_permutation',wrong.shape==right.shape and not np.array_equal(wrong,right),dict(shape=list(right.shape),wrong_first_plane=wrong[0].tolist(),right_first_plane=right[0].tolist()))
    # The processing function accepts bytes/case/config only; make attempted
    # Path reads fail during one actual invocation, rather than trusting a label.
    from unittest.mock import patch
    source=inputs.image('grid');case=next(x for x in inputs.cases if x['case_id']=='I01')
    with patch.object(Path,'read_bytes',side_effect=AssertionError('processor attempted a filesystem read')):
        trace,artifacts=process(source,case,inputs.config)
    check('processing_no_Path_reads_or_oracle',trace['status']=='completed' and bool(artifacts),dict(input_interface=['bytes','case','config'],expected_not_supplied=True))
    return checks


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--case',action='append',dest='cases')
    p.add_argument('--expectation-revision',choices=['v1','v2'],default='v2',help='v1 preserves the original known G09 oracle defect; v2 applies its explicit amendment')
    args=p.parse_args();start=time.monotonic();inputs=Inputs(HERE)
    if PIL.__version__!='12.3.0' or np.__version__!='2.3.5':raise FixtureError('use_pinned_versions')
    verify_all(inputs)
    amendment_raw=(HERE/'expectations-amendment-v2.json').read_bytes() if args.expectation_revision=='v2' else None
    if amendment_raw is not None and sha(amendment_raw)!=AMENDMENT_SHA:raise FixtureError('amendment_identity')
    selected=[x for x in inputs.cases if args.cases is None or x['case_id'] in args.cases]
    if not selected or (args.cases is not None and (len(args.cases)!=len(set(args.cases)) or set(args.cases)!={x['case_id'] for x in selected})): raise FixtureError('case_selection')
    output=args.output.resolve();base=(HERE/'results').resolve()
    if output==base or not output.is_relative_to(base) or output.exists():raise FixtureError('new_results_subdirectory_required')
    output.mkdir(parents=True)
    for row in inputs.freeze['files']+[{'path':'input-freeze.json'}]:
        target=output/'input-copy'/row['path'];target.parent.mkdir(parents=True,exist_ok=True);shutil.copyfile(HERE/row['path'],target)
    if amendment_raw is not None:
        with (output/'input-copy'/'expectations-amendment-v2.json').open('xb') as stream:stream.write(amendment_raw)
    code=[]
    for path in sorted(HERE.glob('*.py')):
        raw=path.read_bytes();target=output/'source-copy'/(path.name+'.txt');target.parent.mkdir(exist_ok=True);target.write_bytes(raw)
        code.append(dict(path=path.name,bytes=len(raw),sha256=sha(raw)))
    results=[];traces={};blobs={}
    for case in selected:
        raw=inputs.image(case['source_id'])
        try: trace,artifacts=process(raw,case,inputs.config)
        except Exception as exc:
            trace=dict(case_id=case['case_id'],source_id=case['source_id'],status='error',error_code='unexpected_exception',
                       exception_type=type(exc).__name__,detail=str(exc),traceback=traceback.format_exc(),stages=[],tensor=None)
            artifacts={}
        folder=output/'cases'/case['case_id'];write(folder/'trace.json',trace)
        for name,data in artifacts.items():
            with (folder/name).open('xb') as stream:stream.write(data)
        traces[case['case_id']]=trace;blobs[case['case_id']]=artifacts
        print(json.dumps({'case':case['case_id'],'actual':trace['status'],'error_code':trace['error_code']}),flush=True)
    # The first semantic read of expected answers occurs after every route ran.
    expectations,expectation_identity=load_expectations(inputs,args.expectation_revision,amendment_raw)
    for case in selected:
        key=case['case_id'];evaluation=compare(traces[key],blobs[key],expectations[key],inputs.config['tensor_comparison_atol'])
        write(output/'cases'/key/'evaluation.json',evaluation)
        results.append(dict(case_id=key,passed=evaluation['passed'],failed_checks=[k for k,v in evaluation['checks'].items() if not v['passed']]))
    try: extra=supplementary(inputs,traces)
    except Exception as exc:extra=[dict(name='supplementary_execution',passed=False,error=traceback.format_exc())]
    write(output/'supplementary.json',extra);verify_all(inputs)
    artifacts=[dict(path=p.relative_to(output).as_posix(),bytes=p.stat().st_size,sha256=sha(p.read_bytes())) for p in sorted(output.rglob('*')) if p.is_file()]
    report=dict(status='passed' if all(x['passed'] for x in results+extra) else 'failed',created_utc=datetime.now(timezone.utc).isoformat(),
                scope='original authored CPU image-input experiment, not model evaluation',environment=dict(python=sys.version,platform=platform.platform(),pillow=PIL.__version__,numpy=np.__version__),
                cases=results,case_count=len(results),cases_passed=sum(r['passed'] for r in results),full_matrix=len(selected)==len(inputs.cases),
                actual_completed=sum(t['status']=='completed' for t in traces.values()),actual_rejected=sum(t['status']=='rejected' for t in traces.values()),
                supplemental_checks=extra,elapsed_seconds=time.monotonic()-start,source_identity=code,
                input_freeze_sha256=sha((HERE/'input-freeze.json').read_bytes()),original_inputs_unchanged=True,
                expectations_parsed_only_after_processing=True,expectation_identity=expectation_identity,
                real_models=0,real_tokenizers=0,artifacts=artifacts,
                independent_review='pending',artifact_scope='all files existing before top report; excludes top report self-hash')
    write(output/'report.json',report)
    print(json.dumps({'status':report['status'],'cases_passed':report['cases_passed'],'case_count':len(results),
                      'failed_cases':[r for r in results if not r['passed']],'supplementary_passed':sum(x['passed'] for x in extra),'artifacts':len(artifacts)}),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
