"""Run the previous suite and the three new exercises on the same staged production pages."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

site=import_module('reader-site-20261231')
past=import_module('reader-delivery-20261230-check')
archive=import_module('archived-notices-20261231')
goals=import_module('reader-goals-20261231')
http=past.http
SELF=Path(__file__).resolve()


def requests(work):
    check=import_module('reader-delivery-20261230-http')
    with patch.object(check,'site',site):
        check.verify(work)
        root,mark,stage=site.locate(work,True)
        folder=work/'all-local'
        folder.mkdir(exist_ok=True)
        port=http.PORT+18
        with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
            result=check.stream(work,root,mark,stage,port)
        write(work/'served.json',result)
        print('local download tree',result['tree'],flush=True)


def exercise(work,cli,action):
    repo,mark,stage=site.locate(work)
    holder=work/('check-'+action)
    holder.mkdir(exist_ok=True)
    output=stage/'pages'
    port=http.PORT+dict(archive=24,signals=25,prefix=26)[action]
    route='zh-cn/resources/'
    def proof(file):
        rel=file.relative_to(ROOT).as_posix()
        assert file.read_bytes()==site.git(repo,'show',mark['source']+':'+rel)
        return digest(file)
    if action=='archive':
        with patch.object(http,'PORT',port):
            data=archive.exercise(holder,cli,output,route)
        assert data['rows']==read(archive.SELF.with_suffix('.json'))['rows']
        for name,h in archive.inputs().items():
            assert proof(ROOT/name)==h
        script=archive.JS
    else:
        folder=holder/'output/playwright'
        folder.mkdir(parents=True,exist_ok=True)
        cfg=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',folder=folder.as_posix())
        if action=='signals':
            script=archive.signal.JS
            evidence=script.with_suffix('.json')
            proof(evidence)
            expected=read(evidence)
            cfg.update(items=expected['items'])
            for row in cfg['items']:
                assert digest(output/row['path'])==row['sha']
                assert digest(output/row['note'])==expected['archives'][row['family']]['note']
            text=script.read_text('utf8')
            assert text.count("base+'notice")==2
            text=text.replace("base+'notice","base+'"+route)
        else:
            assert action=='prefix'
            script=HERE/'rag-prefix-20261230.js'
            text=script.read_text('utf8')
            cfg.update(route='zh-cn/'+site.LESSON)
        assert text.count('__CONFIG__')==1
        src=holder/'probe.js'
        src.write_text(text.replace('__CONFIG__',json.dumps(cfg)),encoding='utf8')
        with patch.object(http,'PORT',port),http.serve(holder,output):
            data=http.cli_run.exercise(str(cli),src)
        assert not data['errors'],data['errors'][:3]
        if action=='signals':
            assert data['visits']==expected['visits'] and len(data['visits'])==22
            assert data['exercises']==expected['exercises'] and len(data['exercises'])==2
            data['downloads']={k:digest(folder/k) for k in expected['downloads']}
            assert data['downloads']==expected['downloads'] and len(data['downloads'])==4
        else:
            rows=data['checks']
            assert len(rows)==4 and {(r['width'],r['font']) for r in rows}=={(w,z) for w in (320,1280) for z in (17,22)}
            for row in rows:
                assert row['returned'] and row['depths']==[1,3] and row['state']['formulas']==44
                assert row['state']['overflow']<=1 and row['prompt']['overflow']<=1
                assert row['prompt']['count']==3 and row['prompt']['visible']
            data['screens']={p.name:digest(p) for p in folder.glob('*.png')}
            assert len(data['screens'])==4
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/('exercise-'+action+'.json'),dict(**mark,script=proof(script),program=digest(SELF),data=data))
    print('confirmed',action,flush=True)


def run(work,cli,commands):
    for command in commands:
        if command=='http':
            requests(work)
        elif command=='goals':
            goals.run(work,cli)
        elif command=='later-sizes':
            check=import_module('reader-delivery-20261230-sizes')
            # Revisit exactly the six pages from the preceding edition.
            with patch.object(check.site,'build',site.build):
                check.sample(work,cli)
        elif command in ('signals','prefix','archive'):
            exercise(work,cli,command)
        else:
            with patch.object(past,'site',site):
                past.run(work,cli,[command])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    work=Path(sys.argv[1]).resolve(strict=True)
    site.build.change.isolation(work/'incoming.git')
    assert len(set(past.before.ACTIONS))==sum(map(len,past.before.GROUPS.values()))==52
    run(work,Path(sys.argv[2]).resolve(strict=True),sys.argv[3:])
