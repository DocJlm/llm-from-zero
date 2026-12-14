"""Cross-check six LoRA snippets and a real meta-device injection without model weights."""
import ast
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sys
import textwrap

from PIL import Image
from systems_media_evidence import (
    Corpus, D, MAN, ROOT, anchors, blob, digest, progress, read, rows, verified,
)

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
CACHE = ROOT/'.references'/STEM
PRIOR = MAN/'self-qwen3-checks-20261214.json'
PREV = '8c936eb2d760bee5bda652fc0d725626da5da16f0415b6746a7ebec1f03f0aab'
WHEEL = CACHE/'peft-0.17.1-py3-none-any.whl'
WHEEL_SHA = '3d129d64def3d74779c32a080d2567e5f7b674e77d546e3585138216d903f99e'
PINS = [
    ('OpenNLPLab/TransNormerLLM-7B','c7fb4c50c7609f098d1db715c73641d6322c9288','modeling_transnormer.py'),
    ('xverse/XVERSE-7B-Chat','60acc8c453c067b54df88be98bfdf60585ab5441','modeling_xverse.py'),
    ('01-ai/Yi-6B-Chat','2dbf63b0cb7bc493c0243502c6e6111a36e3a093','LICENSE'),
]
PROJ = ['q_proj','k_proj','v_proj','o_proj','gate_proj','up_proj','down_proj']


def fixed(repo, revision, extra):
    folder = CACHE/repo.split('/')[-1]
    meta = read(folder/'head.json')
    assert (meta['id'],meta['sha'])==(repo,revision)
    index = ('model.safetensors' if extra=='LICENSE' else 'pytorch_model.bin')+'.index.json'
    hashes = {}
    for f in ['config.json',index,extra]:
        row, = [r for r in meta['siblings'] if r['rfilename']==f]
        raw = (folder/f).read_bytes()
        assert blob(raw)==row['blobId'] and len(raw)==row['size']
        hashes[f] = digest(raw)
    facts = dict(repository=repo,revision=revision,files=hashes,metadata=digest((folder/'head.json').read_bytes()),
                 license_reported=meta['cardData']['license'])
    table = read(folder/index)['weight_map']
    facts['tensor_names'] = len(table)
    cfg = read(folder/'config.json')
    if extra.endswith('.py'):
        tree = ast.parse((folder/extra).read_text('utf-8-sig'))
        facts['linear'] = {ast.unparse(node.targets[0]):node.lineno for node in ast.walk(tree)
                           if isinstance(node,ast.Assign) and isinstance(node.value,ast.Call)
                           and ast.unparse(node.value.func)=='nn.Linear'}
    return facts,cfg,set(table)


def snippet(c,pattern):
    path, = [p for repo,p in c.documents if repo==SELF and re.fullmatch(pattern,p)]
    text = c.document(SELF,path).decode('utf-8-sig')
    if path.endswith('.md'):
        parts = [textwrap.dedent(s) for s in re.findall(r'^```python[ \t]*\r?\n([\s\S]*?)^```',text,re.M)]
    elif path.endswith('.ipynb'):
        parts = [''.join(v['source']) for v in json.loads(text)['cells'] if v['cell_type']=='code']
    else:
        parts = [text]
    # The relevant calls and assignments only. Never import tutorial modules.
    code = '\n'.join(parts)
    calls = {}
    for name in ['LoraConfig','get_peft_model','TrainingArguments','Trainer']:
        pattern = r'(?m)^[ \t]*(\w+)[ \t]*=[ \t]*('+name+r'\([\s\S]*?\))(?=[ \t]*(?:#.*)?\r?$)'
        found = list(re.finditer(pattern,code))
        assert len(found)==len(re.findall(r'\b'+name+r'[ \t]*\(',code)),(path,name)
        assert len(found)==1 or (name=='get_peft_model' and not found)
        if found:
            m, = found
            calls[name] = (m.start(),m[1],ast.parse(m[2],mode='eval').body)
    def keyword(name,key):
        arg, = [k.value for k in calls[name][2].keywords if k.arg==key]
        return arg
    cfg = 'LoraConfig'
    assert calls[cfg][0]<calls['Trainer'][0] and calls[cfg][1]=='config'
    assert ast.unparse(keyword('Trainer','model'))=='model'
    if 'get_peft_model' in calls:
        idx,dest,call = calls['get_peft_model']
        assert calls[cfg][0]<idx<calls['Trainer'][0] and dest=='model'
        assert [ast.unparse(arg) for arg in call.args]==['model','config']
    params = {k:ast.literal_eval(keyword(cfg,k)) for k in (
        'r','target_modules','lora_alpha','lora_dropout','inference_mode')}
    assert ast.unparse(keyword(cfg,'task_type'))=='TaskType.CAUSAL_LM'
    return dict(path=path,parameters=params,wrapped='get_peft_model' in calls,
                epochs=ast.literal_eval(keyword('TrainingArguments','num_train_epochs')))


