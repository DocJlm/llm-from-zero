"""CPU checks against the fixed Datawhale chapter-20 code. No training or model downloads."""
from hashlib import sha1,sha256
from pathlib import Path
import json
import sys
from tempfile import TemporaryDirectory
import torch
from torch import nn
from torch.nn import functional as F

HERE=Path(__file__).resolve().parent
BASE=HERE.parents[1]/".references/datawhalechina/base-llm"
MANIFEST=HERE.parent/"manifests/datawhalechina--base-llm.json"
PREFIX="code/C20/seeker-omni/seeker_omni/"
CHAPTER="docs/chapter20/03_simplified_omni.md"
FILES=["__init__.py","config.py","special_tokens.py",
       *["model/"+name+".py" for name in ("__init__","lm","projector","attention","rope","norm","mlp","block")]]


def imports(temp):
    assert sha256(MANIFEST.read_bytes()).hexdigest()=="d52e34391351ed7a59052e214bc8b066e3887147e137e04623f16a63fd85d5a9"
    manifest=json.loads(MANIFEST.read_bytes())
    assert manifest["commit"]=="b46efecd456cde9b3b0a572d289996dd106a1425"
    paths={d["path"]:d for d in manifest["files"]}
    pinned={}
    for name in [CHAPTER]+[PREFIX+f for f in FILES+["steps/e2e/runner.py","dataset/memmap.py"]]:
        d=paths[name]
        raw=(BASE/name).read_bytes()
        assert len(raw)==d["bytes"] and sha256(raw).hexdigest()==d["sha256"]
        assert sha1(b"blob "+str(len(raw)).encode()+b"\x00"+raw).hexdigest()==d["blob_sha"]
        pinned[name]={k:d[k] for k in ("blob_sha","bytes","sha256")}
        if name in {PREFIX+f for f in FILES}:
            file=temp/"seeker_omni"/name.removeprefix(PREFIX)
            file.parent.mkdir(parents=True,exist_ok=True)
            file.write_bytes(raw)
    assert not any(s.split(".")[0]=="seeker_omni" for s in sys.modules)
    sys.path.insert(0,str(temp))
    try:
        from seeker_omni.model.attention import SeekerSelfAttention
        from seeker_omni.model.projector import inject_feature_tokens
        from seeker_omni.model.lm import SeekerOmniLM
        from seeker_omni.config import ModelConfig
    finally:
        sys.path.pop(0)
    return pinned,SeekerSelfAttention,inject_feature_tokens,SeekerOmniLM,ModelConfig


def image_rows(inject):
    result=[]
    for p,q in [(2,2),(1,3),(3,1),(0,4),(4,0),(1,2),(3,2)]:
        ids=torch.tensor([[4]*k+[9]*(4-k) for k in (p,q)])
        for opening in (0.,.5):
            features=torch.tensor([[[2.],[4.]],[[20.],[40.]]],requires_grad=True)
            gate=torch.tensor([opening]).atanh().requires_grad_()
            out=inject(torch.zeros(2,4,1),input_ids=ids,image_feats=features,img_token_id=4,
                       img_proj=nn.Identity(),img_gate=gate)
            ref=torch.zeros_like(out)
            for i,count in enumerate((p,q)):
                use=min(count,2)
                ref[i,:use]=features.detach()[i,:use]*opening
            flat=(p+q==4)
            expected=ref.clone()
            if flat:
                expected[ids==4]=features.detach().reshape(-1,1)*opening
            torch.testing.assert_close(out,expected)
            row0_grad,gate_grad=torch.autograd.grad(out[0].sum(),(features,gate))
            own_grad=row0_grad[1].abs().sum().item()
            assert (own_grad>0)==(flat and p>2 and opening>0)
            result.append(dict(counts=[p,q],opening=opening,output=out.detach().squeeze(-1).tolist(),
                differs_from_per_row=not torch.allclose(out,ref),row0_wrt_second_features=own_grad,
                row0_wrt_gate=gate_grad.item(),valid_input=(p==q==2)))
    return result


