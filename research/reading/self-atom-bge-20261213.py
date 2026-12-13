"""Reconcile frozen data, saved plots and loop arithmetic without executing the example solutions."""
import ast
import base64
from collections import Counter, defaultdict
from itertools import groupby
from io import BytesIO
import json
import math
from pathlib import Path
import random
import re

from PIL import Image
from systems_media_evidence import (D, MAN, ROOT, COOKBOOK, Corpus, blob, digest,
                                    picture, read, rows)

STEM = Path(__file__).stem
SELF = 'datawhalechina/self-llm'
MREV = 'b2103544c01d5083f4e05ccb325087d06cf3dd6d'
GREV = '4f8b1d34ffe4f6440b4ed5a14af16b22699e8546'
DATA = ROOT/'.references/self-llm-bge-check-20261213'
MBPP = {
    'mbpp_sanitized.jsonl': 'a6ab70704c6b1022911a55df6e53906196b0aa7f',
    'mbpp.jsonl': 'a7e2e271cd7d54491cbbe9078f0cf759558111b0',
    'sanitized-mbpp.json': 'a999d25df7e489e4c183cadfa5c0ecf557a702b6',
    'google-mbpp.jsonl': '96e2dc2f7dd95b7b87b38dc46e42cbed444251bb'
}


def source(book, j):
    return ''.join(book[j]['source'])


def output(book, j, index):
    out = book[j]['outputs'][index]
    return ''.join(out.get('text', out.get('data', {}).get('text/plain', [])))


def png(book, cell, index):
    return base64.b64decode(''.join(book[cell]['outputs'][index]['data']['image/png']))


def constant(text, key):
    matches = [n.value for n in ast.walk(ast.parse(text)) if isinstance(n, ast.Assign)
               and any(isinstance(t, ast.Name) and t.id == key for t in n.targets)]
    assert len(matches) == 1
    return ast.literal_eval(matches[0])


def partition(items, seed, ratio):
    data = items.copy()
    random.Random(seed).shuffle(data)
    n = int(len(data)*ratio)
    result = []
    fields = {'question': defaultdict(list), 'code': defaultdict(list), 'stripped_code': defaultdict(list)}
    for part, records in enumerate((data[:n], data[n:])):
        ids = []
        for r in records:
            task_id = r['task_id']
            q, c = r.get('prompt') or r.get('text'), r['code']
            assert q.strip() and c.strip() and 1 <= task_id <= 974
            ids.append(task_id)
            for f, value in (('question', q), ('code', c), ('stripped_code', c.strip())):
                fields[f][value].append([part, task_id])
        original = Counter('examples' if k <= 10 else 'test' if k <= 510 else
                           'validation' if k <= 600 else 'train' for k in ids)
        result.append(dict(count=len(ids), first_ids=ids[:5], original=dict(original),
                           order_sha256=digest(json.dumps(ids, separators=(',', ':')).encode())))
    assert len({x['task_id'] for x in data}) == len(items)
    return dict(parts=result, duplicates={key: [g for g in field.values() if len(g) > 1]
                                         for key, field in fields.items()})


def inputs(book):
    inputs = {}
    for name, expected in MBPP.items():
        p = DATA/name
        raw = p.read_bytes()
        assert blob(raw) == expected
        base = (f'https://raw.githubusercontent.com/google-research/google-research/{GREV}/mbpp/'
                if name in ('google-mbpp.jsonl', 'sanitized-mbpp.json') else
                f'https://modelscope.cn/datasets/opencompass/mbpp/resolve/{MREV}/')
        inputs[name] = dict(url=base+name.removeprefix('google-'), bytes=len(raw),
                            blob=expected, sha256=digest(raw))
    clean = rows(DATA/'mbpp_sanitized.jsonl')
    full = rows(DATA/'mbpp.jsonl')
    assert len(clean) == 427 and clean == read(DATA/'sanitized-mbpp.json')
    assert len(full) == 974 and full == rows(DATA/'google-mbpp.jsonl')
    saved = re.findall(r'^(\{.+?^\}|\{.*?\})(?=\n\n)', output(book, 1, 0), re.M | re.S)
    assert [ast.literal_eval(item) for item in saved] == [full[0], clean[0]]
    split = source(book, 3)
    assert "items = json.load(f)" in split and 'if not items and os.path.exists(mbpp_jsonl)' in split
    assert "items = load_jsonl(mbpp_jsonl)" in split and 'random.shuffle(items)' in split
    assert constant(split, 'sanitized_json') == './sanitized-mbpp.json'
    seed = constant(split, 'SEED')
    ratio = constant(split, 'TRAIN_RATIO')
    assert (seed, ratio) == (42, .8)
    # A rename changes the path, not the serialization.
    try:
        read(DATA/'mbpp_sanitized.jsonl')
    except json.JSONDecodeError as exc:
        assert (exc.lineno, exc.colno) == (2, 1)
        caught = dict(error=exc.msg, line=exc.lineno, column=exc.colno)
    else:
        raise AssertionError('Expected multiple top-level objects')
    assert json.loads(json.dumps(clean, ensure_ascii=False)) == clean
    fixed, fallback = [partition(data, seed, ratio) for data in (clean, full)]
    assert [p['count'] for p in fixed['parts']] == [341, 86]
    assert [p['count'] for p in fallback['parts']] == [779, 195]
    assert fixed['parts'][0]['original']['test'] == 206
    assert 'total=427, train=341, val=86' in output(book, 3, 0)
    assert fixed['duplicates']['question'] == [[[0, 71], [0, 141]], [[0, 569], [0, 104]]]
    assert not fixed['duplicates']['code']
    assert [[0, 602], [1, 217]] in fallback['duplicates']['question']
    return dict(downloads=inputs, renamed_only=caught, seed=seed, train_ratio=ratio,
                clean=fixed, raw_fallback=fallback)


