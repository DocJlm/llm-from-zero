"""Bounded source checks: configuration, CPU helper algebra and chat serialization.

No JAX/Flax model import, weights, training, accelerator or performance benchmark.
Read upstream helpers are AST-extracted; annotations/decorators are removed and
their array namespace is NumPy. This is not a full JAX runtime compatibility test.
"""
import ast
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from types import SimpleNamespace

import numpy as np
from jinja2 import Environment

ROOT = Path(__file__).resolve().parents[2]
REPO = ROOT / '.references/google-deepmind/gemma'
MANIFEST = json.loads((ROOT / 'research/manifests/google-deepmind--gemma.json').read_text(encoding='utf-8'))
assert MANIFEST['commit'] == '0513283af5afffa27390b6ede2facc35d0f16e08'
JAX_FILES = {row['path']: row for row in MANIFEST['files']}
HF = json.loads((ROOT / 'research/manifests/gemma4-configs.json').read_text(encoding='utf-8'))['files']


def checked_source(relative):
    raw = (REPO / relative).read_bytes()
    assert hashlib.sha256(raw).hexdigest() == JAX_FILES[relative]['sha256'], relative
    return raw.decode('utf-8')


def load_helpers(relative, names, namespace):
    tree = ast.parse(checked_source(relative))
    selected = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in selected} == set(names)
    for node in selected:
        node.returns = None
        node.decorator_list = []
        for arg in node.args.posonlyargs + node.args.args + node.args.kwonlyargs:
            arg.annotation = None
    code = ast.fix_missing_locations(ast.Module(body=selected, type_ignores=[]))
    exec(compile(code, relative, 'exec'), namespace)
    return namespace


