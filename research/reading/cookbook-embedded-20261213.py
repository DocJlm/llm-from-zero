"""Cross-reference saved images and run small offline checks without evaluating upstream code."""
import ast
import base64
from collections import Counter
from hashlib import sha256
from html.parser import HTMLParser
from io import BytesIO
import inspect
import json
import math
from pathlib import Path
import re
from urllib.parse import unquote

from PIL import Image
from cookbook_media import CACHE, COMMIT, D, REPO, TABLE, blob, read, rows, sha, source

STEM = Path(__file__).stem
MAN = D.parent/'manifests'
LEDGER = D/(STEM+'.jsonl')
PRIOR = {k: MAN/f'cookbook-{k}-20261213.json' for k in ('retrieval', 'finetuning', 'figures')}


class Pictures(HTMLParser):
    def __init__(self):
        super().__init__()
        self.urls = []

    def handle_starttag(self, tag, attrs):
        if tag == 'img':
            self.urls.append(dict(attrs)['src'])


def info(raw, **loc):
    with Image.open(BytesIO(raw)) as im:
        im.load()
        assert getattr(im, 'n_frames', 1) == 1
        return dict(**loc, size=list(im.size), encoding=im.format, bytes=len(raw),
                    sha256=sha256(raw).hexdigest(), rgba=sha256(im.convert('RGBA').tobytes()).hexdigest())


def parse_images():
    books, sources, attachments, png, embedded, links, icons = {}, [], [], [], [], [], []
    tree = read(MAN/'datawhalechina--llm-cookbook.json')
    assert tree['commit'] == COMMIT and tree['tree_complete']
    original = {r['path']: r for r in tree['files'] if r['path'].endswith('.ipynb')}
    for r in rows(D/'systems-corpus-coverage-audit.jsonl'):
        path = r['path']
        if r['repository'] != REPO or path not in original:
            continue
        p = CACHE/path
        assert blob(p) == original[path]['blob_sha'] == r['blob_sha']
        assert r['commit'] == COMMIT and sha(p) == r['sha256']
        prior = rows(D/r['ledger'])[r['ledger_line']-1]
        assert prior['path'] == path and prior['commit'] == COMMIT
        cells = books[path] = read(p)['cells']
        sources.append(dict(path=path, sha256=sha(p), cells=len(cells), status=r['reading_status'],
                            ledger=r['ledger'], line=r['ledger_line']))
        for j, cell in enumerate(cells):
            for key, item in cell.get('attachments', {}).items():
                for mime, value in item.items():
                    if mime.startswith('image/'):
                        assert 'attachment:'+key in unquote(source(cell))
                        raw = base64.b64decode(''.join(value))
                        attachments.append(info(raw, path=path, cell=j, key=key, kind='attachment'))
            for oi, output in enumerate(cell.get('outputs', [])):
                loc = dict(path=path, cell=j, output=oi)
                for mime, value in output.get('data', {}).items():
                    if mime.startswith('image/'):
                        assert mime == 'image/png'
                        png.append(info(base64.b64decode(''.join(value)), **loc))
                    elif mime == 'text/html':
                        parser = Pictures()
                        parser.feed(''.join(value))
                        parser.close()
                        for url in parser.urls:
                            if url.startswith('data:image/png;base64,'):
                                raw = base64.b64decode(url.split(',', 1)[1], validate=True)
                                embedded.append(info(raw, **loc, kind='html-output'))
                            else:
                                assert url == 'https://free-images.com/sm/9596/dog_animal_greyhound_983023.jpg'
                                links.append(dict(**loc, url=url, visual_check=False))
                    elif mime == 'application/javascript':
                        for data in re.findall(r'data:image/svg\+xml;base64,([A-Za-z0-9/+=]+)', ''.join(value)):
                            raw = base64.b64decode(data, validate=True)
                            assert b'<circle ' in raw and b'<animateTransform ' in raw and b'type="rotate"' in raw
                            icons.append(dict(**loc, bytes=len(raw), sha256=sha256(raw).hexdigest()))
    assert set(books) == set(original) and len(books) == 73 and sum(map(len, books.values())) == 3481
    assert list(map(len, (attachments, png, embedded, links, icons))) == [83, 9, 1, 1, 2]
    assert icons[0]['sha256'] == icons[1]['sha256']
    return books, sources, attachments+embedded, png, links, icons


