"""Check flowchart locations in the two records. Treat the remote content only as data."""
from hashlib import sha1, sha256
from pathlib import Path
import ast
import json
import re

SELF=Path(__file__).resolve()
MAN=SELF.parents[1]/'manifests'
ROOT=MAN.parents[1]
REPO='datawhalechina/learn-python-the-smart-way-v2'
REV='9c683d7209e03a55fe6fba55a713c4cbfbd855f3'
FOLDER=ROOT/'.references'/REPO


def sha(b):
    return sha256(b).hexdigest()


def read(f):
    return json.loads(f.read_bytes())


def verified(f,files):
    data=(FOLDER/f).read_bytes()
    entry=files[f]
    assert len(data)==entry['bytes']
    assert sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()==entry['blob_sha']
    return dict(path=f,bytes=len(data),blob=entry['blob_sha'],sha256=sha(data))


def form(source):
    """Allow only literal output statements around one if; do not run user input or any other nodes."""
    body=ast.parse(source).body
    assert len(body)==5 and all(isinstance(s,ast.Assign) for s in body[:2])
    first,test,last=body[-3:]
    def literal(expr):
        assert isinstance(expr,ast.Expr) and isinstance(expr.value,ast.Call)
        call=expr.value
        assert isinstance(call.func,ast.Name) and call.func.id=='print' and len(call.args)==1
        assert not call.keywords and isinstance(call.args[0],ast.Constant)
        return call.args[0].value
    assert isinstance(test,ast.If) and ast.unparse(test.test)=='x < 10'
    tell=[literal(first),literal(last)]
    either=[[literal(p) for p in block] for block in (test.body,test.orelse)]
    return tell,either


def check():
    manifest=read(MAN/'datawhalechina--learn-python-the-smart-way-v2.json')
    assert (manifest['repository'],manifest['commit'])==(REPO,REV)
    files={i['path']:i for i in manifest['files']}
    key='slides/chapter_4-Conditionals.ipynb'
    notebook=verified(key,files)
    cells=read(FOLDER/key)['cells']
    def body(i):return ''.join(cells[i]['source'])
    notes=read(ROOT/'.references/p2s-notes-20261227/chapters.json')[3]
    text=notes['body']
    assert sha(text.encode())==read(MAN/'p2s-conditions-20261227.json')['pages'][3]['textSha256']
    urls=re.findall(r'!\[\]\(https://nbviewer\.org/github/'+REPO+r'/blob/main/([^()]+)\)',text)
    assert len(urls)==2
    rows=[]
    for index in [4,22,30]:
        for name in re.findall(r'<img src="\.\./([^"]+)"',body(index)):
            assert name.startswith('resources/slides/chap4/')
            present=name in urls
            if index==4:assert not present
            else:assert urls[[22,30].index(index)]==name
            rows.append(dict(cell=index,linkedInNote=present,**verified(name,files)))
    assert len(rows)==4
    matches=[s for s in re.findall(r'```py\n(.*?)\n```',text,re.S) if 'wahoo!' in s]
    assert len(matches)==1
    original,outputs=form(body(21))
    copied,extra=form(matches[0])
    assert original==copied and outputs[0]==extra[0] and not outputs[1] and len(extra[1])==1
    # Diagram branches transcribed after visual inspection of physical files.
    assert [*original,*outputs[0],*extra[1]]==['hello','goodbye','wahoo!','ruh roh']
    stored=''.join(cells[21]['outputs'][0]['text']).splitlines()
    assert stored==['x=9',original[0],*outputs[0],original[1]]
    checks=[]
    for x in [9,10,99,100]:
        i=0 if x<10 else 1
        a,b=outputs[i],extra[i]
        two='lower' if x<10 else 'other'
        three='lower' if x<10 else 'middle' if x<=99 else 'upper'
        checks.append(dict(input=x,notebookLines=len(a)+2,noteLines=len(b)+2,
                           same=(a==b),diagram22=two,diagram30=three))
    assert [c['same'] for c in checks]==[True,False,False,False]
    return dict(program=sha(SELF.read_bytes()),repo=REPO,version=REV,notebook=notebook,note=notes['url'],
                images=rows,cases=checks,upstreamExecuted=False,unresolvedImageTags=text.count('<image '))


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    data=check()
    print(data['cases'])
    output=MAN/SELF.with_suffix('.json').name
    raw=(json.dumps(data,ensure_ascii=False,indent=2)+'\n').encode()
    if output.exists():assert output.read_bytes()==raw
    else:
        with output.open('xb') as f:f.write(raw)
