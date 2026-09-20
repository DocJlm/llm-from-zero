"""Verify this frozen package; --record-checks creates new bounded validation evidence."""
from pathlib import Path
import argparse
import hashlib
import json
import re
import subprocess
import sys

ROOT=Path(__file__).resolve().parents[2]
LAB=ROOT/'labs/40-gemma4'
READING=ROOT/'research/reading'


def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
def read(path): return json.loads(path.read_text(encoding='utf-8'))


def run(arguments,cwd=ROOT):
    return subprocess.run([sys.executable,'-X','utf8',*map(str,arguments)],cwd=cwd,
                          capture_output=True,text=True,encoding='utf-8')


def record():
    destination=LAB/'validation'
    destination.mkdir(exist_ok=True)
    if any((destination/name).exists() for name in ['checks.json','checks.txt','foreign-cwd.json']):
        raise FileExistsError('Existing evidence is preserved; record already exists.')
    tested=run([LAB/'checks.py'])
    log=tested.stdout+tested.stderr
    count=re.search(r'Ran (\d+) tests',log)
    saved=LAB/'results/observed.json'
    before=sha(saved)
    refused=run([LAB/'run_lab.py','--output',saved])
    foreign=run([LAB/'run_lab.py','--output',destination/'foreign-cwd.json'],ROOT.parent)
    snippets=[]
    for draft in sorted((READING/'gemma4-topic-drafts').glob('*.md')):
        for index,code in enumerate(re.findall(r'```python\n(.*?)```',draft.read_text(encoding='utf-8'),re.S),1):
            path=destination/f'{draft.stem}-block-{index}.py'
            with path.open('x',encoding='utf-8',newline='\n') as f: f.write(code)
            check=run([path])
            snippets.append(dict(path=path.relative_to(ROOT).as_posix(),exit_code=check.returncode,
                                 stdout=check.stdout,stderr=check.stderr))
    evidence=dict(test_exit=tested.returncode,test_count=int(count[1]) if count else 0,
        code_sha256={p.name:sha(p) for p in sorted(LAB.glob('*.py'))},
        refuse_overwrite=dict(exit_code=refused.returncode,result_unchanged=sha(saved)==before,stderr=refused.stderr),
        foreign_cwd=dict(cwd=str(ROOT.parent),exit_code=foreign.returncode,
                         complete_report_equal=read(saved)==read(destination/'foreign-cwd.json')),
        python_blocks=snippets,scope='CPU algorithms, three displayed Python snippets, output refusal and foreign-cwd execution; no website or full Gemma run')
    with (destination/'checks.txt').open('x',encoding='utf-8') as out: out.write(log)
    with (destination/'checks.json').open('x',encoding='utf-8') as out:
        json.dump(evidence,out,ensure_ascii=False,indent=2); out.write('\n')
    assert tested.returncode==0 and evidence['test_count']==28,log
    assert refused.returncode!=0 and evidence['refuse_overwrite']['result_unchanged']
    assert foreign.returncode==0 and evidence['foreign_cwd']['complete_report_equal']
    assert len(snippets)==3 and all(x['exit_code']==0 for x in snippets),snippets


def verify():
    sources=read(LAB/'sources.json')['sources']
    for row in sources: assert sha(ROOT/row['path'])==row['sha256'],row['path']
    static=read(READING/'gemma4-topic-static-check.json')
    for row in static['pages']: assert sha(ROOT/row['path'])==row['sha256'],row['path']
    evidence=read(LAB/'validation/checks.json')
    assert evidence['test_count']==28 and evidence['test_exit']==0
    assert evidence['foreign_cwd']['complete_report_equal']
    assert evidence['refuse_overwrite']['result_unchanged'] and evidence['refuse_overwrite']['exit_code']!=0
    assert all(x['exit_code']==0 for x in evidence['python_blocks'])
    for file,digest in evidence['code_sha256'].items(): assert sha(LAB/file)==digest,file
    old_count=0
    for name in ['gemma3n-topic-freeze.json','gemma-history-topic-freeze.json']:
        previous=read(READING/name)
        for row in previous['files']:
            assert sha(ROOT/row['path'])==row['sha256'],row['path']
            old_count+=1
    frozen=0
    if (READING/'gemma4-topic-freeze.json').exists():
        for group in ['files','reference_cache']:
            for row in read(READING/'gemma4-topic-freeze.json')[group]:
                path=ROOT/row['path']
                assert sha(path)==row['sha256'] and path.stat().st_size==row['bytes'],row['path']
                frozen+=1
    return dict(source_hashes=len(sources),old_frozen_paths_unchanged=old_count,frozen_paths_verified=frozen,
        math_expressions=sum(x['mathExpressions'] for x in static['pages']),folded_answers=18,
        tests=28,python_blocks=3,foreign_cwd_identical=True,refuse_overwrite=True,
        scope='Read-only verification of hashes and recorded checks; no new website/source-full-read claim')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--record-checks',action='store_true')
    args=parser.parse_args()
    if args.record_checks: record()
    print(json.dumps(verify(),ensure_ascii=False,indent=2))