def masks(Attention):
    module=Attention(4,2,1).eval()
    with torch.no_grad():
        for layer in (module.q_proj,module.k_proj):
            layer.weight.zero_()
        module.v_proj.weight.copy_(torch.eye(4)[:2])
        module.o_proj.weight.copy_(torch.eye(4))
    v=torch.tensor([2.,4.,8.,16.,32.])
    x=v.view(1,-1,1).expand(1,5,4).contiguous()
    def apply(x,past=None,mask=None):
        angle=torch.zeros(x.shape[1],1)
        return module(x,cos=angle.cos(),sin=angle.sin(),attention_mask=mask,past_kv=past,use_cache=True)
    full,state=apply(x)
    _,start=apply(x[:,:3])
    suffix,cache=apply(x[:,3:],start)
    torch.testing.assert_close(suffix,full[:,3:])
    assert [list(t.shape) for t in cache]==[[1,1,5,2]]*2
    assert all(torch.equal(a,b) for a,b in zip(state,cache,strict=True))
    expected=(v.cumsum(0)/torch.arange(1,6)).view(1,-1,1).expand_as(full)
    torch.testing.assert_close(full,expected)
    assert torch.allclose(apply(x[:,3:],start,torch.tensor([[1,0,1,1,1]]))[0][0,:,0],
                          torch.tensor([26./3,58./4]))
    try:
        apply(x[:,3:],start,torch.ones(1,2))
    except ValueError as e:
        bad=str(e)
    else:
        raise AssertionError("short mask accepted")
    q=torch.zeros(1,1,2,2)
    k=torch.zeros(1,1,5,2)
    readouts={}
    for word,kwargs in [("upper_left",dict(is_causal=True)),("no_mask",dict(is_causal=False)),
                        ("offset",dict(attn_mask=torch.arange(5)[None,:]<=torch.arange(3,5)[:,None]))]:
        y=F.scaled_dot_product_attention(q,k,x[:,:,:2].unsqueeze(1),**kwargs)[0,0,:,0]
        readouts[word]=y.tolist()
    assert readouts["upper_left"]==[2.,3.]
    for name in ("upper_left","no_mask","offset"):
        assert torch.allclose(torch.tensor(readouts[name]),suffix[0,:,0])==(name=="offset")
    return dict(values=v.tolist(),full=full[0,:,0].tolist(),last_two=suffix[0,:,0].tolist(),test=readouts,
                short_mask=bad,cache_shape=list(cache[0].shape))


def maximum(a,b):
    return (a-b).abs().max().item()


def decoder(Model,Config):
    cfg=Config(name="tiny",vocab_size=48,max_seq_len=48,hidden_size=16,num_layers=2,
               num_heads=4,num_kv_heads=2,image_feat_dim=3,image_tokens=2,mlp_intermediate_size=32)
    m=Model(cfg).eval()
    ids=torch.tensor([[6,3,4,4,5,7,8,9,10],[11,3,4,4,5,12,13,14,15]])
    feats=torch.tensor([[[1.,0.,1.],[0.,1.,1.]],[[2.,-1.,2.],[1.,2.,0.]]])
    assert m.special.img==4 and m.special.img_bos==3 and m.special.img_eos==5
    with torch.no_grad():
        assert torch.equal(m(ids,image_feats=feats).logits,m(ids).logits)
        m.img_gate.fill_(.5)
        full=m(ids,image_feats=feats,use_cache=True)
        loss_test=maximum(full.logits,m(ids).logits)
        assert loss_test>1e-6
        changed=ids.clone()
        changed[:,-1]=27
        assert torch.equal(m(changed,image_feats=feats).logits[:,:-1],full.logits[:,:-1])
        trials=[]
        for cut in (5,6,7,8):
            prefix=m(ids[:,:cut],image_feats=feats,use_cache=True)
            def append(offset):
                return m(ids[:,cut:],past_kv=prefix.kv_cache,position_offset=offset,use_cache=True)
            suffix=append(cut)
            assert len(suffix.kv_cache)==2
            good=maximum(suffix.logits,full.logits[:,cut:])
            wrong=maximum(append(0).logits,full.logits[:,cut:])
            diff=max(maximum(v,w) for aa,bb in zip(suffix.kv_cache,full.kv_cache,strict=True)
                     for v,w in zip(aa,bb,strict=True))
            assert good<2e-6 and diff<2e-6 and wrong>2e-6,(cut,good,diff,wrong)
            trials.append(dict(cut=cut,width=ids.shape[1]-cut,logits=good,kv=diff,reset_offset=wrong))
        protected=m._protected_intervals(ids)
        assert protected==[[(1,5)],[(1,5)]]
        outputs=[]
        for width in (None,1,2,4,5,8):
            try:
                generated=m.generate_text(ids,image_feats=feats,max_new_tokens=3,prefill_chunk_size=width)
            except RuntimeError as exc:
                if "attn_mask" not in str(exc):
                    raise
                outputs.append(dict(width=width,error=str(exc)))
            else:
                outputs.append(dict(width=width,added=generated[:,ids.shape[1]:].tolist()))
        if all("added" in x for x in outputs):
            assert all(x["added"]==outputs[0]["added"] for x in outputs)
        return dict(config=vars(cfg),positions=ids.tolist(),image_effect=loss_test,protected=protected,
                    suffix_tests=trials,generation=outputs)


