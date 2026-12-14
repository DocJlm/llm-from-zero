"""Reproduce the labelled Lab 122 V2 path revision from the exact earlier reader archive."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile
import argparse
import copy
import json
import re
import subprocess

from part17_reader_zip import ROOT,HERE,digest,read,write

REV = '15d40fc95386946c72a73d1ab1cfea258e9be493'
MAIN = 'docs/public/labs/122-capability-project/capability-project-v2.zip'
LEGACY = '4eb6e72f5b5588b44a5985e7f7fafc698d3d2fd3ebc05441e7dc342923e7aacc'
TRIAL = read(HERE/'profile-checks-20261214.json')['answer_pairs']['copy']
RECORDS = ['labs/122-capability-project/results/data-stage-v1/'+f for f in ('commands.json','report.json')]
USER = re.compile(rb'(?i)([a-z]:(?:/|\\{1,2})users(?:/|\\{1,2}))([^\\/"\s]+)(?=[\\/])')
NOTE = """第二版 · 路径修订版
两份数据准备记录中的本机用户名已换成等长下划线。程序、题目、权重、作答和评分保持原样。
要给原有的 24 道题配对，请使用新版 answer-pairs.zip 里的 pair_answers.py。已下载的第二版原主包也能用。
核对整包时，使用与下载版本对应的 SHA-256。原版和本版的压缩包同名，摘要不同。原版摘要见 MANIFEST.json 的 reader_revision 字段。

"""


def sha(data):
    return sha256(data).hexdigest()


def earlier(path):
    return subprocess.check_output(['git','--no-optional-locks','show',REV+':'+path],cwd=ROOT)


def verify(files):
    manifest = json.loads(files['MANIFEST.json'])
    rows = manifest['files']
    assert len(rows) == 537 and len(files) == 538
    assert {r['path'] for r in rows} == files.keys()-{'MANIFEST.json'}
    for rec in rows:
        raw = files[rec['path']]
        assert rec['bytes'] == len(raw) and rec['sha256'] == sha(raw)
    return manifest


def update(files, manifest):
    data = dict(files)
    prior = {}
    for name in RECORDS:
        new,n = USER.subn(lambda m:m.group(1)+b'_'*len(m.group(2)),files[name])
        assert n == 4 and len(new) == len(files[name]) and new != files[name]
        def masked(item):
            if isinstance(item, dict):
                return {key:masked(value) for key,value in item.items()}
            if isinstance(item, list):
                return [masked(value) for value in item]
            if isinstance(item, str):
                return USER.sub(lambda m:m.group(1)+b'_'*len(m.group(2)),item.encode()).decode()
            return item
        assert json.loads(new) == masked(json.loads(files[name]))
        assert all(m.group(2) == b'_'*len(m.group(2)) for m in USER.finditer(new))
        data[name] = new
        prior[name] = dict(replaced=n,original=sha(files[name]),reader=sha(new))
    data['START.txt'] = NOTE.encode()+files['START.txt']
    manifest['reader_revision'] = dict(name='v2-paths-1',original_sha256=LEGACY,original_files=prior,
                                      note='运行记录仅隐去本机用户名。source 指出处。bytes 和 sha256 核验下载包里的文件。')
    for row in manifest['files']:
        key = row['path']
        if key in prior or key == 'START.txt':
            row.update(bytes=len(data[key]),sha256=sha(data[key]))
    data['MANIFEST.json'] = (json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
    assert verify(data) == manifest
    return data


def package(out):
    assert not out.is_relative_to(ROOT)
    out.mkdir(parents=True,exist_ok=True)
    old = earlier(MAIN)
    assert sha(old) == LEGACY
    file = out/Path(MAIN).name
    with ZipFile(BytesIO(old)) as before:
        names = before.namelist()
        assert len(names) == len(set(names))
        raw = {k:before.read(k) for k in names}
        files = update(raw,verify(raw))
        with ZipFile(file,'x') as new:
            new.comment = before.comment
            for entry in before.infolist():
                new.writestr(copy.copy(entry),files[entry.filename])
    with ZipFile(file) as new:
        assert new.namelist() == names
        fresh = {k:new.read(k) for k in names}
    assert fresh == files
    note = verify(fresh)['reader_revision']
    different = sorted(k for k in names if fresh[k] != raw[k])
    assert different == sorted(RECORDS+['MANIFEST.json','START.txt'])
    assert digest(file) not in (LEGACY, TRIAL)
    return dict(revision=REV,source=LEGACY,archive=digest(file),bytes=file.stat().st_size,
                members=len(names),unchanged=len(names)-len(different),changed=different,
                records=note['original_files'],script=digest(Path(__file__)))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('output',type=Path)
    target = p.parse_args().output.resolve()
    result = package(target)
    write(target/'revision.json',result)
    print(result['archive'],result['bytes'],result['unchanged'])
