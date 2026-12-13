"""Recheck the two Gemma notebooks, their figures and the isolated CPU results."""
import ast
from math import ceil
import json
from pathlib import Path
import re

from systems_media_evidence import COOKBOOK, Corpus, D, MAN, ROOT, digest, read

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
PREVIOUS = COOKBOOK + ['self-atom-bge-20261213.jsonl', 'self-chat-outputs-20261213.jsonl',
                       'self-chatglm-20261214.jsonl', 'self-deepseek-pairs-20261214.jsonl',
                       'self-v4-flash-20261214.jsonl', 'self-deepseek-ernie-20261214.jsonl',
                       'self-glm-vision-20261214-video.jsonl', 'self-glm-vision-20261214.jsonl',
                       'self-glm-throughput-20261214.jsonl', 'self-glm52-20261214.jsonl']
REV = '014acb7ac4563a5f77c76d7ff98f31b568c16508'
CONFIG = ROOT/'.references/google-primary/gemma-history-pytorch'/REV/'gemma/config.py'
CACHE = ROOT/'.references'/STEM


def src(c):
    return ''.join(c['source'])


def text(cell):
    return ''.join(''.join(o.get('text', o.get('data', {}).get('text/plain', []))) for o in cell['outputs'])


def weights(cs, index):
    data = CONFIG.read_bytes()
    assert digest(data) == '43bcc8e024815e18e41045fd168509669ffc2af506061fa598db795e021dafd1'
    name = ('get_config_for_2b', 'get_config_for_9b')[index]
    func = next(n for n in ast.parse(data).body if getattr(n, 'name', '') == name)
    cfg = {x.arg: x.value.value for x in func.body[0].value.keywords if isinstance(x.value, ast.Constant)}
    h, layers, q, k, ff = (cfg[key] for key in ('hidden_size', 'num_hidden_layers', 'num_attention_heads',
                                               'num_key_value_heads', 'intermediate_size'))
    d = cfg.get('head_dim', 256)
    norms = (2, 4)[index]
    model = text(cs[11])
    assert f'Embedding(256000, {h},' in model and f'({0}-{layers-1}): {layers} x Gemma' in model
    widths = [(h, q*d), (h, k*d), (h, k*d), (q*d, h), (h, ff), (h, ff), (ff, h)]
    names = ['q', 'k', 'v', 'o', 'gate', 'up', 'down']
    setup = next(src(c) for c in cs if 'LoraConfig(' in src(c))
    assert 'r=8,' in setup and re.findall(r'(\w+)_proj', setup) == names
    for key, (a, b) in zip(names, widths):
        assert f'({key}_proj): Linear(in_features={a}, out_features={b}, bias=False)' in model
    base = h*(256000+layers*norms+1) + layers*sum(a*b for a, b in widths)
    adapter = 8*layers*sum(a+b for a, b in widths)
    assert f'trainable params: {adapter:,} || all params: {base+adapter:,}' in text(cs[17])
    return dict(config=name, dimensions=widths, base=base, lora=adapter, total=base+adapter)


