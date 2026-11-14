"""Generate Lab101 answers from frozen prompt-only arrays on CPU."""
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import platform
import time

import numpy as np
import torch
from transformers import GenerationConfig, Qwen2TokenizerFast, Qwen2VLForConditionalGeneration

LAB = Path(__file__).resolve().parents[2] / 'labs/101-image-resolution'
SHARDS = {
    'model-00001-of-00002.safetensors':'994ac2b03f97de8bc647d0fe5eba2e4b632b3e28dc03574c29bdfc36cf47e1b9',
    'model-00002-of-00002.safetensors':'92540d8353c8d226a589a3b179bdb33851c970ee2cc2ac7ba035f79425e7b833',
}
REVISION='895c3a49bc3fa70a340399125c650a463535e71c'


def read(path):
    return json.loads(path.read_bytes())


def write(path,obj):
    with path.open('x',encoding='utf8',newline='\n') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2,allow_nan=False)
        f.write('\n')


def digest(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()


def run(args):
    import importlib.metadata as md
    spec=read(LAB/'model-inputs-v1/spec.json')
    requests=read(LAB/'model-inputs-v1/requests.json')
    assert spec['revision']==REVISION and len(requests)==16
    ids = set(args.ids or [r['id'] for r in requests])
    budgets = set(args.budgets or spec['max_pixels'])
    if ids.difference(r['id'] for r in requests) or budgets.difference(spec['max_pixels']):
        raise ValueError('Choose an existing frozen request ID and pixel budget.')
    registry=read(LAB.parents[1]/'research/manifests/multimodal-resolution-qwen2-vl-code-v1.json')
    model_files={r['name']:r['identity']['sha256'] for r in registry['model_files']}
    for name,h in (model_files | SHARDS).items():
        if digest(args.weights/name)!=h:
            raise ValueError('Checkpoint mismatch: '+name)
    base=args.prompts
    inputs={r['path']:r['sha256'] for r in read(base/'manifest.json')['files']}
    cases=[]
    for budget in spec['max_pixels']:
        for req in requests:
            rel=f"p{budget}/{req['id']}/prompt.npz"
            if digest(base/rel)!=inputs[rel]:raise ValueError('Changed prompt: '+rel)
            cases.append(dict(id=req['id'],budget=budget,path=rel,sha256=inputs[rel]))
    selected = [case for case in cases if case['id'] in ids and case['budget'] in budgets]
    args.out.mkdir(parents=True,exist_ok=False)
    gen=GenerationConfig(**spec['generation'])
    torch.set_num_threads(args.threads)
    torch.manual_seed(1605)
    write(args.out/'plan.json',dict(created=datetime.now(timezone.utc).isoformat(),revision=REVISION,
        model_id=spec['model'],device='cpu',dtype=args.dtype,attention='eager',threads=args.threads,
        python=platform.python_version(),torch=torch.__version__,transformers=md.version('transformers'),
        weights=model_files | SHARDS, generation=spec['generation'],cases=cases,
        selected_inputs=[case['path'] for case in selected],
        scope='one greedy answer per selected frozen input, no retries, targets withheld during generation'))
    model,loading=Qwen2VLForConditionalGeneration.from_pretrained(args.weights,local_files_only=True,
        use_safetensors=True,weights_only=True,attn_implementation='eager',dtype=getattr(torch,args.dtype),
        output_loading_info=True)
    assert not any(loading.get(k) for k in ['missing_keys','unexpected_keys','mismatched_keys','error_msgs']),loading
    model.eval()
    tok=Qwen2TokenizerFast.from_pretrained(args.weights,local_files_only=True)
    eos=spec['generation']['eos_token_id']
    for case in selected:
        start=time.monotonic()
        with np.load(base/case['path'],allow_pickle=False) as data:
            keys=['input_ids','attention_mask']
            keys.extend(k for k in ['pixel_values','image_grid_thw'] if k in data)
            x={k:torch.from_numpy(data[k].copy()) for k in keys}
        if 'pixel_values' in x:x['pixel_values']=x['pixel_values'].to(model.dtype)
        n=x['input_ids'].shape[1]
        with torch.inference_mode():
            seq=model.generate(**x,generation_config=gen)
        assert torch.equal(seq[:,:n],x['input_ids'])
        new=seq[0,n:].tolist()
        stop=next((i for i,t in enumerate(new) if t in eos),len(new))
        assert stop==len(new) or stop==len(new)-1
        prediction=tok.decode(new[:stop],skip_special_tokens=False,clean_up_tokenization_spaces=False)
        answer=tok.decode(new[:stop],skip_special_tokens=True,clean_up_tokenization_spaces=False)
        finish='eos' if stop<len(new) else 'length'
        write(args.out/f"{case['id']}-{case['budget']}.json",dict(**case,prompt_tokens=n,
            grid=x['image_grid_thw'].tolist() if 'image_grid_thw' in x else [],new_ids=new,finish_reason=finish,
            raw_prediction=prediction,answer=answer,elapsed_seconds=time.monotonic()-start))
        print(case['id'],case['budget'],finish,len(new),round(time.monotonic()-start,2),flush=True)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for n in ['weights','prompts','out']:parser.add_argument('--'+n,required=True,type=Path)
    parser.add_argument('--threads',type=int,default=4)
    parser.add_argument('--id',dest='ids',action='append',help='Run only this request ID. Can repeat.')
    parser.add_argument('--budget',dest='budgets',action='append',type=int,help='Run only this frozen pixel budget. Can repeat.')
    parser.add_argument('--dtype',choices=['bfloat16','float32'],default='bfloat16')
    run(parser.parse_args())
