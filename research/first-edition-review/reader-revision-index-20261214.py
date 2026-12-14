"""Bind the labelled packages to all local indexes, without changing saved experimental evidence."""
from importlib import import_module
from pathlib import Path
from zipfile import ZipFile
import argparse
import json
import os
import shutil
import subprocess
import tempfile

from part17_reader_zip import ROOT,HERE,digest,read,write

b = import_module('reader-paths-20261214')
VERSIONS = 'docs/public/notices/reader-versions.txt'
PLAN = b.PLAN


def present(records):
    rows = ['《零基础入门大模型》实验下载版本对照','',
            '先找文件名，再核对整份 ZIP 的 SHA-256。用下载时的文件核对，不要解压后重新打包。',
            '原包是实验或配套练习当时使用的版本。路径修订版隐去运行记录或来源清单里的本机用户名，更新相关摘要和说明。',
            '两版的实验程序、数据样例、模型权重、作答和评分保持原样。各包所含材料不同，详见包内说明。',
            '有同名旧文件时，可以在这里查原包的摘要。没有匹配项时，先不要执行，请用全书校验总表检查当前下载。',
            'answer-pairs.zip 是另一个配套包。请用其中的新版程序读取 Lab122 第二版的原包或路径修订版。',
            'cpu-pair.zip、paragraph-coverage.zip 和 project-walk.zip 可单独使用，保留制作时的来源摘要。','']
    for name,row in sorted(records.items()):
        rows += [name,'  路径修订版  '+row['reader'],'  原包        '+row['original'],'']
    return '\n'.join(rows).encode('utf-8-sig')


def build(directory):
    report = read(directory/'packages.json')
    assert report['script'] == digest(Path(b.__file__)) and report['revision'] == b.PIN
    assert report['helpers'] == [digest(Path(x.__file__)) for x in (b.lab,b.pr)]
    assert sorted(report['archives']) == b.MAIN and sorted(report['loose']) == sorted(b.LOOSE)
    results = {}
    def register(name, before, raw):
        target = directory/name
        assert target.resolve().is_relative_to(directory)
        target.parent.mkdir(parents=True, exist_ok=True)
        if target.exists():
            assert target.read_bytes() == raw
        else:
            with target.open('xb') as f:
                f.write(raw)
        assert before != b.sha(raw)
        results[name] = dict(before=before, reader=b.sha(raw), bytes=len(raw))

    entries = {**report['archives'],**report['loose']}
    for name,row in entries.items():
        path = b.PUBLIC+name
        raw = (directory/path).read_bytes()
        assert b.sha(raw) == row['reader']
        register(path,row['original'],raw)
    labels = dict(report['archives'])
    previous = read(HERE/'lab122-reader-revision-20261214.json')
    assert digest(ROOT/b.lab.MAIN) == previous['archive']
    labels[b.LAB122] = dict(original=previous['source'],reader=previous['archive'])
    register(VERSIONS,None,present(labels))
    plan = json.loads(b.earlier(PLAN))
    changed = 0
    for record in plan['release']:
        name = record['path']
        if name in labels:
            row = labels[name]
            assert record['sha256'] == row['reader' if name == b.LAB122 else 'original']
            if name != b.LAB122:
                record.update(bytes=row['bytes'],sha256=row['reader'])
                changed += 1
    assert changed == 3 and not any(r['path'] in labels for r in plan['history'])
    register(PLAN,b.sha(b.earlier(PLAN)),b.encode(plan))

    # V1 is historical. Only V2 and the two tables that address V2 follow this revision.
    item = b.PUBLIC+b.WAREHOUSE+'warehouse-source-v2.zip'
    with ZipFile(directory/item) as z:
        raw = z.read('SOURCE-MANIFEST.json')
    register(b.PUBLIC+b.SOURCE,b.sha(b.earlier(b.PUBLIC+b.SOURCE)),raw)
    for name in b.DEPS:
        path = b.PUBLIC+name
        old = b.earlier(path)
        data = json.loads(old)
        updated = set()
        for row in data['assets']:
            target = row['path']
            if target in results:
                assert row['sha256'] == results[target]['before']
                row.update(sha256=results[target]['reader'],bytes=results[target]['bytes'])
                updated.add(target)
            else:
                assert row['sha256'] == digest(ROOT/target) and row['bytes'] == (ROOT/target).stat().st_size
        assert updated == {item,b.PUBLIC+b.SOURCE}
        register(path,b.sha(old),b.encode(data))

    rows = 0
    tables = read(HERE/'profile-checks-20261214.json')['tables']['edits']
    for name,expected in sorted(tables.items()):
        old = b.earlier(name)
        actual = set()
        lines = []
        for line in old.splitlines(keepends=True):
            key = line[66:].rstrip(b'\r\n').decode()
            full = (Path(name).parent/key).as_posix()
            if full in results:
                assert line[:64].decode() == results[full]['before']
                line = results[full]['reader'].encode()+line[64:]
                actual.add(full)
                rows += 1
            lines.append(line)
        assert actual == set(expected)-{b.lab.MAIN}
        if actual:
            register(name,b.sha(old),b''.join(lines))
    assert rows == 14 and len(results) == 33
    result = dict(revision=b.PIN, script=digest(Path(__file__)), packages=digest(directory/'packages.json'),
                  local_rows=rows, separate=changed, warehouse_rows=4, files=results)
    write(directory/'updates.json',result)
    return result


def apply(directory, changes):
    # Validate all destinations before the first write. Repeating an interrupted copy is safe.
    if shutil.disk_usage(ROOT).free < 100*1024**2:
        raise RuntimeError('Need space for a temporary archive')
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip() == b.PIN
    for name,row in changes.items():
        target = ROOT/name
        assert target.resolve().is_relative_to(ROOT)
        assert digest(directory/name) == row['reader']
        assert (digest(target) if target.is_file() else None) in (row['before'],row['reader'])
    for name,row in changes.items():
        target = ROOT/name
        if target.exists() and digest(target) == row['reader']:
            continue
        with tempfile.NamedTemporaryFile(dir=target.parent,delete=False) as buf:
            with (directory/name).open('rb') as source:
                shutil.copyfileobj(source,buf)
        pending = Path(buf.name)
        assert digest(pending) == row['reader']
        assert (digest(target) if target.is_file() else None) == row['before']
        os.replace(pending,target)
        assert digest(target) == row['reader']


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('directory',type=Path)
    parser.add_argument('--apply',action='store_true')
    args = parser.parse_args()
    directory = args.directory.resolve()
    assert not directory.is_relative_to(ROOT)
    report = build(directory)
    if args.apply:
        apply(directory,report['files'])
    print('Bound',len(report['files']),'files, applied',args.apply)
