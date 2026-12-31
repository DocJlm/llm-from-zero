"""Reconcile the two revised lessons with their frozen Part V and VI checks, without rewriting earlier reports."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import subprocess
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
A='docs/zh-cn/course/05-text-language/next-token-objective.md'
B='docs/zh-cn/course/06-transformer/decoder-block.md'
IMPORT="""<script setup>
import PositionRowsLab from '../../../.vitepress/theme/components/PositionRowsLab.vue'
</script>

"""
EXPECTED={A:'13d7bdda18f0719552fca6bc6ade01957ae7abfc8406f47b944c4ff88e07af95',
          B:'9cb2908ac9f3c92cb3413367ae854f96b42df24965d4105838b3814ab55d816a'}


def sha(raw):
    return sha256(raw).hexdigest()


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def verify():
    checked=read('position-rows-20261231-site')
    assert checked['released'] and not checked['fullSite'] and not checked['probe']['errors']
    for name,h in checked['inputs'].items():
        assert sha((ROOT/name).read_bytes())==h,name
    cases=checked['probe']['cases']
    assert len(cases)==8 and sum(r['count'] for r in cases)==768
    assert {(r['width'],r['font']) for r in cases}=={(w,f) for w in [320,390,768,1280] for f in [17,22]}
    assert all(r['layout'][2]==r['font']==r['metrics'][1] and r['back'] and r['count']==96 and
               r['layout'][3]>=44 and r['metrics'][0]>=44 and max(r['firstOverflow'],r['worst'])<=1 for r in cases)
    results={}
    for part,page,tag,end in [(5,A,'window-holes','## 先复算一次更新'),(6,B,'unused-position-rows','## 怎样对应到 nanoGPT')]:
        raw=(ROOT/page).read_bytes()
        assert sha(raw)==EXPECTED[page]
        text=raw.decode()
        h=re.findall(r'^### [^\n]*\{#'+tag+r'\}$',text,re.M)
        assert len(h)==1 and text.count(end)==1
        start=text.index(h[0])
        stop=text.index(end)
        assert start<stop
        earlier=text[:start]+text[stop:]
        if part==6:
            assert earlier.count(IMPORT)==1
            earlier=earlier.replace(IMPORT,'')
        recorded=read(f'part0{part}-goals-20261229-site')['inputs'][page]
        assert sha(earlier.encode())==recorded
        results[page]=recorded
    pages=read('part06-goals-20261229-labs')['pages'][-2:]
    assert sha((ROOT/pages[0]['file']).read_bytes())==pages[0]['sha256']
    assert pages[1]['file']==B and pages[1]['sha256']==results[B]
    print('matched original lessons',results)


def replay():
    sys.path.insert(0,str(HERE))
    legacy=import_module('decoder-calls-20261229')
    saved=read('decoder-calls-20261229')
    assert saved['driver']==sha(legacy.SELF.read_bytes())
    assert sha(legacy.LAB.read_bytes())==saved['inputs'][legacy.LAB.relative_to(ROOT).as_posix()]
    assert legacy.lesson()==saved['lesson'] and legacy.path()==saved['lab28'] and legacy.exact()==saved['exact']
    cmd=[sys.executable,'-I','-B','-X','utf8']
    subprocess.run([*cmd,HERE/'position-rows-20261231.py'],check=True,cwd=ROOT)
    fence=r'^(\x60{3}|~{3})([^\n]*)\n(.*?)^\1[ \t]*$'
    blocks=re.findall(fence,(ROOT/A).read_text('utf8'),re.M|re.S)
    recorded,=[r for r in read('part05-goals-20261229-examples')['pages'] if r['order']==504]
    cases=[]
    for j,(marker,kind,body) in enumerate(blocks):
        if kind!='python':continue
        if j==3:body=blocks[2][2]+'\n'+body
        r=subprocess.run([*cmd,'-c',body],cwd=ROOT,timeout=180,capture_output=True,encoding='utf8')
        if j==3:assert r.returncode==1 and 'ValueError: zip() argument 2 is shorter' in r.stderr
        else:assert r.returncode==0 and not r.stderr,(j,r.stderr[-230:])
        cases.append([j,marker,r.returncode,sha(r.stdout.strip().encode())])
    assert cases==recorded['runs'] and len(cases)==6
    print('matched 504 outputs, including short input, plus 605/606 replay')


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    verify()
    if sys.argv[1:]==['--torch']:replay()
