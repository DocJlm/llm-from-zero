"""Measure the outline hit target at three positions per window, before and after the CSS change."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import sys
from part17_reader_zip import ROOT,read,write,digest

SELF=Path(__file__).resolve()
SCRIPT=SELF.with_suffix('.js')
CSS='docs/.vitepress/theme/style.css'
http=import_module('reader-scores-20261231-browser').http
github=import_module('reader-scores-20261231-history').git
OLD='07d1c2e95138d18d27b60949a1cf894ce407e429'
OLD_TIP='a2aa6b3c6507bb0cb19acc9ec1111c977969115a'


def rule():
    old=github(ROOT,'show',OLD+':'+CSS)
    current=(ROOT/CSS).read_bytes()
    left=old.index(b'/* Keep the focused control')
    right=current.index(b'/* Keep the focused control')
    assert current[:left]+current[right:]==old
    assert current[left:right].count(b'max-height:')==1 and b'.VPDocAsideOutline' in current[left:right]
    return current[left:right].decode()


def inspect(work,cli,probe):
    stage,=work.glob('pages-*')
    build=read(work/'build.json')
    repo=work/'reader'
    assert digest(stage/'manifest.json')==build['manifest']
    assert build['source']==github(repo,'rev-parse','HEAD').decode().strip()
    states=['original','probe'] if probe else ['shipped']
    if probe:
        assert build['source']==OLD_TIP and (repo/CSS).read_bytes()==github(ROOT,'show',OLD+':'+CSS)
    else:
        assert build['source']!=OLD_TIP and (repo/CSS).read_bytes()==(ROOT/CSS).read_bytes()
    directory=work/'output/playwright'/('outline-'+states[-1])
    directory.mkdir(parents=True,exist_ok=True)
    port=5214
    conf=dict(folder=directory.as_posix(),base=f'http://127.0.0.1:{port}/llm-from-zero/',
              style=rule() if probe else '',slug='assistant-research-project',states=states)
    code=directory/'case.js'
    raw=SCRIPT.read_text('utf8')
    code.write_text(raw.replace('__CONFIG__',json.dumps(conf)),encoding='utf8')
    with patch.object(http,'PORT',port),http.serve(directory,stage/'pages'):
        observed=http.cli_run.exercise(str(cli),code)
    assert not observed['errors']
    cases=observed['results']
    assert len(cases)==11*len(states)
    for name in states:
        selected=[r for r in cases if r['k']==name]
        wide=[r for r in selected if r['width']>=1280]
        assert len(wide)==7 and len(selected)==11
        assert all(r['horizontal']<=1 for r in selected)
        assert all(r['rightGap']>=12 and not r['last'] for r in selected if r['width']<1280)
        if name=='original':
            assert any(r['obscured'] for r in wide)
            continue
        for row in wide:
            assert not row['overlap'] and not row['obscured'] and row['bottomGap']>=12,row
            assert row['last']['hit'] and row['last']['inside'] and all(row['end'].values()),row
    result=dict(source=build['source'],manifest=build['manifest'],probe=probe,
                program=digest(SELF),script=digest(SCRIPT),css=digest(ROOT/CSS),report=observed,
                images={p.name:digest(p) for p in directory.glob('*.png')},online=False)
    write(work/('outline-'+states[-1]+'.json'),result)
    print([(s,sum(r['obscured'] for r in cases if r['k']==s)) for s in states],len(result['images']))


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    assert sys.argv[3:] in ([],['--probe'])
    inspect(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True),bool(sys.argv[3:]))