def coverage(record, keys):
    names = record['parameters']['target_modules']
    found = {k[:-7] for k in keys if k.endswith('.weight') and k.split('.')[-2] in names}
    counts = Counter(k.split('.')[-1] for k in found)
    record.update(index_hits=len(found),per_suffix={n:counts[n] for n in names})
    return found


def inject(cfg_file,keys,params):
    assert digest(WHEEL.read_bytes())==WHEEL_SHA
    os.environ['HF_HUB_OFFLINE']='1'
    os.environ['USE_TF']='0'
    sys.path.insert(0,str(WHEEL))
    import torch
    import transformers
    import peft
    assert peft.__file__.startswith(str(WHEEL)) and peft.__version__=='0.17.1'
    runs = {}
    for variant,targets in [('as_written',params['target_modules']),('q_proj',PROJ),('only_q_attn',['q_attn'])]:
        with torch.device('meta'):
            m = transformers.LlamaForCausalLM(transformers.LlamaConfig.from_json_file(cfg_file))
            assert set(m.state_dict())==keys and all(p.is_meta for p in m.parameters())
            base = m.num_parameters()
            config = peft.LoraConfig(task_type='CAUSAL_LM',**{**params,'target_modules':targets})
            if variant=='only_q_attn':
                try:
                    peft.get_peft_model(m,config)
                except ValueError as exc:
                    assert 'not found in the base model' in str(exc)
                    runs[variant] = dict(error='ValueError',reason='no matching module')
                    continue
                raise AssertionError('unexpected success')
            x = peft.get_peft_model(m,config)
            assert all(p.is_meta for p in x.parameters())
            actual = set(x.base_model.targeted_module_names)
            layers = {k[:-7] for k in keys if k.endswith('.weight') and k.split('.')[-2] in targets}
            assert actual==layers
            trained,total = x.get_nb_trainable_parameters()
            shapes = {k:tuple(v.shape) for k,v in x.named_parameters() if v.requires_grad}
            assert base+trained==total and len(shapes)==len(layers)*2
            for layer in layers:
                original = x.base_model.model.get_submodule(layer).base_layer
                a,b = [shapes['base_model.model.'+layer+'.lora_'+s+'.default.weight'] for s in ('A','B')]
                assert a==(8,original.in_features) and b==(original.out_features,8)
            runs[variant] = dict(base=base,matched=len(actual),elements=trained,
                                 trainable_tensors=len(shapes),total=total)
    assert [runs[k]['elements'] for k in ('as_written','q_proj')]==[16056320,18153472]
    return dict(torch=torch.__version__,transformers=transformers.__version__,peft=peft.__version__,
                wheel=WHEEL.name,sha256=WHEEL_SHA,device='meta',runs=runs)


def compare(c):
    items = {}
    for spec,regexes in zip(PINS,[
        [r'TransNormerLLM/04-.*\.md',r'TransNormerLLM/04-.*\.ipynb'],
        [r'XVERSE/05-.*\.md',r'XVERSE/05-.*\.ipynb'],
        [r'Yi/04-.*\.md',r'Yi/04-.*\.py'],
    ],strict=True):
        model,cfg,keys = fixed(*spec)
        name = spec[0].split('/')[-1]
        items[name] = model
        a,b = [snippet(c,'models/'+r) for r in regexes]
        hits = [coverage(record,keys) for record in [a,b]]
        model['examples'] = [a,b]
        if name.startswith('TransNormer'):
            assert a['parameters']==b['parameters'] and not (a['wrapped'] or b['wrapped'] or any(hits))
            assert cfg['decoder_layers']==30
            actual = {k.split('.')[-2] for k in keys if k.startswith('model.layers.') and k.endswith('.weight')}
            assert actual=={'qkvu_proj','out_proj','l1','l2','l3'}
            assert all('self.'+op in model['linear'] for op in actual)
            model['per_layer'] = sorted(actual)
        elif name.startswith('XVERSE'):
            assert not hits[0] and not a['wrapped'] and b['wrapped'] and len(hits[1])==224
            assert b['parameters']['target_modules']==PROJ and b['parameters']['r']==8
            assert all('self.'+op in model['linear'] for op in PROJ)
            d,h,n = (cfg[k] for k in ('hidden_size','intermediate_size','num_hidden_layers'))
            assert (d,h,n)==(4096,11008,32)
            total = 8*n*(4*2*d+3*(d+h))
            cell = json.loads(c.document(SELF,b['path']))['cells'][18]
            stdout = ''.join(''.join(o.get('text',[])) for o in cell['outputs'])
            assert total==19988480 and f'trainable params: {total:,}' in stdout
            model['rank8_elements_from_shapes'] = total
        else:
            assert a['parameters']==b['parameters'] and a['wrapped'] and b['wrapped']
            assert len(hits[0])==192 and a['parameters']['target_modules']==['q_attn',*PROJ[1:]]
            model['injection'] = inject(CACHE/name/'config.json',keys,a['parameters'])
    return items


