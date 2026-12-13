"""Check versioned teaching inputs and saved outputs. Do not import any upstream code."""
import ast
from collections import Counter, defaultdict
import json
import math
from pathlib import Path
import re

from systems_media_evidence import (COOKBOOK, ROOT, MAN, Corpus, blob, digest, picture, read,
                                    rows, verified)

SELF = 'datawhalechina/self-llm'
HERE = Path(__file__)
STEM = HERE.stem
OLD_JSON = '84c3486aeee22cd6585c21771924cd538a081295'
BOOKS = '5877a4145103b8a4c57a54b0dac6bf019537aa08'
CHANGE = '42c1bff4334f4c21c33e5791f29e9cdca5d47c61'
PARENT = '1c5790c2f5ccd7c54dcac4d6767f347fd01991e6'
HISTORY = ROOT/'.references/self-historical-20261213'
KEYS = ('instruction', 'input', 'output')
ARGS = ('per_device_train_batch_size', 'gradient_accumulation_steps', 'num_train_epochs', 'logging_steps')
NAMES = ('BaiChuan', 'BlueLM', 'CharacterGLM')
# Notebook cell and saved output positions, zero-based.
LOC = [
    (3, 7, 8, 10, 18, 20, 22, 0),
    (4, 8, 9, 10, 18, 20, 22, 1),
    (5, 14, 15, 16, 25, 28, 32, 0),
]


def signature(r):
    assert set(r) == set(KEYS) and all(isinstance(r[k], str) for k in KEYS)
    return tuple(r[k] for k in KEYS)


def datasets(c):
    version = c.media[150]['commit']
    fingerprints = []

    def load(rev, extension, oid):
        path = 'dataset/huanhuan.'+extension
        if rev == version:
            raw = verified(c.documents[SELF, path])
        else:
            raw = (HISTORY/rev/SELF/path).read_bytes()
        assert blob(raw) == oid
        records = json.loads(raw) if extension == 'json' else [
            json.loads(line) for line in raw.splitlines() if line.strip()]
        assert len(records) == 3729
        fingerprints.append(dict(revision=rev, path=path, blob=oid, sha256=digest(raw),
                                 lengths=[sum(len(r[k]) for r in records) for k in KEYS],
                                 distinct=[len({r[k] for r in records}) for k in KEYS]))
        return list(map(signature, records))

    old = load(OLD_JSON, 'json', '693c2525698149c6a5288c71642627eff98c01c8')
    old_lines = load(BOOKS, 'jsonl', '2240c62a48f76d0f8561c6b77f215e144afc320c')
    new = load(version, 'json', '58260d5bc56ff134090f1b011f319017d0d64a46')
    assert new == load(version, 'jsonl', '596b9d48ce683c0d1f75010b8e7c31ba461d0816')
    assert len({a for a, b, y in old_lines}) == 1 and len(old_lines[0][0]) == 291
    assert [(b, '', y) for _, b, y in old_lines] == old
    assert Counter(old) == Counter(new) and all(a != b for a, b in zip(old, new, strict=True))
    sample = json.loads(c.document(SELF, 'dataset/huanhuan-100.json'))
    assert list(map(signature, sample)) == new[:100]
    questions = defaultdict(Counter)
    for question, extra, answer in new:
        assert not extra
        questions[question][answer] += 1
    assert len(questions) == 3491 and len(set(new)) == 3617
    multiple = sum(len(g) > 1 for g in questions.values())
    same = sum(len(g) == 1 and sum(g.values()) > 1 for g in questions.values())
    assert (multiple, same) == (50, 2)
    return (dict(files=fingerprints, keys=KEYS, change=CHANGE, parent=PARENT,
                 same_position_count=0, distinct_triples=len(set(new)), unique_questions=len(questions),
                 repeated_question_multiple_outputs=multiple, repeated_question_same_output=same,
                 current_short_matches_first=100, historical_match_by_blob=[OLD_JSON, BOOKS, PARENT]),
            old, new)


def source(book, j):
    return ''.join(book[j]['source'])


def output(book, j, k=0, mime='text/plain'):
    out = book[j]['outputs'][k]
    return ''.join(out.get('text', out.get('data', {}).get(mime, [])))


def config(text):
    # Read only literal values from the TrainingArguments call, including inside Markdown.
    portion = re.search(r'(?ms)^args\s*=\s*TrainingArguments\(.*?^\)', text)[0]
    call = ast.parse(portion).body[0].value
    settings = {kw.arg: ast.literal_eval(kw.value) for kw in call.keywords
                if kw.arg in (*ARGS, 'output_dir', 'save_steps')}
    assert all(k in settings for k in ARGS)
    return settings


