"""Compare two fixed chat templates and two cache entry points on a tiny CPU model."""
import os
import sys
from pathlib import Path
from hashlib import sha256
from tempfile import TemporaryDirectory
import json

SELF=Path(__file__).resolve()
source=SELF.with_name(SELF.stem.replace('-trial','-inputs')+'.py')
read=lambda f:json.loads(f.read_bytes())
fingerprint=lambda f:sha256(f.read_bytes()).hexdigest()
SAMPLE=[dict(role='system',content='/system_override Short answer.'),
        dict(role='user',content='2+2?'),dict(role='assistant',content='4')]


def templates(tmp):
    files={k:(tmp/k/'chat_template.jinja').read_text('utf8') for k in ['early','later']}
    tok=PreTrainedTokenizerFast.from_pretrained(tmp/'later',local_files_only=True)
    assert tok.is_fast and tok.eos_token_id==tok.pad_token_id==128012
    assert tok.chat_template==files['later']
    cases=[]
    for name,messages in [('one',SAMPLE),('two',SAMPLE+[dict(role='user',content='3+3?'),dict(role='assistant',content='6')])]:
        rounds=(len(messages)-1)//2
        for mode in [False,True]:
            pair={}
            for k,template in files.items():
                def run(items,prompt):
                    return tok.apply_chat_template(items,chat_template=template,enable_thinking=mode,
                           add_generation_prompt=prompt,tokenize=True,return_dict=True,return_assistant_tokens_mask=True)
                inputs=run(messages,False)
                prefix=run(messages[:-1],True)
                assert prefix.input_ids==inputs.input_ids[:len(prefix.input_ids)]
                assert all(inputs.attention_mask)
                ids=inputs.input_ids
                hits=[i for i,v in enumerate(inputs.assistant_masks) if v]
                assert 0 not in hits
                start=3 if mode else 7
                assert len(hits)==rounds*(3+(start if k=='early' else 0))
                assert hits[-3:]==list(range(len(ids)-3,len(ids)))
                assert ids[-2:]==[128012,198]
                bad=[i for i in hits if ids[i]!=tok.pad_token_id]
                assert len(bad)==len(hits)-rounds
                pair[k]=dict(ids=ids,prefix=prefix.input_ids,mask=inputs.assistant_masks,targets=hits,
                             wronglyRemoved=sorted(set(hits)-set(bad)),queryPositions=[i-1 for i in hits])
            assert pair['early']['ids']==pair['later']['ids'] and pair['early']['prefix']==pair['later']['prefix']
            assert set(pair['later']['targets'])<set(pair['early']['targets'])
            assert len(ids)-len(pair['later']['prefix'])==3
            cases.append(dict(example=name,thinking=mode,records=pair))
    assert cases[0]['records']['later']['targets']==[24,25,26] and len(cases[0]['records']['later']['ids'])==27
    assert cases[1]['records']['later']['targets']==[20,21,22] and len(cases[1]['records']['later']['ids'])==23
    return dict(sample=SAMPLE,second=['3+3?','6'],tokenPad=tok.pad_token_id,tokenEnd=tok.eos_token_id,cases=cases)


def dimensions(tmp):
    results={}
    for name in ('early','later','base'):
        model=read(tmp/name/'config.json')
        gen=read(tmp/name/'generation_config.json')
        cfg=SmolLM3Config.from_dict(model)
        g=GenerationConfig.from_dict(gen)
        assert list(cfg.no_rope_layers)==[1,1,1,0]*9
        assert (cfg.num_attention_heads,cfg.num_key_value_heads,cfg.hidden_size)==(16,4,2048)
        assert cfg.layer_types==['full_attention']*36 and not cfg.use_sliding_window
        assert cfg.use_cache==(name=='base') and 'use_cache' not in gen and g.use_cache
        results[name]=dict(explicitList='no_rope_layers' in model,rotates=sum(cfg.no_rope_layers),
              bare=cfg.use_cache,generationFieldPresent='use_cache' in gen,parsedGeneration=g.use_cache,
              pad=cfg.pad_token_id,end=cfg.eos_token_id)
    return results


def state(cache):
    if cache is None:return None
    assert len(cache)==4
    saved=[]
    for k,v in cache:
        assert k.size()==v.size() and k.shape[:2]==(1,1) and k.shape[-1]==8
        assert k.dtype==v.dtype==torch.float32
        saved.append(dict(shape=list(k.shape),bytes=(k.numel()+v.numel())*k.element_size()))
    count=cache.get_seq_length()
    total=sum(r['bytes'] for r in saved)
    assert total==count*256
    return dict(length=count,layers=saved,bytes=total)


