"""Reconcile both saved tables, their display, and the evaluated population.
No notebook execution. Read the upstream snapshot through the fixed tree.
"""
import ast
import csv
from hashlib import sha1, sha256
import json
from pathlib import Path
import argparse

ROOT = Path(__file__).resolve().parents[2]
HERE = Path(__file__).resolve()
MANIFEST = ROOT / 'research/manifests' / (HERE.stem + '.json')
REPO = 'datawhalechina/llm-universe'
PIN = '77beb748047e8a0d8ff708716606a8e0b132dc45'
FOLDER = 'notebook/C7 高级 RAG 技巧/2. 数据处理/'
METHOD, LENGTH, LESSON, TABLE_A, TABLE_B = ["附分块方法评估.ipynb","附分块长度评估.ipynb","2.分块优化.ipynb","chunk_mode_recall.csv","chunksize_recall.csv"]


def source(cells, number):
    return ''.join(cells[number-1]['source'])


def kwargs(cells, number, function):
    matches = [e for e in ast.walk(ast.parse(source(cells, number))) if isinstance(e, ast.Call)
               and ast.unparse(e.func) == function]
    obj, = matches
    return {a.arg: ast.unparse(a.value) for a in obj.keywords}


def collect(snapshots):
    tree = json.loads((ROOT / 'research/manifests/datawhalechina--llm-universe.json').read_bytes())
    assert (tree['repository'], tree['commit']) == (REPO, PIN)
    index = {x['path']: x for x in tree['files']}
    files = {}

    def get(name):
        path = FOLDER + name if name != 'requirements.txt' else FOLDER.rsplit('/', 2)[0] + '/' + name
        candidates = [folder / path for folder in snapshots if (folder / path).is_file()]
        if not candidates:
            raise FileNotFoundError(path)
        data = candidates[0].read_bytes()
        assert all(candidate.read_bytes() == data for candidate in candidates[1:])
        entry = index[path]
        assert len(data) == entry['bytes']
        assert sha1(f'blob {len(data)}\0'.encode() + data).hexdigest() == entry['blob_sha']
        digest = sha256(data).hexdigest()
        assert entry.get('sha256', digest) == digest
        files[name] = dict(path=path, blob_sha=entry['blob_sha'], bytes=len(data), sha256=digest)
        return data.decode('utf-8-sig')

    method, length, lesson = [json.loads(get(n))['cells'] for n in [METHOD, LENGTH, LESSON]]
    for cells in [method, length]:
        assert len(cells) == 10 and [c['execution_count'] for c in cells] == list(range(1, 11))
    pairs = [(1, 1), (2, 2), (3, 3), (4, 5), (5, 6), (6, 7)]
    assert all(source(method, i) == source(length, j) for i, j in pairs)
    assert "QaPairs.from_json('train_dataset.json')" in source(method, 4)
    scoring = source(method, 6)
    assert all(x in scoring for x in ("len(qa_pair['query']) > 10", "qa_pair['page_num'] in page_nums", "return i/j"))
    method_split = kwargs(method, 8, 'RecursiveCharacterTextSplitter')
    length_split = kwargs(length, 8, 'RecursiveCharacterTextSplitter')
    assert method_split == {**length_split, 'chunk_size': '200'}
    assert length_split == {'chunk_size': 'chunk_size', 'chunk_overlap': '50', 'separators': "['。', '，', '']"}
    assert 'evaluate_chunk(i) for i in [200, 300, 400, 500]' in source(length, 9)
    for cells, i in [(method, 7), (method, 8), (method, 9), (length, 8)]:
        assert kwargs(cells, i, 'Chroma.from_documents') == {'documents': 'split_docs', 'embedding': 'embedding'}
    requirements = get('requirements.txt').splitlines()
    pins = [k for k in requirements if k.startswith(('chromadb==', 'langchain==', 'langchain-community==', 'langchain-core=='))]
    assert pins.count('chromadb==0.4.14') == 2
    helper = get('generate_qa_pairs.py')
    assert 'self.qa_pairs = qa_pairs' in helper and 'data = json.load(f)' in helper
    entries = json.loads(get('train_dataset.json'))
    eligible = [x for x in entries if len(x['query']) > 10]
    n = len(eligible)
    assert (len(entries), n, sum(not x['query'] for x in entries)) == (119, 110, 9)
    assert len({x['page_num'] for x in eligible}) == len({x['query'] for x in eligible}) == n
    for cells, i in [(method, 5), (length, 6)]:
        text = ''.join(''.join(x.get('text', '')) for x in cells[i-1]['outputs'])
        assert '119/119' in text and str(n/len(entries)) in text
    printed = [line.strip('|').split('|')[1:] for line in source(lesson, 31).splitlines()
               if line.startswith('|') and '|0.' in line]
    assert len(printed) == 7
    tables = {}
    for name, headers, labels in [
        (TABLE_A, printed[4:], ['fixed_chunk', 'recursive_chunk', 'semantic_recursive_chunk']),
        (TABLE_B, printed[:4], ['chunk_200', 'chunk_300', 'chunk_400', 'chunk_500'])
    ]:
        rows = list(csv.reader(get(name).splitlines()))
        assert rows[0] == ['', 'top_1', 'top_3', 'top_5', 'top_10']
        assert [row[0] for row in rows[1:]] == labels
        results = {}
        for row, formatted in zip(rows[1:], headers, strict=True):
            values = list(map(float, row[1:]))
            counts = [round(x*n) for x in values]
            assert len(counts) == 4 and [x/n for x in counts] == values
            assert [f'{x:.2f}' for x in values] == formatted
            results[row[0]] = counts
        tables[name] = results
    a, b = tables[TABLE_A]['recursive_chunk'], tables[TABLE_B]['chunk_200']
    bounds = []
    for k, left, right in zip([1,3,5,10], a, b, strict=True):
        low, high = max(0, left + right - n), min(left, right)
        feasible = [i for i in range(n+1) if min(i, left-i, right-i, n-left-right+i) >= 0]
        assert feasible == list(range(low, high+1))
        bounds.append(dict(k=k, method=left, length=right, both=[low, high],
                           different=[left+right-2*high, left+right-2*low]))
    return dict(repository=REPO, commit=PIN, files=files, same_cells=pairs, pins=pins,
                rows=len(entries), eligible=n, dropped_empty=len(entries)-n, counts=tables,
                same_settings=bounds, method='arithmetic from aggregates, no individual rankings or model run')


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('snapshot', nargs='*', type=Path, help='one or more roots of the same pinned repository')
    parser.add_argument('--write', action='store_true')
    args = parser.parse_args()
    result = collect(args.snapshot or [ROOT / '.references' / REPO])
    expected = (json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + '\n').encode()
    if args.write:
        with MANIFEST.open('xb') as file:
            file.write(expected)
    assert MANIFEST.read_bytes() == expected
    print(result['same_settings'])
