"""Check the four supplements against the original tree. No Notebook execution."""
import base64
from collections import defaultdict
from decimal import Decimal
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import posixpath
import re
from urllib.parse import unquote

from PIL import Image
from cookbook_media import (CACHE, COMMIT, D, MAP, REPO, TABLE, blob, locate,
                            progress, read, rows, sha, source)

STEM = Path(__file__).stem
MAN = D.parent/'manifests'
NOTES = [f'cookbook-{name}-20261213.jsonl' for name in
         ('semantic', 'retrieval', 'finetuning', 'figures')]


def image_info(raw):
    with Image.open(BytesIO(raw)) as im:
        assert getattr(im, 'n_frames', 1) == 1
        pixels = im.convert('RGBA').tobytes()
        return dict(size=list(im.size), encoding=im.format, bytes=len(raw),
                    sha256=sha256(raw).hexdigest(), rgba=sha256(pixels).hexdigest())


def verify_tree():
    assert sha(TABLE) == read(MAP)['input_sha256']
    tree = read(MAN/'datawhalechina--llm-cookbook.json')
    assert tree['commit'] == COMMIT and tree['tree_complete']
    original = {r['path']: r for r in tree['files']}
    docs = {r['path']: r for r in rows(D/'systems-corpus-coverage-audit.jsonl')
            if r['repository'] == REPO}
    assert set(original) == set(docs) and len(docs) == 474
    text = {}
    for name, r in docs.items():
        assert r['commit'] == COMMIT
        assert all(original[name][k] == r[k] for k in ('blob_sha', 'bytes'))
        if name.endswith(('.md', '.ipynb', '.py')):
            p = CACHE/name
            assert blob(p) == r['blob_sha'] and sha(p) == r['sha256']
            text[name] = r
    assert len(text) == 234
    table = {i: r for i, r in enumerate(rows(TABLE), 1) if r['repository'] == REPO}
    for r in table.values():
        assert r['reading_status'] == 'unrecorded' and r['commit'] == COMMIT
        assert all(original[r['path']][k] == r[k] for k in ('blob_sha', 'bytes'))
    assert len(table) == 167 and table[1570]['path'].endswith('.m4a')
    assert {r['path'] for i, r in table.items() if i != 1570} == {
        name for name in docs if name.lower().endswith(('.jpg', '.jpeg', '.png'))}
    return tree.get('license_reported'), text, table


def references(doc, target):
    path = doc['path']
    found = [dict(**r, kind='markdown') for r in locate([doc], target)]
    if path.endswith('.ipynb'):
        parts = enumerate(source(c) for c in read(CACHE/path)['cells'])
    else:
        parts = [(None, (CACHE/path).read_text('utf-8-sig'))]
    for cell, section in parts:
        for j, line in enumerate(section.splitlines(), 1):
            for url in re.findall(r'<img\b[^>]*?\bsrc="([^"]+)"', line):
                link = posixpath.join(posixpath.dirname(path), unquote(url))
                if posixpath.normpath(link) == target:
                    found.append(dict(path=path, cell=cell, line=j, kind='html'))
    assert found, (path, target)
    return [dict(**item, status=doc['reading_status']) for item in found]


def directory(text, table):
    groups = defaultdict(list)
    for ledger in NOTES:
        notes = rows(D/ledger)
        for n in notes:
            i = n['row']
            assert n['path'] == table[i]['path'] and n['role'] and n['note']
            if ledger == NOTES[-1]:
                groups[table[i]['blob_sha']].append(i)
    assert len(notes) == 101 and len(groups) == 71
    assert {n['row'] for f in NOTES for n in rows(D/f)} == set(table) - {1570}
    aliases = {n['row'] for n in notes if n['role'] == '重复'}
    assert aliases == {i for g in groups.values() for i in g[1:]}
    pictures = {}
    for oid, ids in groups.items():
        # Match one available copy. Additional copies are identified by the Git tree.
        files = [i for i in ids if (CACHE/table[i]['path']).is_file()]
        assert files
        for i in files:
            p = CACHE/table[i]['path']
            assert blob(p) == oid and table[i]['bytes'] == p.stat().st_size
        raw = (CACHE/table[files[0]]['path']).read_bytes()
        refs = []
        for i in ids:
            assert table[i]['bytes'] == len(raw)
            for ref in table[i].get('source_references', []):
                for loc in references(text[ref['path']], table[i]['path']):
                    refs.append(dict(row=i, **loc))
        pictures[ids[0]] = dict(rows=ids, blob=oid, representative=files[0],
                                **image_info(raw), references=refs)
    pairs = {(r['row'], r['path']) for item in pictures.values() for r in item['references']}
    assert len(pairs) == 44 and len({p for _, p in pairs}) == 20
    assert sum(text[p]['reading_status'] == 'full_text_read' for _, p in pairs) == 41
    return pictures