def join_ledgers(images, png):
    prior = {k: read(p) for k, p in PRIOR.items()}
    for d in prior.values():
        assert d.get('revision', d.get('commit')) == COMMIT
    retrieval = prior['retrieval']
    records = {r['sha256']: r for r in retrieval['outputs']}
    assert len(records) == 9 and set(records) == {r['sha256'] for r in png}
    for img in png:
        old = records[img['sha256']]
        assert old['chapter'] == int(Path(img['path']).name[0])
        assert all(img[k] == old[k] for k in ('cell', 'output', 'size'))
    current = rows(LEDGER)
    notes = {r['slot']: r for r in current}
    assert len(notes) == len(current) == 54
    table = rows(TABLE)
    refs = {}
    for r in retrieval['attachments']:
        p = CACHE/table[r['match']-1]['path']
        assert blob(p) == table[r['match']-1]['blob_sha']
        refs[sha(p)] = dict(ledger='retrieval', row=r['match'], cell=r['cell'], key=r['filename'])
    for r in prior['finetuning']['inventory']['attachments']:
        refs[r['sha256']] = dict(ledger='finetuning', cell=r['cell'])
    for r in prior['figures']['attachment_matches']:
        refs[r['sha256']] = dict(ledger='figures', row=r['row'], path=r['path'],
                                  cell=r['cell'], key=r['key'], same_bytes=r['same_bytes'])
    assert len(refs) == 30
    for i, img in enumerate(images, 1):
        img['slot'] = i
        if i in notes:
            assert notes[i]['note'] and all(notes[i][k] == img[k] for k in ('path', 'cell', 'kind', 'sha256'))
            img['ledger'] = 'embedded'
        else:
            ref = refs.pop(img['sha256'])
            assert all(img[k] == ref[k] for k in ('cell', 'path', 'key') if k in ref)
            img.update(ref)
    assert not refs and len(set(r['sha256'] for r in images)) == 82
    for i, j in [(5, 4), (64, 57)]:
        assert images[i-1]['sha256'] == images[j-1]['sha256']
        images[i-1]['duplicate_of'] = j
    return Counter(r['ledger'] for r in images)


def named(tree, name):
    one, = [node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef) and node.name == name]
    return one


def call(tree, name):
    one, = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and (getattr(node.func, 'attr', '') == name or getattr(node.func, 'id', '') == name)]
    return one


def gradio(cells, html):
    nodes = {j: ast.parse(source(cells[j])) for j in (12, 14, 16, 19, 24, 29, 33)}
    remote = named(nodes[12], 'get_completion')
    local = named(nodes[14], 'get_completion')
    assert ast.literal_eval(remote.args.defaults[0]) is None
    branch = remote.body[2]
    assert ast.unparse(branch.test) == 'parameters is not None' and not branch.orelse
    assert [n.lineno for n in ast.walk(remote) if isinstance(n, ast.Name)
            and n.id == 'response' and isinstance(n.ctx, ast.Store)] == [branch.body[-1].lineno]
    assert 'response.content' in ast.unparse(remote.body[-1])
    assert ast.unparse(local.body[-1]) == 'return pipeline(prompt).images[0]'
    assert len(call(nodes[16], 'get_completion').args) == len(call(nodes[19], 'get_completion').args) == 1
    assert call(nodes[19], 'b64decode')
    generator = named(nodes[24], 'generate')
    fields = [a.arg for a in generator.args.args]
    assert fields == ['prompt', 'negative_prompt', 'steps', 'guidance', 'width', 'height']
    for j in (29, 33):
        bind = call(nodes[j], 'click')
        inputs, = [k.value for k in bind.keywords if k.arg == 'inputs']
        assert [v.id for v in inputs.elts] == fields
    forwarded = call(generator, 'get_completion')
    assert [arg.id for arg in forwarded.args] == ['prompt', 'params']
    assert [a.arg for a in local.args.args] == ['prompt'] and not local.args.vararg
    # Only test a local one-argument stand-in and Python's standard decoder.
    def single(prompt):
        return Image.new('RGB', (1, 1))
    failures = []
    for test in (lambda: inspect.signature(single).bind('test', {}), lambda: base64.b64decode(single('test'))):
        try:
            test()
        except TypeError:
            failures.append('TypeError')
    assert len(failures) == 2
    counts = [cells[j]['execution_count'] for j in nodes]
    assert counts == [3, None, 4, None, None, None, None]
    assert html['cell'] == 16 and html['size'] == [512, 512]
    return dict(cells=list(nodes), counts=counts, fields=fields, forwarded_args=2, local_args=1,
                offline_stand_in_errors=failures)