def lesson(c, idx, old, new):
    name = NAMES[idx]
    files = [path for repo, path in c.documents if repo == SELF and
             path.startswith(f'models/{name}/04-') and path.endswith(('.py', '.md', '.ipynb'))]
    versions = {}
    for path in files:
        raw = c.document(SELF, path)
        if path.endswith('.ipynb'):
            book = json.loads(raw)['cells']
        else:
            versions[path.rsplit('.', 1)[1]] = config(raw.decode('utf-8-sig'))
    head, ds, prompt, label, trainable, args, train, position = LOC[idx]
    assert 'pd.read_json(' in source(book, head-1) and 'ds[:3]' in source(book, head)
    saved = ast.literal_eval(output(book, head))
    triples = list(zip(*(saved[k] for k in KEYS), strict=True))
    assert triples == old[:3]
    where = [[i for i, record in enumerate(new) if record == t] for t in triples]
    assert where == [[1234], [2426], [2086]]
    shown = ast.literal_eval(output(book, prompt))
    row = 0 if idx == 0 else 1
    assert triples[row][0] in shown and triples[row][2] in shown
    target = ast.literal_eval(output(book, label))
    assert triples[1][2] in target and triples[1][0] not in target
    n = int(re.search(r'num_rows: (\d+)', output(book, ds, 1))[1])
    assert n == len(old)
    active, total, percent = re.search(r'trainable params: ([\d,]+) \|\| all params: ([\d,]+) \|\| trainable%: ([\d.]+)',
                                       output(book, trainable)).groups()
    active, total = int(active.replace(',', '')), int(total.replace(',', ''))
    assert math.isclose(100*active/total, float(percent), rel_tol=1e-10)
    versions['ipynb'] = config(source(book, args))
    batch, accum, epochs, interval = [versions['ipynb'][k] for k in ARGS]
    html = output(book, train, position, 'text/html')
    assert re.findall(r'<th>(.*?)</th>', html) == ['Step', 'Training Loss']
    cells = re.findall(r'<td>([\d.]+)</td>', html)
    pairs = [(int(k), v) for k, v in zip(cells[::2], cells[1::2], strict=True)]
    result = output(book, train, position+1)
    steps = int(re.search(r'global_step=(\d+)', result)[1])
    summary = ast.literal_eval(re.search(r'metrics=(\{.*?\})\)', result)[1])
    assert float(re.search(r'training_loss=([\d.]+)', result)[1]) == summary['train_loss']
    assert f"value='{steps}' max='{steps}'" in html
    assert [k for k, value in pairs] == list(range(interval, steps+1, interval))
    assert all(math.isfinite(float(v)) and float(v) >= 0 for _, v in pairs)
    batches = math.ceil(n/batch)
    assert batches//accum*epochs == steps
    assert f"{steps/summary['train_runtime']:.3f}" == f"{summary['train_steps_per_second']:.3f}"
    if idx == 0:
        visible = ('1.657900 1.804100 1.755200 1.693800 1.632600 1.627600 1.580600 1.656600 '
                   '1.738800 1.683800 1.712100 1.662600 1.744000 1.784600 1.709400')
        assert pairs[-15:] == list(zip(range(790, 931, 10), visible.split(), strict=True))
        assert float(summary['train_loss']) == 2.322160057755499
        assert pairs[-1] != (930, '1.492900')  # The other crop, media row 162.
        assert [book[j]['execution_count'] for j in (22, 23, 24, 25, 26)] == [21, 22, 5, 13, 12]
        assert 'checkpoint-1100' in source(book, 24) and 'Baichuan5/' in source(book, 24)
        assert 'max_new_tokens=100' in source(book, 23)
        assert 'max_length = 512' in source(book, 25)
        assert '2048' in output(book, 25) and 'will take precedence' in output(book, 25)
    return dict(model=name, cells=len(book), preview_current_indices=where, decoded_row=row, label_row=1,
                trainable=active, total=total, reported_percent=percent, settings=versions,
                microbatches_if_single_worker=batches, remainder_per_epoch=batches % accum,
                last_batch=n-(batches-1)*batch, logged_count=len(pairs), first=pairs[0], last=pairs[-1],
                loss_table_sha256=digest(json.dumps(pairs, separators=(',', ':')).encode()),
                global_step=steps, saved_epoch=summary['epoch'], reported_loss=summary['train_loss'])


def main():
    c = Corpus()
    snapshots, old, new = datasets(c)
    lessons = [lesson(c, i, old, new) for i in range(3)]
    assert [x['logged_count'] for x in lessons] == [93, 69, 23]
    assert [x['global_step'] for x in lessons] == [932, 699, 466]
    # References with external image URLs do not establish local file identity.
    for name in NAMES:
        for repo, path in c.documents:
            if repo == SELF and path.startswith(f'models/{name}/') and path.endswith('.md'):
                c.document(SELF, path)
    report = c.review(STEM+'.jsonl', COOKBOOK+['self-atom-bge-20261213.jsonl'])
    assert len(report['images']) == 32 and report['progress']['outside'] == 1870
    missing = [r['row'] for im in report['images'] for r in im['locations'] if not r['refs']]
    assert missing == [156, 157, 158, 159, 162, 177, 178, 179, 180, 182, 183, 184]
    partial = []
    for i in (151, 152):
        r = c.media[i]
        assert r['reading_status'] == 'partial'
        partial.append(dict(row=i, status='partial', **picture(verified(r))))
    def text(name, number):
        path, = [path for repo, path in c.documents if repo == SELF and path.startswith(
            f'models/{name}/{number:02d}-') and path.endswith('.md')]
        return c.document(SELF, path).decode('utf-8-sig')
    assert 'max_new_tokens=max_length' in text('BaiChuan', 2)
    assert 'outputs[0][input_tensor.shape[1]:]' in text('BaiChuan', 2)
    assert 'Baichuan3/checkpoint-600' in text('BaiChuan', 4)
    assert all('decode(outputs.cpu()[0]' in text('BlueLM', n) for n in [1, 2])
    web = text('BlueLM', 3)
    assert 'st.chat_message("assistant").write(msg[1])' in web
    assert 'res += f"[|Human|]:{query}[|AI|]:{response}</s>"' in web
    assert web.index('def end(self)') < web.index('self.response = text')
    assert 'return response.json()[\'response\']' in text('CharacterGLM', 2)
    report.update(script=digest(HERE.read_bytes()), data=snapshots, unlocated=missing,
                  previous_partial=partial, lessons=lessons, ran_notebooks=False, trained=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(report, ensure_ascii=False, indent=2)+'\n').encode())
    print(report['progress']['by_repository'], report['progress']['groups_without_supplement'])
    print([x['global_step'] for x in lessons], sum(x['logged_count'] for x in lessons), len(report['sources']))


if __name__ == '__main__':
    main()
