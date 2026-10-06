"""Re-evaluate preserved development outputs; exercise targeted negative controls."""
from copy import deepcopy
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/97-image-inputs'
sys.path.insert(0,str(LAB))
from run import AMENDMENT_SHA, compare, contiguous_strides_check, load_expectations, verify_all, write
from pipeline import Inputs, FixtureError, sha


def main():
    output=ROOT/'research/image-input-boundary-v1/evaluator-repair-check.json'
    if output.exists():raise RuntimeError('preserve existing evidence')
    inputs=Inputs(LAB);verify_all(inputs)
    dev=LAB/'results/development-v1';report=json.loads((dev/'report.json').read_bytes())
    for artifact in report['artifacts']:
        raw=(dev/artifact['path']).read_bytes()
        assert len(raw)==artifact['bytes'] and sha(raw)==artifact['sha256'],artifact['path']
    assert (LAB/'pipeline.py').read_bytes()==(dev/'source-copy/pipeline.py.txt').read_bytes()
    amended=(LAB/'expectations-amendment-v2.json').read_bytes()
    v1,_=load_expectations(inputs,'v1',None);v2,_=load_expectations(inputs,'v2',amended)
    only_changed=[key for key in v1 if v1[key]!=v2[key]]
    assert only_changed==['G09']
    versions={}
    traces={};blobs={}
    for case in inputs.cases:
        key=case['case_id'];folder=dev/'cases'/key
        traces[key]=json.loads((folder/'trace.json').read_bytes())
        blobs[key]={name:(folder/name).read_bytes() for name in ['tensor.f32le','final-rgb.png'] if (folder/name).exists()}
    for name,expected in [('v1',v1),('v2',v2)]:
        rows=[]
        for key in expected:
            evaluation=compare(traces[key],blobs[key],expected[key],inputs.config['tensor_comparison_atol'])
            rows.append(dict(case_id=key,passed=evaluation['passed'],failed_checks=[k for k,v in evaluation['checks'].items() if not v['passed']]))
        versions[name]=rows
    assert [r['case_id'] for r in versions['v1'] if not r['passed']]==['G09']
    assert all(r['passed'] for r in versions['v2'])
    controls=[]
    def record(name,passed,details):
        controls.append(dict(name=name,passed=bool(passed),details=details));assert passed,name
    record('singleton_strides_allowed',contiguous_strides_check([3,1,1],[4,12,12],4)['passed'],dict(shape=[3,1,1],strides=[4,12,12]))
    record('non_singleton_stride_rejected',not contiguous_strides_check([3,1,4],[16,48,8],4)['passed'],dict(shape=[3,1,4],strides=[16,48,8]))
    for name,key,mutate,check in [
        ('false_contiguous_flag_rejected','A01',lambda t:t['tensor'].__setitem__('c_contiguous',False),'tensor_c_contiguous'),
        ('wrong_channel_stride_rejected','A01',lambda t:t['tensor']['strides'].__setitem__(0,20),'tensor_strides'),
        ('changed_numeric_value_rejected','I01',lambda t:t['tensor']['values'][0][0].__setitem__(0,0.0),'tensor_binary_matches_values')]:
        trace=deepcopy(traces[key]);mutate(trace)
        evaluation=compare(trace,blobs[key],v2[key],inputs.config['tensor_comparison_atol'])
        record(name,not evaluation['passed'] and not evaluation['checks'][check]['passed'],evaluation['checks'][check])
    corrupted=dict(blobs['I01']);corrupted['tensor.f32le']=bytes(len(corrupted['tensor.f32le']))
    evaluation=compare(traces['I01'],corrupted,v2['I01'],inputs.config['tensor_comparison_atol'])
    record('changed_binary_payload_rejected',not evaluation['passed'] and not evaluation['checks']['tensor_rational_values']['passed'],evaluation['checks']['tensor_rational_values'])
    try:load_expectations(inputs,'v2',amended+b'\n')
    except FixtureError as exc:record('amendment_mutation_rejected',str(exc)=='amendment_identity',str(exc))
    else:raise AssertionError('amendment mutation accepted')
    write(output,dict(status='passed',scope='author evaluator repair and preserved-output checks, not independent review',
                      development_report=dict(path=(dev/'report.json').relative_to(ROOT).as_posix(),sha256=sha((dev/'report.json').read_bytes())),
                      original_development_passed=report['cases_passed'],original_development_total=report['case_count'],
                      preserved_artifact_identities_checked=len(report['artifacts']),pipeline_unchanged_since_development=True,
                      processing_rerun=False,base_inputs_unchanged=True,amendment_sha256=AMENDMENT_SHA,
                      only_expected_case_changed=only_changed,re_evaluation=versions,negative_and_boundary_controls=controls,
                      checker_source_sha256=sha((LAB/'run.py').read_bytes()),script_sha256=sha(Path(__file__).read_bytes())))
    print(json.dumps(dict(status='passed',v1_matches=sum(x['passed'] for x in versions['v1']),v2_matches=sum(x['passed'] for x in versions['v2']),controls=len(controls),preserved_artifacts=len(report['artifacts']))))


if __name__=='__main__':main()
