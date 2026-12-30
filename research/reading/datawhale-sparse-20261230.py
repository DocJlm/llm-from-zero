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


def collect(files=None):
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
        value=json.loads(load(name,scope.PIN))
        if files is not None and name.startswith('research/manifests/datawhalechina--'):
            for item in value['files']:
                files[value['repository'],item['path']]=item
        return value

    with patch.object(scope.B,'frozen',frozen),patch.object(scope.B,'PIN',scope.PIN),patch.dict(os.environ,ENV):
        summary, status, lines, extra = scope.collect()
    actual = (json.dumps(summary,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
    expected = load(scope.OUT.relative_to(ROOT).as_posix(),BASE)
    assert actual == expected and len(seen)==34
    return summary, status, lines, extra, dict(inputs=len(seen),skipped=len(sparse),
        summarySHA256=hashlib.sha256(actual).hexdigest())


# Follow-up evidence is separate from the 34 inputs and historical status counts.
FOLLOW_UP='6abc6cb102c73823873f342b707a9912c039f345'
DIY='3afe8d3883167c1417d796f50c24e1f039f34a01'


def companion(repository, commit, path):
    if repository!='datawhalechina/diy-llm' or commit!=DIY:
        return None
    if path=='coursework/assignment2-systems/requirements.txt':
        stem='diy-platform-20261230'
        scope_note='逐行核固定声明、注释和本地项目，程序核 551 个哈希与四组环境标记。未逐字抄读哈希或安装依赖。'
    elif path in ('coursework/assignment3-scaling/tokenizer.json',
                  'coursework/assignment1-basics/Assignment1_Ablations/tokenizer.json'):
        stem='scaling-batch-20261230'
        scope_note='两份原件逐字节相同，程序核编号和全部合并项的结构。未按词义通读词表。'
    elif path=='coursework/assignment3-scaling/train.py':
        stem='scaling-batch-20261230'
        scope_note='局部运行数据读取与验证计分，390 种分批安排。使用固定概率，未训练原模型。'
    else:
        return None
    name='research/reading/'+stem
    receipt=json.loads(git('show',FOLLOW_UP+':'+name+'.json'))
    if receipt.get('source',receipt.get('reference'))!=commit:
        raise ValueError('补查记录的上游版本不符')
    if receipt['program']!=hashlib.sha256(git('show',FOLLOW_UP+':'+name+'.py')).hexdigest():
        raise ValueError('补查程序与回执不符')
    if stem=='diy-platform-20261230':
        source_sha=receipt['inputs']['requirements.txt']['sha256']
    else:
        source_sha=receipt['train' if path.endswith('train.py') else 'tokenizer']
    return dict(review=FOLLOW_UP,note=name+'.md',receipt=name+'.json',
                sourceSHA256=source_sha,scope=scope_note)


def main():
    if not __debug__:
        raise ValueError('Enable assertions')
    parser = argparse.ArgumentParser(description='用本地 Git 固定提交查阅读笔记，可重复指定 --find')
    parser.add_argument('--find',action='append',nargs=2,metavar=('REPOSITORY','PATH'))
    parser.add_argument('--partial', action='store_true', help='展开历史表中只有部分阅读记录的 15 个路径')
    parser.add_argument('--verify-sources', action='append', type=Path, metavar='ROOT',
                        help='逐件校验补查原件，可重复给出包含 datawhalechina 的本地目录')
    args = parser.parse_args()
    files = {}
    summary, status, lines, extra, validated = collect(files)
    follow = import_module('datawhale-followups-20261230')
    records, later = follow.collect(git,scope.PIN,summary,status,files,validated['summarySHA256'])
    if args.verify_sources:
        roots=list(dict.fromkeys(p.resolve(strict=True) for p in args.verify_sources))
        later['verifiedSources']=follow.verify_sources(records,roots,scope.B.blob)
    result = {k:summary[k] for k in ('author','pathCount','matchedLines','directPaths','assignedReading')}
    result['verified'] = validated
    result['found'] = []
    result['followups'] = later
    requested = [tuple(k) for k in args.find or []]
    if args.partial:
        requested.extend((r,p) for r,p,_ in summary['partialOnly'] if (r,p) not in requested)
    for repository, path in requested:
        key = (repository,path)
        if key not in status:
            parser.error('固定版本中没有这个路径 '+path)
        result['found'].append(dict(repository=repository,path=path,
            upstream=summary['repositories'][repository]['commit'],status=status[key],
            notes=[[file,n,rec['status'],rec['read_scope']] for rec,file,n in lines.get(key,())],
            additional=extra.get(key),later=records.get(key),
            companion=companion(repository,summary['repositories'][repository]['commit'],path)))
    print(json.dumps(result,ensure_ascii=False,indent=2))


if __name__ == '__main__':
    main()
