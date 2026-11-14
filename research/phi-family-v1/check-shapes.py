"""Reconcile every Phi shard's tensor header with its index and the configured projection dimensions."""
from collections import Counter
from hashlib import sha256
import json
from math import prod
from pathlib import Path
import struct

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
manifest=json.loads((ROOT/'research/manifests/microsoft-phi-20261114.json').read_bytes())
base=ROOT/manifest['snapshot']


def verified(entry):
    raw=(base/entry['path']).read_bytes()
    assert len(raw)==entry['bytes'] and sha256(raw).hexdigest()==entry['sha256']
    return raw


def audit(row):
    files={Path(e['path']).name:verified(e) for e in row['files']}
    c=json.loads(files['config.json'])
    index=json.loads(files['model.safetensors.index.json'])['weight_map'] if 'model.safetensors.index.json' in files else None
    weights={}
    counts=Counter()
    total_bytes=0
    for hdr in row['safetensors_headers']:
        b=verified(hdr)
        assert struct.unpack('<Q',b[:8])[0]==len(b)-8
        header=json.loads(b[8:])
        header.pop('__metadata__',None)
        cursor=0
        for name,entry in sorted(header.items(),key=lambda kv:kv[1]['data_offsets'][0]):
            start, stop=entry['data_offsets']
            elems=prod(entry['shape'])
            size={'F32':4,'F16':2,'BF16':2}[entry['dtype']]
            assert cursor==start and stop-start==elems*size and name not in weights
            if index is not None: assert index[name]==Path(hdr['path']).name.removesuffix('.header')
            cursor=stop
            weights[name]=entry['shape']
            counts[entry['dtype']]+=elems
        assert cursor+len(b)==hdr['full_shard_bytes']
        total_bytes+=cursor
    if index is not None: assert set(index)==set(weights)
    width=c['hidden_size']
    q=c['num_attention_heads']
    dim=c.get('head_dim') or width//q
    kv=c.get('num_key_value_heads') or q
    h=c['intermediate_size']
    fused=c['model_type']=='phi3'
    if fused:
        shapes={'self_attn.qkv_proj':[(q+2*kv)*dim,width], 'self_attn.o_proj':[width,q*dim],
                'mlp.gate_up_proj':[2*h,width],'mlp.down_proj':[width,h]}
    else:
        shapes={'self_attn.q_proj':[q*dim,width],'self_attn.k_proj':[kv*dim,width],'self_attn.v_proj':[kv*dim,width],
                'self_attn.dense':[width,q*dim],'mlp.fc1':[h,width],'mlp.fc2':[width,h]}
    layers=c['num_hidden_layers']
    assert {int(n.split('.')[2]) for n in weights if n.startswith('model.layers.')}==set(range(layers))
    for i in range(layers):
        for name,shape in shapes.items():
            assert weights[f'model.layers.{i}.{name}.weight']==shape,(row['repository'],i,name)
    return dict(repository=row['repository'],revision=row['revision'],layers=layers,width=width,heads=q,head_width=dim,
                configured_kv_heads=c.get('num_key_value_heads'),shape_verified_kv_heads=kv,max_positions=c['max_position_embeddings'],
                tied_embeddings=c['tie_word_embeddings'],has_separate_serialized_output='lm_head.weight' in weights,
                projection_shapes=shapes,checked_layer_matrices=layers*len(shapes),serialized_elements_by_dtype=dict(counts),
                tensor_names=len(weights),payload_bytes=total_bytes,header_count=len(row['safetensors_headers']))


reports=[audit(row) for row in manifest['models']]
(HERE/'shapes.json').write_bytes((json.dumps(reports,indent=2)+'\n').encode())
print('models',len(reports),'layers',sum(r['layers'] for r in reports),
      'projection matrices',sum(r['checked_layer_matrices'] for r in reports),'headers',sum(r['header_count'] for r in reports))
