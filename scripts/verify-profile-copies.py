"""Verify the complete author or reader set from a single local Git revision, without checkout."""
import argparse
from collections import defaultdict
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess

ROOT=Path(__file__).resolve().parents[1]
TABLE='research/first-edition-review/reader-path-records-v1.json'
PIN='44be0235d9551e8d2ae8fac3d71e7a3d82ecd8e8dad6136839222327245911d7'
ENV=dict(os.environ,GIT_NO_REPLACE_OBJECTS='1',GIT_NO_LAZY_FETCH='1',GIT_ALLOW_PROTOCOL='file')


def require(ok,where):
    if not ok:raise ValueError('文件或版本不符，位置为 '+where)


def git(*args):
    return subprocess.check_output(['git',*args],cwd=ROOT,env=ENV)


def table(raw):
    require(sha256(raw).hexdigest()==PIN,TABLE)
    doc=json.loads(raw)
    records=doc['records']
    require(doc['schema']==1 and len(records)==337,TABLE)
    paths=[path for r in records for path in r['paths']]
    require(len(set(paths))==len(paths)==346,TABLE)
    require(sum(len(r.get('copies',{})) for r in records)==34,TABLE)
    return {p:r for r in records for p in r['paths']}


def locate(commit,index):
    grouped=defaultdict(list)
    found=set()
    for line in git('ls-tree','-r','-z',commit,'--','labs','research').split(b'\0'):
        if not line:continue
        header,path=line.split(b'\t',1)
        name=path.decode('utf8')
        if name not in index:continue
        mode,kind,oid=header.split()
        require(mode in (b'100644',b'100755') and kind==b'blob' and name not in found,name)
        found.add(name)
        grouped[oid].append(name)
    require(found==index.keys(),'目录缺项')
    return grouped


def source_bytes(grouped):
    # Read one blob at a time, including skipped files in a sparse checkout.
    with subprocess.Popen(['git','cat-file','--batch'],cwd=ROOT,env=ENV,
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as proc:
        for oid,paths in grouped.items():
            proc.stdin.write(oid+b'\n')
            proc.stdin.flush()
            recorded,kind,length=proc.stdout.readline().split()
            require(recorded==oid and kind==b'blob' and int(length)<128*1024*1024,paths[0])
            raw=proc.stdout.read(int(length))
            require(len(raw)==int(length) and proc.stdout.read(1)==b'\n',paths[0])
            actual=sha256(raw).hexdigest()
            del raw
            for path in paths:yield path,actual
        proc.stdin.close()
        require(proc.wait()==0,'git cat-file')


def verify(index,rows):
    allowed={'author','reader'}
    seen=set()
    for path,actual in rows:
        require(path in index and path not in seen,path)
        r=index[path]
        allowed.intersection_update(k for k in ('author','reader') if actual==r[k])
        require(allowed,path+'（内容变化或混用两套文件）')
        seen.add(path)
    require(seen==index.keys() and len(allowed)==1,'记录范围')
    return allowed.pop()


def main():
    ap=argparse.ArgumentParser(description='核对本地 Git 提交中保存的实验记录与路径整理副本。')
    ap.add_argument('--path',help='核对全部记录后，另列这个仓库相对路径的两个文件摘要')
    args=ap.parse_args()
    commit=git('rev-parse','--verify','HEAD^{commit}').decode().strip()
    index=table(git('show',commit+':'+TABLE))
    key=args.path.replace('\\','/') if args.path else None
    if key is not None and key not in index:ap.error('该路径不在本次清单中。')
    grouped=locate(commit,index)
    result=verify(index,source_bytes(grouped))
    print('已核对',commit,len(index),'个路径，版本为','读者副本' if result=='reader' else '作者原件')
    if key:
        r=index[key]
        print(key)
        print('作者原件 SHA-256',r['author'])
        print('读者副本 SHA-256',r['reader'])
        if key in r.get('copies',{}):
            source=r['copies'][key]
            print('对应实验包及成员',source['archive'],source['member'])
    print('这里只核已提交的文件。未重新训练或检查未提交的编辑。')


if __name__=='__main__':
    main()
