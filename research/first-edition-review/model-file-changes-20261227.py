"""Triage changed pinned files. Read public blobs, never import or run the retrieved code."""
import ast
import base64
from collections import Counter,defaultdict
from hashlib import sha1,sha256
import json
from pathlib import Path
import re
import subprocess
from urllib.parse import urlsplit,quote
import time

SELF=Path(__file__).resolve()
ROOT=SELF.parents[2]
FIXED=SELF.with_name('model-artifacts-20261227.json')
PIN='70004d141d22d5afbd18dac09e19d4d39f483061'


def fetch(repo,path,point):
    assert not path.startswith('/') and '..' not in path.split('/') and point['size']<200000
    assert re.fullmatch('[A-Za-z0-9._-]+/[A-Za-z0-9._-]+',repo)
    assert re.fullmatch('[a-f0-9]{40}',point['revision'])
    address='repos/'+repo+'/contents/'+quote(path,safe='/')+'?ref='+point['revision']
    result=subprocess.run(['gh','api',address],capture_output=True,timeout=60)
    if result.returncode: raise RuntimeError('Unavailable pinned blob',path)
    data=json.loads(result.stdout)
    assert data['path']==path and data['encoding']=='base64' and data['type']=='file'
    raw=base64.b64decode(data['content'])
    assert len(raw)==point['size'] and data['sha']==point['blob']
    assert sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==point['blob']
    time.sleep(.5)
    return raw


def sha(raw):
    return sha256(raw).hexdigest()


def names(raw):
    parsed=ast.parse(raw)
    out=defaultdict(list)
    def visit(node,prefix):
        for item in node.body:
            if isinstance(item,ast.ClassDef):
                visit(item,prefix+item.name+'.')
            elif isinstance(item,(ast.FunctionDef,ast.AsyncFunctionDef)):
                signature=ast.dump(item.args,include_attributes=False)
                code=ast.dump(item,include_attributes=False)
                out[prefix+item.name].append((signature,code))
    visit(parsed,'')
    return dict(out)


def compare(left,right):
    a,b=names(left),names(right)
    counts=Counter()
    labels={}
    for key in sorted(set(a)|set(b)):
        if key not in a: status='added'
        elif key not in b: status='absent'
        elif a[key]==b[key]:status='same'
        elif [x for x,y in a[key]]!=[x for x,y in b[key]]:status='parameters'
        else:status='otherEdit'
        counts[status]+=1
        labels[key]=status
    return counts,labels


def main():
    source=json.loads(FIXED.read_bytes())
    scope=[r for r in source['records'] if r['kind']=='blob' and r['comparison']=='changedEntry']
    assert len(scope)==22 and all(r['source']=='github' for r in scope)
    docs=json.loads(subprocess.check_output(['git','show',PIN+':docs/.vitepress/theme/data/catalog.json'],cwd=ROOT))
    pages={p['id']:p for p in docs if p['kind']=='model'}
    totals=Counter()
    summary=[]
    for row in scope:
        parts=urlsplit(row['url']).path.strip('/').split('/')
        repo='/'.join(parts[:2])
        path='/'.join(parts[4:])
        assert path==row['path']
        desc,seen={},{}
        for page,index in row['uses']:
            ref=pages[page]
            name='docs/zh-cn/'+ref['slug']+'.md'
            assert ref['sources'][index]['url'].split('#')[0]==row['url']
            seen[page]=subprocess.check_output(['git','show',PIN+':'+name],cwd=ROOT)
            desc[page]=sha(seen[page])
        old,new=[fetch(repo,path,row[s]) for s in ('fixed','current')]
        assert old!=new
        entry=dict(source=row['url'],articleHashes=desc,old=sha(old),new=sha(new),
                   original=row['fixed']['revision'],later=row['current']['revision'])
        if path.endswith('.py'):
            counts,named=compare(old,new)
            totals.update(counts)
            # These candidate hits are only names, even when a line of the book mentions one.
            mentions=[]
            for key,status in named.items():
                token=key.split('.')[-1]
                if len(token)<5 or token.startswith('__'): continue
                needle=re.compile(r'(?<!\w)'+re.escape(token)+r'(?!\w)',flags=re.ASCII)
                for page,text in seen.items():
                    lines=[n for n,t in enumerate(text.decode().splitlines(),1) if needle.search(t)]
                    if lines:mentions.append([key,status,page,lines])
            entry.update(counts=counts,names=named,mentions=mentions)
            print(path.split('/')[-1],dict(counts),len(mentions),flush=True)
        else:
            assert path.endswith('minimax_music3.md')
            import difflib
            entry['lineChanges']=[list(op) for op in difflib.SequenceMatcher(
                None,old.splitlines(),new.splitlines(),autojunk=False).get_opcodes() if op[0]!='equal']
            print('markdown',entry['lineChanges'],flush=True)
        summary.append(entry)
    record=dict(input=PIN,driver=sha(SELF.read_bytes()),prior=sha(FIXED.read_bytes()),counts=totals,
            bytes=sum(r[v]['size'] for r in scope for v in ['fixed','current']),files=summary,executedUpstream=False)
    print(dict(totals),flush=True)
    target=SELF.with_suffix('.json')
    if not target.exists():
        target.write_bytes((json.dumps(record,ensure_ascii=False,indent=2)+'\n').encode())
    assert json.loads(target.read_bytes())==record


if __name__=='__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    main()
