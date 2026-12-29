"""Test the exact 1301 snippets and the cached decoder shapes, with no pretrained model."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
import json
import os
import re
import sys

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
SELF=Path(__file__).resolve()
PAGE='docs/zh-cn/course/13-inference-deployment/request-lifecycle.md'
WHEEL='https://files.pythonhosted.org/packages/03/b8/e484ef633af3887baeeb4b6ad12743363af7cce68ae51e938e00aaa0529d/transformers-4.57.6-py3-none-any.whl'
EXPECTED='4c9e9de11333ddfe5114bc872c9f370509198acf0b87a832a0ab9458e2bd0550'
MANIFEST=ROOT/'research/reading/inference-request-lifecycle-sources.json'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def package(top):
    # A local copy may be supplied. Network access is explicit and only for the wheel.
    if '--wheel' in sys.argv:
        raw=Path(sys.argv[sys.argv.index('--wheel')+1]).read_bytes()
    elif '--pypi' in sys.argv:
        import urllib.request
        with urllib.request.urlopen(WHEEL,timeout=90) as r:raw=r.read(11993499)
    else:
        raise ValueError('Use --wheel PATH or --pypi')
    assert len(raw)==11993498 and sha256(raw).hexdigest()==EXPECTED
    with ZipFile(BytesIO(raw)) as z:
        for name in z.namelist():
            if not name.startswith('transformers/') or name.endswith('/'):continue
            p=(top/name).resolve()
            assert p.is_relative_to(top) and not p.exists()
            p.parent.mkdir(parents=True,exist_ok=True)
            p.write_bytes(z.read(name))
    expected={Path(q['path']).name:q['sha256'] for q in json.loads(MANIFEST.read_bytes())['sources']}
    keys={}
    for path in ['generation/utils.py','generation/stopping_criteria.py','generation/streamers.py',
                 'tokenization_utils_base.py','utils/chat_template_utils.py','models/gpt2/tokenization_gpt2.py']:
        k='generation_utils.py' if path=='generation/utils.py' else Path(path).name
        keys[path]=digest(top/'transformers'/path)
        assert keys[path]==expected[k],path
    return keys


def exercise(top):
    os.environ.update(HF_HUB_OFFLINE='1',HF_HOME=str(top/'cache'),TOKENIZERS_PARALLELISM='false')
    sys.path.insert(0,str(top))
    import torch
    import transformers
    import tokenizers
    from tokenizers import Tokenizer,models,pre_tokenizers,decoders
    from transformers import (PreTrainedTokenizerFast,GPT2Config,GPT2LMHeadModel,
                              TextIteratorStreamer,StopStringCriteria)
    assert Path(transformers.__file__).resolve()==top/'transformers/__init__.py'
    assert transformers.__version__=='4.57.6' and torch.__version__=='2.9.1+cpu'
    torch.manual_seed(23)
    torch.set_num_threads(1)
    symbols=['<PAD>','<UNK>','<BOS>','<USER>','<ASSISTANT>','<EOT>','甲','乙','<SYSTEM>','你',
             '请使用清楚的中文。','只用一句话解释梯度。','abcdef','E','NDmore','END','X']
    word=Tokenizer(models.WordLevel({s:i for i,s in enumerate(symbols)},unk_token='<UNK>'))
    word.pre_tokenizer=pre_tokenizers.WhitespaceSplit()
    word.decoder=decoders.Fuse()
    tok=PreTrainedTokenizerFast(tokenizer_object=word,bos_token='<BOS>',eos_token='<EOT>',
              pad_token='<PAD>',unk_token='<UNK>',additional_special_tokens=['<SYSTEM>','<USER>','<ASSISTANT>'])
    tok.model_input_names=['input_ids','attention_mask']
    tok.chat_template=("<BOS> {% for m in messages %}<{{ m.role|upper }}> {{ m.content }} <EOT> {% endfor %}"
                       "{% if add_generation_prompt %}<ASSISTANT>{% endif %}")
    model=GPT2LMHeadModel(GPT2Config(vocab_size=len(symbols),n_positions=64,n_embd=8,n_head=2,n_layer=1,
                                   bos_token_id=2,eos_token_id=5,pad_token_id=0,attn_implementation='eager'))
    src=re.findall(r'^```python\n(.*?)^```$',(ROOT/PAGE).read_text('utf8'),re.M|re.S)
    assert len(src)==6
    scope=dict(model=model,tokenizer=tok)
    for piece in src[:3]:exec(compile(piece,PAGE,'exec'),scope)
    assert scope['encoded'].input_ids.tolist()==[[2,8,10,5,3,11,5,4]]
    assert scope['encoded'].attention_mask.tolist()==[[1]*8]
    text=tok.apply_chat_template(scope['prefill_messages'],continue_final_message=True,tokenize=False)
    assert text.endswith(scope['prefill_messages'][-1]['content']),repr(text[-30:])
    try:tok.apply_chat_template(scope['prefill_messages'],continue_final_message=True,add_generation_prompt=True)
    except ValueError as e:assert 'continue_final_message' in str(e)
    else:raise AssertionError('Conflicting options')
    trace=[]
    def hook(module,args,kwargs,output):
        cache=output.past_key_values
        trace.append([kwargs['input_ids'].shape[-1],list(output.logits.shape),
                      cache.get_seq_length() if cache is not None else None,torch.is_grad_enabled(),module.training])
    handle=model.register_forward_hook(hook,with_kwargs=True)
    exec(compile(src[3],PAGE,'exec'),scope)
    answer=scope['answer_ids'].tolist()
    assert not model.training and torch.is_grad_enabled()
    assert scope['prompt_width']==8 and scope['output_ids'].tolist()==[[2,8,10,5,3,11,5,4]+answer]
    assert scope['answer_text']==tok.decode(answer,skip_special_tokens=True)
    assert len(trace)==len(answer) and 1<=len(answer)<=32 and (len(answer)==32 or answer[-1]==5)
    assert trace==[[8 if not i else 1,[1,1,17],8+i,False,False] for i in range(len(answer))],trace[:2]
    first=dict(prompt=scope['encoded'].input_ids.tolist()[0],tokens=answer,forwards=trace.copy())
    prompt=torch.tensor([[2,3,6,5,4]])
    assert tok.apply_chat_template([dict(role='user',content='甲')],add_generation_prompt=True)==prompt[0].tolist()
    runs=[]
    for use_cache,budget in [(True,2),(False,2),(True,1),(True,5)]:
        trace.clear()
        def force(input_ids,scores):
            token=[7,5][input_ids.shape[-1]-5]
            scores.fill_(-torch.inf)
            scores[:,token]=0
            return scores
        stream=TextIteratorStreamer(tok,skip_prompt=True,skip_special_tokens=True,timeout=2)
        out=model.generate(prompt,attention_mask=torch.ones_like(prompt),max_new_tokens=budget,
                           do_sample=False,use_cache=use_cache,logits_processor=[force],streamer=stream)
        pieces=list(stream)
        n=min(budget,2)
        assert out.tolist()==[[2,3,6,5,4]+[7,5][:n]] and ''.join(pieces)=='乙'
        assert trace==[[1 if i and use_cache else 5+i,[1,1,17],5+i if use_cache else None,False,False] for i in range(n)],trace
        runs.append(dict(cache=use_cache,budget=budget,ids=out.tolist()[0],pieces=pieces,forwards=trace.copy()))
    handle.remove()
    stop=StopStringCriteria(tok,'END')
    hits=[bool(stop(torch.tensor([ids]),None).item()) for ids in ([13],[13,14],[13,14,16],[15])]
    assert hits==[False,True,False,True]
    return dict(torch=str(torch.__version__),transformers=transformers.__version__,tokenizers=tokenizers.__version__,
                first=first,forced=runs,stop=hits,code=[sha256(s.encode()).hexdigest() for s in src[:4]])


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    with TemporaryDirectory(prefix='generation-reader-') as work:
        top=Path(work).resolve()
        keys=package(top)
        checked=exercise(top)
    assert not top.exists()
    result=dict(driver=digest(SELF),page=digest(ROOT/PAGE),manifest=digest(MANIFEST),
                wheel=EXPECTED,sources=keys,released=True,**checked)
    target=SELF.with_suffix('.json')
    if target.exists():assert json.loads(target.read_bytes())==result
    elif '--record' in sys.argv:
        with target.open('x',encoding='utf8',newline='\n') as f:
            f.write(json.dumps(result,ensure_ascii=False,indent=2)+'\n')
    print('released',len(checked['first']['tokens']),len(checked['forced']),checked['stop'])
