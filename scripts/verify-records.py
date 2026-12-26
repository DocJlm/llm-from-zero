"""Verify archived experiment records from one Git commit, including in a sparse checkout."""
from collections import Counter
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
TABLE='research/first-edition-review/record-copies-v1.json'
PIN='6f14b7dbd46d3c3daa282244c3d7eec62c5b1b774319c2c89229a1d00759e61f'
BASE='labs/94-task-state/results/'


def sha(raw):
    return sha256(raw).hexdigest()


def require(test,where):
    if not test:raise ValueError('校验不符，位置为 '+where)


def git(root,*args,data=None):
    return subprocess.run(['git','--no-replace-objects','-C',str(root),*args],input=data,
                          stdout=subprocess.PIPE,check=True).stdout


def load(root,commit,index):
    """Read objects directly, bypassing checkout filters. Never write files or change refs."""
    files=index['files']
    raw=git(root,'ls-tree','-r','-z',commit,'--',BASE,*sorted(files))
    paths={}
    for row in raw.split(b'\0')[:-1]:
        header,name=row.split(b'\t',1)
        name=name.decode('utf8')
        mode,kind,oid=header.split()
        require(mode==b'100644' and kind==b'blob' and name not in paths,name)
        paths[name]=oid
    require(set(files)<=paths.keys() and len(paths)==4167+len(files),'文件清单')
    ids=sorted(set(paths.values()))
    stream=BytesIO(git(root,'cat-file','--batch',data=b'\n'.join(ids)+b'\n'))
    contents={}
    for oid in ids:
        key,kind,size=stream.readline().split()
        require(key==oid and kind==b'blob',oid.decode())
        contents[oid]=stream.read(int(size))
        require(len(contents[oid])==int(size) and stream.read(1)==b'\n',oid.decode())
    require(not stream.read(1),'对象流末尾')
    return {name:contents[key] for name,key in paths.items()}


def links(index,data,version):
    result=Counter()
    for edge in index['links']:
        name,target=edge['report'],edge['path']
        report=json.loads(data[name])
        use=edge['use']
        require(use in ('historical','current'),name)
        key='author' if use=='historical' else version
        ref=index['files'][target]
        for field in edge['fields']:
            row=report
            keys=field.split('/')
            for k in keys[:-1]:
                row=row[int(k)] if isinstance(row,list) else row[k]
            require(row[keys[-1]]==ref[key],name+' / '+field)
            if keys[-1]=='sha256':
                relative=row.get('path',row.get('report'))
                base=name.rsplit('/',1)[0]+'/'
                require(relative in (target,target.removeprefix(base)) and row['bytes']==ref['bytes'],target)
            elif 'source_record' in row:
                require(row['source_record']==target,target)
            result[use]+=1
    require(result=={'historical':16,'current':12},'字段计数')
    return dict(result)


def sessions(folder,artifacts,data):
    counts=Counter()
    rows={}
    def record(name):
        if name not in rows:rows[name]=json.loads(data[name])
        return rows[name]
    for name in artifacts:
        if not name.endswith('.parent.json'):continue
        row=record(name)
        scenario=name.split('/workers/')[0]
        sid=row['session_id']
        stem=scenario+'/workers/'+sid
        require(stem+'.parent.json'==name and name.startswith(folder),name)
        workers=record(scenario+'/parent.json')['workers']
        executed=record(scenario+'/result.json')['execution']['workers']
        for group in (workers,executed):
            require([x for x in group if x['session_id']==sid]==[row],name)
        for channel in ('stdout','stderr'):
            path=stem+'.'+channel+'.bin'
            entry=artifacts[path]
            require(row[channel+'_sha256']==entry['sha256'] and row[channel+'_bytes']==entry['bytes'],path)
            counts[channel]+=3
        counts['sessions']+=1
    return counts


def verify(index,data):
    require(index['schema']==1 and len(index['files'])==38,'索引格式')
    expected=set(index['files'])
    allowed={'author','reader'}
    totals=Counter()
    def check(name,size,original,reader):
        raw=data[name]
        require(len(raw)==size,name)
        actual=sha(raw)
        allowed.intersection_update(v for v,h in [('author',original),('reader',reader)] if h==actual)
        require(allowed,name+'（文件损坏或混用了不同版本）')
    for name,row in index['files'].items():
        check(name,row['bytes'],row['author'],row['reader'])
    for run,r in index['lab94'].items():
        folder=BASE+run+'/'
        top=folder+'report.json'
        require(sha(data[top])==r['report'],top)
        expected.add(top)
        report=json.loads(data[top])
        require(report['status']==r['status'],top)
        members={folder+x['path']:x for x in report['artifacts']}
        require(len(members)==len(report['artifacts'])==r['files'],top)
        expected.update(members)
        changes=r['copies']
        require(set(changes)<={x['path'] for x in members.values()},top)
        for path,entry in members.items():
            source=entry['sha256']
            other=changes.get(entry['path'],source)
            check(path,entry['bytes'],source,other)
            if other!=source:totals['changed']+=1
        counts=sessions(folder,members,data)
        require(counts['sessions']==r['sessions'],top)
        totals.update(counts)
        totals['reports']+=1
        totals['members']+=len(members)
    require(set(data)==expected and len(allowed)==1,'版本或文件范围')
    require(totals==dict(changed=622,reports=7,members=4160,sessions=250,stdout=750,stderr=750),'Lab94 总数')
    version=next(iter(allowed))
    return dict(version=version,paths=len(expected),lab94=dict(totals),fields=links(index,data,version))


def table(raw):
    require(sha(raw)==PIN,TABLE)
    return json.loads(raw)


def main():
    commit=git(ROOT,'rev-parse','--verify','HEAD^{commit}').decode().strip()
    index=table(git(ROOT,'show',commit+':'+TABLE))
    result=verify(index,load(ROOT,commit,index))
    print('已核对提交',commit,'中的',result['paths'],'个文件')
    print('读者副本' if result['version']=='reader' else '作者原件')
    print('Lab94 七份报告和 250 个会话一致。其余 12 处当前引用和 16 处历史引用均相符。')
    print('仅核对该次提交中的记录，不含工作区改动，也没有重新运行实验。')


if __name__=='__main__':
    main()
