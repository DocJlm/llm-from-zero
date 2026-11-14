"""Inspect tensor shapes in a fixed PyTorch ZIP prefix without loading weights or executing pickle."""
import json
import pickletools
import re
import struct
import zlib
from hashlib import sha256
from math import prod
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/nemotron-minitron-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']


def checked(entry):
    data = (snapshot/entry['file']).read_bytes()
    assert len(data) == entry['bytes'] and sha256(data).hexdigest() == entry['sha256']
    return data


def tensor_shapes(prefix):
    header = struct.unpack_from('<IHHHHHIIIHH', prefix)
    length, extra = header[-2:]
    assert header[0] == 0x04034b50 and header[3] == 0
    assert prefix[30:30+length] == b'pytorch_model/data.pkl'
    start = 30+length+extra
    ops = [(op.name,arg,offset) for op,arg,offset in pickletools.genops(prefix[start:])]
    end = start+ops[-1][2]+1
    signature, crc, compressed, size = struct.unpack_from('<IIII', prefix, end)
    assert signature == 0x08074b50 and size == compressed == end-start
    assert zlib.crc32(prefix[start:end]) == crc
    shapes = {}
    key = None
    for i,(op,arg,_) in enumerate(ops):
        if op == 'BINUNICODE' and re.fullmatch(r'[\w.]+\.(weight|bias)',arg):
            assert key is None and arg not in shapes
            key = arg
        if op == 'BINPERSID':
            assert key and ops[i+1][:2] == ('BININT1',0)
            j = i+2
            dims = []
            while ops[j][0] in {'BININT1','BININT2','BININT'}:
                dims.append(ops[j][1])
                j += 1
            assert ops[j][0] == f'TUPLE{len(dims)}' and min(dims)>0
            shapes[key] = dims
            key = None
    assert key is None
    return shapes


results = []
for model in manifest['models']:
    files = {e['file'].split('--',1)[1]:e for e in model['files']}
    config = json.loads(checked(files['config.json']))
    card = checked(files['README.md']).decode()
    declared = int(re.search(r'(\d+) attention heads, and an MLP',card)[1])
    shapes = tensor_shapes(checked(model['weight_metadata_prefix']))
    width = config['hidden_size']
    mid = config['intermediate_size']
    head_dim = config['head_dim']
    q = config['num_attention_heads']*head_dim
    kv = config['num_key_value_heads']*head_dim
    expected = {'self_attn.q_proj':[q,width], 'self_attn.k_proj':[kv,width], 'self_attn.v_proj':[kv,width],
                'self_attn.o_proj':[width,q], 'mlp.up_proj':[mid,width], 'mlp.down_proj':[width,mid]}
    for layer in range(config['num_hidden_layers']):
        for name,shape in expected.items():
            assert shapes[f'model.layers.{layer}.{name}.weight'] == shape
    results.append(dict(repository=model['repository'], revision=model['revision'], tensors=len(shapes),
                        elements=sum(prod(s) for s in shapes.values()), layer_count=config['num_hidden_layers'],
                        card_attention_heads=declared, config_attention_heads=q//head_dim,
                        head_dim=head_dim, per_layer_shapes=expected, verified_projection_matrices=6*config['num_hidden_layers']))
(HERE/'matrix-shapes.json').write_bytes((json.dumps(results,indent=2)+'\n').encode())
print(results)
