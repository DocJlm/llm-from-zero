"""Verify immutable run artifacts, diagnostic repair and two CLI refusal boundaries."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/98-visual-sequence'
OUT=ROOT/'research/visual-sequence-final-check-v1'
sys.path.insert(0,str(LAB))
from pipeline import Inputs,sha
from run import compare,verify_inputs,write


def identity(path):
    raw=path.read_bytes();return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(raw),sha256=sha(raw))


def directory_identity(folder):
    return {p.relative_to(folder).as_posix():identity(p) for p in folder.rglob('*') if p.is_file()}


def main():
    if OUT.exists():raise RuntimeError('fresh adoption evidence directory required')
    OUT.mkdir();inputs=Inputs(LAB);verify_inputs(inputs)
    runs=[]
    for name in ['development-v1','reference-v1']:
        folder=LAB/'results'/name;report=json.loads((folder/'report.json').read_bytes())
        assert report['status']=='passed' and report['cases_passed']==report['case_count']==63
        assert report['actual_completed']==43 and report['actual_rejected']==20
        assert len(report['artifacts'])==232
        for row in report['artifacts']:
            raw=(folder/row['path']).read_bytes();assert len(raw)==row['bytes'] and sha(raw)==row['sha256'],row['path']
        for row in inputs.freeze['files']:assert (folder/'input-copy'/row['path']).read_bytes()==(LAB/row['path']).read_bytes()
        if name=='reference-v1':
            for source in report['source_identity']:
                assert (folder/'source-copy'/(source['path']+'.txt')).read_bytes()==(LAB/source['path']).read_bytes()
            assert all(r['diagnostic_passed'] for r in report['cases'])
        runs.append(dict(report=identity(folder/'report.json'),elapsed_seconds=report['elapsed_seconds'],artifacts_verified=232,
                         supplementary_passed=sum(r['passed'] for r in report['supplementary']),max_numeric_error=max(r['max_abs_error'] for r in report['cases'])))
    unchanged=[]
    for case in inputs.cases:
        name=case['case_id'];old=json.loads((LAB/'results/development-v1/cases'/name/'trace.json').read_bytes())
        new=json.loads((LAB/'results/reference-v1/cases'/name/'trace.json').read_bytes())
        new.pop('stage');new.pop('stages_reached')
        assert old==new,name
        unchanged.append(name)
    before=directory_identity(LAB/'results/reference-v1')
    commands=[]
    for label,args in [('existing_output',['--output',str(LAB/'results/reference-v1')]),
                       ('unknown_case',['--output',str(LAB/'results/invalid-selection-not-created'),'--case','NOT-A-CASE'])]:
        result=subprocess.run([sys.executable,'-X','utf8','-B',str(LAB/'run.py'),*args],capture_output=True,timeout=30)
        (OUT/(label+'.stdout')).write_bytes(result.stdout);(OUT/(label+'.stderr')).write_bytes(result.stderr)
        message=result.stderr.decode('utf-8')
        token='fresh_results_subdirectory_required' if label=='existing_output' else 'case_selection'
        assert result.returncode!=0 and token in message
        commands.append(dict(label=label,exit_code=result.returncode,expected_refusal=token,stdout=identity(OUT/(label+'.stdout')),stderr=identity(OUT/(label+'.stderr'))))
    assert not (LAB/'results/invalid-selection-not-created').exists()
    assert directory_identity(LAB/'results/reference-v1')==before
    expected={r['case_id']:r for r in json.loads(inputs.bytes('expectations.json'))['cases']}
    tests=[]
    for label,case,modify in [
        ('second_layer_mutation_despite_same_logits','E02',lambda t:t['images'][0]['encoder'][1]['residual2'][0].__setitem__(0,t['images'][0]['encoder'][1]['residual2'][0][0]+0.01)),
        ('wrong_rejection_code','N11',lambda t:t.__setitem__('error_code','invalid_attention_shape'))]:
        trace=json.loads((LAB/'results/reference-v1/cases'/case/'trace.json').read_bytes());changed=deepcopy(trace);modify(changed)
        evaluation=compare(changed,expected[case],inputs.config['atol']);assert not evaluation['passed']
        tests.append(dict(name=label,passed=True,evaluation=evaluation))
    verify_inputs(inputs)
    record=dict(status='passed',scope='author adoption checks; original untrained CPU experiment only, independent review pending',
                runs=runs,unchanged_numeric_and_spatial_traces_after_diagnostic_repair=unchanged,
                actual_changes='stage history and unexpected-exception classification only; neither frozen oracle nor numeric results changed',
                commands=commands,reference_output_unchanged_by_refused_commands=True,comparator_negative_controls=tests,
                freeze=identity(LAB/'input-freeze.json'),input_files_unchanged=len(inputs.freeze['files']),
                adopted_source=[identity(LAB/n) for n in ['pipeline.py','run.py']],script=identity(Path(__file__)),
                training_runs=0,pretrained_models=0,gpu_runs=0,toy_encoder_routes=15)
    write(OUT/'verification.json',record)
    print(json.dumps(dict(status='passed',artifact_checks=464,unchanged_case_traces=len(unchanged),cli_refusals=len(commands),comparator_controls=len(tests),adopted_source=record['adopted_source']),ensure_ascii=False))


if __name__=='__main__':main()
