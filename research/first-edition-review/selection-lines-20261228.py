"""Inspect narrow line breaks with a temporary CSS override, leaving the tested site unchanged."""
from importlib import import_module
import json
from pathlib import Path
from hashlib import sha256
import sys
from part17_reader_zip import ROOT,HERE,read,write,digest

site=import_module('selection-site-20261228')
SELF=Path(__file__).resolve()
JS=SELF.with_suffix('.js')
CHANGES=[
    [
        "RepairWeights",
        ".metric span { color:var(--vp-c-brand-1); text-wrap:balance; }",
        ".metric span { display:block; color:var(--vp-c-brand-1); text-wrap:balance; word-break:keep-all; }"
    ],
    [
        "GalleryLabelLab",
        ".gallery-groups .merged { margin:.6rem 0 0; font-weight:600; }",
        ".gallery-groups .merged { margin:.6rem 0 0; font-weight:600; text-wrap:balance; word-break:keep-all; }"
    ]
]


def check(work,cli):
    build,stage=site.locate(work)
    http=site.v.http
    files={}
    css={}
    for name,before,after in CHANGES:
        path=ROOT/('docs/.vitepress/theme/components/'+name+'.vue')
        src=path.read_bytes()
        assert src.count(before.encode())==1
        files[name]=dict(before=digest(path),after=sha256(src.replace(before.encode(),after.encode())).hexdigest())
        css[name]=after
    script=work/'try-lines.js'
    config=dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),css=css)
    script.write_text(JS.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,stage/'pages'):
        result=http.cli_run.exercise(str(cli),script)
    rows=result['checks']
    assert len(rows)==16 and not result['errors']
    for x in rows:
        if x['file']:
            print(x)
            x['picture']=digest(work/x['file'])
        assert len(x['after'])==(2 if x['key']=='RepairWeights' else 1)
        for s in x['after']:
            assert s['spill']<=1 and all(len(line)>1 for line in s['lines']),x
            assert any(('个百分点' if x['key']=='RepairWeights' else '6 / 7') in line for line in s['lines']),x
    write(work/'style-lines.json',dict(manifest=build['manifest'],program=digest(SELF),driver=digest(JS),files=files,rows=rows))


if __name__=='__main__':
    if not __debug__:raise ValueError('enable assertions')
    check(*[Path(x).resolve(strict=True) for x in sys.argv[1:]])