def batching(book, n):
    cfg = constant(source(book, 7), 'config')
    assert cfg == dict(train_file='./mbpp_train.jsonl', model_path='./bge-m3',
                       output_dir='./models/bge-m3-finetuned', epochs=10, batch_size=80,
                       query_max_len=512, passage_max_len=512, lr=.0002, accumulation_steps=2,
                       fp16=True, weight_decay=.01, num_workers=2, temperature=.02)
    code = source(book, 5)
    assert code.count('zero_grad(') == 1
    for snippet in ('sim = q_emb @ p_emb.t() / self.temperature', 'labels = torch.arange(sim.size(0)',
                    'if (step + 1) % accumulation == 0:', "loss = out['loss'] / accumulation",
                    "len(dataloader) * cfg['epochs'] // cfg['accumulation_steps']",
                    'avg_loss = total_loss / steps', 'self.scheduler.step()'):
        assert snippet in code
    assert code.index('json.dump(self.history') < code.index("self.history['eval'].append")
    b, k, epochs = cfg['batch_size'], cfg['accumulation_steps'], cfg['epochs']
    sizes = [min(b, n-j) for j in range(0, n, b)]
    pending, windows = [], []
    for epoch in range(1, epochs+1):
        for j, size in enumerate(sizes, 1):
            pending.append([epoch, j, size])
            if j % k == 0:
                windows.append(pending)
                pending = []
    planned = len(sizes)*epochs//k
    assert planned == 25 and len(windows) == 20 and pending == [[10, 5, 21]]
    assert Counter(sum(v[2] for v in group) for group in windows) == {160: 11, 181: 9}
    assert sum(row[2] for g in [*windows, pending] for row in g) == n*epochs
    return dict(config=cfg, microbatch_sizes=sizes, planned=planned, step_calls=len(windows),
                windows=windows, pending=pending, actual_optimizer_updates=None)


def training(book):
    assert 'final_model' in source(book, 9) and 'best_checkpoint' in source(book, 5)
    assert 'baseline from ./models/bge-m3-finetuned/final_model' in output(book, 9, 0)
    assert 'steps: 50, epochs: 10' in output(book, 11, 0)
    curves = []
    for epoch in range(1, 11):
        train = output(book, 7, epoch*4-2)
        val = output(book, 7, epoch*4)
        loss, acc = re.search(rf'Epoch {epoch} finished. avg_loss=([\d.]+), avg_acc=([\d.]+)%', train).groups()
        top, mrr = re.search(rf'Eval after epoch {epoch}: Recall@1=([\d.]+), MRR=([\d.]+)', val).groups()
        hits, = [i for i in range(87) if f'{i/86:.4f}' == top]
        curves.append(dict(epoch=epoch, printed_mean_loss=loss, printed_batch_acc_percent=acc,
                           recall_at_1=top, mrr=mrr, implied_hits=hits))
    assert max(curves, key=lambda r: float(r['mrr']))['epoch'] == 3
    comparison = output(book, 9, 4)
    assert 'baseline: n=86, Recall@1=0.8372, MRR=0.8886' in comparison
    assert 'bge_m3: n=86, Recall@1=0.7791, MRR=0.8380' in comparison
    assert curves[-1]['implied_hits'] == 72 and f'{67/86:.4f}' == '0.7791'
    last_losses, last_accs, steps = [ast.literal_eval(s.split(': ', 1)[1])
                                     for s in output(book, 11, 3).splitlines() if s.strip()]
    for row, loss, acc in zip(curves[-5:], last_losses, last_accs, strict=True):
        assert f'{loss:.4f}' == row['printed_mean_loss'] and f'{100*acc:.2f}' == row['printed_batch_acc_percent']
    sizes = [80, 80, 80, 80, 21]
    average = math.fsum(steps)/len(steps)
    weighted = math.fsum(v*s for v, s in zip(steps, sizes, strict=True))/sum(sizes)
    assert math.isclose(average, last_losses[-1], abs_tol=1e-12)
    assert not math.isclose(average, weighted)
    return dict(values_from_saved_output=curves, last_micro_means=steps, mean_of_means=average,
                sample_weighted_under_assumed_sizes=weighted, comparison_implied_hits=[72, 67],
                mrr_from_print='0.8886', mrr_labels_from_images=dict(directory='0.893', notebook='0.889'))