def diffusion(train, test):
    path = Path(next(p for p in rows(D/'systems-batch15-cookbook10.jsonl')
                     if p['path'].endswith('/utilities.py'))['path'])
    util = CACHE/path
    original = next(r for r in read(MAN/'datawhalechina--llm-cookbook.json')['files']
                    if r['path'] == path.as_posix())
    assert blob(util) == original['blob_sha']
    code = util.read_text('utf-8-sig').splitlines()
    assert '(1 - ab_t[t, None, None, None]) * noise' in code[434]
    assert 'range(timesteps, 0, -1)' in code[450] and 'timesteps // n' in code[493]
    assert 'range(timesteps, 0, -step_size)' in code[494] and 'i - step_size' in code[502]
    classes = ['hero', 'non-hero', 'food', 'spell', 'side-facing']
    assert ','.join(classes) in code[512]
    def config(cells):
        params = call(ast.parse(source(cells[7])), 'SimpleNamespace')
        return {k.arg: ast.literal_eval(k.value) for k in params.keywords}
    a, b = config(train), config(test)
    assert all(a[k] == b[k] for k in ('num_samples', 'timesteps', 'beta1', 'beta2', 'height'))
    assert a['n_epoch'] == 32 and b['num_samples'] == 30 and b['timesteps'] == 500 and b['ddim_n'] == 25
    assert 'F.mse_loss(pred_noise, noise)' in source(train[14])
    assert 'samples.split(1)' in source(train[14]) and 'ep%4==0' in source(train[14])
    labels = ast.literal_eval(call(ast.parse(source(test[14])), 'tensor').args[0])
    assert labels == [i//6 for i in range(30)]
    assert ast.literal_eval(call(ast.parse(source(train[13])), 'tensor').args[0]) == labels
    assert 'to_classes(ctx_vector)' in source(test[22])
    # Visible row numbers and class labels transcribed from four screenshots.
    ranges = {66: (1, [0]*6+[1]), 67: (24, [3]+[4]*6), 68: (8, [1]*5+[2]*2), 69: (15, [2]*4+[3]*3)}
    seen = {}
    for slot, (start, ys) in ranges.items():
        for i, y in enumerate(ys, start):
            assert i not in seen and labels[i-1] == y
            seen[i] = dict(slot=slot, condition=classes[y])
    missing = sorted(set(range(1, 31))-seen.keys())
    assert missing == [22, 23]
    for j, count in [(17, 500), (18, 25)]:
        assert any(f'0/{count}' in ''.join(o.get('data', {}).get('text/plain', []))
                   for o in test[j]['outputs'])
    def schedule(n):
        step = b['timesteps']//n
        steps = list(range(b['timesteps'], 0, -step))
        return [step, len(steps), steps[-1]-step]
    assert schedule(25) == [20, 25, 0] and schedule(24) == [20, 25, 0]
    assert schedule(30) == [16, 32, -12]
    # A scalar counterexample, independent of any checkpoint, using a chosen cumulative alpha.
    ab, clean, eps = .75, 0., 1.
    expected = math.sqrt(ab)*clean+math.sqrt(1-ab)*eps
    printed = math.sqrt(ab)*clean+(1-ab)*eps
    assert expected == .5 and printed == .25
    return dict(utilities_sha256=sha(util), configs=[a, b], visible=seen, missing=missing,
                schedules={n: schedule(n) for n in (25, 24, 30)},
                probe=dict(alpha_bar=ab, x0=clean, epsilon=eps, reference=expected, example=printed))


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    books, sources, images, png, links, icons = parse_images()
    counts = join_ledgers(images, png)
    def get(i):
        return books[images[i-1]['path']]
    assert 9+90*2+401*3 == 1392 and 23-20+6 == 9 and 16//2//2 == 4
    assert 2*(16-4-3) == 18 and (200-93-39+6, 200-93-39-6) == (74, 62)
    result = dict(repository=REPO, revision=COMMIT, script=sha(Path(__file__)), notes=sha(LEDGER),
                  prior={k: sha(p) for k, p in PRIOR.items()}, notebooks=sources,
                  by_ledger=counts, images=images, png_outputs=png, external_html=links,
                  js_icon_source_only=icons, interface=gradio(get(34), images[83]),
                  diffusion=diffusion(get(55), get(65)), ran_notebook=False, model_inference=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(books), counts, len(png), result['interface'], result['diffusion']['missing'])


if __name__ == '__main__':
    main()