def probe(m,inputs,expected):
    rows=[]
    for key,options in [('inherit',{}),('on',{'use_cache':True}),('off',{'use_cache':False})]:
        direct=state(m(inputs,**options).past_key_values)
        assert (direct is not None)==options.get('use_cache',m.config.use_cache)
        calls=[]
        def capture(module,args,kwargs):
            calls.append([int(kwargs['input_ids'].shape[1]),kwargs.get('use_cache')])
        hook=m.model.register_forward_pre_hook(capture,with_kwargs=True)
        try:
            output=m.generate(inputs,max_new_tokens=3,min_new_tokens=3,do_sample=False,temperature=1.,top_p=1.,
                     return_dict_in_generate=True,**options)
        finally:
            hook.remove()
        kv=state(output.past_key_values)
        enabled=options.get('use_cache',expected)
        assert [pair[0] for pair in calls]==([4,1,1] if enabled else [4,5,6])
        assert all(pair[1]==enabled for pair in calls)
        assert (kv and kv['length']==6) if enabled else kv is None
        rows.append(dict(mode=key,bare=direct,calls=calls,sequence=output.sequences.tolist()[0],cache=kv))
    assert rows[0]['sequence']==rows[1]['sequence']==rows[2]['sequence']
    return rows


def miniature(tmp):
    torch.set_num_threads(1)
    torch.manual_seed(712)
    inputs=torch.tensor([[3,5,7,11]])
    cfg=SmolLM3Config(vocab_size=64,hidden_size=32,intermediate_size=64,
        num_hidden_layers=4,num_attention_heads=4,num_key_value_heads=1,no_rope_layers=[1,1,1,0],
        rope_theta=5000000.,pad_token_id=0,bos_token_id=1,eos_token_id=2,use_cache=False,attn_implementation='eager')
    m=SmolLM3ForCausalLM(cfg).eval()
    assert not m.generation_config.use_cache
    plain=probe(m,inputs,False)
    with TemporaryDirectory(dir=tmp,prefix='local-') as folder:
        m.save_pretrained(folder)
        # Only the generation defaults change. Remap special IDs into this toy vocabulary.
        g=read(tmp/'later/generation_config.json')
        g.update(bos_token_id=1,pad_token_id=0,eos_token_id=2)
        (Path(folder)/'generation_config.json').write_text(json.dumps(g),'utf8')
        twin=SmolLM3ForCausalLM.from_pretrained(folder,local_files_only=True,attn_implementation='eager').eval()
        assert not twin.config.use_cache and twin.generation_config.use_cache
        assert all(torch.equal(a,b) for a,b in zip(twin.parameters(),m.parameters(),strict=True))
        loaded=probe(twin,inputs,True)
    assert not Path(folder).exists()
    assert plain[0]['sequence']==loaded[0]['sequence']
    phases=[]
    for end in range(4,8):
        x=torch.tensor([loaded[0]['sequence'][:end]])
        full=m(x,use_cache=False).logits
        out=m(x if end==4 else x[:,-1:],use_cache=True,past_key_values=None if end==4 else cache)
        cache=out.past_key_values
        diff=float((full[:,-1]-out.logits[:,-1]).abs().max())
        assert diff<=1e-6 and cache.get_seq_length()==end
        phases.append(dict(processed=end,cache=state(cache),maxAbs=diff))
    assert phases[2]['cache']==loaded[0]['cache'] and phases[3]['cache']['bytes']==1792
    return dict(plain=plain,loaded=loaded,phases=phases,seed=712,initial=inputs.tolist()[0],
                actualFlags=[layer.self_attn.use_rope for layer in m.model.layers],
                parameters=sum(p.numel() for p in m.parameters()),layers=4,heads=4,kvHeads=1,headWidth=8,
                dtype='float32',vocabulary=64,width=32,intermediate=64,weights='random',downloaded=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    tmp=Path(sys.argv[1]).resolve(strict=True)
    assert tmp.parent==SELF.parents[2]/'.references' and tmp.name.startswith('switches-')
    data=read(tmp/'sources.json')
    assert data['loader']==fingerprint(source)
    for k,h in data['received'].items():
        assert h==fingerprint(tmp/k)
    isolated=sys.argv[2]=='4.57.6'
    if isolated:sys.path.insert(0,str(tmp/'libs'))
    assert os.environ.get('HF_HUB_OFFLINE')=='1'
    import torch,tokenizers,transformers
    from transformers import PreTrainedTokenizerFast,SmolLM3Config,SmolLM3ForCausalLM,GenerationConfig
    assert transformers.__version__==sys.argv[2] and Path(transformers.__file__).is_relative_to(tmp)==isolated
    with torch.inference_mode():
        value=dict(version=transformers.__version__,tokenizers=tokenizers.__version__,torch=torch.__version__,
                   python=sys.version.split()[0],templates=templates(tmp),settings=dimensions(tmp),model=miniature(tmp))
    print(value['version'],value['settings'],flush=True)
    print([(p['processed'],p['maxAbs']) for p in value['model']['phases']],flush=True)
    path=tmp/('run-'+sys.argv[2]+'.json')
    path.write_text(json.dumps(dict(check=fingerprint(SELF),**value),ensure_ascii=False),'utf8')
    if isolated:
        before=read(tmp/'run-4.57.3.json')
        current=read(path)
        assert all(current[k]==v for k,v in before.items() if k!='version')
        record=dict(**data,experiment=current,compared=before['version'],identicalResults=True)
        final=SELF.with_suffix('.json')
        if final.exists():
            assert record==read(final)
        else:
            with final.open('x',encoding='utf8',newline='\n') as f:
                json.dump(record,f,ensure_ascii=False,indent=2)
                f.write('\n')
