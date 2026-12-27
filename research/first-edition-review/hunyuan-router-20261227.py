"""Compare two specific native Hunyuan reference paths using small CPU tensors only."""
import ast
import base64
import time
from hashlib import sha1,sha256
from importlib import import_module
from pathlib import Path
from types import SimpleNamespace
import torch
from torch import nn
from torch.nn import functional as F
from part17_reader_zip import ROOT,HERE,digest,read,write

SELF=Path(__file__).resolve()
SCOPE=HERE/'model-members-20261227.json'
MANIFEST=ROOT/'research/manifests/hunyuan-dense-a13b-code-v1.json'
API=import_module('model-artifacts-20261227')
APPROVED={'old':'63d58a77e1bdf3d13780c374ca0dd5b0bb6c0e2d','later':'f00bb81965c2d705753e1d7c07ac96f7766b5bdf'}
PREFIX='src/transformers/models/'


def methods(raw):
    found={}
    for cls in ast.parse(raw).body:
        if isinstance(cls,ast.ClassDef):
            for method in cls.body:
                if isinstance(method,ast.FunctionDef):
                    found[cls.name+'.'+method.name]=method
    return found


def retrieve(obj):
    assert API.OID.fullmatch(obj)
    response=API.github('repos/huggingface/transformers/git/blobs/'+obj)
    assert response['sha']==obj and response['size']<160000 and response['encoding']=='base64'
    time.sleep(.55)
    return base64.b64decode(response['content'])


def load():
    info,=[s for s in read(SCOPE)['items'] if s['old']=='47b0e478f324b54f177ea7998a0791870fdd0324']
    assert info['later']=='f49b28caecaa62d8ada68f639d06aad8b2aea7b6'
    assert info['repo']=='huggingface/transformers'
    originals={PREFIX+v['path'].split('/models/')[1]:v for v in read(MANIFEST)['local_source_inventory']}
    assert len(originals)==len(info['entries'])==8
    files={}
    inputs={}
    for row in info['entries']:
        path=row['path']
        tracked=originals[path]
        assert path.startswith(PREFIX+'hunyuan_v1_') and path.endswith('.py') and '..' not in path
        files[path]={}
        for side in ('old','later'):
            src=ROOT/tracked['path']
            data=src.read_bytes() if side=='old' and src.exists() else retrieve(row[side])
            obj=sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert len(data)<160000 and obj==row[side]
            if side=='old':
                assert len(data)==tracked['bytes'] and sha256(data).hexdigest()==tracked['sha256']
            nodes=methods(data)
            files[path][side]=dict(bytes=len(data),sha256=sha256(data).hexdigest(),blob=obj)
            if '/modeling_' not in path:continue
            name='MoE' if '_moe/' in path else 'Dense'
            init=nodes['HunYuan'+name+'V1Attention.__init__']
            selects={n.targets[0].attr:n.value for n in init.body if isinstance(n,ast.Assign) and
                     isinstance(n.targets[0],ast.Attribute) and n.targets[0].attr in
                     {'head_dim','q_proj','k_proj','v_proj','o_proj'}}
            assert len(selects)==5
            for k,n in selects.items():
                if k!='head_dim':
                    assert ast.unparse(n.func)=='nn.Linear'
            shapes={k:ast.dump(v,include_attributes=False) for k,v in selects.items()}
            files[path][side]['assignments']={k:ast.unparse(n) for k,n in selects.items()}
            if side=='old':before=shapes
            else:assert before==shapes
            if name=='MoE':
                assert obj==APPROVED[side]
                inputs[side]=nodes
    return info,files,inputs


def method(nodes,cls,lines):
    node=nodes['HunYuanMoEV1'+cls+'.forward']
    assert not node.decorator_list
    lines[cls]=[node.lineno,node.end_lineno]
    # Only the reviewed forward definitions at the exact identities above.
    space={'torch':torch,'nn':nn,'F':F}
    exec(compile(ast.Module(body=[node],type_ignores=[]),'<verified reference method>','exec'),space)
    return space['forward']


def trial(rows,inputs):
    x=torch.tensor(rows,dtype=torch.float32).reshape(1,-1,2)
    top=2
    gate_w=torch.tensor([[2.,0.],[0.,1.],[-1.,0.],[0.,-2.]])
    logits=F.linear(x.reshape(-1,2),gate_w)
    assert all(torch.unique(r).numel()==4 for r in logits)
    selected_scores,chosen=logits.topk(top,dim=1)
    prob=selected_scores.softmax(dim=1)
    # Same matrices supplied as separate experts and as three-dimensional arrays.
    grouped=torch.arange(48,dtype=torch.float32).reshape(4,6,2)/32-.75
    down=torch.arange(24,dtype=torch.float32).reshape(4,2,3)/16-.625
    def expert(index,values):
        left=F.silu(F.linear(values,grouped[index,:3,:]))
        right=F.linear(values,grouped[index,3:,:])
        return F.linear(left*right,down[index])
    def shared(values):
        return values/8
    target=shared(x).clone()
    for token,vec in enumerate(x[0]):
        for index,weight in zip(chosen[token].tolist(),prob[token],strict=True):
            target[0,token]+=weight*expert(index,vec)
    actual={}
    lines={}
    for side,nodes in inputs.items():
        ranges=lines[side]={}
        gating=method(nodes,'Gate',ranges)
        combine=method(nodes,'Moe',ranges)
        wg=nn.Linear(2,4,bias=False)
        wg.weight.copy_(gate_w)
        gate=SimpleNamespace(top_k=top,wg=wg)
        def apply(values):
            return gating(gate,values)
        if side=='old':
            assert torch.equal(apply(x),logits)
            experts=[lambda v,i=i:expert(i,v) for i in range(4)]
        else:
            raw,weights,ids=apply(x.reshape(-1,2))
            assert torch.equal(raw,logits) and torch.equal(ids,chosen) and torch.allclose(weights,prob)
            indexed=method(nodes,'Experts',ranges)
            stack=SimpleNamespace(num_experts=4,gate_up_proj=grouped,down_proj=down,act_fn=F.silu)
            experts=lambda values,idx,w:indexed(stack,values,idx,w)
        model=SimpleNamespace(gate=apply,num_experts=4,top_k=top,experts=experts,shared_mlp=shared)
        y=combine(model,x)
        assert y.shape==x.shape and torch.isfinite(y).all()
        torch.testing.assert_close(y,target,rtol=1e-6,atol=1e-6)
        actual[side]=y
    delta=(actual['old']-actual['later']).abs().max().item()
    assert delta<=1e-6
    return dict(input=rows,logits=logits.tolist(),chosen=chosen.tolist(),selectedWeights=prob.tolist(),
                targets=target.tolist(),outputs={k:v.tolist() for k,v in actual.items()},maxDelta=delta,
                referenceErrors={k:(v-target).abs().max().item() for k,v in actual.items()},ranges=lines)


def main():
    torch.set_num_threads(1)
    info,files,nodes=load()
    with torch.no_grad():
        tests=[trial(rows,nodes) for rows in ([[1,1],[3,1],[4,1]],[[1,1],[-3,1],[3,-1],[-3,-1]])]
    result=dict(driver=digest(SELF),manifest=digest(MANIFEST),input=digest(SCOPE),old=info['old'],later=info['later'],
                files=files,torch=torch.__version__,device='cpu',dtype='float32',tests=tests,
                loadedCheckpoint=False,backends=False)
    out=SELF.with_suffix('.json')
    if not out.exists():write(out,result)
    assert read(out)==result
    print([(r['chosen'],r['maxDelta'],r['referenceErrors']) for r in tests])


if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    main()
