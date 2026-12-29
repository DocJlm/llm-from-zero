"""Feed saved K/V blocks to three Transformers cache layers. No model inference."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys

SELF=Path(__file__).resolve()
sys.path.insert(0,str(SELF.parent))
base=import_module('part13-generation-cpu-20261230')
attention=import_module('part13_attention')
EXPECTED='f4e11caf14c75bdefa5e3003b93ef0e8b97fb6103375705ad944b0b344d7da8a'


def exercise(top,report):
    os.environ.update(HF_HUB_OFFLINE='1',HF_HOME=str(top/'cache'),TOKENIZERS_PARALLELISM='false')
    sys.path.insert(0,str(top))
    import torch
    import transformers
    from transformers.cache_utils import DynamicLayer,StaticLayer,DynamicSlidingWindowLayer
    assert torch.__version__=='2.9.1+cpu' and transformers.__version__=='4.57.6'
    assert Path(transformers.__file__).resolve()==top/'transformers/__init__.py'
    torch.set_num_threads(1)
    k,v=[torch.tensor(report['cache'][name],dtype=torch.float64) for name in ('key','value')]
    assert tuple(k.shape)==(2,2,7,4) and tuple(v.shape)==(2,2,7,3)
    broken=StaticLayer(max_cache_len=12)
    try:broken.update(k[:,:,:3],v[:,:,:3],{'cache_position':torch.arange(3)})
    except (RuntimeError,IndexError) as e:
        # Never use a partially updated object for a subsequent call.
        assert 'size' in str(e).lower() or 'shape' in str(e).lower()
        mismatch=dict(error=type(e).__name__,keyWritten=torch.equal(broken.keys[:,:,:3],k[:,:,:3]),
                      valuesZero=not bool(torch.count_nonzero(broken.values)),shape=list(broken.values.shape))
    else:raise AssertionError('expected different widths to fail')
    del broken
    # Equal-width test only. The padding below changes storage and is not the original V.
    padded=torch.nn.functional.pad(v,(0,1))
    detail={}
    for sizes in [[3,2,1,1],[2,3,2]]:
        dynamic=DynamicLayer()
        static=StaticLayer(max_cache_len=12)
        window=DynamicSlidingWindowLayer(sliding_window=4)
        assert not static.is_initialized
        start=0
        rows=[]
        for size in sizes:
            end=start+size
            pos=torch.arange(start,end)
            args={'cache_position':pos}
            new_k=k[:,:,start:end]
            new_v=v[:,:,start:end]
            assert dynamic.get_mask_sizes(pos)==(end,0)
            dk,dv=dynamic.update(new_k,new_v,args)
            assert torch.equal(dk,k[:,:,:end]) and torch.equal(dv,v[:,:,:end])
            assert static.get_mask_sizes(pos)==(12,0)
            sk,sv=static.update(new_k,padded[:,:,start:end],args)
            assert torch.equal(sk[:,:,:end],dk) and torch.equal(sv[:,:,:end,:3],dv)
            assert not sk[:,:,end:].any() and not sv[:,:,end:].any() and not sv[:,:,:,3].any()
            assert int(static.get_seq_length())==end and sk.size(-2)==sv.size(-2)==12
            begin=max(0,start-3)
            assert window.get_mask_sizes(pos)==(end-begin,begin)
            wk,wv=window.update(new_k,new_v,args)
            assert torch.equal(wk,k[:,:,begin:end]) and torch.equal(wv,v[:,:,begin:end])
            kept=max(0,end-3)
            assert window.get_seq_length()==end
            assert torch.equal(window.keys,k[:,:,kept:end]) and torch.equal(window.values,v[:,:,kept:end])
            assert window.keys.untyped_storage().data_ptr()==wk.untyped_storage().data_ptr()
            assert window.values.untyped_storage().data_ptr()==wv.untyped_storage().data_ptr()
            logical=lambda a,b:(a.numel()+b.numel())*8
            held=window.keys.untyped_storage().nbytes()+window.values.untyped_storage().nbytes()
            assert held==logical(wk,wv)==224*(end-begin)
            assert logical(dk,dv)==end*224 and logical(sk,sv)==3072
            rows.append(dict(start=start,end=end,dynamic=logical(dk,dv),equal_width_static=logical(sk,sv),
                             returned=list(range(begin,end)),retained=list(range(kept,end)),
                             retainedBytes=logical(window.keys,window.values),backingBytes=held))
            start=end
        detail[''.join(map(str,sizes))]=rows
    zero=StaticLayer(max_cache_len=12)
    # Three indexed writes, including an all-zero K row in head 0 of batch 0.
    special=k[:,:,:3].clone()
    special[0,0,1]=0
    zero.update(special,padded[:,:,:3],{'cache_position':torch.arange(3)})
    measured=int(zero.get_seq_length())
    assert measured==2 and torch.equal(zero.values[:,:,:3],padded[:,:,:3])
    return dict(version=transformers.__version__,torch=str(torch.__version__),mismatch=mismatch,
                runs=detail,zero_key_length=measured)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    info,report=attention.attention()
    with TemporaryDirectory(prefix='check-cache-') as d:
        top=Path(d).resolve()
        base.package(top)
        assert base.digest(top/'transformers/cache_utils.py')==EXPECTED
        output=exercise(top,report)
    assert not top.exists()
    proof=dict(**output,driver=base.digest(SELF),loader=base.digest(Path(base.__file__)),
               helper=info['helper43'],sources=info['sources'],cache_utils=EXPECTED,released=True)
    out=SELF.with_suffix('.json')
    if out.exists():assert json.loads(out.read_bytes())==proof
    elif '--record' in sys.argv:
        with out.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(proof,indent=2,allow_nan=False)+'\n')
    print('released',output['mismatch'],output['runs']['232'][-1])
