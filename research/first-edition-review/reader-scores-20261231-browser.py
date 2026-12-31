"""Run the same production checks with the new revision and add the five modified sections."""
from importlib import import_module
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

SELF=Path(__file__).resolve()
site=import_module('reader-scores-20261231-site')
goals=import_module('reader-scores-20261231-goals')
earlier=import_module('reader-probes-20261231')
companion=import_module('reader-companion-20261231')
viewport=import_module('reader-viewport-20261231')
http=earlier.http


def previous(work,cli,actions):
    site.build.change.paired(work)
    assert len(set(earlier.past.before.ACTIONS))==sum(map(len,earlier.past.before.GROUPS.values()))==52
    with patch.multiple(earlier,site=site,goals=goals):
        for action in actions:
            if action=='rankings':
                # Exercise the old routes, then the five new sections separately.
                anchors={**site.last.ANCHORS,site.LESSON:['prefix-or-rerun']}
                with patch.object(site,'ANCHORS',anchors):
                    earlier.run(work,cli,[action])
            elif action=='companion':
                predecessor(work,cli)
            elif action=='viewport':
                viewport.run(work,cli)
            elif action=='scores':
                scores(work,cli)
            else:
                earlier.run(work,cli,[action])
    site.build.change.paired(work)


def predecessor(work,cli):
    legacy=companion.legacy
    EXPECTED=companion.EXPECTED
    repo,mark,stage=site.locate(work,True)
    site.build.change.paired(work)
    case=read(repo/legacy.TABLE)[1]
    path=case['path']
    assert path=='labs/155-doorway-world/doorway-assets-v1.zip' and case['previous']==EXPECTED
    key='docs/public/'+path
    tip=mark['source']
    newer,old=site.git(repo,'log','--format=%H',tip,'--',key).decode().splitlines()
    assert old=='bae4bb8ab38e84f3afa087773b0d5f029d5d6796'
    assert not site.git(repo,'merge-base','--is-ancestor',old,newer)
    raw=site.git(repo,'show',old+':'+key)
    assert sha256(raw).hexdigest()==EXPECTED
    assert site.git(repo,'show',newer+':'+key)==site.git(repo,'show',tip+':'+key)
    assert digest(stage/'release'/Path(path).name)==case['current']==digest(repo/key)
    # Read the named predecessor through the declared local base and recheck the delta store.
    with patch.object(legacy.site.driver.source.rec,'READER',old):
        earlier.run(work,cli,['notices'])
    assert (work/'output/playwright/notices/renamed.zip').read_bytes()==raw
    proof=read(work/'browser-notices.json')
    assert proof['tip']==tip and proof['manifest']==mark['manifest']
    assert not proof['visits']['errors']
    site.build.change.paired(work)
    out=work/'reader-companion.json'
    row=dict(author=mark['private'],reader=tip,manifest=mark['manifest'],path=path,
             before=old,after=newer,previous=EXPECTED,latest=case['current'],program=digest(SELF))
    if out.exists():assert row==read(out)
    else:write(out,row)
    earlier.run(work,cli,['features'])


def scores(work,cli):
    repo,mark,stage=site.locate(work,True)
    folder=work/'scores'
    folder.mkdir(exist_ok=True)
    port=http.PORT+26
    plans=[read(HERE/(stem+'.json'))['after']['fresh'] for stem in site.UPDATES[-3:]]
    links={}
    for test in sum(plans,[]):
        links.setdefault(test['target'],test['query'])
    assert len(links)==5 and len(sum(plans,[]))==17
    expected=read(ROOT/'research/manifests/task-variants-20261231.json')['denominators']
    config=dict(base=f'http://127.0.0.1:{port}/llm-from-zero/',tests=links,expected=expected)
    source=SELF.with_suffix('.js')
    script=folder/'instructions.js'
    script.write_text(source.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with patch.object(http,'PORT',port),http.serve(folder,stage/'pages'):
        report=http.cli_run.exercise(str(cli),script)
    assert not report['errors'],report['errors'][:2]
    assert len(report['cases'])==4
    for row in report['cases']:
        assert row['width'] in (320,1280) and row['font'] in (17,22)
        assert len(row['found'])==5 and row['trials']==9 and row['overflow']<=1
    assert {(r['width'],r['font']) for r in report['cases']}=={(w,f) for w in (320,1280) for f in (17,22)}
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/'reader-scores.json',dict(**mark,program=digest(SELF),script=digest(source),report=report))
    print('five revised lessons',len(report['cases']),flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    previous(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True),sys.argv[3:])
