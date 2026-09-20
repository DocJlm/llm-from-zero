"""Freeze this bounded research package or verify its exact bytes (no model run)."""
from pathlib import Path
import argparse
import hashlib
import json
import subprocess

ROOT = Path(__file__).resolve().parents[1]
FREEZE = ROOT / 'research/reading/task-arithmetic-primary-freeze.json'
PAPER = ROOT / 'research/manifests/merging-primary-task-arithmetic-v3.json'
CODE = ROOT / 'research/manifests/task-arithmetic-primary-code.json'
REPO = ROOT / '.references/merging-primary/task-arithmetic-code/repository'
EXPECTED = '826a64c67082fab0f40628233287948f0f8d7fa3'

def identity(p):
    data = p.read_bytes()
    return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest()}

def check(item):
    assert identity(ROOT/item['path']) == {k:item[k] for k in ['path','bytes','sha256']}, item['path']

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    assert subprocess.check_output(['git','-C',str(REPO),'rev-parse','HEAD'],text=True).strip()==EXPECTED
    assert not subprocess.check_output(['git','-C',str(REPO),'status','--porcelain'],text=True).strip()
    if args.verify:
        d=json.loads(FREEZE.read_text(encoding='utf-8'))
    else:
        original=json.loads(PAPER.read_text(encoding='utf-8'))
        sources=[original['sources']['abs'],original['sources']['pdf']]
        for page in original['pages']:
            sources.extend([page['text'],page['image']])
        sources.append(identity(PAPER))
        code=json.loads(CODE.read_text(encoding='utf-8'))
        sources.extend({k:i[k] for k in ['path','bytes','sha256']} for i in code['tracked_files'])
        for i in sources: check(i)
        artifact_paths=[]
        for folder,pattern in [('research','task-arithmetic-primary-*'),('research/manifests','task-arithmetic-primary-*'),('research/reading','task-arithmetic-primary-*')]:
            artifact_paths.extend(p for p in (ROOT/folder).glob(pattern) if p.is_file() and p!=FREEZE)
        d={'schema':'task-arithmetic-research-freeze-v1',
           'paper':'2212.04089v3','code_commit':EXPECTED,
           'reading':{'paper_pages':31,'figures':20,'tables':12,'code_files_full_read':21,'code_lines_full_read':2548},
           'checks':{'count':22,'scope':'original arithmetic and tiny tensor API; no model loading/training or measured quality/resources'},
           'artifacts':[identity(p) for p in sorted(artifact_paths)],
           'sources':sources}
        with FREEZE.open('x',encoding='utf-8',newline='\n') as stream:
            json.dump(d,stream,ensure_ascii=False,indent=2)
            stream.write('\n')
    for item in d['artifacts']+d['sources']: check(item)
    print(json.dumps({'freeze':identity(FREEZE), 'artifacts':len(d['artifacts']), 'sources':len(d['sources']),
        'all_exact':True,'verified_bytes':sum(i['bytes'] for i in d['artifacts']+d['sources'])},ensure_ascii=False))

if __name__=='__main__':
    main()
