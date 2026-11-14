"""Measure the installed Granite cache class on CPU with fixed 4.0 configurations, no weights."""
from hashlib import sha256
from importlib.metadata import version
import inspect
import json
from pathlib import Path
import sys

import torch
from transformers.models.granitemoehybrid.configuration_granitemoehybrid import GraniteMoeHybridConfig
from transformers.models.granitemoehybrid.modeling_granitemoehybrid import HybridMambaAttentionDynamicCache

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0,str(ROOT/'labs/175-hybrid-history'))
from run import ledger, profiles

manifest = json.loads((HERE.parent/'manifests/granite4-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']
assert version('transformers') == '4.57.3'
for cls in (GraniteMoeHybridConfig, HybridMambaAttentionDynamicCache):
    f = Path(inspect.getfile(cls))
    src = next(it for it in manifest['sources'] if it['file']==f.name)
    assert sha256(f.read_bytes().replace(b'\r\n',b'\n')).hexdigest()==src['sha256']


def size(tensors):
    return sum(t.numel()*t.element_size() for t in tensors)


def replay(cfg, p, batch, dtype):
    cache = HybridMambaAttentionDynamicCache(cfg, batch_size=batch, dtype=dtype,device='cpu')
    attention = [i for i,t in enumerate(cfg.layer_types) if t=='attention']
    assert cache.transformer_layers==attention
    checkpoints = []
    previous = 0
    for length in (0,1,7,8):
        delta = length-previous
        if delta:
            for idx in attention:
                shape = (batch,p['kv_heads'],delta,p['head_size'])
                # Unique row, layer and position markers, exactly representable in float16.
                key = (torch.arange(batch).reshape(-1,1,1,1)*512 + idx*8 +
                       torch.arange(previous,length).reshape(1,1,-1,1)).expand(shape).to(dtype).contiguous()
                cache.update(key, -key, idx)
                assert cache.get_seq_length(idx)==length
        kv = size(cache.key_cache)+size(cache.value_cache)
        c, s = size(cache.conv_states),size(cache.ssm_states)
        actual = dict(kv_bytes=kv, conv_bytes=c, ssm_bytes=s, total_bytes=kv+c+s)
        bpe = torch.empty((),dtype=dtype).element_size()
        assert ledger(p,length,batch,bpe)==actual
        checkpoints.append(dict(tokens=length,**actual))
        previous = length
    reorder = []
    if batch==2:
        mamba = [i for i in range(cfg.num_hidden_layers) if i not in attention]
        for i in mamba:
            for store in (cache.conv_states,cache.ssm_states):
                store[i][0].fill_(3)
                store[i][1].fill_(7)
        cache.reorder_cache(torch.tensor([1,0]))
        for i in attention:
            for row, orig in enumerate((1,0)):
                expected = torch.arange(8,dtype=dtype) + (orig*512+i*8)
                assert torch.equal(cache.key_cache[i][row,0,:,0], expected)
                assert torch.equal(cache.value_cache[i][row,0,:,0], -expected)
        for i in mamba:
            for store in (cache.conv_states,cache.ssm_states):
                assert torch.all(store[i][0]==7) and torch.all(store[i][1]==3)
        reorder = [1,0]
    return dict(batch=batch,dtype=str(dtype),checkpoints=checkpoints,reordered=reorder)


torch.set_num_threads(1)
results = {}
for model in manifest['models']:
    name=model['repository'].split('4.0-')[-1]
    src=model['files'][0]
    raw=(snapshot/src['file']).read_bytes()
    assert sha256(raw).hexdigest()==src['sha256']
    cfg = GraniteMoeHybridConfig.from_dict(json.loads(raw))
    dims = profiles()[name]
    results[name] = [replay(cfg,dims,1,torch.float32),replay(cfg,dims,2,torch.float16)]
report = dict(scope='Actual cache tensors and batched reorder, artificial K/V and state markers. No full model.',
              transformers=version('transformers'),torch=torch.__version__,results=results)
(HERE/'cache-results.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())
print('Four configurations, two batch/dtype settings, 32 tensor checkpoints and four reorder checks.')