def attachments(text, pictures, table):
    result = []
    n = 0
    by_pixels = {(tuple(r['size']), r['rgba']): i for i, r in pictures.items()}
    for name in text:
        if not name.endswith('.ipynb'):
            continue
        for j, cell in enumerate(read(CACHE/name)['cells']):
            for key, item in cell.get('attachments', {}).items():
                for mime, value in item.items():
                    if not mime.startswith('image/'):
                        continue
                    n += 1
                    assert 'attachment:'+key in unquote(source(cell))
                    raw = base64.b64decode(''.join(value))
                    info = image_info(raw)
                    i = by_pixels.get((tuple(info['size']), info['rgba']))
                    if i is None:
                        continue
                    p = CACHE/table[pictures[i]['representative']]['path']
                    same = raw == p.read_bytes()
                    if not same:
                        with Image.open(p) as a, Image.open(BytesIO(raw)) as b:
                            assert a.convert('RGBA').tobytes() == b.convert('RGBA').tobytes()
                    result.append(dict(row=i, path=name, cell=j, key=key,
                                       same_bytes=same, **info))
    assert n == 83 and sorted(r['row'] for r in result) == list(range(1648, 1672))
    assert [r['row'] for r in result if not r['same_bytes']] == [1661]
    return result


def arithmetic(matches):
    # Inputs below are transcribed from the named images, not extracted by OCR.
    items = ['10.95', '1.50', '7.25', '3.00']
    subtotal = sum(map(Decimal, items))
    assert subtotal == Decimal('22.70') and subtotal+Decimal('3.50') == Decimal('26.20')
    accuracy = [.9955, .9925, .961, .9605, .9505, .95, .922, .916]
    loss = [.06938, .05326, .2964, .3089, .3535, .3549, .4738, .4622]
    assert accuracy.index(max(accuracy)) == 0 and loss.index(min(loss)) == 1
    tokens = [[61, 16, 77], [101, 30, 131], [63, 18, 81], [102, 42, 144]]
    assert all(x+y == z for x, y, z in tokens)
    count = sum(z for x, y, z in tokens)
    rate = Decimal('0.0000015')
    book = next(m['path'] for m in matches if m['row'] == 1664)
    assert '0.0000015' in source(read(CACHE/book)['cells'][26])
    assert count == 433 and count*rate == Decimal('0.0006495')
    assert rate*tokens[-1][-1] == Decimal('0.000216')
    assert 3003+834 == 3837 and 3003+1018 == 4021
    return dict(row1624=dict(items=items, subtotal=str(subtotal), unexplained='3.50', total='26.20'),
                row1660=dict(accuracy=accuracy, loss=loss),
                row1664=tokens, row1666=dict(rate=str(rate), calculated=str(count*rate)),
                row1668_ms=[3003, 834, 3837], rows1669_1670_ms=[3003, 1018, 4021])


def main():
    if not __debug__:
        raise RuntimeError('Run without -O')
    license_reported, text, table = verify_tree()
    images = directory(text, table)
    matches = attachments(text, images, table)
    unmatched = [i for i, img in images.items() if not img['references']
                 and not any(r['row'] == i for r in matches)]
    assert unmatched == [1625, 1628, 1639, 1729, 1731, 1732, 1733]
    names = {posixpath.basename(table[i]['path']) for i in unmatched}
    for path in text:
        p = CACHE/path
        parts = (source(c) for c in read(p)['cells']) if path.endswith('.ipynb') else [p.read_text('utf-8-sig')]
        for part in parts:
            decoded = unquote(part)
            assert not any(name in decoded for name in names), path
    stats = progress(NOTES)
    result = dict(repository=REPO, revision=COMMIT, license_reported=license_reported,
                  media_table=sha(TABLE), script=sha(Path(__file__)), helper=sha(D/'cookbook_media.py'),
                  notes={f: sha(D/f) for f in NOTES}, images=images, attachment_matches=matches,
                  no_table_or_attachment_match=unmatched, checks=arithmetic(matches),
                  progress=stats, ran_notebooks=False, listened_to_audio=False)
    (MAN/(STEM+'.json')).write_bytes((json.dumps(result, ensure_ascii=False, indent=2)+'\n').encode())
    print(len(images), len(matches), unmatched, stats)


if __name__ == '__main__':
    main()
