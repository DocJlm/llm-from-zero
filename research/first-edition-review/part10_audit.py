"""Bind a Part X review ledger to its lesson text, CPU evidence, ZIP and local browser run."""
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile
import json
import re
import subprocess
import sys

BASE=import_module('part09a-goals-20261229-check')
ROOT,HERE=BASE.ROOT,BASE.HERE


def sha(blob):
    return sha256(blob).hexdigest()


def verify(source,rev,orders,tests,checks):
    stem=source.name.removesuffix('-check.py')
    ledger=(HERE/(stem+'.md')).read_text('utf8')
    assert rev in ledger
    table=[]
    for line in ledger.splitlines():
        if line.startswith('| ['):
            item,goal,task,answer=line[2:-2].split(' | ')
            assert len(task)>=9 and len(answer)>=18
            table.append((item,goal))
    for target in re.findall(r'\]\(([^)]+)\)',ledger):
        assert target.startswith('https://') or (HERE/target).is_file(),target
    base='research/first-edition-review/'+stem
    lab,site=[json.loads((ROOT/(base+'-'+kind+'.json')).read_bytes()) for kind in ['labs','site']]
    assert site['released'] and site['fixtureOnly'] and not site['errors'] and not site['uploaded']
    pack=lab['archive']
    names=set(site['inputs']) | set(lab['pages']) | {pack['path']} | set(tests)
    names.update(base+s for s in ('-labs.py','-labs.json','-site.py','-site.js','-site.json'))
    extra=lab.get('extra')
    if extra:
        names.add(extra['path'])
    with patch.object(BASE,'REVISION',rev):
        files=dict(BASE.frozen_files(names))
    assert lab['driver']==sha(files[base+'-labs.py'])
    for group in [lab['pages'],site['inputs']]:
        assert all(sha(files[k])==v for k,v in group.items())
    raw=files[pack['path']]
    assert sha(raw)==pack['sha256'] and len(raw)==pack['bytes']
    if extra:
        small=files[extra['path']]
        assert sha(small)==extra['sha256'] and len(small)==extra['bytes']
        with ZipFile(BytesIO(small)) as other:
            assert other.testzip() is None
    with ZipFile(BytesIO(raw)) as z:
        assert z.testzip() is None
        checks(lab,site,z,files)
    articles={r['order']:r for r in json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
              if r['kind']=='course' and r['order'] in orders}
    goals=[]
    for i in orders:
        entry=articles[i]
        path='docs/zh-cn/'+entry['slug']+'.md'
        assert path in lab['pages'] and path in site['inputs']
        # Normalize line endings only for parsing. The byte hashes above remain exact.
        content=files[path].decode().replace('\r\n','\n')
        header=re.split(r'\n\S',content.split('goals:\n',1)[1],maxsplit=1)[0].splitlines()
        assert header==['  - '+goal for goal in entry['goals']]
        goals.extend((f'[{i}.{j}](../../{path})',goal) for j,goal in enumerate(entry['goals'],1))
    assert goals==table and len(articles)==len(lab['pages'])==len(orders)
    assert len(site['visits'])==4*len(orders)
    known=[pack,extra] if extra else [pack]
    expected=[]
    for width in (320,1280):
        for key in orders:
            page=files['docs/zh-cn/'+articles[key]['slug']+'.md'].decode()
            for obj in known:
                path=obj['path'].removeprefix('docs/public/')
                expected.extend([[width,key,path,obj['bytes'],obj['sha256']]]*page.count('(/'+path+')'))
        for size in (17,22):
            assert sorted(k for w,p,k,d in site['visits'] if w==width and p==size and d<=1)==orders
    assert expected and sorted(expected)==sorted(site['links'])
    assert set(t[2] for t in expected)=={item['path'].removeprefix('docs/public/') for item in known}
    if '--node' in sys.argv:
        subprocess.run(['node','--test','--test-reporter=tap','--test-concurrency=2',*tests],cwd=ROOT,check=True)
    print(orders,len(goals),'goals',len(site['visits']),'views',len(site['states']),'states',len(site['links']),'downloads')
