"""Create path-labelled reader revisions. Only process the fixed earlier objects specified below."""
from collections import Counter
from hashlib import sha256
from importlib import import_module
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import copy
import json
import re
import subprocess

from part17_reader_zip import ROOT,HERE,digest,read,write

lab = import_module('lab122-reader-revision-20261214')
pr = import_module('profile-rehearsal-20261214')
PIN = '7d286546718be3ae0efdc6c0da5fdb5e9cfbd680'
PUBLIC = 'docs/public/'
CHECKS = PUBLIC+'labs/archive-checksums.txt'
PLAN = 'scripts/pages-downloads.json'
EARLIER = HERE/'profile-packages-20261214.json'
LAB122 = lab.MAIN.removeprefix(PUBLIC)
MAIN = sorted(set(read(EARLIER)['notices']['updated_active'])-{LAB122})
LOOSE = ['labs/130-glmv-curriculum-sampling/source-manifest-v1.json',
         'labs/131-glm5-async-credit/source-manifest-v1.json',
         'labs/148-rule-drafts/references/run-summary.json']
WAREHOUSE = 'labs/157-warehouse-route/'
SOURCE = WAREHOUSE+'source-manifest-v2.json'
DEPS = [WAREHOUSE+'download-manifest-v'+str(i)+'.json' for i in (2,3)]
MANIFESTS = ('MANIFEST.json','SOURCE-MANIFEST.json','154-star-surface/PACKAGE_MANIFEST.json')


def sha(v):
    return sha256(v).hexdigest()


def earlier(name):
    return subprocess.check_output(['git','--no-optional-locks','show',PIN+':'+name],cwd=ROOT)


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode()


def find_user():
    names = {m.group(2) for m in lab.USER.finditer(earlier(PUBLIC+LOOSE[0]))}
    user, = names
    assert user.isalnum()
    return re.compile(rb'[a-z]:(?:/|\\{1,2})users(?:/|\\{1,2})'+re.escape(user)+rb'(?=[\\/])',re.I),len(user)


def manifest(data):
    which = [k for k in MANIFESTS if k in data]
    if not which:
        return None
    key, = which
    doc = json.loads(data[key])
    records = doc['files'] if 'files' in doc else doc['members']
    prefix = '154-star-surface/' if key.startswith('154-') else ''
    rows = {prefix+r['path']:r for r in records}
    assert len(rows) == len(records) and rows.keys() == data.keys()-{key}
    for name,row in rows.items():
        assert row['bytes'] == len(data[name]) and row['sha256'] == sha(data[name])
    return key,doc,rows


def make_archive(path, raw, mask):
    with ZipFile(BytesIO(raw)) as z:
        members = z.namelist()
        assert len(set(members)) == len(members)
        files = {k:z.read(k) for k in members}
        manifest(files)
        direct = {k:sha(v) for k,v in files.items() if k.lower().endswith(('.json','.raw','.log','.stdout'))
                  and mask[0].search(v)}
        assert direct
        clean, mapping, counts = pr.rewrite(files,direct,mask)
        intro, = [k for k in members if k.endswith(('START.txt','README_DOWNLOAD.md','PACKAGE_README.md'))]
        assert files[intro] == clean[intro]
        info = manifest(clean)
        text = ('路径修订版\n本包把运行记录或来源清单中的本机用户名改成等长下划线，并同步相关校验值。'
                '程序、题目和实验数值保持原样。\n'
                '下列摘要用来辨认修订前的版本。核对当前下载请查全书实验包校验总表。\n'
                '原包 SHA-256  '+sha(raw)+'\n')
        if intro.endswith('.md'):
            clean[intro] = files[intro].rstrip()+('\n\n## '+text).encode()
        else:
            clean[intro] = (text+'\n').encode()+files[intro]
        if info:
            key,doc,rows = info
            rows[intro].update(bytes=len(clean[intro]),sha256=sha(clean[intro]))
            clean[key] = encode(doc)
            manifest(clean)
        roles = {k:'paths' for k in direct}
        roles[intro] = 'instructions'
        if info:
            roles[info[0]] = 'manifest'
        detail = {}
        for name,original in files.items():
            current = clean[name]
            assert not mask[0].search(current)
            if current == original:
                continue
            role = roles.get(name,'digest')
            if role in ('digest','paths'):
                assert name.endswith(('.json','.log','.stdout','.raw'))
                pr.compare(original,current,mask,mapping)
            if role == 'manifest':
                before = json.loads(files[name])
                after = json.loads(current)
                field = 'files' if 'files' in before else 'members'
                assert [r['path'] for r in before[field]] == [r['path'] for r in after[field]]
                for a,b in zip(before[field],after[field],strict=True):
                    a.update(bytes=b['bytes'],sha256=b['sha256'])
                assert before == after
            assert not name.endswith(('.py','.js','.pt','.npz','.jsonl','.wav','.png'))
            detail[name] = dict(role=role,original=sha(original),reader=sha(current))
        with ZipFile(path,'x') as result:
            result.comment = z.comment
            for entry in z.infolist():
                result.writestr(copy.copy(entry),clean[entry.filename])
    with ZipFile(path) as out:
        assert out.namelist() == members
        for name in members:
            assert out.read(name) == clean[name]
    row = dict(original=sha(raw),reader=digest(path),bytes=path.stat().st_size,members=len(files),
               paths=counts['paths'],direct=len(direct),unchanged=len(files)-len(detail),edited=detail)
    return row


def make(out):
    assert not out.is_relative_to(ROOT)
    out.mkdir(parents=True,exist_ok=False)
    mask = find_user()
    chart = {name:h for h,name in (r.split('  ') for r in earlier(CHECKS).decode().splitlines())}
    assert len(chart) == 198 and len(MAIN) == 15 and set(MAIN) < chart.keys()
    changes, loose = {}, {}
    for name in MAIN:
        raw = earlier(PUBLIC+name)
        assert sha(raw) == chart[name]
        path = out/PUBLIC/name
        path.parent.mkdir(parents=True, exist_ok=True)
        changes[name] = make_archive(path,raw,mask)
        print(path.name, changes[name]['paths'],flush=True)
    for name in LOOSE:
        raw = earlier(PUBLIC+name)
        result, n = pr.replace_home(raw,mask)
        assert n and pr.shape(json.loads(raw)) == pr.shape(json.loads(result))
        path = out/PUBLIC/name
        path.parent.mkdir(parents=True,exist_ok=True)
        with path.open('xb') as f:
            f.write(result)
        loose[name] = dict(original=sha(raw),reader=digest(path),paths=n)
    assert sum(row['direct'] for row in changes.values()) == 38
    assert sum(row['paths'] for row in [*changes.values(),*loose.values()]) == 92
    report = dict(revision=PIN,script=digest(Path(__file__)),helpers=[digest(Path(x.__file__)) for x in (lab,pr)],
                  earlier=digest(EARLIER),archives=changes,loose=loose,uploaded=False)
    write(out/'packages.json',report)
    print('Primary files verified',len(changes),len(loose), flush=True)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output',type=Path)
    args = parser.parse_args()
    make(args.output.resolve())
