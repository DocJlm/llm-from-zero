"""CPU tokenization probes. No model weights, training, network, or performance measurement."""
from pathlib import Path
import hashlib
import json
import re
import sys
import transformers
from tokenizers import Tokenizer
from tokenizers.models import WordLevel
from tokenizers.pre_tokenizers import WhitespaceSplit
from tokenizers.processors import TemplateProcessing
from transformers import AutoTokenizer, PreTrainedTokenizerFast
from transformers.utils.chat_template_utils import _compile_jinja_template

ROOT = Path(__file__).resolve().parents[1]
assert transformers.__version__ == '4.57.6'
manifest = json.loads((ROOT / 'research/manifests/sft-template-primary.json').read_text(encoding='utf-8'))
for item in manifest['sources']:
    if 'path' in item:
        assert hashlib.sha256((ROOT / item['path']).read_bytes()).hexdigest() == item['sha256']

vocab = {'<PAD>': 0, '<UNK>': 1, '<BOS>': 2, '<USER>': 3,
         '<ASSISTANT>': 4, '<EOT>': 5, '甲': 6, '乙': 7, '丙': 8, '丁': 9}
backend = Tokenizer(WordLevel(vocab, unk_token='<UNK>'))
backend.pre_tokenizer = WhitespaceSplit()
backend.post_processor = TemplateProcessing(single='<BOS> $A', special_tokens=[('<BOS>', 2)])
tokenizer = PreTrainedTokenizerFast(tokenizer_object=backend, bos_token='<BOS>',
    eos_token='<EOT>', pad_token='<PAD>', unk_token='<UNK>',
    additional_special_tokens=['<USER>', '<ASSISTANT>'])
# Original teaching format. It does not claim compatibility with a pretrained model.
template = """{{- bos_token -}}
{%- for message in messages -%}
{%- if message.role == 'user' -%}
{{- '<USER>' + message.content + eos_token -}}
{%- elif message.role == 'assistant' -%}
{{- '<ASSISTANT>' -}}
{% generation %}{{- message.content + eos_token -}}{% endgeneration %}
{%- else -%}{{- raise_exception('Only user and assistant supported') -}}{%- endif -%}
{%- endfor -%}
{%- if add_generation_prompt -%}{{- '<ASSISTANT>' -}}{%- endif -%}"""
tokenizer.chat_template = template
messages = [{'role': 'user', 'content': '甲'}, {'role': 'assistant', 'content': '乙'},
            {'role': 'user', 'content': '丙'}, {'role': 'assistant', 'content': '丁'}]
encoded = tokenizer.apply_chat_template(messages, return_dict=True, return_assistant_tokens_mask=True)
expected = [2, 3, 6, 5, 4, 7, 5, 3, 8, 5, 4, 9, 5]
expected_mask = [0, 0, 0, 0, 0, 1, 1, 0, 0, 0, 0, 1, 1]
assert encoded['input_ids'] == expected
assert encoded['assistant_masks'] == expected_mask
labels = [token if scored else -100 for token, scored in zip(expected, expected_mask)]
target_rows = [{'predictor_position': i, 'input_id': token, 'target_id': label}
    for i, (token, label) in enumerate(zip(expected[:-1], labels[1:])) if label != -100]
assert [row['predictor_position'] for row in target_rows] == [4, 5, 10, 11]
rendered = tokenizer.apply_chat_template(messages, tokenize=False)
duplicate = tokenizer(rendered)['input_ids']
assert duplicate == [2] + expected
assert tokenizer(rendered, add_special_tokens=False)['input_ids'] == expected

truncated = {}
for length, count in ((5, 0), (6, 1), (7, 2), (12, 3), (13, 4)):
    value = tokenizer.apply_chat_template(messages, return_dict=True, return_assistant_tokens_mask=True,
        truncation=True, max_length=length)
    assert sum(value['assistant_masks']) == count
    truncated[str(length)] = dict(value)

# EOS and PAD may share an ID. Positions, not equality with EOS, determine padding.
tokenizer.pad_token = '<EOT>'
batch = tokenizer.apply_chat_template([messages[:2], messages], return_dict=True,
    return_assistant_tokens_mask=True, padding=True)
correct = [[token if a and m else -100 for token, a, m in zip(ids, attn, mask)]
    for ids, attn, mask in zip(batch['input_ids'], batch['attention_mask'], batch['assistant_masks'])]
