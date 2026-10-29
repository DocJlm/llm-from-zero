"""Bounded source/configuration checks; no pretrained model or full runtime.

AST-selected upstream functions run with explicit lightweight fixtures. The
fixtures do not implement BPE, serving, GPU kernels, or the parser engine.
"""
from pathlib import Path
import ast, contextlib, copy, hashlib, io, json, re
from collections import Counter
from decimal import Decimal
from enum import Enum
from types import SimpleNamespace as NS

D = Path(__file__).resolve().parent
R = D.parents[1]
S = R / '.references' / D.name
COMMON = R / '.references/mistral-general-backends-v1/mistral-common/src/mistral_common/tokens/tokenizers'
groups, anchors = [], {}

def read(p):
    b = p.read_bytes()
    anchors[p.relative_to(R).as_posix()] = hashlib.sha256(b).hexdigest()
    return b.decode('utf8')

def data(p):
    return json.loads(read(p))

def definition(path, name, outer=None, env=None):
    tree = ast.parse(read(path))
    scope = tree if outer is None else next(n for n in tree.body if isinstance(n, ast.ClassDef) and n.name == outer)
    node = copy.deepcopy(next(n for n in scope.body if isinstance(n, ast.FunctionDef) and n.name == name))
    node.decorator_list = []
    module = ast.Module(body=[ast.ImportFrom(module='__future__', names=[ast.alias(name='annotations')], level=0), node], type_ignores=[])
    ns = {} if env is None else env
    exec(compile(ast.fix_missing_locations(module), str(path), 'exec'), ns)
    return ns[name]

versions = ['2506', '2507', '2509']
configs, params, tokens = {}, {}, {}
accounting = []
for version in versions:
    folder = S / 'hf' / ('Magistral-Small-' + version)
    config, native = data(folder / 'config.json'), data(folder / 'params.json')
    configs[version], params[version] = config, native
    tokens[version] = data(folder / 'tekken.json')
    c = config.get('text_config', config)
    h, q, kv, d, f, layers, vocab = [c[k] for k in ['hidden_size', 'num_attention_heads', 'num_key_value_heads', 'head_dim', 'intermediate_size', 'num_hidden_layers', 'vocab_size']]
    assert q * d == 4096 and h == 5120  # head_dim is not H / Q.
    language = layers * (2*h*q*d + 2*h*kv*d + 3*h*f + 2*h) + h + 2*vocab*h
    vision, projector = 0, 0
    if 'vision_config' in config:
        v = config['vision_config']
        vh, vf, vl, patch = [v[k] for k in ['hidden_size', 'intermediate_size', 'num_hidden_layers', 'patch_size']]
        vision = v['num_channels']*vh*patch**2 + vl*(4*vh**2 + 3*vh*vf + 2*vh) + vh
        projector = vh + vh**2*config['spatial_merge_size']**2 + vh*h + h*h
    total = language + vision + projector
    index = data(folder / 'model.safetensors.index.json')
    assert total * 2 == index['metadata']['total_size']
    if 'total_parameters' in index['metadata']:
        assert total == index['metadata']['total_parameters']
    assert total == (24011361280 if version == '2509' else 23572403200)
    assert len(index['weight_map']) == (585 if version == '2509' else 363)
    accounting.append(dict(version=version, language=language, vision=vision, projector=projector,
        total=total, checkpoint_metadata_bytes=index['metadata']['total_size'],
        KV_elements_per_token=2*layers*kv*d, BF16_KV_GiB_at_configured_length=2*2*layers*kv*d*c['max_position_embeddings']/2**30,
        nominal_4bit_weight_GiB=total/2/2**30,
        note='Two stored IO banks match metadata. No weight load/tie equality or actual quantized overhead measured.'))
groups.append(dict(name='geometry_and_checkpoint_metadata', models=accounting))

a, b = copy.deepcopy(configs['2506']), copy.deepcopy(configs['2507'])
del a['transformers_version'], b['transformers_version']
assert a == b and params['2506'] == params['2507']
base = data(R / '.references/mistral-general-adopted-v1/hf/Mistral-Small-3.2-24B-Instruct-2506/config.json')
assert configs['2509']['text_config'] == base['text_config']
assert configs['2509']['vision_config'] == base['vision_config']
assert 'tie_word_embeddings' not in configs['2509']
groups.append(dict(name='prior_architecture_reuse', v2506_v2507_only_config_change='transformers_version',
    v2509_text_and_vision_config_match_small32=True, outer_tying_default_is_not_weight_equality=True))

for v in versions:
    t = tokens[v]
    special = {x['token_str']: x['rank'] for x in t['special_tokens']}
    assert len(t['vocab']) == 150000
    assert t['config']['default_vocab_size'] - t['config']['default_num_special_tokens'] == 130072
    assert t['config']['version'] == ('v11' if v == '2506' else 'v13')
    assert ('[THINK]' in special) == (v != '2506')
    if v != '2506':
        assert (special['[THINK]'], special['[/THINK]']) == (34, 35)
