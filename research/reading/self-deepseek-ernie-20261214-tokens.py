"""Offline tokenizer probe. Use the two indicated Python environments separately."""
import ast
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import sys

os.environ.update(USE_TORCH='0', USE_TF='0', USE_FLAX='0', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1')
import tokenizers
import transformers

CACHE = Path('.references/self-chat-pairs-20261214')
REPO = Path('.references/datawhalechina/self-llm')
DATA = REPO/'dataset/huanhuan.json'
BOOKS = [
    REPO/'models/DeepSeek/05-DeepSeek-7B-chat 4bits量化 Qlora 微调.ipynb',
    REPO/'models/ERNIE-4.5/01-ERNIE-4.5-0.3B-PT Lora 微调及 SwanLab 可视化记录.ipynb',
]
FILES = [
    {
        "config.json": "e659937a8435b099bf0778c1cf14e4bf4e01dc3a26b5213a3463c0fc3ec65c4c",
        "generation_config.json": "61993b60064b2e8e4d5e2ae5a5b7ed107c34a4c1a90810433342176e0ab3509d",
        "tokenizer.json": "a08b02921f08548065a7b2ec13b2ffeed873231add60f9c3c7b08b04f2cc212a",
        "tokenizer_config.json": "9e4d4a34afe6db6096508a5363b065cf684ec3a9047da1c2dbe30bd8537a6086"
    },
    {
        "added_tokens.json": "08ab98258652553a53455b164c258488ce840322f0949877676d962a1d958cad",
        "chat_template.jinja": "471fb571976770318fe6f27749e37940be8d29c0a7770558140f141f5906f2a2",
        "config.json": "5918624eab9c56ba3552672a97481bd2743abf2567611caca758df1939935a56",
        "generation_config.json": "7ad1494c9fb6d26f0fdf1be2a542fe6e1f776597037661fd360daded217308c1",
        "special_tokens_map.json": "d96a4630d4a8bbddabc3e1ad272a0e6a42f37a515239c8d25626d09154d7603b",
        "tokenizer.json": "4e5b4d49475d27c7ef7a61eea2d675f9cc013e91e3ddb5e06d964f5027c1814a",
        "tokenizer.model": "34ef7db83df785924fb83d7b887b6e822a031c56e15cff40aaf9b982988180df",
        "tokenizer_config.json": "e9bc80502f0e997cc36b4d1f2bd025a3ca549a108736f7a1cef014229db0a82d"
    }
]


def sha(p):
    return sha256(p.read_bytes()).hexdigest()


def printed(cell):
    out = cell['outputs'][0]
    if 'text' in out:
        return ''.join(out['text']).rstrip('\n')
    return ast.literal_eval(''.join(out['data']['text/plain']))


def run(i):
    assert (transformers.__version__, tokenizers.__version__) == [
        ('4.35.2', '0.15.2'), ('4.53.0', '0.21.2')][i]
    root = CACHE/str(i)
    for file, expected in FILES[i].items():
        assert sha(root/file) == expected
    assert sha(DATA) == '1bbe8b09857274adc58186919622554df7f71dcee8655537f6a8b80993d6e6f3'
    examples = json.loads(DATA.read_bytes())
    assert len(examples) == 3729 and all(not row['input'] for row in examples)
    cells = json.loads(BOOKS[i].read_bytes())['cells']
    t = transformers.AutoTokenizer.from_pretrained(
        root, trust_remote_code=False, local_files_only=True, use_fast=bool(i))
    assert type(t).__name__ == 'LlamaTokenizerFast'
    pad_before = t.pad_token_id
    if i == 0:
        assert t.eos_token_id == t.pad_token_id == 100001
        pos, expected_tail, limit = 7, [100001, 100001], 384
    else:
        assert (pad_before, t.eos_token_id, t.sep_token_id) == (0, 2, 100272)
        t.pad_token = t.eos_token
        pos, expected_tail, limit = 9, [100272, 2], 1024
    saved = [printed(cells[j]) for j in [pos, pos+1]]
    system = '现在你要扮演皇帝身边的女人--甄嬛'

    def ids(s):
        return t.encode(s, add_special_tokens=False)

    def inputs(row):
        user = row['instruction'] + row['input']
        if not i:
            return 'User: '+user+'\n\n', 'Assistant: '+row['output']+'<｜end▁of▁sentence｜>'
        prefix = '<|begin_of_sentence|>'+system+'\nUser: '+user+'\nAssistant: '
        return prefix, row['output']+'<|end_of_sentence|>'

    if i:
        md = transformers.AutoTokenizer.from_pretrained(root, trust_remote_code=False,
                                                        local_files_only=True, use_fast=False)
        assert type(md).__name__ == 'LlamaTokenizer' and md.pad_token_id == 0
    counts = Counter()
    matches, lengths = [[], []], []
    for index, row in enumerate(examples):
        left, right = inputs(row)
        context, response = ids(left), ids(right)
        targets = response + [t.pad_token_id]
        if i:
            slow_context = md.encode(left, add_special_tokens=False)
            slow_target = md.encode(right, add_special_tokens=False) + [md.pad_token_id]
            assert slow_target[-2:] == [100272, 0]
            counts['slow_same_before_pad'] += slow_context == context and slow_target[:-1] == response
            counts['slow_ends_sep_then_zero'] += slow_target[-2:] == [100272, 0]
        whole = context + targets
        labels = [-100]*len(context) + targets
        lengths.append((len(context), len(whole)))
        counts['two_last_as_expected'] += labels[:limit][-2:] == expected_tail
        counts['split_differs_from_joint'] += context+response != ids(left+right)
        counts['truncated'] += len(whole) > limit
        counts['no_supervised_label'] += all(v == -100 for v in labels[:limit])
        counts['same_last_two_ids'] += targets[-1] == targets[-2]
        for which, (v, old) in enumerate(zip((whole, targets), saved)):
            if row['output'] not in old:
                continue
            decoded = t.decode(v, clean_up_tokenization_spaces=False)
            if decoded.replace(' ', '') == old.replace(' ', ''):
                matches[which].append(dict(index=index, exact=decoded == old,
                                           saved_spaces=old.count(' '), new_spaces=decoded.count(' ')))
    assert counts['two_last_as_expected'] == len(examples)
    assert counts['same_last_two_ids'] == (0 if i else len(examples))
    assert not counts['truncated'] and not counts['no_supervised_label']
    assert [[x['index'] for x in group] for group in matches] == [[1234], [2426]]
    probe = dict(instruction='首都？', input='', output='北京')
    a, b = inputs(probe)
    # Use only the authored example for published token IDs.
    prompt, answer = ids(a), ids(b) + [t.pad_token_id]
    toy = dict(prompt_tokens=len(prompt), target_ids=answer, joint_tokens=len(ids(a+b)),
               split_tokens=len(prompt)+len(answer)-1)
    toy.update(split_last=(ids(a)+ids(b))[-5:], joint_last=ids(a+b)[-5:])
    assert (ids(a)+ids(b) != ids(a+b)) == bool(i)
    report = dict(script=sha(Path(__file__)), files=FILES[i], book=sha(BOOKS[i]), data=sha(DATA),
                  python=platform.python_version(), transformers=transformers.__version__,
                  tokenizers=tokenizers.__version__, tokenizer=type(t).__name__, pad_before=pad_before,
                  pad_after=t.pad_token_id, eos=t.eos_token_id, last_two=expected_tail,
                  rows=len(examples), counts=dict(counts), max_prompt=max(x for x, _ in lengths),
                  max_full=max(x for _, x in lengths), limit=limit, saved_match=matches,
                  toy=toy, loaded_weights=False, ran_training=False)
    (CACHE/f'check-{i}.json').write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(i, dict(counts), matches, report['max_prompt'], report['max_full'], toy)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    run(['deepseek', 'ernie'].index(sys.argv[1]))
