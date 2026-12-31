"""Exercise the release-tag build using the existing reading and browser checks."""
from collections import Counter
from contextlib import contextmanager
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from urllib.parse import urlsplit
from unittest.mock import patch
import json
import re
import subprocess
import sys
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
build=import_module('edition-v1-20270101-build')
history=build.change
git=history.git
ui=import_module('reader-scores-20261231-browser')
site=ui.site
previous=read(history.last.source.segments.RECEIPT)
legacy=site.build
policy=import_module('reader-integrated-20261230-policies')
actions=import_module('reader-scores-20261231-upload')
coverage=import_module('reader-scores-20261231-coverage')
audio=import_module('reader-scores-20261231-audio')
RELEASE='https://github.com/DocJlm/llm-from-zero/releases/download/'
BASE=RELEASE+build.TAG+'/'
OLD=RELEASE+'first-edition-rehearsal/'


@contextmanager
def for_version(work,offset):
    stage,=work.glob('pages-*')
    manifest=read(stage/'manifest.json')
    assert not manifest['uploaded'] and manifest['tag']==build.TAG=='v1.0.0'
    assert all(item['url']==BASE+item['name'] for item in manifest['release'])
    assert len(manifest['release'])==29 and manifest['releaseBytes']==738928433
    assert offset in (0,100,200,300,400,500)
    # Only the old tests' expected URL prefix, input selector and loopback port change.
    # The production builder, package validation and web files are never patched.
    with patch.object(site.driver.prev,'PREVIEW',build.TAG),patch.object(site,'build',build),\
            patch.object(ui.http,'PORT',ui.http.PORT+offset):
        yield
    assert site.driver.prev.PREVIEW=='first-edition-rehearsal'


def compare(work):
    repo,mark,stage=site.locate(work)
    raw=read(stage/'manifest.json')
    old=previous['pages']
    summary=read(work/'pages.json')
    for key in ('catalog','sources','filters','signature','checksums','zipCRC','zipBytes','releaseBytes',
                'placements','widgets','links','nav','notice','credits'):
        assert summary[key]==old[key],key
    assert summary['manifest']==mark['manifest'] and summary['source']==mark['source']
    outputs=stage/'pages'
    rows=read(repo/site.earlier.CATALOG)
    hashes,original=sha256(),sha256()
    assets={r['url']:r['sha256'] for r in raw['release']}
    occurrences=Counter()
    links=[]
    for row in rows:
        slug='zh-cn/'+row['slug']
        data=(outputs/(slug+'.html')).read_bytes()
        main=data[data.index(b'<main '):data.index(b'</main>')+7]
        patched=main.replace(BASE.encode(),OLD.encode())
        hashes.update(sha256(main).digest())
        original.update(sha256(patched).digest())
        if row['slug'] in old['revised']:
            assert sha256(patched).hexdigest()==old['revised'][row['slug']]['main'],slug
        urls=re.findall(r'<a\b[^>]*?\bhref="([^"]+)"',data.decode())
        moved=[url for url in urls if url.startswith(RELEASE)]
        assert len(moved)==data.count(BASE.encode()),slug
        for url in moved:
            assert url in assets and urlsplit(url).query==''
            occurrences[url]+=1
            links.append([slug,url,assets[url]])
    assert len(rows)==560 and len(links)==67 and occurrences.keys()==assets.keys()
    assert hashes.hexdigest()==summary['main']
    assert original.hexdigest()==old['main'],(original.hexdigest(),old['main'])
    # Server HTML alone would miss a wrong URL introduced by Vue after hydration.
    counts=Counter()
    found=set()
    prefix=BASE.encode()
    for f in outputs.rglob('*'):
        if f.suffix not in {'.js','.html','.json','.xml','.css'}:continue
        raw=f.read_bytes()
        assert OLD.encode() not in raw,f.name
        if prefix in raw:
            counts[f.suffix]+=1
            if f.suffix=='.js':
                found.update(url for url in assets if url.encode() in raw)
    assert found==assets.keys(),sorted(assets.keys()-found)
    result=dict(**mark,program=digest(SELF),actual=hashes.hexdigest(),normalized=original.hexdigest(),
                baseline=digest(history.last.source.segments.RECEIPT),pages=len(rows),links=links,assets=assets,files=counts)
    write(work/'compare.json',result)
    print('matched main text and release links',len(rows),len(links),len(found),counts,flush=True)


def policies(work):
    repo,mark,stage=site.locate(work,True)
    proof=mark['transport']['prepared']
    assert proof['tag']==build.TAG and proof['rehearsal'] is False
    assert not proof['uploaded'] and proof['records']['version']=='reader'
    result={}
    for version,root,revision in [('author',ROOT,mark['private']),('reader',repo,mark['source'])]:
        for key in ('publishing/record_sets.py','scripts/verify-records.py','scripts/verify-profile-copies.py',
                    'publishing/site_release.py','scripts/pages-downloads.json','docs/public/labs/archive-checksums.txt'):
            assert (root/key).read_bytes()==git(root,'show',revision+':'+key)
        cmd=[sys.executable,'-I','-B','-X','utf8','-c',policy.PROBE,revision,str(stage)]
        r=json.loads(subprocess.check_output(cmd,cwd=root,env=site.driver.prev.clean_env(),timeout=360))
        assert r['rehearsal']==dict(proof['records'],version=version)
        assert r['release']==('reader-required' if version=='author' else proof['records'])
        result[version]=r
    assert digest(stage/'manifest.json')==mark['manifest']
    write(work/'policies.json',dict(script=digest(SELF),fixture=digest(policy.SELF),manifest=mark['manifest'],
          commit=mark['source'],private=mark['private'],uploaded=False,checks=result))
    print('release rule rejected author, accepted reader',flush=True)


def run(work,offset,cli,args):
    with for_version(work,offset):
        for action in args:
            if action=='pages':site.pages(work)
            elif action=='compare':compare(work)
            elif action=='coverage':coverage.run(work)
            elif action=='search':site.search(work)
            elif action=='policies':policies(work)
            elif action=='audio':audio.inspect(work,cli)
            elif action=='upload':actions.run(work,str(cli))
            else:
                # The course evidence is pinned to the last change to the lessons.
                # The new commits must not have altered any input to the site.
                if action=='goals':
                    assert not git(ROOT,'diff','--name-only',legacy.change.PIN,history.PIN,'--','docs')
                ui.previous(work,cli,[action])
            print('passed',action,flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    history.run.h.b.repo.last.shell()
    work=Path(sys.argv[1]).resolve(strict=True)
    history.paired(work)
    run(work,int(sys.argv[2]),Path(sys.argv[3]).resolve(strict=True),sys.argv[4:])
