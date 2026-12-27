"""Rebuild the two application workbooks from verified originals and explicit replacements.

Run without options to check only. --write updates the two archives and their
release and version records. No model, upstream checkout or downloaded executable.
"""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
ORIGIN='eba7d4c996b84fa71c23f0fab02a7fc504dc8fdd'
PREVIOUS={
    'application-retrieval':'9c094bd01af379a523b7e23a9dbd136a6abdea24ca239ad443980427149f5300',
    'assistant-workbook':'ba4dece244f4491bfbd760bd4babc273c7af2c9fb502c1634ee5ec60b68329dd'
}
GUIDE='docs/public/notices/reader-versions.txt'
PLAN='scripts/pages-downloads.json'
LESSONS='docs/zh-cn/course/15-applications/'
LAB='labs/95-trust-boundaries/'
RAG='labs/91-grounded-answers/'
BOOKS=list(PREVIOUS)
REVIEW=SELF.relative_to(ROOT).as_posix().replace('.py','.json')
INDEX='docs/.vitepress/application-versions.json'


def sha(raw):
    return sha256(raw).hexdigest()


def original(path):
    return subprocess.check_output(['git','show',ORIGIN+':'+path],cwd=ROOT)


def local(path):
    return (ROOT/path).read_bytes()


def encode(value):
    return (json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode()


def permission_files(read):
    spec=read(LAB+'input-freeze.json')
    assert sha(spec)=='1a8b2000f3a5e64459a8c28107e6da595ce8ad0a3de1054b251be890eeb22513'
    data={LAB+'input-freeze.json':spec}
    for r in json.loads(spec)['files']:
        key=LAB+r['path']
        raw=read(key)
        assert key not in data and sha(raw)==r['sha256'] and len(raw)==r['bytes']
        data[key]=raw
    assert len(data)==110
    assert sum(k.endswith('.bin') for k in data)==52
    for n in ('common.py','backend.py','controller.py','evaluator.py','run.py','IMPLEMENTATION.md'):
        data[LAB+n]=read(LAB+n)
    return data


def rebuild(name,read=local):
    path='labs/'+name+'/'+name+'.zip'
    src=original('docs/public/'+path)
    assert sha(src)==PREVIOUS[name]
    with ZipFile(BytesIO(src)) as z:
        before={n.removeprefix(name+'/'):z.read(n) for n in z.namelist()}
        assert len(before)==len(z.namelist()) and all(n.startswith(name+'/') for n in z.namelist())
    data=before.copy()
    start=before['START.txt'].decode()
    if name==BOOKS[0]:
        assert len(before)==1236
        for n in ('answers.py','test_answers.py','README.md'):
            data[RAG+n]=read(RAG+n)
        chapters=['structured-output','limited-tools','retrieval-vectors','fusion-and-reranking',
                  'retrieval-grounded-answers','retrieval-answer-evaluation']
        old=start.index('第十五编')
        start=('引文次数修订版\n原始作答、参考记录和评分保留原样。Lab91 现按十进制原值检查次数。'
               '旧记录对应修订前的七组测试，新程序有八组，重跑会生成新的合同和资料包标识。\n'
               '上版路径修订包 SHA-256  '+sha(src)+'\n'
               '该版先隐去了记录中的本机用户名。下列摘要用于核对当时的原包。\n'
               +start[start.index('原包 SHA-256'):old]+start[old:])
    else:
        assert len(before)==943
        new=permission_files(read)
        assert {k for k in new.keys()&data.keys()}=={LAB+k for k in
                ('common.py','evaluator.py','schemas.json','requirements.txt')}
        assert all(new[k]==data[k] for k in new.keys()&data.keys())
        data.update(new)
        chapters=['agent-control-loop','task-state-and-memory','untrusted-data-and-permissions',
                  'delivering-a-debuggable-assistant']
        start=start.replace('1514：python',
            '要重跑 42 道题各三种设置，另运行下面一行。输出目录须尚未使用。\n'
            'python -X utf8 -B labs/95-trust-boundaries/run.py --output labs/95-trust-boundaries/results/reader-v1\n'
            'raw 和 negative-raw 文件夹保存待检查的字节。程序只在本地处理固定输入，不会调用模型。'
            '先比较 I01 的写入，再看 R06 撤回读取权后的第二次请求。参考材料仍只保留上述五例。\n'
            '1514：python')
        assert 'I01' in start
    data['START.txt']=(start+'\n本包随附的正文位于 '+LESSONS+'，交互图和跨章链接请在书中打开。\n').encode()
    for title in chapters:
        key=LESSONS+title+'.md'
        data[key]=read(key)
    out=BytesIO()
    with ZipFile(out,'w') as z:
        for key,raw in sorted(data.items()):
            item=ZipInfo(name+'/'+key,(2026,12,27,0,0,0))
            item.create_system=3
            item.external_attr=0o100644<<16
            z.writestr(item,raw,compress_type=ZIP_DEFLATED)
    with ZipFile(out) as z:
        assert len(data)==len(z.infolist()) and z.testzip() is None
        assert all(z.read(name+'/'+k)==v for k,v in data.items())
    raw=out.getvalue()
    added=sorted(data.keys()-before.keys())
    changed=sorted(k for k,v in before.items() if data[k]!=v)
    assert all(k=='START.txt' or k.startswith(LESSONS) or k in
               {RAG+'answers.py',RAG+'test_answers.py',RAG+'README.md'} for k in changed)
    assert all('/results/' not in k for k in changed+added)
    evidence=dict(previousBytes=len(src),members=len(data),unchanged=len(before)-len(changed),
                  changed={k:[sha(before[k]),sha(data[k])] for k in changed},
                  added={k:sha(data[k]) for k in added})
    row=dict(path=path,previous=sha(src),current=sha(raw),bytes=len(raw))
    return row,evidence,raw


def outputs(read=local):
    pending={}
    records={}
    index=[]
    for name in BOOKS:
        row,details,archive=rebuild(name,read)
        pending['docs/public/'+row['path']]=archive
        index.append(row)
        records[name]=details
    pending[INDEX]=encode(index)
    guide=original(GUIDE)
    change=('application-retrieval.zip 在路径修订后又更新了 Lab91 的引文检查。下面的路径修订版仅供对照，'
            '现用版 SHA-256 为 '+index[0]['current']+'。\n')
    pending[GUIDE]=guide.replace(b'answer-pairs.zip ',change.encode()+b'answer-pairs.zip ',1)
    assert pending[GUIDE].replace(change.encode(),b'')==guide and pending[GUIDE]!=guide
    base=original(PLAN)
    plan=json.loads(base)
    first=index[0]
    entry,=[r for r in plan['release'] if r['path']==first['path']]
    assert entry['sha256']==first['previous'] and entry['bytes']==records[BOOKS[0]]['previousBytes']
    entry.update(sha256=first['current'],bytes=first['bytes'])
    assert encode(json.loads(base))==base
    pending[PLAN]=encode(plan)
    pending[REVIEW]=encode(dict(base=ORIGIN,archives=records,update=change.strip(),
        index=sha(pending[INDEX]),guide=sha(pending[GUIDE]),plan=sha(pending[PLAN])))
    return pending


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser=argparse.ArgumentParser()
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    entries=outputs()
    if args.write:
        for key,raw in entries.items():
            path=ROOT/key
            if path.exists() and path.read_bytes()!=raw:
                assert key not in (REVIEW,INDEX) and path.read_bytes()==original(key),key
        for key,raw in entries.items():
            (ROOT/key).write_bytes(raw)
    for key,raw in entries.items():
        assert local(key)==raw,key
        print(key,len(raw),sha(raw))