def training(cs, md, i, n):
    assert len(cs) == (26, 24)[i]
    code = src(cs[6])
    for pattern in ['MAX_LENGTH = 384', 'if len(input_ids) > MAX_LENGTH:',
                    'attention_mask = instruction["attention_mask"] + response["attention_mask"] + [1]']:
        assert pattern in code and pattern in md
    assert code.count('+ [tokenizer.pad_token_id]') == 2*i
    if not i:
        assert '<end_of_turn>model' in code
    else:
        assert 'tokenizer.pad_token_id = tokenizer.eos_token_id' in src(cs[5])
        assert all(x in src(cs[23]) and x in md for x in
                   ('checkpoint-90', 'PeftModel.from_pretrained', "outputs.split('model')[-1]"))
    assert 'DataCollatorForSeq2Seq(tokenizer=tokenizer, padding=True)' in src(cs[20])
    batch = (4, 1)[i]
    for key, value in [('per_device_train_batch_size', batch), ('gradient_accumulation_steps', 4),
                       ('num_train_epochs', 3), ('logging_steps', 10)]:
        assert f'{key}={value},' in src(cs[19])
    steps = (ceil(n / batch) // 4)*3
    saved = cs[21]
    h = ''.join(''.join(o.get('data', {}).get('text/html', [])) for o in saved['outputs'])
    current = [699, 196][i]
    assert f'{current}/{steps} ' in h
    assert re.findall(r'<th>(.*?)</th>', h) == ['Step', 'Training Loss']
    table = [[float(s) for s in re.findall(r'<td>(.*?)</td>', row)]
             for row in re.findall(r'<tr>(.*?)</tr>', h, re.S)]
    assert [x for x, _ in table] == list(range(10, current+1, 10))
    best = min(table, key=lambda t: t[1])
    if i:
        # Manually transcribed from image 348 only as far as the visible crop.
        visible = [3.5485, 2.9802, 2.6621, 3.0721, 2.5307, 2.6699, 2.8347, 2.6805,
                   2.5738, 2.5564, 2.9091, 2.6987, 2.6254]
        assert visible == [v for _, v in table[:13]]
        assert best == [140, 2.443] and 'TrainOutput' not in text(saved)
    else:
        assert best == [680, 2.9818] and table[-1] == [690, 3.0879]
        assert 'global_step=699, training_loss=3.7700800834295576' in text(saved)
    return dict(weights=weights(cs, i), single_process_planned_steps=steps, progress=current,
                saved_rows=len(table), lowest_logged=best, last=table[-1], matched_image_rows=13*i,
                loss_at_step_90=dict(table)[90], train_output_loss=None if i else 3.7700800834295576)


def probes():
    results = {}
    for v in ['4.40.0', '4.42.3', '4.57.3']:
        file = CACHE/(v+'.json')
        trial = read(file)
        assert trial['script'] == digest((D/(STEM+'-cpu.py')).read_bytes())
        assert trial['versions']['transformers'] == v and trial['optimizer_updates'] == 0
        sides = ['left', 'right']
        tests = trial['comparisons']
        assert [(t['side'], t['backend']) for t in tests] == [(s, b) for s in sides for b in ('eager', 'sdpa')]
        for t in tests:
            assert t['supervised'] == 8 and t['max_diffs'] == [0, 0, 0]
        edges = trial['boundary_cases']
        assert [(t['side'], t['lengths'], t['extra']) for t in edges] == [
            (s, pair, e) for s in sides for pair in ([5, 384], [5, 385], [384, 385], [385, 386]) for e in [0, 1]]
        for t in edges:
            a, b = t['lengths']
            expected = 384
            if t['extra'] and a <= 384:
                expected = 385 if b <= 384 else 'ValueError: attention_mask'
            assert t['result'] == expected
        results[v] = dict(sha256=digest(file.read_bytes()), **trial)
    return results


def main():
    c = Corpus()
    sample_count = len(json.loads(c.document(SELF, 'dataset/huanhuan.json')))
    assert sample_count == 3729
    studies = {}
    for i, model in enumerate(['Gemma', 'Gemma2']):
        docs = {p: c.document(repo, p) for repo, p in c.documents if repo == SELF
                and p.startswith(f'models/{model}/') and p.endswith(('.md', '.ipynb'))}
        assert len(docs) == 5
        cs, = [json.loads(b)['cells'] for p, b in docs.items() if p.endswith('.ipynb')]
        md, = [b.decode('utf-8-sig') for p, b in docs.items() if Path(p).name.startswith('04') and p.endswith('.md')]
        studies[model] = training(cs, md, i, sample_count)
    r = c.review(STEM+'.jsonl', PREVIOUS)
    assert [t['representative'] for t in r['images']] == [j for j in range(333, 350) if j not in (337, 344)]
    assert len(r['sources']) == 16 and sum(len(k['refs']) for t in r['images'] for k in t['locations']) == 24
    assert r['progress']['paths'] == 448 and r['progress']['outside'] == 1658
    r.update(script=digest(Path(__file__).read_bytes()), upstream=dict(revision=REV, config=digest(CONFIG.read_bytes())),
             samples_in_current_file=sample_count, notebooks=studies, synthetic_cpu=probes(),
             executed_upstream=False, loaded_pretrained_weights=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(r, ensure_ascii=False, indent=2)+'\n').encode())
    print(studies, r['progress']['by_repository'])


if __name__ == '__main__':
    main()
