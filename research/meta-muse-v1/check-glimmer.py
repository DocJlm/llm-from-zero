"""Reconcile the text and perception tower layer numbers with the released weight index."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
m=json.loads((ROOT/'research/manifests/meta-muse-open-20261114.json').read_bytes())
row=next(r for r in m['models'] if r['repository'].endswith('/Muse-Glimmer-30B'))
files={}
for entry in row['files']:
    b=(ROOT/m['snapshot']/entry['file']).read_bytes()
    assert len(b)==entry['bytes'] and sha256(b).hexdigest()==entry['sha256']
    files[entry['file'].split('--')[1]]=b
config=json.loads(files['config.json'])
weights=json.loads(files['model.safetensors.index.json'])['weight_map']
out=[]
for field,tower,attention in [('text_config','language_model','self_attn'),('vision_config','vision_tower','attn')]:
    c=config[field]
    pattern=re.compile(r'model\.'+tower+r'\.layers\.(\d+)\.(.*)')
    layers={}
    for name in weights:
        match=pattern.fullmatch(name)
        if match:
            layers.setdefault(int(match[1]),set()).add(match[2])
    assert set(layers)==set(range(c['num_hidden_layers'])) and len(layers)==len(c['layer_types'])
    for names in layers.values():
        assert {attention+'.'+key+'_proj.weight' for key in 'qkv'}<=names
    out.append(dict(tower=tower,layers=len(layers),config_attention_types=dict(Counter(c['layer_types'])),
                    full_indices=[i for i,k in enumerate(c['layer_types']) if k=='full_attention'],
                    index_names_checked=sum(map(len,layers.values())),width=c['hidden_size']))
result=dict(revision=row['revision'],weight_index_entries=len(weights),shards=len(set(weights.values())),towers=out)
(HERE/'glimmer-layer-index.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
print(result)