assert tokens['2506']['multimodal'] == tokens['2509']['image']
assert 'vision_encoder' not in params['2506'] and 'vision_encoder' in params['2509']
groups.append(dict(name='tokenizer_capability_is_not_model_capability', asset_regular_entries=150000,
    configured_regular_entries=130072, reserved_special_slots=1000,
    legacy_2506_image_metadata_without_model_vision=True, vocabulary_read=False))

encode = definition(COMMON/'tekken.py', 'encode', 'Tekkenizer')
think = definition(COMMON/'instruct.py', 'encode_think', 'InstructTokenizerV13')
fixture = NS(_model=NS(encode=lambda s: list(s.encode('utf8'))), num_special_tokens=1000, bos_id=1, eos_id=2)
fixture.encode = lambda text, bos=False, eos=False: encode(fixture, text, bos, eos)
wrapped = NS(tokenizer=fixture, BEGIN_THINK=34, END_THINK=35)
for text in ['', '核对', '[THINK]literal[/THINK]']:
    for closed in [False, True]:
        result = think(wrapped, NS(thinking=text, closed=closed))
        assert result == [34] + fixture.encode(text) + ([35] if closed else [])
assert all(t >= 1000 for t in fixture.encode('[THINK]'))
assert encode(fixture, 'x', True, True) == [1, 1120, 2]
rejected = False
try:
    think(NS(tokenizer=fixture, BEGIN_THINK=None, END_THINK=None), NS(thinking='x', closed=True))
except AssertionError:
    rejected = True
assert rejected
groups.append(dict(name='adopted_encode_methods_with_utf8_fixture', think_calls=7, successful_think_calls=6,
    rejected_missing_markers=1, actual_BPE=False, actual_full_tokenizer=False))

State = Enum('State', ['CONTENT', 'REASONING', 'TOOL_NAME', 'TOOL_ARGS'])
Event = Enum('Event', ['REASONING_END', 'TOOL_CALL_START', 'ARG_VALUE_CHUNK', 'TOOL_CALL_END'])
env = dict(ParserState=State, EventType=Event, Transition=lambda state, events: NS(state=state, events=events),
    ParserEngineConfig=lambda **kw: NS(**kw), _THINK_START_SPECIAL='[THINK]', _THINK_END_SPECIAL='[/THINK]',
    _THINK_START_TEXT='<think>', _THINK_END_TEXT='</think>', _TOOL_CALLS='[TOOL_CALLS]', _ARGS='[ARGS]', _OPEN_BRACE='{')
config_fn = definition(S/'vllm/vllm/parser/mistral.py', 'mistral_config', env=env)
for mode in ['special_token', 'text', 'none']:
    c = config_fn(reasoning_encoding=mode)
    assert c.initial_state == State.CONTENT and c.wait_for_reasoning == (mode != 'none')
    assert ('THINK_START' in c.token_id_terminals) == (mode == 'special_token')
    assert ('THINK_START' in c.terminals) == (mode != 'none')
    if mode != 'none':
        assert c.transitions[State.REASONING, 'THINK_END'].state == State.CONTENT
        assert c.transitions[State.REASONING, 'THINK_START'].state == State.REASONING
        assert c.transitions[State.CONTENT, 'THINK_END'].events == ()
        assert c.transitions[State.REASONING, 'TOOL_CALLS'].events == (Event.REASONING_END, Event.TOOL_CALL_START)
groups.append(dict(name='adopted_parser_configuration', modes=3, actual_parser_engine_executed=False,
    containers='Explicit Enum and SimpleNamespace fixtures; upstream config function only.'))

def run_card_loop(version, deltas):
    card = read(S/'hf'/('Magistral-Small-'+version)/'README.md')
    block = next(b for b in re.findall(r'```python\n(.*?)```', card, re.S) if 'for chunk in stream:' in b)
    tree = ast.parse(block)
    loop = next(n for n in tree.body if isinstance(n, ast.For) and isinstance(n.target, ast.Name) and n.target.id == 'chunk')
    ns = dict(stream=[NS(choices=[NS(delta=NS(**delta))]) for delta in deltas], printed_reasoning_content=False, answer=[])
    stdout = io.StringIO()
    with contextlib.redirect_stdout(stdout):
        exec(compile(ast.Module(body=[loop], type_ignores=[]), 'fixed-model-card-loop', 'exec'), ns)
    return dict(printed=stdout.getvalue(), answer=''.join(ns['answer']))

case_results = []
for v in ['2507', '2509']:
    for kind, ds in [
        ('null_reasoning_field', [dict(reasoning_content='R', content=None), dict(reasoning_content=None, content='A')]),
        ('both_fields_nonnull', [dict(reasoning_content='R', content='A')]),
        ('content_without_reasoning', [dict(content='A')]),
    ]:
        result = run_card_loop(v, ds)
        if kind == 'null_reasoning_field':
            assert result['answer'] == ('' if v == '2507' else 'A')
        else:
            assert result['answer'] == ''
        if kind == 'content_without_reasoning':
            assert result['printed'] == 'A'
        case_results.append(dict(version=v, case=kind, **result))