def validate_example(row,image):
    # Original teaching check for a single two-token illustration and a complete assistant turn.
    ids=row["input_ids"]
    labels=row["labels"][row["labels"]!=-100]
    defects=[]
    if image:
        starts=(ids==3).nonzero().flatten().tolist()
        if len(starts)!=1 or ids[starts[0]:starts[0]+4].tolist()!=[3,4,4,5] or int((ids==4).sum())!=2:
            defects.append("image_span")
    elif bool((ids==4).any()):
        defects.append("unexpected_image")
    if not labels.numel():
        defects.append("no_supervision")
    elif not bool((labels==2).any()):
        defects.append("answer_cut")
    return defects


def cutoff_test(Model,Config):
    """Run only the two chapter dataset indexing methods with a stand-in integer encoder."""
    from types import SimpleNamespace
    import ast
    name=PREFIX+"steps/e2e/runner.py"
    file=BASE/name
    source=ast.parse(file.read_bytes())
    items=dict(image="synthetic",id="A",system="s",prompt="q",answer="ok")
    records=[]
    with torch.no_grad():
        cfg=Config(name="cutoff",vocab_size=48,max_seq_len=64,hidden_size=16,num_layers=2,
                   num_heads=4,num_kv_heads=2,image_feat_dim=3,image_tokens=2,mlp_intermediate_size=32)
        model=Model(cfg).eval()
        model.img_gate.fill_(1.)
        for image,kind in [(True,"JsonlImageOnlySFTDataset"),(False,"JsonlTextOnlySFTDataset")]:
            cls,=[v for v in source.body if isinstance(v,ast.ClassDef) and v.name==kind]
            method,=[v for v in cls.body if isinstance(v,ast.FunctionDef) and v.name=="__getitem__"]
            local={"torch":torch}
            exec(compile(ast.Module(body=[method],type_ignores=[]),name,"exec"),local)
            def make(n):
                fake=SimpleNamespace(items=[items],max_seq_len=n,image_tokens=2,bos_id=1,eos_id=2,
                    pad_id=0,img_bos_id=3,img_id=4,img_eos_id=5,_enc=lambda text:[6+ord(t)%30 for t in text])
                return local["__getitem__"](fake,0)
            full=make(64)
            start=int(torch.where(full["labels"]!=-100)[0][0])
            if image:
                marker=int(torch.where(full["input_ids"]==4)[0][0])
            for n in (marker+1,marker+3,start,start+1,start+2,start+3,start+4,64):
                r=make(n)
                assert torch.equal(r["input_ids"],full["input_ids"][:n])
                labels=r["labels"]
                supervised=int((labels!=-100).sum())
                assert supervised==min(4,max(0,n-start))
                ids=r["input_ids"].view(1,-1)
                feats=torch.ones(1,2,3) if image else None
                loss=model(ids,attention_mask=r["attention_mask"].view(1,-1),
                           labels=labels.view(1,-1),image_feats=feats).loss
                if supervised:
                    assert torch.isfinite(loss) and float(loss)>0
                elif image:
                    assert loss.item()==0.
                else:
                    assert loss.isnan().item()
                defects=validate_example(r,image)
                assert ("no_supervision" in defects)==(n<=start)
                assert ("answer_cut" in defects)==(start<n<start+3)
                assert ("image_span" in defects)==(image and n==marker+1)
                records.append(dict(image=image,max_len=n,answer_start=start,positions=int((ids==4).sum()),defects=defects,
                     supervised=supervised,labels=labels[labels!=-100].tolist(),
                     loss=float(loss) if torch.isfinite(loss) else "nan"))
    return records


def main():
    if not __debug__:
        raise RuntimeError("Assertions required")
    torch.manual_seed(20261211)
    torch.set_num_threads(1)
    with TemporaryDirectory() as d:
        pins,attention,inject,model,config=imports(Path(d))
        result=dict(program=sha256(Path(__file__).read_bytes()).hexdigest(),version=str(torch.__version__),
                    python=sys.version.split()[0],cpu_threads=torch.get_num_threads(),seed=20261211,
                    inputs=pins,rows=image_rows(inject),attention=masks(attention),decoder=decoder(model,config),
                    cutoffs=cutoff_test(model,config))
    print(result["attention"])
    print(result["decoder"]["suffix_tests"],result["decoder"]["generation"])
    report=Path(__file__).with_suffix(".json")
    encoded=(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False)+"\n").encode()
    if sys.argv[1:]==["--check"]:
        assert report.read_bytes()==encoded
        print("Identical receipt",sha256(encoded).hexdigest())
    elif len(sys.argv)==1:
        report.write_bytes(encoded)
    else:
        raise ValueError("Use --check to compare with the existing receipt")


if __name__=="__main__":
    main()