wrong = [[label if token != tokenizer.pad_token_id else -100 for token, label in zip(ids, labels)]
    for ids, labels in zip(batch['input_ids'], correct)]
assert sum(label == 5 for row in correct for label in row) == 3
assert sum(label == 5 for row in wrong for label in row) == 0

exceptions = {}
for name, kwargs in (
    ('generation_and_continue', {'add_generation_prompt': True, 'continue_final_message': True}),
    ('mask_without_dict', {'return_assistant_tokens_mask': True}),
    ('mask_with_continue', {'return_assistant_tokens_mask': True, 'return_dict': True, 'continue_final_message': True}),
):
    try:
        tokenizer.apply_chat_template(messages, **kwargs)
    except ValueError as error:
        exceptions[name] = str(error)
    else:
        raise AssertionError(f'{name} unexpectedly accepted')

qwen_path = ROOT / '.references/huggingface/Qwen/qwen3-initial/Qwen3-0.6B/c1899de289a04d12100db370d81485cdf75e47ca'
qwen = AutoTokenizer.from_pretrained(qwen_path, local_files_only=True, trust_remote_code=False)
real_messages = [{'role': 'user', 'content': '解释梯度。'}, {'role': 'assistant', 'content': '梯度指向函数增长最快的方向。'}]
qwen_rendered = qwen.apply_chat_template(real_messages, tokenize=False, add_generation_prompt=False)
qwen_training = qwen.apply_chat_template(real_messages, return_dict=True, return_assistant_tokens_mask=True)
assert not any(qwen_training['assistant_masks'])
qwen_prompt = qwen.apply_chat_template(real_messages[:1], tokenize=False, add_generation_prompt=True, enable_thinking=False)
qwen_prefill = qwen.apply_chat_template([real_messages[0], {'role': 'assistant', 'content': '{"答案": "'}],
    tokenize=False, continue_final_message=True)
assert qwen_prefill.endswith('{"答案": "')
assert qwen.convert_tokens_to_ids('<|im_start|>') == 151644
assert qwen.eos_token_id == 151645 and qwen.pad_token_id == 151643

# Check syntax observations from the versioned writing guide; never execute its publishing snippets.
doc = (ROOT / '.references/sft-template-primary/transformers-4.57.6/docs/chat_templating_writing.md').read_text(encoding='utf-8')
doc_syntax = []
for index, block in enumerate(re.findall(r'```jinja\n(.*?)\n```', doc, re.S), 1):
    try:
        _compile_jinja_template(block)
        doc_syntax.append({'block': index, 'compiled': True})
    except Exception as error:
        doc_syntax.append({'block': index, 'compiled': False, 'error': str(error)})
assert [x['block'] for x in doc_syntax if not x['compiled']] == [1, 5, 6]

result = {'scope': 'tokenization and template mechanics only; no model loaded or trained',
    'python': sys.version, 'transformers': transformers.__version__,
    'script_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    'manifest_sha256': hashlib.sha256((ROOT / 'research/manifests/sft-template-primary.json').read_bytes()).hexdigest(),
    'toy_template': template, 'toy_rendered': rendered, 'toy_tokens': encoded['input_ids'],
    'toy_assistant_masks': encoded['assistant_masks'], 'labels_unshifted': labels,
    'scored_next_token_rows': target_rows, 'double_bos_tokens': duplicate,
    'truncation': truncated, 'shared_pad_eot_batch': dict(batch), 'correct_labels': correct,
    'wrong_id_based_padding_labels': wrong, 'exceptions': exceptions,
    'qwen_rendered_training': qwen_rendered, 'qwen_encoded': dict(qwen_training),
    'qwen_non_thinking_generation_prefix': qwen_prompt, 'qwen_json_prefill': qwen_prefill,
    'versioned_writing_guide_syntax': doc_syntax}
output = ROOT / 'research/reading/sft-template-primary-probe.json'
output.write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
print(json.dumps({key: result[key] for key in ('scope', 'toy_tokens', 'toy_assistant_masks',
    'scored_next_token_rows', 'qwen_rendered_training', 'qwen_non_thinking_generation_prefix',
    'qwen_json_prefill', 'versioned_writing_guide_syntax')}, ensure_ascii=False, indent=2))