def motion(c):
    clips = []
    path = 'models/SpatialLM/readme.md'
    article = c.document(SELF,path)
    for i,n,duration,line in [(822,248,24970,96),(823,283,28730,109)]:
        row = c.media[i]
        assert row['repository']==SELF
        ref, = anchors(article,path,row['path'])
        assert ref['line']==line
        raw = verified(row)
        periods = []
        hashes = []
        with Image.open(BytesIO(raw)) as gif:
            assert gif.format=='GIF' and gif.info['loop']==0 and gif.n_frames==n
            for j in range(n):
                gif.seek(j)
                periods.append(gif.info['duration'])
                hashes.append(digest(gif.convert('RGBA').tobytes()))
            assert sum(periods)==duration
            clips.append(dict(row=i,ref=ref,blob=row['blob_sha'],sha256=digest(raw),frames=n,
                              size=gif.size,periods_ms=Counter(periods),duration_ms=duration,
                              frame_sha256=digest('\n'.join(hashes).encode())))
    return clips


def step(c):
    records = {}
    for k in ('01','02'):
        path, = [p for repo,p in c.documents if repo==SELF and p.startswith('models/Step-3.5-Flash/'+k+'-')
                 and p.endswith('.md')]
        s = c.document(SELF,path).decode('utf-8-sig')
        rec = dict(path=path,served=sorted(set(re.findall(r'--served-model-name (\S+)',s))),
                   parsers=sorted(set(re.findall(r'--tool-call-parser ([\w.]+)',s))),
                   model_arguments=sorted(set(re.findall(r'^\s*model="([^"]+)"',s,re.M))))
        assert rec['served']==['step3p5-flash']
        if k=='01':
            assert all('images\\'+Path(c.media[i]['path']).name in s for i in range(824,828))
            assert rec['parsers']==['step3p5'] and rec['model_arguments']==rec['served']
            rec['backslash_mentions'] = [i for i,line in enumerate(s.splitlines(),1) if '(images\\' in line]
        else:
            assert rec['parsers']==['step3','step3p5'] and 'step-3.5-flash' in rec['model_arguments']
            assert not set(rec['served']) & set(rec['model_arguments'])
        records[k] = rec
    return records


def main():
    c = Corpus()
    assert digest(PRIOR.read_bytes())==PREV
    before = read(PRIOR)['progress']
    ledgers = list(before['notes'])
    assert progress(ledgers,c.media)==before
    static,animated = STEM+'.jsonl',STEM+'-gif.jsonl'
    assert [r['row'] for r in rows(D/animated)]==[822,823]
    assert [r['row'] for r in rows(D/static)]==[821,*range(824,830),*range(832,848),849,850,852,853,854]
    clips = motion(c)
    servers = step(c)
    models = compare(c)
    result = c.review(static,ledgers+[animated])
    assert len(result['images'])==28
    earlier = [(loc['row'],loc['matching_earlier_rows']) for im in result['images']
               for loc in im['locations'] if loc['matching_earlier_rows']]
    assert earlier==[(849,[590])]
    after = result['progress']
    assert not after['remaining_aliases'] and after['paths']==871 and after['outside']==1235
    assert after['by_repository'][SELF]==104
    result.update(previous=dict(file=PRIOR.name,sha256=PREV),script=digest(Path(__file__).read_bytes()),
                  evidence=dict(clips=clips,servers=servers,models=models),
                  loaded_weights=False,trained=False,executed_remote_code=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(sum(v['frames'] for v in clips),len(result['sources']),after['paths'],after['outside'])


if __name__=='__main__':
    main()
