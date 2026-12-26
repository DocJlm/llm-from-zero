"""Replay uploads, pasted digests and privacy checks against the local reader server."""
from collections import defaultdict
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import sys
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
CLI=import_module('lab-directory-20261226').qa.page_check.http.cli_run
PUBLIC=ROOT/'docs/public'
PACKS=ROOT/'docs/.vitepress/media-packs.json'
FORMATS=set(read(PACKS)['formats'])
PROGRAM=SELF.with_suffix('.js')


def inputs(work):
    owners=defaultdict(list)
    for folder in (PUBLIC/'images',PUBLIC/'labs'):
        for f in folder.rglob('*'):
            if f.suffix in FORMATS:owners[digest(f)].append(f.relative_to(PUBLIC).as_posix())
    owners[digest(PUBLIC/'favicon.svg')].append('favicon.svg')
    biggest=max(owners,key=lambda h:len(owners[h]))
    copies=read(PACKS)['archives']
    names={'table':'images/resolution/P1.png','clock':'labs/clock-asr-samples/61-70968-0000-relabelled.wav',
           'spoken':'labs/generated-speech/D02-0007.flac','signal':'labs/104-audio/alias_3k_8k.wav',
           'svg':'favicon.svg','large':sorted(owners[biggest])[0],
           'package':'labs/first-four-labs/first-four-labs.zip'}
    hints={'clock':'Paul-Gabriel Wiener','spoken':'模型合成','signal':'采样与声道','table':'证据笔记'}
    items={}
    for name,path in names.items():
        f=PUBLIC/path
        h=digest(f)
        items[name]=dict(path=path,file=f.as_posix(),hash=h,copies=len(owners[h]),
                         archives=sum(h in v for v in copies.values()),
                         hint=hints.get(name),kind='current' if name=='package' else 'media')
    assert items['large']['copies']==28
    table=items['table']
    raw=Path(table['file']).read_bytes()
    alias,broken=work/'practice-renamed.zip',work/'P1.png'
    alias.write_bytes(raw)
    broken.write_bytes(raw[:-1]+bytes([raw[-1]^1]))
    items['renamed']={**table,'file':alias.as_posix()}
    items['tampered']=dict(path='P1.png',file=broken.as_posix(),hash=digest(broken),kind='unknown')
    return items


def run(work,cli,url):
    assert url.startswith('http://127.0.0.1:') and url.endswith('/llm-from-zero/')
    items=inputs(work)
    params=dict(base=url,folder=work.as_posix(),items=items)
    script=work/'check.js'
    script.write_text(PROGRAM.read_text('utf8').replace('__CONFIG__',json.dumps(params)),'utf8')
    result=CLI.exercise(str(cli),script)
    assert not result['errors'],result['errors'][:5]
    assert len(result['pictures'])==12
    assert [r['width'] for r in result['visits']]==[320,390,768,1280]
    assert all(len(r['states'])==17 and r['requests']==0 for r in result['visits'])
    for pic in result['pictures']:pic['sha256']=digest(work/pic['file'])
    for item in items.values():del item['file']
    result.update(inputs=items,driver=digest(SELF),browser=digest(PROGRAM),index=digest(PACKS))
    write(work/'media-check.json',result)
    print([(r['width'],len(r['states']),r['requests']) for r in result['visits']],result['favicon'],flush=True)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    run(Path(sys.argv[1]).resolve(strict=True),Path(sys.argv[2]).resolve(strict=True),sys.argv[3])
