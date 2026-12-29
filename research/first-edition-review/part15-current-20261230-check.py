"""Validate the joint Part XV preview, per-lesson data and the set of relevant Node tests."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import re
import subprocess
import sys
from part11_proof import ROOT,HERE,digest,sha,git,read
from part10_audit import BASE
preview=import_module('part15-current-20261230')


def verify():
    result=read(preview.SELF.with_suffix('.json'))
    assert result['driver']==digest(preview.SELF) and result['pin']==preview.PIN
    assert result['released'] and not result['uploaded'] and result['fixtureOnly']
    pages,files=preview.cases()
    assert result['archives']==preview.resources(pages)
    for path,meta in result['archives'].items():
        raw=git(preview.PIN,'docs/public/'+path)
        assert sha(raw)==meta['sha256'] and len(raw)==meta['bytes']
    assert result['inputs']==sha(json.dumps(files,sort_keys=True).encode())
    with patch.object(BASE,'REVISION',preview.PIN):
        for name,data in BASE.frozen_files(set(files)):
            assert sha(data)==files[name]
    tests=set()
    goals=0
    for n,slug,script,lab,previous in pages:
        name=preview.ledger(n)
        driver=import_module(name+'-check')
        tests.update(driver.TESTS)
        text=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        rows=re.split(r'\n\S',text.split('goals:\n')[1])[0].splitlines()
        ledger=(HERE/(name+'.md')).read_text('utf8')
        items=[s.split(' | ')[1] for s in ledger.splitlines() if s.startswith('| [')]
        assert items==[s.removeprefix('  - ') for s in rows] and 4<=len(items)<=9
        goals+=len(items)
        current=result['pages'][str(n)]
        assert current['matchedOriginal']
        assert current['stateHash']==sha(json.dumps(previous['states'],ensure_ascii=False,separators=(',',':')).encode())
        for k in ['states','visits','links']:assert current[k]==len(previous[k])
        if '--individual' in sys.argv:
            subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(name+'-check.py'))],cwd=ROOT,check=True)
    assert goals==74 and len(tests)==27
    for field,count in dict(visits=56,states=4252,links=34).items():
        assert sum(r[field] for r in result['pages'].values())==result['totals'][field]==count
    print(len(pages),'pages',goals,'goals',result['totals'],len(tests),'test files',flush=True)
    subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/'part15-control-replay-20261230-check.py')],cwd=ROOT,check=True)
    subprocess.run(['node',str(HERE/'part15-current-20261230-links.mjs')],cwd=ROOT,check=True)
    if '--node' in sys.argv:
        subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify()
