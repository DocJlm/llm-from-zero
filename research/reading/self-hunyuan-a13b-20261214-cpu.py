"""Offline ID comparison. No network, model class, custom tokenizer or training."""
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re

os.environ.update(USE_TORCH='0', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', TOKENIZERS_PARALLELISM='false')
import tokenizers
import transformers
from transformers import PreTrainedTokenizerFast

ROOT = Path(__file__).resolve().parents[2]
REF = ROOT/'.references'
SRC = REF/'datawhalechina/self-llm'
OLD = REF/'self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295/datawhalechina/self-llm'
FILES = REF/'hunyuan-dense-a13b-intake-v1/hf/Hunyuan-A13B-Instruct'
VOCAB = REF/'hunyuan-dense-a13b-code-v1/tencent/Hunyuan-A13B-Instruct/tokenizer.json'
OUT = REF/'self-hunyuan-a13b-20261214'


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def output(c):
    return ''.join(''.join(o.get('text', [])) for o in c['outputs'])


def comparison():
    assert digest(VOCAB) == '4185389a69284fdd3ebf737c6120bbeee36cbed9763151fa5bac5986a39e05d4'
    tc = FILES/'tokenizer_config.json'
    assert digest(tc) == 'b2e1225428746d48b9fa435a918b7684622bbe0212ce6f822fc6005b157b2bad'
    cfg = json.loads(tc.read_bytes())
    assert cfg.pop('tokenizer_class') == 'PreTrainedTokenizerFast'
    tok = PreTrainedTokenizerFast(tokenizer_file=str(VOCAB), **cfg)
    assert (tok.pad_token_id, tok.eos_token_id) == (127961, 127960)
    notebook, = list((SRC/'models/Hunyuan-A13B-Instruct').glob('05-*.ipynb'))
    cells = json.loads(notebook.read_bytes())['cells']
    code = ''.join(cells[9]['source'])
    system, = re.findall(r'<s><\|im_start\|>system\\n([^\n]+?)<\|im_end\|>', code)
    files = [base/'dataset/huanhuan.json' for base in [OLD, SRC]]
    old, new = (json.loads(p.read_bytes()) for p in files)
    assert len(old) == len(new) == 3729
    key = lambda r: (r['instruction'], r['input'], r['output'])
    assert Counter(map(key, old)) == Counter(map(key, new))
    assert [new.index(old[i]) for i in range(3)] == [1234, 2426, 2086]

    def ids(s):
        return tok.encode(s, add_special_tokens=False)

    def chat(s, q, a=None):
        msgs = [{'role': 'system', 'content': s}, {'role': 'user', 'content': q}]
        if a is not None:
            msgs.append({'role': 'assistant', 'content': a})
        return tok.apply_chat_template(msgs, tokenize=False, add_generation_prompt=a is None)

    def manual(s, q):
        return (f'<s><|im_start|>system\n{s}<|im_end|>\n<|im_start|>user\n{q}<|im_end|>\n'
                '<|im_start|>assistant\n<think>\n\n</think>\n\n')

    markers = {s: ids(s) for s in ['<s>', '<|im_start|>', '<|im_end|>', '<|startoftext|>', '<|extra_4|>',
                                    '<|extra_0|>', '<|eos|>', '<|pad|>']}
    check = chat(*(f'==={role}_message_test===' for role in ['system', 'user', 'assistant']))
    assert check == output(cells[8]).rstrip('\n')
    lengths, official, targets = [], [], []
    counts = Counter()
    for i, r in enumerate(old):
        q, a = r['instruction'] + r['input'], r['output']
        prompt, reply = ids(manual(system, q)), ids(a)
        row = prompt + reply + [tok.pad_token_id]
        answer = ([-100]*len(prompt) + reply + [tok.pad_token_id])[:1024]
        valid = [t for t in answer[1:] if t != -100]
        if i == 0:
            assert tok.decode(row[:1024]) == output(cells[11]).removesuffix('\n')
        if i == 1:
            assert tok.decode(valid) == output(cells[12]).removesuffix('\n')
        prefix, rendered = ids(chat(system, q)), ids(chat(system, q, a))
        assert rendered[-1] == tok.eos_token_id
        lengths.append(len(row))
        official.append(len(rendered))
        targets.append(len(valid))
        counts['hand_over_1024'] += len(row) > 1024
        counts['template_over_1024'] += len(rendered) > 1024
        counts['empty_hand_target'] += not valid
        counts['last_hand_target_pad'] += bool(valid) and valid[-1] == tok.pad_token_id
        counts['all_hand_pad_targets'] += valid.count(tok.pad_token_id)
        counts['last_template_id_eos'] += rendered[-1] == tok.eos_token_id
        counts['full_sequence_same'] += row == rendered
        counts['same_reply_before_last_id'] += (prefix + reply + [tok.eos_token_id] == rendered)
    tiny = ['只说颜色。', '天空通常是什么颜色？', '蓝色。']
    print(counts, min(lengths), max(lengths), min(official), max(official), min(targets), max(targets), markers)
    return dict(script=digest(Path(__file__)), vocabulary=digest(VOCAB), settings=digest(tc),
                notebook=digest(notebook), old=digest(files[0]), current=digest(files[1]),
                python=platform.python_version(), transformers=transformers.__version__, tokenizers=tokenizers.__version__,
                rows=len(old), rows_with_multiplicity_equal=True, first_three_now=[1234, 2426, 2086],
                markers=markers, counts=counts, hand_lengths=[min(lengths), max(lengths)],
                template_lengths=[min(official), max(official)], hand_targets_after_shift=[min(targets), max(targets)],
                example=dict(messages=tiny, hand=ids(manual(*tiny[:2]))+ids(tiny[2])+[tok.pad_token_id],
                             template=ids(chat(*tiny))))


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    trial = comparison()
    OUT.mkdir(exist_ok=True, parents=True)
    (OUT/'ids.json').write_bytes((json.dumps(trial, ensure_ascii=False, indent=2)+'\n').encode())