def heights(raw):
    # These two figures have the same 1389 x 590 canvas. Start below the legend.
    with Image.open(BytesIO(raw)) as im:
        assert im.size == (1389, 590)
        rgb = im.convert('RGB')

    def color(x, y):
        r, g, b = rgb.getpixel((x, y))
        if r < 85 and g > 75 and b > 130:
            return 'blue'
        if r > 195 and 75 < g < 195 and b < 95:
            return 'orange'
        return None

    bars = []
    for name, run in groupby(range(80, 1350), lambda x: color(x, 452)):
        if name is None:
            continue
        coords = list(run)
        assert len(coords) >= 18
        x = (coords[0]+coords[-1])//2
        y = 452
        while y > 1 and color(x, y-1) == name:
            y -= 1
        assert name == ('orange' if len(bars) % 2 else 'blue')
        bars.append(484-y)
    assert len(bars) == 40
    return list(zip(bars[::2], bars[1::2]))


def plots(corpus, books):
    results = []
    for idx, cell, output_idx, row in [(0, 11, 1, 145), (0, 11, 2, 136), (1, 27, 0, 137)]:
        raw = png(books[idx], cell, output_idx)
        directory = (ROOT/'.references'/SELF/corpus.media[row]['path']).read_bytes()
        p, q = picture(raw), picture(directory)
        assert p['size'] == q['size'] and p['encoding'] == 'PNG' and q['encoding'] == 'JPEG'
        results.append(dict(book=idx+1, cell=cell, output=output_idx, directory_row=row, **p))
    test = books[1]
    assert 'final_model' in source(test, 11)
    assert 'all_results["BGE-M3"][0].scores' == source(test, 25).strip()
    scores = ast.literal_eval(output(test, 25, 0))['dev'][0]
    metrics = constant(source(test, 26), 'metrics')
    assert metrics == [f'{key}_at_{n}' for key in ('ndcg', 'map', 'recall', 'precision', 'mrr')
                       for n in (1, 3, 5, 10)]
    assert [test[j]['execution_count'] for j in [26, 27]] == [41, 16]
    assert "label='BGE-M3-Finetuned'" in source(test, 27)
    measured = heights(raw)
    assert measured == heights(directory) and all(before > after for before, after in measured)
    evidence = [dict(metric=m, original_saved=scores[m], plotted_pixels=pair, finetuned_exact=None)
                for m, pair in zip(metrics, measured, strict=True)]
    return dict(notebook_images=results, t2retrieval=evidence)


def temperatures():
    def probabilities(t):
        exps = [math.exp((x-.9)/t) for x in [.9, .8, .5, .2]]
        return [x/math.fsum(exps) for x in exps]
    values = {str(t): probabilities(t) for t in [1, .25, .1]}
    assert values['0.25'][1] > values['1'][1] > values['0.1'][1]
    assert round(math.exp(10), 2) == 22026.47
    return values


def main():
    corpus = Corpus()
    root = 'models/BGE-M3-finetune-embedding-with-valid/'
    books = [json.loads(corpus.document(SELF, root+name))['cells'] for name in
             ('01-train_embedding_with_validation.ipynb', '02-C-MTEB_retrieval_evaluation.ipynb')]
    assert list(map(len, books)) == [12, 29]
    atom = 'models/Atom/03-Atom-7B-Chat 接入langchain搭建知识库助手/'
    assert 'decode(generate_ids[0])' in corpus.document(SELF, atom+'LLM.py').decode('utf-8-sig')
    ui = corpus.document(SELF, atom+'run_gradio.py').decode('utf-8-sig')
    assert 'return_source_documents=True' in ui and 'self.chain({"query": question})["result"]' in ui
    ex = corpus.document(SELF, 'examples/数字生命/readme.md').decode('utf-8-sig')
    assert '1738593252102.png' not in ex
    report = corpus.review(STEM+'.jsonl', COOKBOOK, {1418: 1643})
    assert len(report['images']) == 29 and report['progress']['outside'] == 1902
    data = inputs(books[0])
    report.update(script=digest(Path(__file__).read_bytes()), mbpp=data, training=training(books[0]),
                  batching=batching(books[0], data['clean']['parts'][0]['count']),
                  plots=plots(corpus, books), probabilities=temperatures(),
                  ran_model=False, executed_dataset_code=False, executed_notebook=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['progress']['by_repository'], report['progress']['groups_without_supplement'])
    print(report['training']['sample_weighted_under_assumed_sizes'], report['probabilities'])


if __name__ == '__main__':
    main()
