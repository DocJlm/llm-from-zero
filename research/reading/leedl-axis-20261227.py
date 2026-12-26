"""Compare notebook sources, exercise boundaries and stored results without executing them."""
import ast
from base64 import b64decode
from hashlib import sha1, sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve()
ROOT = HERE.parents[2]
REF = ROOT/'.references'
OUT = ROOT/'research/manifests'
COURSE = '1BcYS4bAInDCTo4Ilsc6w4o_SEoFTuHSO'
DW = 'Homework/HW10_AdversarialAttack/HW10-AdversarialAttack.ipynb'
COPIES = {
    'syllabus': ('Fafa-DL/Lhy_Machine_Learning', '20cc56196c89a4171c6f003a9cffcd162055893a',
        '2022 ML/README.md', '2ed8a7976d91920376c6dcf3bed612ce12e6ef45'),
    'list': ('GarlicWang/ML_2022_Spring', 'b22172c63c75d36ab941d6d1ef6f4d0af146a8dd',
        'README.md', 'c324407f2f1febf626a6123c723428a51eacf2f8'),
    'export': ('kodmas/NTU_ML2022', 'dcddbd084f7d3dc73c8d5f9d442c26761bb23f07',
        'HW10/ml2022_hw10.py', '2858568b1130b8035f6852d5e8352651eefd147e'),
    'fafa': ('Fafa-DL/Lhy_Machine_Learning', '20cc56196c89a4171c6f003a9cffcd162055893a',
        '2022 ML/10 Attack/ML2022_hw10.ipynb', '586314c4e1d3702ef689d30703ec9453e40ed023'),
    'template': ('yaoweizhang/LHY2022-SPRING', 'ebf0ec8ba17ef7193b2bebe25d677fc843b9d249',
        'Hw10/ML2022_hw10.ipynb', 'fcc930156bf89511ae932cadafe286278b698696'),
    'garlic': ('GarlicWang/ML_2022_Spring', 'b22172c63c75d36ab941d6d1ef6f4d0af146a8dd',
        'src/HW10.ipynb', 'f8ae2e5f72c3249e06d7fae1e314696bbf704e51'),
}


def digest(data):
    return sha256(data).hexdigest()


def identify(raw, repo, commit, path, oid):
    actual = sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
    assert actual == oid, path
    lines = [i for i, line in enumerate(raw.decode().splitlines(), 1) if COURSE in line]
    return dict(repo=repo, commit=commit, path=path, blob=actual, bytes=len(raw),
                sha256=digest(raw), idAt=lines)


def sources():
    manifest = json.loads((OUT/'datawhalechina--leedl-tutorial.json').read_bytes())
    repo = manifest['repository']
    key = manifest['commit']
    assert key == '42006a081f7bd9b977bd830cc6baa9c83b1dfa07'
    meta, = [r for r in manifest['files'] if r['path'] == DW]
    raw = (REF/repo/DW).read_bytes()
    assert (len(raw), digest(raw)) == (meta['bytes'], meta['sha256'])
    content = {'fixed': raw}
    records = {'fixed': identify(raw, repo, key, DW, meta['blob_sha'])}
    for k, loc in COPIES.items():
        b = (REF/'leedl-course-copies-20261227'/(k+'.source')).read_bytes()
        records[k] = identify(b, *loc)
        content[k] = b
    assert {k: v['idAt'] for k, v in records.items() if v['idAt']} == {
        'syllabus': [97], 'list': [60], 'export': [7]}
    return content, records


def inspect(cells):
    errors, pictures, count, sequence = [], [], 0, []
    for i, c in enumerate(cells):
        if c['cell_type'] != 'code':
            assert c['cell_type'] == 'markdown'
            continue
        count += 1
        sequence.append([i, c.get('execution_count')])
        try:
            ast.parse(''.join(c['source']))
        except SyntaxError as e:
            errors.append([i, type(e).__name__, e.lineno])
        for j, out in enumerate(c.get('outputs', [])):
            data = out.get('data', {}).get('image/png')
            if data:
                png = b64decode(''.join(data))
                assert png.startswith(b'\x89PNG\r\n\x1a\n')
                pictures.append([i, j, digest(png)])
    return dict(total=len(cells), code=count, parseOnly=errors, executions=sequence, png=pictures)


def jpeg_steps(src):
    tree = ast.parse(src)
    return dict(assign=sorted(n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name)
                              and n.id == 'compressed_x' and isinstance(n.ctx, ast.Store)),
                read=sorted(n.lineno for n in ast.walk(tree) if isinstance(n, ast.Name)
                            and n.id == 'compressed_x' and isinstance(n.ctx, ast.Load)),
                keywords=sorted([n.lineno, n.arg] for n in ast.walk(tree)
                                if isinstance(n, ast.keyword) and n.arg in ('image', 'images')))


def inspect_all():
    content, records = sources()
    cells = {k: json.loads(b)['cells'] for k, b in content.items() if records[k]['path'].endswith('.ipynb')}
    stats = {k: inspect(v) for k, v in cells.items()}
    assert [(k, s['total'], s['code']) for k, s in stats.items()] == [
        ('fixed', 34, 19), ('fafa', 33, 17), ('template', 33, 17), ('garlic', 37, 20)]
    text = {k: [''.join(c['source']) for c in cc] for k, cc in cells.items()}
    assert [i for i, (a, b) in enumerate(zip(text['fafa'], text['template'], strict=True))
            if a != b] == [24, 30, 32]
    assert stats['fafa']['png'] == stats['template']['png'] and len(stats['fafa']['png']) == 3
    assert not set(p[2] for p in stats['fixed']['png']) & set(p[2] for p in stats['fafa']['png'])
    assert not any(text['fixed'][32:])
    aligned = []
    for i in range(32):
        j = i if i < 25 else i+1
        assert cells['fixed'][i]['cell_type'] == cells['fafa'][j]['cell_type']
        if text['fixed'][i] == text['fafa'][j]:
            aligned.append([i, j])
    assert [a for a, b in aligned] == [3, 8, 17, 19, 22, 25, 26]
    assert text['fixed'][29].splitlines() == text['fafa'][30].splitlines()
    last = {'fixed': 31, 'template': 32, 'fafa': 32, 'garlic': 36}
    uses = {k: jpeg_steps(text[k][i]) for k, i in last.items()}
    assert uses['fixed']['assign'] == [6, 21] and uses['fixed']['keywords'] == [[21, 'images']]
    assert uses['template']['assign'] == [] and uses['fafa']['assign'] == [6]
    assert uses['garlic']['keywords'] == [[11, 'images']]
    assert 'aug(image=x)' in content['export'].decode().splitlines()[390]
    before, warning, after = cells['fixed'][31]['outputs']
    assert before['output_type'] == after['output_type'] == 'display_data'
    message = ''.join(warning['text'])
    assert warning['name'] == 'stderr' and all(v in message for v in (
        'SuspiciousMultiImageShapeWarning', '(32, 32, 3)', '(N, H, W)', '(H, W, C)'))
    return dict(script=digest(HERE.read_bytes()), course=COURSE, inputs=records, notebooks=stats,
                changedBetweenCopies=[24, 30, 32], equalFixedAndFafa=aligned, jpegCells=last,
                uses=uses, warningSha256=digest(message.encode()), executedUpstream=False)


if __name__ == '__main__':
    result = inspect_all()
    path = OUT/(HERE.stem+'.json')
    if path.exists():
        assert json.loads(path.read_bytes()) == result
    else:
        with path.open('x', encoding='utf8', newline='\n') as h:
            json.dump(result, h, indent=2)
            h.write('\n')
    print(result['uses'])
