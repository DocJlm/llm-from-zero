"""Offline tokenizer, loss-boundary and forced-stop checks. No checkpoint or tutorial execution."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform

os.environ.update(USE_TORCH='1', USE_TF='0', USE_FLAX='0', HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1',
                  HF_HUB_DISABLE_TELEMETRY='1', OMP_NUM_THREADS='1', MKL_NUM_THREADS='1', TOKENIZERS_PARALLELISM='false')
import torch
import tokenizers
import jinja2
import logging
import tempfile
import transformers as tr
from transformers.generation import utils

OUT = Path('.references/self-llama3-20261214')
DATA = Path('.references/self-historical-20261213/84c3486aeee22cd6585c21771924cd538a081295/'
            'datawhalechina/self-llm/dataset/huanhuan.json')
BOS, EOT = 128000, 128009
PINS = {
    '0': {
        'config.json': '61f3de03a16ca8046b05dc777bce72717022bc8522152eee61a69072272ef54b',
        'generation_config.json': 'd1af74d8ba49428ab2faa65f7948165cc6bf52b740e57e840f8af772587c894c',
        'model.safetensors.index.json': '146776fce3f6db1103aa6f249e65ee5544c5923ce6f971b092eee79aa6e5d37b',
        'special_tokens_map.json': '462d91939dbc37178aa5a3eae7068d1990ccc92e09f288cc71f42cdf139d69cc',
        'tokenizer.json': 'e134af98b985517b4f068e3755ae90d4e9cd2d45d328325dc503f1c6b2d06cc7',
        'tokenizer_config.json': 'da0e3a7cce6e4d787e85eb1c24d548420e0d7fe2c7a214e192795c46e40d75bb',
    },
    '1': {
        'config.json': '29e4c210b0d6ac178b16b2a255a568bdb23b581e50ca1ef6a6d071dd85704e6e',
        'generation_config.json': '189fb0c0d7fd8a527db217c0a60a0e013f0394cd8800f9697a666a9e75e5f7fd',
        'model.safetensors.index.json': '146776fce3f6db1103aa6f249e65ee5544c5923ce6f971b092eee79aa6e5d37b',
        'special_tokens_map.json': '6f38c73729248f6c127296386e3cdde96e254636cc58b4169d3fd32328d9a8ec',
        'tokenizer.json': '79e3e522635f3171300913bb421464a87de6222182a0570b9b2ccba2a964b2b4',
        'tokenizer_config.json': '177c7b61e616fecb84c17ce0591acb92c6c4d60e9ac5ababfb940ff23bbcd424',
    },
    '0/ccdc34064d2ac9f2d99d1a6885333773a6f12c09': {
        'config.json': '2430cee764b6530ff8673cf9ba8561e1d5a33152d503cd0de909ff5718261441',
        'generation_config.json': '55550e95c40c53fb0ee3f960d6d2b25a46405c8f790e5c4bb02caf3e98f2b5d0',
        'model.safetensors.index.json': '146776fce3f6db1103aa6f249e65ee5544c5923ce6f971b092eee79aa6e5d37b',
        'special_tokens_map.json': '462d91939dbc37178aa5a3eae7068d1990ccc92e09f288cc71f42cdf139d69cc',
        'tokenizer.json': 'c05a3c2174e9edd5be19dc5a0748c42a9037bec2811ce062728bfd71f8702d78',
        'tokenizer_config.json': 'c058e1ff967585f08c1c4dc1577c68a825a482b38bc0b2bff059ab113bf603bf',
    },
    '1/043efdca396f2b6f4b5714d76d70df7840856ed7': {
        'config.json': '29e4c210b0d6ac178b16b2a255a568bdb23b581e50ca1ef6a6d071dd85704e6e',
        'generation_config.json': '189fb0c0d7fd8a527db217c0a60a0e013f0394cd8800f9697a666a9e75e5f7fd',
        'model.safetensors.index.json': '146776fce3f6db1103aa6f249e65ee5544c5923ce6f971b092eee79aa6e5d37b',
        'special_tokens_map.json': 'b7455f0e8f00539108837bfa586c4fbf424e31f8717819a6798be74bef813d05',
        'tokenizer.json': 'bbc1904d35169c542dffbe1f7589a5994ec7426d9e5b609d07bab876f32e97ab',
        'tokenizer_config.json': '24e8a6dc2547164b7002e3125f10b415105644fcf02bf9ad8b674c87b1eaaed6',
    },
}
HEADER = '<|start_header_id|>{}<|end_header_id|>\n\n'
END = '<|eot_id|>'
DATES = 'Cutting Knowledge Date: December 2023\nToday Date: 26 Jul 2024\n\n'


def digest(b):
    return sha256(b).hexdigest()


def metadata(key, tmp):
    table = json.loads((OUT/key/'tree.json').read_bytes())['Data']['Files']
    result = {}
    for name, pin in PINS[key].items():
        row, = [r for r in table if r['Path'] == name]
        local = OUT/key/name
        buf = (local if local.is_file() else OUT/key[0]/name).read_bytes()
        assert len(buf) == row['Size'] and pin == digest(buf) == row['Sha256']
        if name != 'model.safetensors.index.json':
            (tmp/name).write_bytes(buf)
        result[name] = dict(revision=row['Revision'], size=len(buf), sha256=pin)
    return result


class Fixed(tr.LogitsProcessor):
    def __init__(self, start):
        self.start = start

    def __call__(self, input_ids, scores):
        scores.fill_(-torch.inf)
        scores[:, [EOT, 42, BOS][input_ids.size(1)-self.start]] = 0
        return scores


class Warnings(logging.Handler):
    def __init__(self):
        super().__init__()
        self.items = []

    def emit(self, record):
        self.items.append(record.getMessage())


def generate(model, ids, stops, mask=None):
    warnings = Warnings()
    utils.logger.addHandler(warnings)
    inputs = torch.tensor(ids)
    try:
        kw = {} if mask is None else dict(attention_mask=torch.tensor(mask))
        out = model.generate(inputs, do_sample=False, max_new_tokens=3, eos_token_id=stops,
                             logits_processor=[Fixed(inputs.size(1))], **kw)
    finally:
        utils.logger.removeHandler(warnings)
    tail = out[:, inputs.size(1):].tolist()
    assert all(t == tail[0] for t in tail)
    return dict(new=tail[0], right_warning=any('right-padding' in s for s in warnings.items))


def diagnose(model, manual, direct, shorter):
    tests = {}
    for n in (1, 2):
        for name, seq in [('eot', manual), ('header', direct)]:
            for explicit in (True, False):
                mask = [[1]*len(seq)]*n if explicit else None
                result = generate(model, [seq]*n, EOT, mask)
                assert result['right_warning'] == (name == 'eot' and (n > 1 or tr.__version__ == '4.40.0'))
                tests[f'{name}_{n}_mask{int(explicit)}'] = result
    for side in ['left', 'right']:
        gap = len(direct)-len(shorter)
        assert gap > 0
        left = side == 'left'
        pad = [EOT]*gap
        padded = pad+shorter if left else shorter+pad
        mask = [0]*gap + [1]*len(shorter)
        if not left:
            mask = mask[::-1]
        result = generate(model, [direct, padded], EOT, [[1]*len(direct), mask])
        assert result['right_warning'] == (not left)
        tests['real_'+side] = result
    return tests


def labels(tok, data, system):
    prefix = ''
    if system:
        prefix = tok.bos_token + HEADER.format('system') + DATES + '现在你要扮演皇帝身边的女人--甄嬛' + END
    def ids(texts):
        return tok(texts, add_special_tokens=False, verbose=False)['input_ids']
    prompts = ids([prefix + HEADER.format('user') + r['instruction'] + r['input'] + END
                   + HEADER.format('assistant') for r in data])
    replies = ids([r['output'] + END for r in data])
    assert all(r[-1] == EOT for r in replies)
    lengths = [len(p)+len(r)+1 for p,r in zip(prompts, replies)]
    tails = [r + [tok.eos_token_id] for r in replies]
    valid = [t[:max(0,384-len(p))] for p,t in zip(prompts, tails)]
    decoded = tok.decode((prompts[0]+tails[0])[:384])
    return dict(max_length=max(lengths), clipped=sum(k > 384 for k in lengths),
                no_label=valid.count([]), last_pair=tails[0][-2:],
                intact_pairs=sum(len(t) == len(v) for t,v in zip(tails, valid)),
                lost_eot_id_mask=sum(len(p)+len(r) <= 384 and EOT == tok.eos_token_id
                                     for p,r in zip(prompts, replies)),
                input0=digest(decoded.encode()), without_dates=digest(decoded.replace(DATES, '').encode()),
                target1=digest(tok.decode(valid[1]).encode()))


def inspect(model, key, tmp, data):
    files = metadata(key, tmp)
    generation = json.loads((tmp/'generation_config.json').read_bytes())['eos_token_id']
    tok = tr.AutoTokenizer.from_pretrained(str(tmp), local_files_only=True, use_fast=False, trust_remote_code=False)
    assert tok.is_fast and tok.convert_tokens_to_ids(END) == EOT and tok.encode(END, add_special_tokens=False) == [EOT]
    msg = [dict(role='user', content='你好呀')]
    manual = tok.encode(HEADER.format('user') + msg[0]['content'] + END, add_special_tokens=False)
    plain = tok.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
    direct = tok.apply_chat_template(msg, tokenize=True, add_generation_prompt=True)
    shorter = tok.apply_chat_template([dict(role='user', content='a')], tokenize=True, add_generation_prompt=True)
    assert direct == tok([plain], add_special_tokens=False).input_ids[0]
    double = tok([plain]).input_ids[0]
    closed = tok.apply_chat_template(msg+[dict(role='assistant', content='好')], tokenize=False,
                                     add_generation_prompt=False)
    raw = tok.encode(END)
    assert manual[-1] == EOT and direct[0] == BOS and direct[-1] != EOT
    stops = {name: generate(model, [manual], token)['new'] for name, token in
             [('first', raw[0]), ('eot', EOT), ('generation_file', generation)]}
    return dict(files=files, tokenizer=type(tok).__name__, tokenizer_eos=tok.eos_token_id, encoded_eot=raw,
                generation_file=generation, manual=manual, direct=direct, retokenized=double,
                closed_has_extra_header=closed.endswith(HEADER.format('assistant')), date=DATES in closed,
                stop_tests=stops, warnings=diagnose(model, manual, direct, shorter), labels=labels(tok, data, key[0]=='1'))


def main():
    assert tr.__version__ in ['4.40.0', '4.43.2']
    data = DATA.read_bytes()
    assert digest(data) == '1a0172c731eee506fb58f888f5efd953f7bb183f416affecbe3f93dbb9596a34'
    torch.set_num_threads(1)
    torch.manual_seed(17)
    cfg = tr.LlamaConfig(vocab_size=128256, hidden_size=16, intermediate_size=32, num_hidden_layers=1,
                         num_attention_heads=2, num_key_value_heads=1, pad_token_id=None,
                         bos_token_id=BOS, eos_token_id=EOT)
    model = tr.LlamaForCausalLM(cfg).cpu().eval()
    report = dict(script=digest(Path(__file__).read_bytes()), dataset=digest(data), python=platform.python_version(),
                  transformers=tr.__version__, torch=torch.__version__, tokenizers=tokenizers.__version__,
                  jinja2=jinja2.__version__, generation_utils=digest(Path(utils.__file__).read_bytes()), cases={})
    for key in PINS:
        with tempfile.TemporaryDirectory() as tmp:
            result = inspect(model, key, Path(tmp), json.loads(data))
        print(key, result['encoded_eot'], result['stop_tests'], result['labels'])
        report['cases'][key] = result
    (OUT/(tr.__version__+'.json')).write_bytes((json.dumps(report, indent=2)+'\n').encode())


if __name__ == '__main__':
    main()
