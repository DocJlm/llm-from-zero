"""Validate the joint Part XI preview, per-lesson data and the set of relevant Node tests."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import re
import subprocess
import sys
from part11_proof import ROOT,HERE,digest,sha,pack,read
from part10_audit import BASE
preview=import_module('part11-current-20261229')


def verify():
    result=read(preview.SELF.with_suffix('.json'))
    assert result['driver']==digest(preview.SELF) and result['pin']==preview.PIN
    assert result['released'] and not result['uploaded'] and result['fixtureOnly']
    assert result['archive']==pack(preview.PIN)[0]
    pages,files=preview.cases()
    assert result['inputs']==sha(json.dumps(files,sort_keys=True).encode())
    with patch.object(BASE,'REVISION',preview.PIN):
        for name,data in BASE.frozen_files(set(files)):
            assert sha(data)==files[name]
    tests=set()
    goals=0
    for n,slug,script,lab,previous in pages:
        name='part11'+chr(ord('a')+n-1101)+'-goals-20261229'
        driver=import_module(name+'-check')
        tests.update(driver.TESTS)
        text=(ROOT/'docs'/(slug+'.md')).read_text('utf8')
        rows=re.split(r'\n\S',text.split('goals:\n')[1])[0].splitlines()
        ledger=(HERE/(name+'.md')).read_text('utf8')
        items=[s.split(' | ')[1] for s in ledger.splitlines() if s.startswith('| [')]
        assert items==[s.removeprefix('  - ') for s in rows] and len(items)==5
        goals+=len(items)
        current=result['pages'][str(n)]
        assert current['matchedOriginal'] and current['downloadUpdated']==(n<=1104)
        assert current['stateHash']==sha(json.dumps(previous['states'],ensure_ascii=False,separators=(',',':')).encode())
        for k in ['states','visits','links']:assert current[k]==len(previous[k])
        if '--individual' in sys.argv and n>1104:
            subprocess.run([sys.executable,'-B','-X','utf8',str(HERE/(name+'-check.py'))],cwd=ROOT,check=True)
    if '--individual' in sys.argv:
        # The first four original ledgers use the previous download index.
        import_module('reader-packages-20261229-history').run()
    assert goals==60 and len(tests)==20
    for field,count in dict(visits=48,states=1312,links=26).items():
        assert sum(r[field] for r in result['pages'].values())==result['totals'][field]==count
    print(len(pages),'pages',goals,'goals',result['totals'],len(tests),'test files',flush=True)
    if '--node' in sys.argv:
        subprocess.run(['node','--test','--test-concurrency=2','--test-reporter=tap',*sorted(tests)],cwd=ROOT,check=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    verify()
