"""Audit linked CPU artifacts and CLI non-overwrite boundaries; no model runs."""
from datetime import datetime, timezone
from pathlib import Path
import ast
import hashlib
import json
import math
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/100-visual-language-connectors'


def read(p):return json.loads(p.read_text(encoding='utf-8'))
def identity(p,base=ROOT):
    b=p.read_bytes();return dict(path=p.relative_to(base).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def same(a,b):
    if type(b) in (int,float):return type(a) in (int,float) and math.isfinite(a) and math.isclose(a,b,rel_tol=1e-9,abs_tol=1e-10)
    if isinstance(b,list):return isinstance(a,list) and len(a)==len(b) and all(same(x,y) for x,y in zip(a,b))
    if isinstance(b,dict):return isinstance(a,dict) and set(a)==set(b) and all(same(a[k],v) for k,v in b.items())
    return type(a) is type(b) and a==b


def main():
    output=ROOT/'research/connector-cpu-acceptance-v1.json'
    assert not output.exists()
    freeze=read(LAB/'input-freeze.json')
    for item in freeze['files']:assert identity(ROOT/item['path'])==item,item['path']
    cases=read(LAB/'cases.json')['cases'];expected=read(LAB/'expectations.json')
    sys.path.insert(0,str(LAB));import run
    directories=['development-v1','subset-v1','autograd-v1'];manifest_counts={};reports={}
    for dirname in directories:
        base=LAB/'results'/dirname;manifest=read(base/'manifest.json')
        paths=set()
        for item in manifest['files']:
            p=(base/item['path']).resolve()
            assert p.is_relative_to(base.resolve()) and identity(p,base)==item,item['path']
            paths.add(item['path'])
        assert len(paths)==len(manifest['files'])
        assert paths=={p.relative_to(base).as_posix() for p in base.rglob('*') if p.is_file() and p.name!='manifest.json'}
        manifest_counts[dirname]=len(paths);reports[dirname]=read(base/'report.json')
        assert reports[dirname]['passed'] is True
        assert identity(base/'input-copy'/ (LAB/'input-freeze.json').relative_to(ROOT),base)['sha256']==identity(LAB/'input-freeze.json')['sha256']
    full=reports['development-v1'];subset=reports['subset-v1'];auto=reports['autograd-v1']
    assert full['full_matrix'] and full['executed_cases']==66 and full['completed']==38 and full['rejected']==28 and full['unexpected_errors']==0
    assert full['selected_case_ids']==[c['case_id'] for c in cases]
    assert subset['full_matrix'] is False and subset['selected_case_ids']==['R05'] and subset['executed_cases']==1
    for c in cases:
        cid=c['case_id'];trace=read(LAB/f'results/development-v1/cases/{cid}/trace.json')
        assert trace['input']==identity(LAB/c['input'])
        if c['expected_status']=='complete':
            assert trace['status']=='complete' and trace['history']==['decode','validate','compute','complete']
            assert run.compare(trace['result'],expected['success'][cid])['passed'],cid
        else:
            assert {k:trace[k] for k in ['status','stage','error']}==expected['rejections'][cid],cid
    for item in full['source']:assert identity(ROOT/item['path'])==item
    assert identity(ROOT/auto['source']['path'])==auto['source']
    assert auto['check_count']==114 and len(auto['checks'])==114 and auto['device']=='cpu' and auto['torch']=='2.9.1+cpu'
    assert all(c['passed'] and same(c['actual'],c['expected']) for c in auto['checks'])
    extra=read(LAB/'results/development-v1/supplementary.json')
    assert extra['applicable']==14 and all(c['applicable'] and c['passed'] for c in extra['checks'])
    # CLI rejects are not calculated by pipeline; exercise the actual entry point.
    protected=LAB/'results/development-v1/manifest.json';before=protected.read_bytes()
    invalid=[(['--output','results/development-v1'],'existing_output'),
             (['--output','results/must-not-exist-v1','--case','NO_SUCH_CASE'],'unknown_case'),
             (['--output','outside-result-v1'],'outside_results'),
             (['--output','results/must-not-exist-v1','--case','R05','--case','R05'],'duplicate_case')]
    assert not (LAB/'results/must-not-exist-v1').exists() and not (LAB/'outside-result-v1').exists()
    cli=[]
    for args,name in invalid:
        result=subprocess.run([sys.executable,'-X','utf8',str(LAB/'run.py')]+args,cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
        cli.append(dict(name=name,arguments=args,exit_code=result.returncode,stdout=result.stdout,stderr=result.stderr))
        assert result.returncode==2,name
    assert protected.read_bytes()==before and not (LAB/'results/must-not-exist-v1').exists() and not (LAB/'outside-result-v1').exists()
    for item in read(protected)['files']:
        assert identity(protected.parent/item['path'],protected.parent)==item,item['path']
    scripts=[ROOT/f'research/{s}' for s in ['build-connector-inputs-v1.py','build-connector-reference-v1.py','freeze-connector-inputs-v1.py','accept-connector-cpu-v1.py']]+[LAB/s for s in ['pipeline.py','run.py','check_autograd.py']]
    for p in scripts:ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='original_CPU_mechanisms_accepted_not_pretrained_model_or_chapter_acceptance',
                frozen_files_verified=len(freeze['files']),input_freeze=identity(LAB/'input-freeze.json'),
                reference=identity(ROOT/'research/connector-reference-checks-v1.json'),reference_checks=105,
                numpy_cases=66,numpy_completed=38,numpy_expected_rejections=28,numpy_compared_fields=full['fields_checked'],
                numpy_numeric_fields=full['numeric_fields_checked'],cross_case_checks=14,
                autograd_checks=114,autograd_fixture_count=15,autograd_torch=auto['torch'],
                subset_explicitly_not_full_matrix=True,cli_boundary_checks=cli,existing_results_preserved=True,
                manifest_files_verified=manifest_counts,
                artifacts=[identity(LAB/'results'/name/file) for name in directories for file in ['report.json','manifest.json']],
                scripts=[identity(p) for p in scripts],
                scope='NumPy original mechanisms, CPU scalar/tiny autograd, no-grad failure evidence, one SGD step, query finite differences, label CE; not full Transformer/MLLM',
                unverified=['third-party JSON Schema engine unavailable; schema route/key structure and actual Python validation checked',
                            'fixed real checkpoint/processor/tokenizer and complete CPU-to-multiGPU protocol',
                            'full1604 prose, original interactive UI, site integration and browser QA',
                            'independent16xx review'],
                pretrained_models_executed=0,upstream_code_executed=False,cloud_gpu_or_api_used=False,
                unique_datawhale_full_reads_added=0,whole_goal='active full scope; private backup only')
    with output.open('x',encoding='utf-8',newline='\n') as f:f.write(json.dumps(result,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
    print(json.dumps(dict(acceptance=identity(output),frozen_files=78,numpy_cases=66,autograd_checks=114,cli_checks=4,manifest_files_verified=manifest_counts)))


if __name__=='__main__':main()
