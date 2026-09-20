"""Read-only frozen-bundle verification; --record-checks creates new validation evidence."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/'labs/38-gemma3n'
READING=ROOT/'research/reading'

def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read(p):return json.loads(p.read_text(encoding='utf-8'))

def record():
    destination=LAB/'validation'
    destination.mkdir(exist_ok=True)
    if any((destination/n).exists() for n in ['checks.json','checks.txt','foreign-cwd.json']):
        raise FileExistsError('validation already exists; do not replace existing evidence')
    run=subprocess.run([sys.executable,'-X','utf8',str(LAB/'checks.py')],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    log=run.stdout+run.stderr
    count=re.search(r'Ran (\d+) tests',log)
    saved=LAB/'results/reference.json'
    before=sha(saved)
    refused=subprocess.run([sys.executable,'-X','utf8',str(LAB/'run_lab.py'),'--output',str(saved)],cwd=ROOT,capture_output=True,text=True,encoding='utf-8')
    foreign=subprocess.run([sys.executable,'-X','utf8',str(LAB/'run_lab.py'),'--output',str(destination/'foreign-cwd.json')],cwd=ROOT.parent,capture_output=True,text=True,encoding='utf-8')
    record=dict(command=[sys.executable,'-X','utf8',str(LAB/'checks.py')],exit_code=run.returncode,
        tests=int(count[1]) if count else 0,code_sha256={p.name:sha(p) for p in sorted(LAB.glob('*.py'))},
        refusal=dict(exit_code=refused.returncode,result_unchanged=sha(saved)==before,message=refused.stderr),
        foreign_cwd=dict(cwd=str(ROOT.parent),exit_code=foreign.returncode,complete_report_equal=read(saved)==read(destination/'foreign-cwd.json')))
    with (destination/'checks.txt').open('x',encoding='utf-8') as f:f.write(log)
    with (destination/'checks.json').open('x',encoding='utf-8') as f:json.dump(record,f,ensure_ascii=False,indent=2);f.write('\n')
    assert run.returncode==0 and record['tests']==27,log
    assert refused.returncode!=0 and record['refusal']['result_unchanged']
    assert foreign.returncode==0 and record['foreign_cwd']['complete_report_equal']

def verify():
    source_rows=read(LAB/'sources.json')['sources']
    for row in source_rows:assert sha(ROOT/row['path'])==row['sha256'],row['path']
    static=read(READING/'gemma3n-topic-static-check.json')
    assert static['allPassed']
    for row in static['pages']:assert sha(ROOT/row['path'])==row['sha256'],row['path']
    result=read(LAB/'results/reference.json')
    for file,digest in result['code_sha256'].items():assert sha(LAB/file)==digest,file
    checks=read(LAB/'validation/checks.json')
    assert checks['exit_code']==0 and checks['tests']==27
    assert checks['foreign_cwd']['complete_report_equal'] and checks['refusal']['result_unchanged']
    assert checks['refusal']['exit_code']!=0
    for file,digest in checks['code_sha256'].items():assert sha(LAB/file)==digest,file
    old_count=0
    for path,key in [('gemma3n-delivery-sha256.json','records'),('gemma-history-topic-freeze.json','files'),('kimi-k3-topic-freeze.json','files')]:
        for row in read(READING/path)[key]:
            assert sha(ROOT/row['path'])==row['sha256'],row['path']
            old_count+=1
    freeze=READING/'gemma3n-topic-freeze.json'
    frozen=0
    if freeze.exists():
        for group in ['files','reference_cache']:
            for row in read(freeze)[group]:
                assert sha(ROOT/row['path'])==row['sha256'],row['path']
                assert (ROOT/row['path']).stat().st_size==row['bytes']
                frozen+=1
    return dict(source_hashes=len(source_rows),old_frozen_paths_unchanged=old_count,frozen_paths_verified=frozen,
                math_expressions=sum(p['mathExpressions'] for p in static['pages']),folded_answers=18,tests=27,
                foreign_cwd_identical=True,refuse_overwrite=True,code_sha256=result['code_sha256'],
                scope='Hash/record verification only; no new full-read or website QA claim')

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-checks',action='store_true')
    args=parser.parse_args()
    if args.record_checks:record()
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
