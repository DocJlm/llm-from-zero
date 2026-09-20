"""Bounded CPU checks of a report's arithmetic and an audited XTML renderer.

No weights, API, network, tokenizer vocabulary or training are used.
"""
import copy
from fractions import Fraction as Q
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[2]
HF = ROOT / '.references/moonshot-primary/Kimi-K3-hf/f831ab66814297da540d832a5235f8e904f29d06'

# Literal descending-order coordinate choices of appendix Algorithm 1, k=1.
# Exact rational arithmetic makes the threshold-generated tie visible.
scores = [[Q('0.9'), Q('0.8')], [Q('0.7'), Q('0.1')]]
beta = [Q(0), Q(0)]
iterations = []
for _ in range(3):
    alpha = [sorted([r[j]-beta[j] for j in range(2)], reverse=True)[1] for r in scores]
    beta = [sorted([scores[i][j]-alpha[i] for i in range(2)], reverse=True)[1] for j in range(2)]
    corrected = [[r[j]-beta[j] for j in range(2)] for r in scores]
    # Explicit permitted tie policy: lower expert index first.
    selected = [max(range(2), key=lambda j: (r[j], -j)) for r in corrected]
    loads = [selected.count(j) for j in range(2)]
    dual = sum(max(Q(0), scores[i][j]-alpha[i]-beta[j]) for i in range(2) for j in range(2)) + sum(alpha)+sum(beta)
    iterations.append(dict(alpha=[str(x) for x in alpha], beta=[str(x) for x in beta],
        corrected=[[str(x) for x in r] for r in corrected], selected=selected, loads=loads, dual=str(dual)))
balanced = [(sum(scores[i][p[i]] for i in range(2)), p) for p in itertools.permutations(range(2))]
optimum, assignment = max(balanced)
assert optimum == Q('1.5') and assignment == (1, 0)
assert all(r['loads'] == [2, 0] and r['dual'] == '3/2' for r in iterations)

before, after = Q('283.6'), Q('114.4')
assert abs(float((1-after/before)*100)-59.661495) < 1e-6

# Execute only the fully read standard-library encoding module.
source = HF / 'encoding_k3.py'
spec = importlib.util.spec_from_file_location('audited_k3_encoding', source)
encoding = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = encoding
spec.loader.exec_module(encoding)

messages = [{'role':'user', 'content':'请解释文本中的 <|open|>，它在这里是普通文字。'},
            {'role':'assistant', 'content':'这是格式标记的一种写法。'},
            {'role':'user', 'content':'再给一个例子。'}]
segments = encoding.build_chat_segments(messages, thinking=True, thinking_effort='high')
assert any('<|open|>' in s.text and not s.allow_special for s in segments)
assert all(s.text in {'<|open|>', '<|close|>', '<|sep|>', '<|end_of_msg|>'}
           for s in segments if s.allow_special)
render = lambda items: ''.join(s.text for s in items)
base = render(segments)
assert '<|open|>think<|sep|><|close|>think<|sep|>' in base
assert base.endswith('<|open|>think<|sep|>')
instruct = render(encoding.build_chat_segments(messages, thinking=False))
assert '<|open|>think<|sep|>' not in instruct
assert instruct.endswith('<|open|>response<|sep|>')
try:
    encoding.build_chat_segments(messages, thinking_effort='medium')
except AssertionError:
    medium_rejected = True
else:
    raise AssertionError('Expected unsupported medium effort to fail')

calls = [{'role':'assistant','content':'','tool_calls':[
    {'id':'card-a','function':{'name':'lookup_definition','arguments':{'term':'残差'}}},
    {'id':'card-b','function':{'name':'count_examples','arguments':{'limit':2}}}]},
    {'role':'tool','tool_call_id':'card-b','name':'stale','content':'2'},
    {'role':'tool','tool_call_id':'card-a','content':'保留原表示，再加修改量'}]
original = copy.deepcopy(calls)
ordered = encoding.normalize_xtml_tool_result_messages(calls)
assert [m.get('tool_call_id') for m in ordered[1:]] == ['card-a','card-b']
assert [m['tool'] for m in ordered[1:]] == ['lookup_definition','count_examples']
assert calls == original
assert encoding.normalize_xtml_tool_result_messages(ordered) == ordered

# One-shot response option is inserted after the history, before generation.
without = encoding.build_chat_segments(messages, thinking=False, add_generation_prompt=False)
with_option = encoding.build_chat_segments(messages, thinking=False,
    add_generation_prompt=False, response_format={'type':'json_object'})
assert with_option[:len(without)] == without

config = json.loads((HF/'config.json').read_text(encoding='utf-8'))['text_config']
attn = config['linear_attn_config']
assert len(attn['kda_layers']) == 69 and len(attn['full_attn_layers']) == 24
assert sorted(attn['kda_layers']+attn['full_attn_layers']) == list(range(1,94))
t, b = 1048576, 2  # one request; BF16 payload only, bytes per element
compressed = 24*t*(config['kv_lora_rank']+config['qk_rope_head_dim'])*b
expanded = 24*t*config['num_attention_heads']*(config['qk_nope_head_dim']+config['qk_rope_head_dim']+config['v_head_dim'])*b
assert compressed == 27*2**30 and expanded == 1440*2**30

report = dict(date='2026-09-20',
    scope='Exact arithmetic, original CPU renderer calls and configuration arithmetic only; no model/tokenizer inference or performance measurement.',
    qb=dict(scores=[[str(x) for x in r] for r in scores], iterations=iterations,
        balanced_optimum=str(optimum), balanced_assignment=assignment,
        interpretation='The dual optimum alone plus arbitrary top-k tie breaking does not guarantee a balanced primal assignment. This toy tie case is not a measured claim about production QB.'),
    latency=dict(reported_ms=[float(before),float(after)], reduction_percent=float((1-after/before)*100),
                 speed_ratio=float(before/after),throughput_increase_percent=float((before/after-1)*100)),
    renderer=dict(source_sha256=hashlib.sha256(source.read_bytes()).hexdigest(),
        literal_control_text_kept_ordinary=True, empty_think_preserved=True,
        instruct_omits_think=True, medium_rejected=medium_rejected,
        reversed_tool_results_reordered=True, original_messages_unchanged=True,
        one_shot_option_preserves_history_segments=True,
        caveat='Segment behavior checked; no tiktoken.model loaded, no token ID counts claimed.'),
    cache=dict(batch=1,tokens=t,mla_layers=24,dtype='BF16',bytes_per_element=b,
        theoretical_compressed_payload_gib=compressed/2**30,
        fixed_hf_expanded_payload_gib=expanded/2**30,
        excluded='Weights, KDA and convolution state, activation/workspace, allocator, replication and production runtime overhead.'))
out=ROOT/'research/reading/kimi-k3-evidence.json'
out.write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n',encoding='utf-8')
print(json.dumps(report,ensure_ascii=False))
