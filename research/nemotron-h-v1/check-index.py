"""Reconcile ordered block symbols against every layer's parameter names in four fixed indexes."""
from collections import Counter, defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/nemotron-h-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']
signatures = {
    'M': {'A_log','D','conv1d.bias','conv1d.weight','dt_bias','in_proj.weight','norm.weight','out_proj.weight'},
    '*': {'k_proj.weight','o_proj.weight','q_proj.weight','v_proj.weight'},
    '-': {'down_proj.weight','up_proj.weight'},
}
rows = []
for model in manifest['models']:
    contents = {}
    for entry in model['files']:
        data = (snapshot/entry['file']).read_bytes()
        assert len(data)==entry['bytes'] and sha256(data).hexdigest()==entry['sha256']
        contents[entry['file'].split('--')[1]] = data
    config = json.loads(contents['config.json'])
    mapping = json.loads(contents['model.safetensors.index.json'])['weight_map']
    pattern = config['hybrid_override_pattern']
    groups = defaultdict(set)
    norms = set()
    for name in mapping:
        match = re.fullmatch(r'backbone\.layers\.(\d+)\.(.*)',name)
        if match:
            index = int(match[1])
            if match[2]=='norm.weight':
                norms.add(index)
            else:
                assert match[2].startswith('mixer.'),name
                groups[index].add(match[2].removeprefix('mixer.'))
    n = config['num_hidden_layers']
    assert n == len(pattern) and set(range(n)) == norms == set(groups)
    for i,symbol in enumerate(pattern):
        assert groups[i] == signatures[symbol],(model['repository'],i,symbol,groups[i])
    rows.append(dict(repository=model['repository'],revision=model['revision'],pattern=pattern,
                     counts=dict(Counter(pattern)),verified_layers=n,attention_indices=[i for i,k in enumerate(pattern) if k=='*'],
                     index_entries=len(mapping), shard_count=len(set(mapping.values())),context_config=config['max_position_embeddings']))
(HERE/'layer-index.json').write_bytes((json.dumps(rows,indent=2)+'\n').encode())
print([(r['repository'],r['verified_layers'],r['counts']) for r in rows])
