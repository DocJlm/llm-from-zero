"""Execute only selected, fully read CPU helpers from the pinned reference source.

No model weights, images, complete upstream module import, GPU or model inference.
"""
from pathlib import Path
from types import SimpleNamespace
import __future__
import ast
import hashlib
import json
import math
import platform
import torch

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT/'.references/moonshot-primary/Kimi-K3-hf/f831ab66814297da540d832a5235f8e904f29d06'


def selected(path, wanted, nested=False):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    nodes = ast.walk(tree) if nested else tree.body
    chosen = [node for node in nodes if isinstance(node, (ast.FunctionDef, ast.ClassDef)) and node.name in wanted]
    assert {node.name for node in chosen} == set(wanted)
    namespace = {'torch': torch, 'math': math}
    code = compile(ast.Module(body=chosen, type_ignores=[]), str(path), 'exec', flags=__future__.annotations.compiler_flag)
    exec(code, namespace)
    return namespace


def run():
    torch.set_num_threads(1)
    source = CACHE/'modeling_kimi_k3.py'
    assert hashlib.sha256(source.read_bytes()).hexdigest() == 'b9171c96726eda55234c92ac8dfae7e24c512fda68968ae8f2c3782b42665ea2'
    assert hashlib.sha256((CACHE/'modeling_kimi_linear.py').read_bytes()).hexdigest() == '9e3564c70ac21854ce5a090cc946c5dc76b70d1050ef50840449181a20fff44a'
    functions = selected(source, ['eager_attention', 'tpool_patch_merger', '_merge_input_ids_with_image_features'], nested=True)
    q = torch.zeros(5, 2, 2)
    v = torch.arange(20, dtype=torch.float32).reshape(5, 2, 2)
    cu = torch.tensor([0, 2, 5], dtype=torch.int32)
    output = functions['eager_attention'](q, q, v, cu, cu)
    expected = torch.cat([v[:2].mean(0).expand(2, -1, -1), v[2:].mean(0).expand(3, -1, -1)]).reshape(5, 4)
    assert torch.allclose(output, expected, atol=1e-6)
    changed = v.clone()
    changed[1] += 100
    changed_out = functions['eager_attention'](q, q, changed, cu, cu)
    assert torch.allclose(changed_out[0]-output[0], torch.full((4,), 50.))
    assert torch.equal(changed_out[2:], output[2:])

    pixels = torch.arange(16, dtype=torch.float32).reshape(16, 1)
    pooled = functions['tpool_patch_merger'](pixels, torch.tensor([[2, 2, 4]]))[0]
    pool_expected = torch.tensor([[[4.],[5.],[8.],[9.]], [[6.],[7.],[10.],[11.]]])
    assert torch.equal(pooled, pool_expected)

    fake = SimpleNamespace(config=SimpleNamespace(media_placeholder_token_id=99, pad_token_id=0, ignore_index=-100))
    features = [torch.tensor([[101.],[102.]]), torch.tensor([[201.],[202.],[203.]])]
    merge = functions['_merge_input_ids_with_image_features']
    def merge_case(ids):
        mask = (ids != 0).long()
        labels = ids.clone()
        labels[mask == 0] = -100
        return merge(fake, features, ids.float().unsqueeze(-1), ids, mask, labels)
    left = merge_case(torch.tensor([[0,10,99],[20,99,30]]))
    assert left[0][0,:,0].tolist() == [0.,0.,10.,101.,102.]
    assert left[1][0].tolist() == [0,0,1,1,1]
    assert left[2][0].tolist() == [-100,-100,10,-100,-100]
    right = merge_case(torch.tensor([[10,99,0],[20,99,30]]))
    desired_right = [10.,101.,102.,0.,0.]
    assert right[0][0,:,0].tolist() == [10.,0.,101.,0.,102.]
    assert right[0][0,:,0].tolist() != desired_right
    cache_source = CACHE/'modeling_kimi_linear.py'
    cache_class = selected(cache_source, ['KimiDynamicCache'])['KimiDynamicCache']
    cache = cache_class(SimpleNamespace(num_hidden_layers=4, linear_attn_config={}, is_kda_layer=lambda i: i < 3))
    try:
        cache[0]
    except TypeError as error:
        indexing_error = str(error)
    else:
        raise AssertionError('Expected non-subscriptable cache')
    return {
        'scope': 'Selected original CPU helpers only, AST extraction after full reading. No full K3 inference or production system test.',
        'python': platform.python_version(), 'torch': torch.__version__,
        'source_sha256': {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in [source,cache_source]},
        'packed_bidirectional_attention': {'max_error':float((output-expected).abs().max()), 'future_patch_changes_earlier_same_pack_by':50., 'other_pack_unchanged':True},
        'temporal_pool_spatial_group_output':pooled.tolist(),
        'left_padding_merge': {'embeddings':left[0].squeeze(-1).tolist(), 'mask':left[1].tolist(), 'labels':left[2].tolist()},
        'right_padding_counterexample': {'actual':right[0].squeeze(-1).tolist(), 'expected_first_row':desired_right, 'mask':right[1].tolist(), 'labels':right[2].tolist()},
        'cache_indexing_error':indexing_error,
        'all_checks_passed':True,
    }


if __name__ == '__main__':
    report=run()
    Path(__file__).with_suffix('.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(report,ensure_ascii=False,indent=2))