def run():
    checks = []

    def require(name, condition):
        assert bool(condition), name
        checks.append(name)

    def close(name, actual, expected, atol=1e-10):
        require(name, np.allclose(actual, expected, rtol=0, atol=atol))

    configs, templates, generations = {}, {}, {}
    for row in HF:
        raw = (ROOT / row['cache']).read_bytes()
        require('source_sha:' + row['repository'] + '/' + Path(row['cache']).name,
                hashlib.sha256(raw).hexdigest() == row['sha256'])
        name = row['repository'].removeprefix('google/gemma-4-').removesuffix('-it')
        if row['cache'].endswith('/config.json'):
            configs[name] = json.loads(raw)
        elif row['cache'].endswith('/generation_config.json'):
            generations[name] = json.loads(raw)
        else:
            templates[name] = raw.decode('utf-8')

    require('two_template_byte_variants', len(set(templates.values())) == 2)
    require('small_template_dedup', templates['E2B'] == templates['E4B'])
    require('medium_template_dedup', templates['12B'] == templates['31B'] == templates['26B-A4B'])
    shapes = {}
    for name, config in configs.items():
        c = config['text_config']
        counts = Counter(c['layer_types'])
        require('layer_count:' + name, sum(counts.values()) == c['num_hidden_layers'])
        require('last_global:' + name, c['layer_types'][-1] == 'full_attention')
        require('literal_vocab:' + name, c['vocab_size'] == 262144)
        require('KV_projection_exception:' + name, c['attention_k_eq_v'] == (name not in ['E2B', 'E4B']))
        shapes[name] = {'layers': c['num_hidden_layers'], 'width': c['hidden_size'], 'pattern_counts': dict(counts),
                        'full_context': c['max_position_embeddings'], 'local_window': c['sliding_window'],
                        'shared_layers': c['num_kv_shared_layers'],
                        'PLE_table_parameters': c['vocab_size'] * c['num_hidden_layers'] * c['hidden_size_per_layer_input'],
                        'word_embedding_parameters': c['vocab_size'] * c['hidden_size']}
    require('E2B_PLE', shapes['E2B']['PLE_table_parameters'] == 2348810240)
    require('E4B_PLE', shapes['E4B']['PLE_table_parameters'] == 2818572288)

    modes = SimpleNamespace(GLOBAL=1, LOCAL_SLIDING=2)
    cache = load_helpers('gemma/gm/nn/gemma4/_config.py',
                         ['make_attention_layers_types', 'create_kv_cache_sharing_patterns'],
                         {'_modules': SimpleNamespace(AttentionType=modes)})
    sharing = {}
    for name in ['E2B', 'E4B']:
        c = configs[name]['text_config']
        pattern = tuple(1 if x == 'full_attention' else 2 for x in c['layer_types'])
        cfg = SimpleNamespace(frac_shared_layers=c['num_kv_shared_layers']/c['num_hidden_layers'],
                              share_global=True, share_local=True)
        mapping = cache['create_kv_cache_sharing_patterns'](cfg, len(pattern), pattern)
        unshared = len(pattern) - c['num_kv_shared_layers']
        require('sharing_prefix:' + name, mapping[:unshared] == list(range(unshared)))
        require('sharing_preserves_type:' + name, all(pattern[i] == pattern[j] for i, j in enumerate(mapping)))
        require('sharing_sources:' + name, set(mapping[unshared:]) == {unshared-2, unshared-1})
        sharing[name] = {'source_layer_indices': sorted(set(mapping)), 'suffix_targets': sorted(set(mapping[unshared:]))}

    rope = load_helpers('gemma/gm/math/_positional_embeddings.py', ['apply_rope'], {'jnp': np})['apply_rope']
    x = np.arange(16, dtype=np.float64).reshape(1, 1, 1, 16) / 10
    actual = rope(x, np.array([[3]]), base_frequency=1000000, rope_proportion=.25)
    expected = x.copy()
    for j in range(2):
        theta = 3 / (1000000**(2*j/16))
        a, b = x[..., j], x[..., j+8]
        expected[..., j] = a*math.cos(theta)-b*math.sin(theta)
        expected[..., j+8] = b*math.cos(theta)+a*math.sin(theta)
    close('proportional_rope_full_head_frequency_denominator', actual, expected, 2e-8)
    close('proportional_rope_unrotated_coordinates', actual[..., [2,3,4,5,6,7,10,11,12,13,14,15]], x[..., [2,3,4,5,6,7,10,11,12,13,14,15]])
    close('rope_preserves_norm', np.sum(actual**2), np.sum(x**2), 2e-8)

    # K=V is the raw projection. K has learned RMS scale and rotation; V does not.
    raw = np.array([1., 2., 3., 4., 5., 6., 7., 8.])
    value = raw / math.sqrt(float(np.mean(raw**2)) + 1e-6)
    scale = np.linspace(.5, 1.5, 8)
    key = rope((value*scale).reshape(1,1,1,8), np.array([[2]]), base_frequency=1000000, rope_proportion=.25).reshape(8)
    require('K_eq_V_projection_does_not_mean_final_K_equals_V', not np.allclose(key, value))
    # A compressed representation could retain V plus only the rotated K coordinates.
    recovered = value*scale
    recovered[[0,4]] = key[[0,4]]
    close('compressed_global_K_reconstruction', recovered, key)
    close('ideal_global_cache_fraction', (1+.25)/2, .625)

    sliding = load_helpers('gemma/gm/nn/gemma4/_modules.py', ['_create_sliding_mask'], {'jnp':np})['_create_sliding_mask']
    pos = np.arange(5).reshape(1,5)
    sm = sliding(pos, sliding_window_size=2)
    require('sliding_mask_by_itself_is_not_causal', sm[0,2,3] and not sm[0,2,4])
    cm = sm & (pos[:,None,:] <= pos[:,:,None])
    require('composed_causal_window', np.flatnonzero(cm[0,2]).tolist() == [1,2])

    resize = load_helpers('gemma/gm/nn/gemma4/vision/_preprocessing.py',
                          ['get_target_dimensions', 'predict_soft_token_count'], {'math':math})
    target = resize['get_target_dimensions'](572,1024,max_patches=90)
    require('paper_figure_2_resize', target == (96,192))
    require('paper_figure_2_soft_tokens', resize['predict_soft_token_count'](572,1024,max_soft_tokens=10) == 8)
    narrow = resize['get_target_dimensions'](1,10000,max_patches=90)
    require('production_helper_handles_zero_height_floor', narrow == (48,480))

    def fail(message):
        raise ValueError(message)

    env = Environment()
    env.globals['raise_exception'] = fail
    # Symbolic BOS marker; this tests text formatting, not tokenizer IDs.
    def render(size, messages, **kwargs):
        return env.from_string(templates[size]).render(messages=messages, tools=[], bos_token='<BOS_ID_2>',
                                                      add_generation_prompt=True, **kwargs)
    user = [{'role':'user','content':'解释一下列表。'}]
    small = render('E2B', user)
    medium = render('12B', user)
    require('small_disabled_no_forced_empty_thought', small.endswith('<|turn>model\n'))
    require('medium_disabled_empty_thought_prefix', medium.endswith('<|turn>model\n<|channel>thought\n<channel|>'))
    enabled = render('12B', user, enable_thinking=True)
    require('thinking_is_first_system_token', enabled.startswith('<BOS_ID_2><|turn>system\n<|think|>\n'))
    history = [user[0], {'role':'assistant','reasoning':'OLD_THOUGHT','content':'列表按顺序保存元素。'},
               {'role':'user','content':'继续。'}]
    require('historical_normal_thought_removed', 'OLD_THOUGHT' not in render('12B',history))
    calls = [{'id':'c1','function':{'name':'lookup','arguments':{'topic':'列表'}}}]
    tool_turn = [user[0], {'role':'assistant','reasoning':'CURRENT_THOUGHT','content':'', 'tool_calls': calls},
                 {'role':'tool','tool_call_id':'c1','content':'FOUND'},
                 {'role':'assistant','content':'已找到。'}]
    rendered_tool = render('12B',tool_turn,enable_thinking=True)
    require('tool_call_and_response_serialized', '<|tool_call>call:lookup{topic:<|"|>列表<|"|>}<tool_call|>' in rendered_tool and 'response:lookup' in rendered_tool)
    require('current_tool_thought_preserved', 'CURRENT_THOUGHT' in rendered_tool)
    require('one_model_turn_across_tool_roundtrip', rendered_tool.count('<|turn>model') == 2) # one history turn plus generation prefix
    malformed = [user[0], {'role':'assistant','tool_calls':[{'function':{'name':'lookup','arguments':'{"topic":"列表"}'}}]}]
    try:
        render('12B',malformed)
    except ValueError as exc:
        require('string_arguments_rejected', 'Deserialize arguments' in str(exc))
    else:
        raise AssertionError('string arguments unexpectedly accepted')

    return {'checks_passed':len(checks), 'checks':checks, 'configurations':shapes, 'sharing':sharing,
            'figure_2_target_hw':target, 'narrow_target_hw':narrow,
            'template_examples': {'small_no_thinking':small,'medium_no_thinking':medium,
                                  'medium_thinking':enabled,'tool_roundtrip':rendered_tool},
            'scope':'Selected AST helpers with NumPy namespace, formula arithmetic, Jinja serialization; no full JAX/Transformers model or weights.'}


if __name__ == '__main__':
    result = run()
    path = ROOT / 'research/reading/gemma4-evidence.json'
    path.write_text(json.dumps(result, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
    print(f'{result["checks_passed"]} bounded checks passed; {path.relative_to(ROOT)}')
