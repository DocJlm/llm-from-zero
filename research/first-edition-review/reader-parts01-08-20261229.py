"""Inspect incremental inputs and the updated reader bundle before rebuilding the full site.

No reader history is written. The only reviewed scanner hit is an exact template
file and line. Other paths, rows or field categories require their own review.
"""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
PIN='0f28f15e773160dea13aecfbf220dbaa53e3cd9c'
BASE='13458a92b631f1491f077cff15a189972d922dd6'
TEMPLATE='research/first-edition-review/part02-goals-20261229-jupyter.js'
TEMPLATE_SHA='fb0d2fd3d5fb82e40cc1198145bbe23c238c687d9efe812037f40844c5e6346c'


def check_hits(temp,files,changes):
    rows=read(temp/'delta-fields.json')
    assert rows==[dict(paths=[TEMPLATE],member=[],hits=[['literal_assignment',5]])]
    blobs={oid for _,chunk in changes for name,_,_,_,oid in chunk if name==TEMPLATE}
    oid,=blobs
    assert digest(files[oid])==TEMPLATE_SHA
    raw=files[oid].read_text('utf8')
    assert raw.count('__ACCESS__')==1
    assert raw.splitlines()[4].endswith("'+encodeURIComponent(__ACCESS__))")
    return dict(template=TEMPLATE,sha256=TEMPLATE_SHA,placeholderLine=5)


def scan(tmp):
    h=DRIVER.h
    changes=h.his.transitions(git(ROOT,*h.his.RAW[:-1],BASE+'..'+PIN))
    assert len(changes)==19 and changes[-1][0]==PIN
    blocked,_=h.verify.verify()
    files,counts=DRIVER.trial.delta(tmp,changes,{},blocked)
    hit=check_hits(tmp,files,changes)
    touched={name for _,chunk in changes for name,_,_,_,_ in chunk}
    assert counts['objects']==len(files)==221 and len(touched)==204 and len(blocked)==34
    assert counts['members']==24 and counts['field_files']==1
    assert {n for n in touched if n.endswith('.zip')}=={'docs/public/'+live.TEXT_ZIP}
    assert DRIVER.p.MANIFEST not in touched
    masked=set()
    for _,chunk in changes:
        for name,_,_,mode,oid in chunk:
            assert mode=='100644'
            if DRIVER.trial.identify('blob',files[oid].read_bytes())!=oid:
                assert name=='HANDOFF.md'
                masked.add(oid)
    assert len(masked)==counts['new_handoffs']==9
    courses=[p for p in read(ROOT/'docs/.vitepress/theme/data/catalog.json') if p['kind']=='course' and p['order']<900]
    assert len(courses)==67 and sum(len(p['goals']) for p in courses)==294
    assert {n for n in touched if n.startswith('docs/zh-cn/')}=={
        'docs/zh-cn/'+p['slug']+'.md' for p in courses} | {'docs/zh-cn/labs/practice-audit.md'}
    return dict(changes=len(changes),distinctPaths=len(touched),inspected=counts,reviewed=hit,
                excludedObjectCount=len(blocked),courses=len(courses),goals=294)


def paired():
    def source(rev,name):
        return git(ROOT,'show',rev+':docs/public/'+name)
    chart='labs/archive-checksums.txt'
    current=source(PIN,chart)
    old=source(BASE,chart)
    assert current==live.CHART.read_bytes()
    assert current.count(live.TEXT_NOW.encode())==1
    assert current.replace(live.TEXT_NOW.encode(),live.TEXT_BEFORE.encode())==old
    assert live.DIGEST[live.TEXT_ZIP]==live.TEXT_NOW and len(live.DIGEST)==201
    before,after=[source(rev,live.TEXT_ZIP) for rev in (BASE,PIN)]
    assert sha256(before).hexdigest()==live.TEXT_BEFORE and sha256(after).hexdigest()==live.TEXT_NOW
    with ZipFile(BytesIO(before)) as a,ZipFile(BytesIO(after)) as b:
        assert a.testzip() is None and b.testzip() is None
        names=set(a.namelist())
        assert names<=set(b.namelist()) and len(names)==len(a.namelist())==23 and len(b.namelist())==24
        extra=sorted(set(b.namelist())-names)
        changed=sorted(n for n in names if a.read(n)!=b.read(n))
        assert extra==['text-language/labs/21-language-objectives/verify_step.py']
        assert changed==['text-language/START.txt','text-language/labs/21-language-objectives/README.md']
        assert b.read(extra[0])==(ROOT/extra[0].split('/',1)[1]).read_bytes()
    return dict(previous=live.TEXT_BEFORE,current=live.TEXT_NOW,added=extra,changed=changed,
                chartBefore=sha256(old).hexdigest(),chartAfter=sha256(current).hexdigest())


def rounding(torch_check):
    """Also callable inside the new reader worktree, where old author commits are absent."""
    old=import_module('greedy-rounding-20261229')
    prior=read(old.OUT)
    reference=read(HERE/'part05-goals-20261229-examples.json')
    lab,package=old.load_lab()
    assert package==reference['package']=='a937e5687c0908df0d6cbfa5a5c2b4bb8b73f0ff0b91a4690c1972e12ff43554'
    assert prior['zip']==reference['scoring']['priorZip'] and prior['zip']!=package
    assert digest(old.SELF)==prior['program'] and digest(old.LAB)==prior['lab']
    rows=list(old.examples(lab))
    assert rows==prior['rows'] and len(rows)==12 and old.replay(lab)==prior['demo']
    if torch_check:
        assert old.torch_cpu(rows)==prior['torch']
    return dict(zip=package,rows=len(rows),torchChecked=torch_check)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if '--reader-rounding' in sys.argv:
        print(rounding('--torch' in sys.argv))
    else:
        import relocation_inputs as live
        DRIVER=import_module('reader-update-20261229-delta')
        assert DRIVER.PIN==BASE
        git=DRIVER.git
        with TemporaryDirectory(prefix='reader-inputs08-') as tmp:
            result=scan(Path(tmp))
        assert not Path(tmp).exists()
        data=dict(base=BASE,author=PIN,driver=digest(SELF),relocation=digest(Path(live.__file__)),
                  scan=result,downloads=paired(),rounding=rounding(False),released=True,
                  readerBuilt=False,uploaded=False)
        if '--record' in sys.argv:
            write(SELF.with_suffix('.json'),data)
        assert data==read(SELF.with_suffix('.json'))
        print(data['scan']['inspected'],data['rounding'],'released')
