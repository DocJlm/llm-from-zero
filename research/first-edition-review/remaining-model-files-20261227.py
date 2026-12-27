"""Compare the remaining 40 changed GitHub file pairs as data only. Do not execute any upstream source."""
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from difflib import SequenceMatcher,unified_diff
from hashlib import sha1,sha256
from importlib import import_module
from pathlib import Path
import ast
import base64
import subprocess
import sys
import time
from part17_reader_zip import HERE,ROOT,digest,read,write

SELF=Path(__file__).resolve()
LIST=HERE/'model-members-20261227.json'
API=import_module('model-artifacts-20261227')
CODE=import_module('model-file-changes-20261227')
HY=HERE/'hunyuan-router-20261227.json'


def blob(repo,oid):
    assert API.OID.fullmatch(oid)
    for i in range(3):
        try:
            record=API.github('repos/'+repo+'/git/blobs/'+oid)
            break
        except (ValueError,subprocess.TimeoutExpired):
            if i==2:raise
            time.sleep(2**(i+1))
    assert record['sha']==oid and record['size']<512000 and record['encoding']=='base64'
    data=base64.b64decode(record['content'])
    assert len(data)==record['size'] and sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==oid
    data.decode('utf8')
    time.sleep(.75)
    return data


def without_docstrings(tree):
    for node in ast.walk(tree):
        if isinstance(node,(ast.Module,ast.ClassDef,ast.FunctionDef,ast.AsyncFunctionDef)) and node.body:
            first=node.body[0]
            if isinstance(first,ast.Expr) and isinstance(first.value,ast.Constant) and isinstance(first.value.value,str):
                del node.body[0]
    return ast.dump(tree,include_attributes=False)


def compare(work):
    index,repo,entry=work
    path=entry['path']
    assert Path(path).suffix in ('.md','.txt','.py')
    a,b=[blob(repo,entry[k]) for k in ('old','later')]
    assert a!=b
    old,new=[d.decode('utf8').splitlines() for d in (a,b)]
    edits=[list(r) for r in SequenceMatcher(None,old,new,autojunk=False).get_opcodes() if r[0]!='equal']
    result=dict(group=index,repo=repo,path=path,old=sha256(a).hexdigest(),later=sha256(b).hexdigest(),
                bytes=[len(a),len(b)],edits=edits)
    if path.endswith('.py'):
        same=ast.dump(ast.parse(a))==ast.dump(ast.parse(b))
        no_docs=without_docstrings(ast.parse(a))==without_docstrings(ast.parse(b))
        counts,labels=CODE.compare(a,b)
        result.update(sameParsed=same,sameIgnoringDocstrings=no_docs,functions=counts,
                      changedNames={k:v for k,v in labels.items() if v!='same'})
    detail=''
    if '--show' in sys.argv:
        fragments=[t[:250] for t in unified_diff(old,new,n=0) if t.startswith(('+','-')) and t not in ('--- \n','+++ \n')]
        detail='\n'.join(fragments[:48])
    return result,detail


def main():
    groups=read(LIST)
    tested=read(HY)
    assert tested['input']==digest(LIST) and len(tested['files'])==8
    jobs=[]
    for i,repo in enumerate(groups['items'],13):
        for item in repo['entries']:
            if item['state']!='changed':continue
            if i==24:
                for side in ('old','later'):
                    assert item[side]==tested['files'][item['path']][side]['blob']
                continue
            jobs.append((i,repo['repo'],item))
    assert len(jobs)==40 and groups['counts']['changed']==len(tested['files'])+len(jobs)
    reads=[]
    with ThreadPoolExecutor(max_workers=2) as pool:
        for row,diff in pool.map(compare,jobs):
            reads.append(row)
            print('FILE',row['group'],row['path'],len(row['edits']),row.get('functions',''),flush=True)
            if diff:print(diff,flush=True)
    code=[row for row in reads if 'functions' in row]
    assert len(code)==28
    counts=Counter()
    for item in code:counts.update(item['functions'])
    summary=dict(code=len(code),others=len(reads)-len(code),bytes=sum(sum(r['bytes']) for r in reads),
                 sameParsed=sum(r['sameParsed'] for r in code),
                 sameIgnoringDocstrings=sum(r['sameIgnoringDocstrings'] for r in code),functions=counts)
    print(summary)
    result=dict(driver=digest(SELF),input=digest(LIST),separate=digest(HY),summary=summary,
                upstreamExecuted=False,records=reads)
    dst=SELF.with_suffix('.json')
    if not dst.exists():write(dst,result)
    assert read(dst)==result


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
