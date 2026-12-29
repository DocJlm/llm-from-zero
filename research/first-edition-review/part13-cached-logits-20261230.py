"""Compare logits before the controlled choices in the two CPU generation paths."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import os
import sys

SELF=Path(__file__).resolve()
sys.path.insert(0,str(SELF.parent))
base=import_module('part13-generation-cpu-20261230')
REFERENCE=Path(base.__file__).with_suffix('.json')
TOL=1e-6


def collect(top,reference):
    os.environ.update(HF_HUB_OFFLINE='1',HF_HOME=str(top/'cache'),TOKENIZERS_PARALLELISM='false')
    sys.path.insert(0,str(top))
    import torch
    import transformers
    from transformers import GPT2Config,GPT2LMHeadModel
    assert Path(transformers.__file__).resolve()==top/'transformers/__init__.py'
    assert torch.__version__==reference['torch'] and transformers.__version__==reference['transformers']
    torch.set_num_threads(1)
    torch.manual_seed(23)
    model=GPT2LMHeadModel(GPT2Config(vocab_size=17,n_positions=64,n_embd=8,n_head=2,n_layer=1,
                                    bos_token_id=2,eos_token_id=5,pad_token_id=0,attn_implementation='eager'))
    model.eval()
    def path(prompt,tail,enabled):
        calls=[]
        def observe(module,args,kwargs,out):
            cache=out.past_key_values
            calls.append(dict(inputs=kwargs['input_ids'][0].tolist(),
                              length=None if cache is None else int(cache.get_seq_length()),
                              raw=out.logits[0,-1].clone().tolist()))
        def choose(ids,scores):
            step=len(calls)-1
            assert ids[0].tolist()==prompt+tail[:step] and scores[0].tolist()==calls[-1]['raw']
            token=tail[step]
            # Compare recorded scores before forcing identical histories.
            forced=torch.full_like(scores,-torch.inf)
            forced[:,token]=0
            return forced
        handle=model.register_forward_hook(observe,with_kwargs=True)
        try:
            ids=torch.tensor([prompt])
            result=model.generate(ids,attention_mask=torch.ones_like(ids),max_new_tokens=len(tail),
                                  do_sample=False,use_cache=enabled,logits_processor=[choose])
        finally:handle.remove()
        assert result[0].tolist()==prompt+tail and len(calls)==len(tail)
        for i,call in enumerate(calls):
            assert call['inputs']==(tail[i-1:i] if enabled and i else prompt+tail[:i])
            assert call['length']==(len(prompt)+i if enabled else None)
            assert len(call['raw'])==17
        return calls
    results=[]
    for prompt,tail in [([2,3,6,5,4],[7,5]),(reference['first']['prompt'],reference['first']['tokens'])]:
        first=path(prompt,tail,True)
        second=path(prompt,tail,False)
        scores=lambda rows:torch.tensor([c['raw'] for c in rows],dtype=torch.float64)
        x,y=scores(first),scores(second)
        assert torch.isfinite(x).all() and torch.isfinite(y).all()
        torch.testing.assert_close(x,y,atol=TOL,rtol=0)
        if len(tail)==32:assert x.argmax(dim=1).tolist()==y.argmax(dim=1).tolist()==tail
        results.append(dict(prompt=prompt,tail=tail,values=x.numel(),
                            cached=[c['inputs'] for c in first],widths=[len(c['inputs']) for c in second],
                            kv=[c['length'] for c in first],errors=(x-y).abs().amax(dim=1).tolist(),
                            example=[first[-1]['raw'],second[-1]['raw']]))
    return results


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    ref=json.loads(REFERENCE.read_bytes())
    assert ref['driver']==base.digest(Path(base.__file__)) and ref['wheel']==base.EXPECTED
    with TemporaryDirectory(prefix='cached-logits-') as work:
        folder=Path(work).resolve()
        assert base.package(folder)==ref['sources']
        rows=collect(folder,ref)
    assert not folder.exists()
    result=dict(driver=base.digest(SELF),reference=base.digest(REFERENCE),released=True,atol=TOL,rtol=0,rows=rows)
    out=SELF.with_suffix('.json')
    if out.exists():assert json.loads(out.read_bytes())==result
    elif '--record' in sys.argv:
        with out.open('x',encoding='utf8',newline='\n') as file:
            file.write(json.dumps(result,indent=2,allow_nan=False)+'\n')
    print('released',[(r['values'],max(r['errors'])) for r in rows])
