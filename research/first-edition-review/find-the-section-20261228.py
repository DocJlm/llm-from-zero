"""Verify four textbook edits before replaying the dated Python and JS examples."""
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import json
import re
import subprocess

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
read=lambda p:json.loads(p.read_bytes())
hashof=lambda payload:sha256(payload).hexdigest()
receipt=lambda side:read(SELF.with_name(SELF.stem+'-'+side+'.json'))


def replay():
    baseline=read(SELF.with_name('reader-lessons-20261228.json'))
    before,after=receipt('before'),receipt('after')
    assert before['before'] is True and after['before'] is False
    assert before['checked']==after['checked'] and len(before['checked'])==4
    assert before['serial']==baseline['search']['equivalentContent']['serial']['sha256']
    for row in (before,after):
        assert row['source']==baseline['build']['private'] and row['prior']==baseline['source']
        assert hashof(SELF.with_suffix('.mjs').read_bytes())==row['program']
        assert row['titles']==row['pages']==560 and row['documents']==9674
        assert row['parts']==(189 if row['before'] else 190)
        assert row['segments']['terms']>0 and row['segments']['bytes']>row['segments']['largest']>0
        assert row['targets']==92 and row['priorFirst']==97 and row['queries']==758
        assert len(row['empty'])==3
    assert before['empty']==after['empty']
    assert len(after['rows'])==10
    for spec,a,b in zip(baseline['search']['added']['rows'],before['rows'],after['rows'],strict=True):
        assert a['query']==b['query']==spec['query'] and a['rank']==spec['rank']
        assert b['rank']==1
        assert (b['first'] if '#' in spec['target'] else b['first'].split('#')[0])==spec['target']
    assert len(after['shared'])==3 and after['shared']==before['shared']
    assert sorted(r['rank'] for r in after['shared'])==[1,1,3]
    first=import_module('opening-cases-20261227')
    grad=import_module('two-gradients-20261227')
    original=read(first.SELF.with_suffix('.json'))
    previous=read(grad.SELF.with_suffix('.json'))
    assert first.digest(first.SELF)==original['program'] and first.digest(grad.SELF)==previous['driver']
    assert grad.PAGES==previous['pages']
    assert {p.name:first.digest(p) for p in (first.EXAMPLE,first.LAB,first.INDEX)}==original['inputs']
    versions={value['path']:value['sha256'] for value in original['pages'].values()}
    versions.update(grad.PAGES)
    for row in after['checked']:
        path=row['path']
        saved=subprocess.check_output(['git','--no-replace-objects','show',before['source']+':'+path],cwd=ROOT)
        current=(ROOT/path).read_bytes()
        assert hashof(saved)==row['before'] and hashof(current)==row['after']
        if path.startswith('docs/zh-cn/papers/'):
            assert path in ('docs/zh-cn/papers/minimax-speech.md','docs/zh-cn/papers/bge-m3.md')
            continue
        assert row['before']==versions[path]
        changes=[(a,b) for a,b in zip(saved.splitlines(),current.splitlines(),strict=True) if a!=b]
        assert len(changes)==1 and re.findall(rb'\x60{3}.*?\x60{3}',saved,re.S)==re.findall(rb'\x60{3}.*?\x60{3}',current,re.S)
        versions[path]=row['after']
    assert all(first.digest(ROOT/path)==expected for path,expected in versions.items())
    first.torch.set_num_threads(1)
    assert first.answer()==original['supervision'] and first.handbook()==original['packing']
    assert first.sizes()==original['weights'] and first.steps()==original['training']
    pinned=grad.PAGES
    try:
        grad.PAGES={p:versions[p] for p in pinned}
        assert grad.snippets()==previous['stdout']
        assert grad.branches()==previous['branches'] and grad.compare()==previous['average']
    finally:
        grad.PAGES=pinned
    print('matched',len(versions),'pages',len(original['packing']),'handbook cases',
          len(previous['stdout']),'snippets',len(after['rows']),'queries')


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Use enabled assertions')
    replay()
