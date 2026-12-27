"""Compare file identity on both sides of a rename and inspect one dispatch condition as data."""
from hashlib import sha1,sha256
from itertools import product
from pathlib import Path
import ast
import base64
import json
import subprocess

SELF=Path(__file__).resolve()
SOURCE=SELF.with_name('model-artifacts-20261227.json')
BASE='repos/sgl-project/sglang/'
REV='216b750c8f5b80c3875b27b198b39a09bae871a0'
LATER='41fef804426dff5190b361ebb41a7deb5ec7844b'
CALL='chain_speculative_sampling_triton'


def get(uri):
    return json.loads(subprocess.check_output(['gh','api',BASE+uri],timeout=60))


def source(ref,path):
    item=get('contents/'+path+'?ref='+ref)
    body=base64.b64decode(item['content'])
    assert item['size']==len(body) and item['path']==path
    assert sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==item['sha']
    module=ast.parse(body)
    methods=[n for n in module.body if isinstance(n,ast.FunctionDef)]
    fn,=[node for node in methods if node.name==CALL]
    info=dict(ref=ref,path=path,oid=item['sha'],bytes=len(body),sha256=sha256(body).hexdigest(),
              lines=len(body.splitlines()),topLevelDefs=len(methods),start=fn.lineno,
              positional=len(fn.args.args),keywordOnly=[k.arg for k in fn.args.kwonlyargs])
    return body,fn,info


def check():
    entries=json.loads(SOURCE.read_bytes())['records']
    old,=[r for r in entries if r['comparison']=='headUnavailable']
    assert old['uses']==[['model-glm51-glm52',4]] and old['current']['errors']==['HTTP 404']
    event=get('commits/'+REV)
    assert event['sha']==REV
    change,=[r for r in event['files'] if r.get('previous_filename')==old['path']]
    assert change['status']=='renamed' and change['changes']==0
    assert change['sha']==old['fixed']['blob']
    path=change['filename']
    assert path=='python/sglang/kernels/ops/speculative/reject_sampling.py'
    original,a,x=source(old['ref'],old['path'])
    moved,_,y=source(REV,path)
    latest,b,z=source(LATER,path)
    assert x['oid']==y['oid']==change['sha'] and original==moved!=latest
    assert [v.arg for v in a.args.args]==[v.arg for v in b.args.args]
    assert x['positional']==14 and x['keywordOnly']==[] and z['keywordOnly']==['block_verification']
    assert ast.literal_eval(b.args.kw_defaults[0]) is False
    branch,=[node for node in b.body if isinstance(node,ast.If)
             and any(isinstance(c,ast.Call) and isinstance(c.func,ast.Name)
             and c.func.id=='_chain_speculative_sampling_block_split' for c in ast.walk(node))]
    expected=ast.parse('block_verification and target_probs.dtype == draft_probs.dtype == torch.float32'
                       ' and batch_size < 128',mode='eval').body
    assert ast.dump(branch.test)==ast.dump(expected),ast.dump(branch.test)
    # No upstream imports or execution. Check an independently written truth table.
    checks=[]
    for use,p,q,n in product((False,True),('fp16','fp32'),('fp16','fp32'),(127,128)):
        match=use and p==q=='fp32' and n<128
        checks.append(dict(block=use,target=p,draft=q,batch=n,enters=match))
    assert [v for v in checks if v['enters']]==[dict(block=True,target='fp32',draft='fp32',batch=127,enters=True)]
    return dict(driver=sha256(SELF.read_bytes()).hexdigest(),audit=sha256(SOURCE.read_bytes()).hexdigest(),
                original=x,renamed=y,later=z,moveDate=event['commit']['author']['date'],
                section=branch.lineno,conditions=checks,executedUpstream=False)


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    result=check()
    p=SELF.with_suffix('.json')
    if not p.exists():p.write_bytes((json.dumps(result,indent=2)+'\n').encode())
    assert json.loads(p.read_bytes())==result
    print(result['original'],result['later'],result['section'])
