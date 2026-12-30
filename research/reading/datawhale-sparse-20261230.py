"""Recheck the historical reading table without expanding intentionally skipped inputs."""
import argparse
import hashlib
from importlib import import_module
import json
import os
from pathlib import Path
import subprocess
from unittest.mock import patch

scope = import_module('datawhale-scope-20261227')
ROOT = scope.B.ROOT
BASE = '1447815236f0db44eceb2846d93541b439099fbe'
ENV = dict(os.environ, GIT_NO_REPLACE_OBJECTS='1', GIT_NO_LAZY_FETCH='1',
           GIT_ALLOW_PROTOCOL='file', GIT_OPTIONAL_LOCKS='0')


def git(*args):
    return subprocess.check_output(['git', '--no-replace-objects', *args], cwd=ROOT, env=ENV)


def tracked(path, reference, flag, index):
    if path.is_symlink():
        raise ValueError('拒绝链接文件 '+path.name)
    try:
        raw = path.read_bytes()
    except FileNotFoundError:
        if flag != 'S' or index != scope.B.blob(reference):
            raise ValueError('缺失的文件未按固定版本收起 '+path.name) from None
        return reference, True
    if raw != reference or flag not in ('S','H') or index != scope.B.blob(reference):
        raise ValueError('工作区、索引和固定版本不一致 '+path.name)
    return raw, False


def collect():
    tree = git('ls-files','-t','--stage','-z','--','research/datawhale-repos.json',
               'research/reading/datawhale-*.json','research/manifests/datawhale*.json')
    items = {}
    for record in tree.decode().strip('\0').split('\0'):
        header, name = record.split('\t',1)
        flag, mode, oid, stage = header.split()
        if stage!='0' or mode!='100644' or name in items:
            raise ValueError('清单索引记录异常 '+name)
        items[name] = flag, oid
    seen, sparse = set(), set()

    def load(name, pin):
        if name not in items:
            raise ValueError('未知清单 '+name)
        data = git('show',pin+':'+name)
        raw, skipped = tracked(ROOT/name, data, *items[name])
        seen.add(name)
        if skipped:
            sparse.add(name)
        return raw

    def frozen(name):
        return json.loads(load(name,scope.PIN))

    with patch.object(scope.B,'frozen',frozen),patch.object(scope.B,'PIN',scope.PIN),patch.dict(os.environ,ENV):
        summary, status, lines, extra = scope.collect()
    actual = (json.dumps(summary,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    expected = load(scope.OUT.relative_to(ROOT).as_posix(),BASE)
    assert actual == expected and len(seen)==34
    return summary, status, lines, extra, dict(inputs=len(seen),skipped=len(sparse),
        summarySHA256=hashlib.sha256(actual).hexdigest())


def main():
    if not __debug__:
        raise ValueError('Enable assertions')
    parser = argparse.ArgumentParser(description='用本地 Git 固定提交查阅读笔记，可重复指定 --find')
    parser.add_argument('--find',action='append',nargs=2,metavar=('REPOSITORY','PATH'))
    args = parser.parse_args()
    summary, status, lines, extra, validated = collect()
    result = {k:summary[k] for k in ('author','pathCount','matchedLines','directPaths','assignedReading')}
    result['verified'] = validated
    result['found'] = []
    for repository, path in args.find or []:
        key = (repository,path)
        if key not in status:
            parser.error('固定版本中没有这个路径 '+path)
        result['found'].append(dict(repository=repository,path=path,
            upstream=summary['repositories'][repository]['commit'],status=status[key],
            notes=[[file,n,rec['status'],rec['read_scope']] for rec,file,n in lines.get(key,())],
            additional=extra.get(key)))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