groups.append(dict(name='actual_card_loop_with_synthetic_deltas', cases=case_results,
    real_SDK_or_HTTP_stream=False, finding='Guard change fixes null-field case; elif still skips simultaneous content; answer list misses content-only output.'))

expression = '7 * (10 + 3 * (5 - 2))'
tree = ast.parse(expression, mode='eval')
assert Counter(n.value for n in ast.walk(tree) if isinstance(n, ast.Constant)) == Counter([5, 10, 2, 7, 3])
assert 7*(10+3*(5-2)) == 133
assert (6/2)*(5+3) == 24 and 6*(5-3+2) == 24
assert 5*1 + 2*Decimal('-3.5') == -2 and 3*1 - 4*Decimal('-3.5') == 17
groups.append(dict(name='published_example_arithmetic', impossible_claim_counterexample=expression,
    verified_result=133, other_exact_equations=4, image_recognition_not_verified=True))

bench = []
for line in read(S/'hf/Magistral-Small-2509/README.md').splitlines():
    cells = [x.strip().replace('**', '') for x in line.strip('|').split('|')]
    if len(cells) == 5 and cells[0].startswith('Magistral'):
        bench.append(dict(model=cells[0], values=[x.rstrip('%') for x in cells[1:]]))
assert len(bench) == 6
by_name = {r['model']: list(map(Decimal, r['values'])) for r in bench}
changes = {}
for size in ['Small', 'Medium']:
    for old, new in [('1.0', '1.1'), ('1.1', '1.2')]:
        delta = [y-x for x, y in zip(by_name[f'Magistral {size} {old}'], by_name[f'Magistral {size} {new}'])]
        changes[f'{size}_{old}_to_{new}'] = list(map(str, delta))
assert changes['Small_1.0_to_1.1'] == ['-0.16', '-0.73', '-2.40', '3.33']
assert changes['Medium_1.0_to_1.1'] == ['-1.56', '-3.96', '0.63', '-0.01']
groups.append(dict(name='benchmark_cells_and_percentage_points', cells=24, source_rows=bench, percentage_point_changes=changes,
    report_eval_protocol_not_assumed_for_later_cards=True, measured_by_this_project=False))

for v in versions:
    limit = configs[v].get('text_config', configs[v])['max_position_embeddings']
    for prompt in [1, 1000, 4096]:
        assert prompt + limit > limit
        assert prompt + (limit-prompt) == limit
groups.append(dict(name='shared_context_budget', examples=9, policy='Output allowance must subtract actual encoded input including image tokens.',
    actual_runtime_rejection_test=False))

inventory = data(D/'hf-inventory.json')
assert len(inventory) == 6 and all(x['metadata_license'] == 'apache-2.0' and not x['gated'] for x in inventory)
gguf9 = read(S/'hf/Magistral-Small-2509-GGUF/README.md')
assert 'The **vision encoder**' in gguf9 and 'does **not support vision**' in gguf9
assert not any('mmproj' in f or 'vision' in f for x in inventory if x['repository'].endswith('2509-GGUF') for f in x['inventory'])
groups.append(dict(name='license_and_distribution_scope', repositories=6, weight_downloads=0,
    apache_marker_is_model_card_declaration=True, Medium_not_assigned_Small_license=True,
    v2509_official_GGUF_has_no_vision_encoder=True))

overview = read(S/'overview-visible.txt').splitlines()
lifecycle_rows = []
for size in ['Small', 'Medium']:
    for ver, suffix in [('1.0','1-0-25-06'),('1.1','1-1-25-07'),('1.2','1-2-25-09')]:
        name = f'Magistral {size} {ver}'
        i = overview.index(name)
        segment = overview[i:i+7]
        assert segment[5] == ('7/31/2026' if ver == '1.2' else '11/30/2025')
        text = read(S/f'magistral-{size.lower()}-{suffix}-visible.txt')
        state = 'Deprecated' if ver == '1.2' else 'Retired'
        assert state in text.splitlines()
        lifecycle_rows.append(dict(model=name, overview_retirement=segment[5], detail_page_state=state,
                                   current_API_availability='not tested', archived_weights_separate=True))
changelog = read(S/'changelog-visible.txt')
assert 'September 17\nWe released Magistral' in changelog
assert 'September 18, 2025' in read(S/'magistral-small-1-2-25-09-visible.txt')
groups.append(dict(name='release_date_and_lifecycle_discrepancies', rows=lifecycle_rows,
    v1_2_release_date_sources=['changelog September 17 2025','individual docs September 18 2025'],
    later_page_status_not_silently_reconciled=True))

result = dict(passed=True, groups=len(groups), checks=groups, source_sha256=anchors,
    scope='Finite configuration, selected upstream methods, arithmetic and synthetic-delta checks.',
    full_tokenizers=0, full_parser_engines=0, full_models=0, training_steps=0, GPU_calls=0, dependency_installs=0)
with (D/'finite-checks-v1.json').open('x', encoding='utf8', newline='\n') as f:
    json.dump(result, f, ensure_ascii=False, indent=2)
    f.write('\n')
print(json.dumps(dict(passed=True, groups=len(groups), models=accounting, card_loop_cases=len(case_results))))
