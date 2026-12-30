"""Check the fixed browser evidence and compare both download revisions with their predecessors."""
from importlib import import_module
from pathlib import Path
import json, sys

pkg=import_module('browser-notices-20261230-packs')
ROOT,archive=pkg.ROOT,pkg.provenance
HERE=Path(__file__).resolve().parent
NAME='browser-notices-20261230'
OUTPUT=HERE/(NAME+'-site.json')
sha=pkg.digest

def read(path):
    return json.loads(path.read_bytes())

def negative():
    rejected=[]
    for path,member in pkg.PATHS.items():
        name=pkg.PUBLIC+path
        old=pkg.unpack(pkg.read_at(pkg.BASE,name))
        now=pkg.unpack(pkg.current(name))
        pkg.compare(path,old,now)
        wheel=next(k for k in now if k.endswith('.whl'))
        for label,key in [('missing',member),('truncated',member),('altered',wheel)]:
            test=now.copy()
            if label=='missing':del test[key]
            else:test[key]=test[key][:-1]
            # Even a coherent local file list must not let new installer bytes through.
            if path==pkg.EVIDENCE:
                metadata=json.loads(test[pkg.INDEX])
                metadata['files']=[dict(file=k,bytes=len(test[k]),sha256=sha(test[k]))
                                   for k in sorted(test) if k!=pkg.INDEX]
                test[pkg.INDEX]=pkg.encode(metadata)
                pkg.verify_table(test)
            try:pkg.compare(path,old,test)
            except AssertionError:rejected.append([path,label])
            else:raise ValueError('accepted changed input: '+label)
    assert len(rejected)==6
    return rejected

def verify(report):
    # The full three-page run predates the clarification of the Lab114 error paths.
    # Bind it to its own immutable driver and receipt. Check the later answer separately.
    edition='a13e7379350b8a92729d393fad7025615faeb953'
    proof=archive.read_at(edition,OUTPUT.relative_to(ROOT).as_posix())
    assert sha(proof)=='65103232547cc77508a930e736ac7273996d7ff39870b9adc97132f201db9483'
    assert proof==OUTPUT.read_bytes() and json.loads(proof)==report
    assert report['driver']==sha(archive.read_at(edition,Path(__file__).resolve().relative_to(ROOT).as_posix()))
    render=HERE/'evidence-buttons-20261230-render.json'
    change=read(render)
    assert change['pin']==edition and change['file']=='docs/zh-cn/labs/multimodal-evidence-assistant.md'
    assert change['before']==report['inputs'][change['file']]
    assert change['after']==sha(pkg.current(change['file']))
    assert change['driver']==sha(render.with_suffix('.mjs').read_bytes())
    assert change['evidence']==sha((HERE/'evidence-buttons-20261230.json').read_bytes())
    assert report['provenance']==sha((HERE/(NAME+'.json')).read_bytes())
    assert report['packageDriver']==sha(Path(pkg.__file__).read_bytes())
    assert report['mutations']==negative()
    for name,value in report['inputs'].items():
        if name==change['file']:
            assert sha(archive.read_at(edition,name))==value
        else:
            assert sha(pkg.current(name))==value,name
    evidence=report['site']
    visit=evidence['browser']
    assert not visit['errors'] and len(visit['events'])==20
    assert len(visit['views'])==26 and max(row[2] for row in visit['views'])==0
    assert evidence['driver']==sha((HERE/(NAME+'-site.py')).read_bytes())
    assert evidence['script']==sha((HERE/(NAME+'-site.js')).read_bytes())
    render=evidence['render']
    assert render['driver']==sha((HERE/(NAME+'-render.mjs')).read_bytes())
    assert len(render['html'])==3 and not render['uploaded'] and not render['completeSite']
    assert len(evidence['screens'])==4 and len(evidence['verified'])==16
    known={Path(k).name:h for k,h in render['copies'].items()}
    for key,h in render['copies'].items():assert sha(pkg.current(pkg.PUBLIC+key))==h
    assert known[archive.NAME]==archive.check_notice()
    for width in (320,1280):
        tags={tag for w,tag,label,visible in visit['events'] if w==width and visible}
        expect={app+'-'+suffix for app in ['study','evidence'] for suffix in ['old','member-0','member-1']}
        assert tags==expect
        group=[(t,n,d) for w,t,n,d in visit['downloads'] if w==width]
        assert len(group)==8 and {t for t,n,d in group if n==archive.NAME}==expect
        assert {n for t,n,d in group}=={archive.NAME,Path(pkg.STUDY).name,Path(pkg.EVIDENCE).name}
        for tag,name,dest in group:
            assert dest==f'{width}-{tag}-{name}' and evidence['verified'][dest]==known[name]
    summary=report['tests']
    assert summary==dict(tests=1212,passed=1212,failed=0,cancelled=0,skipped=0,todo=0)
    print('verified',len(report['inputs']),'changed inputs, 6 mutations, 20 browser cases, 16 downloads')

if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    if len(sys.argv)!=1:raise ValueError('For historical collection, use the original driver at a13e73793')
    pkg.main()
    verify(read(OUTPUT))
