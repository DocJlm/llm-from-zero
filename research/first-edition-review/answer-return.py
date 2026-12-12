"""Test the original and fixed reading paths in isolated browsers against local production previews."""
import argparse
from collections import Counter
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
from urllib.request import urlopen

from lxml import html
from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = 'answer-return'
BOXES = [('labs/preserve-edits', 0, 20), ('labs/beat-preservation', 6, 21),
         ('course/16-multimodal/unified-multimodal', 4, 15)]
SIZES = [(1280, 360), (360, 768), (768, 1280)]
PASSAGES = import_module('reading-address').SLUGS
PAGES = sorted(set(PASSAGES + [s for s, _, _ in BOXES] + ['reading']))


def record(key):
    return HERE / f'{STEM}-{key}.json'


def compare(row, old):
    assert row['errors'] == []
    assert [(r['slug'], r['index'], r['p'], r['from'], r['to']) for r in row['cases']] == [
        (*example, *size) for example in BOXES for size in SIZES]
    for entry in row['cases']:
        assert 0.22 < entry['fraction'] < 0.28
        assert entry['same'] and entry['ok'] != old and entry['inner'] != old
        if old:
            assert not entry['open']
        else:
            assert entry['open'] == [entry['index']] and entry['delta'] <= 2
            assert entry['top'] <= 128 < entry['top'] + entry['height']
            if entry['from'] == 768:
                assert entry['closed']
    assert [r['method'] for r in row['rapid']] == ['link', 'pagehide']
    for r in row['rapid']:
        assert r['target'] > 500 and r['ok'] != old
        assert r['saved'] == 0 if old else abs(r['saved']-r['target']) <= 1
    assert [r['inside'] for r in row['anchors']] == [False, True, True]
    assert row['anchors'][1]['samePage']
    assert [r['ok'] for r in row['anchors']] == [True, not old, True]


def check_passages(row):
    assert not row['errors']
    assert [(r['width'], r['slug']) for r in row['cases']] == [(w, s) for w in [360, 1280] for s in PASSAGES]
    for r in row['cases']:
        assert [c['entry'] for c in r['checks']] == ['recent', 'direct']
        assert all(c['sameText'] and c['delta'] <= 2 for c in r['checks'])


def check_library(row):
    assert not row['errors']
    f, d = row['favorite'], row['delay']
    assert f['same'] and f['sameStamp'] and f['open'] and f['pressed'] == 'true'
    assert f['delta'] <= 2 and abs(f['fraction']-.5) < .03 and f['remaining'] == 0
    assert f['recent'] == '/llm-from-zero/zh-cn/labs/preserve-edits' and '评分与错误分母' in f['summary']
    assert d['requests'] and '改一格' in d['stillOld'] and '从噪声走向数据' in d['finalHeading']
    assert d['target'] == d['oldY'] > 500 and d['pendingTitle'] == '旧版像素记录'
    assert d['pendingY'] == d['finalY'] == 333


def exercise(cli, work, folder, mode, port):
    old = mode == 'before'
    stamp = read(HERE/'ranked-documents-build.json' if old else record('build'))
    site = f'http://127.0.0.1:{port}/llm-from-zero/zh-cn'
    local = {}
    for slug in PAGES:
        with urlopen(site+'/'+slug, timeout=30) as response:
            local[slug] = sha256(response.read()).hexdigest()
        assert local[slug] == digest(folder/'zh-cn'/(slug+'.html')), slug
    work.mkdir(exist_ok=True, parents=True)

    def run(stem, label, **options):
        script = HERE/(stem+'.js')
        temp = work/(label+'.js')
        cfg = dict(root=site, **options)
        temp.write_text(script.read_text('utf8').replace('__CONFIG__', json.dumps(cfg)), encoding='utf8')
        data = import_module('kimi-sparse').exercise(str(cli), temp)
        data.update(checker=digest(script), commit=stamp['commit'], port=port, pages=local)
        return data

    shot = work/(mode+'.png')
    row = run(STEM, 'browser-'+mode, shot=str(shot))
    compare(row, old)
    row.update(screenshot_sha256=digest(shot))
    print(mode, 'answer checks', len(row['cases']), row['rapid'], row['anchors'], flush=True)
    write(record(mode), row)
    if not old:
        basic = run('reading-address-passages', 'basic-'+mode, slugs=PASSAGES)
        check_passages(basic)
        write(record('basic-'+mode), basic)
        print(mode, 'ordinary paragraphs', len(basic['cases'])*2, flush=True)
        library = run(STEM+'-library', 'library-'+mode)
        check_library(library)
        write(record('library-'+mode), library)


def inventory(folder):
    catalog = read(ROOT/'docs/.vitepress/theme/data/catalog.json')
    files = sorted((folder/'zh-cn').rglob('*.html'))
    assert {p.relative_to(folder/'zh-cn').as_posix()[:-5] for p in files} == {a['slug'] for a in catalog}
    counts = Counter()
    groups = Counter()
    for p in files:
        tree = html.fromstring(p.read_bytes().decode('utf8'))
        boxes = tree.xpath('//main//*[contains(concat(" ", normalize-space(@class), " "), " vp-doc ")]//h1/../details')
        assert boxes == tree.xpath('//main//h1/../details')
        if not boxes:
            continue
        counts['pages_with_details'] += 1
        labels = Counter()
        for el in boxes:
            children = [n for n in el if isinstance(n.tag, str)]
            counts['direct_details'] += 1
            if not children or children[0].tag != 'summary':
                counts['no_leading_summary'] += 1
                continue
            labels[children[0].text_content().strip()] += 1
            if len(children) > 1:
                counts['with_child_after_summary'] += 1
                groups.update(n.tag for n in children[1:])
            else:
                assert any((node.tail or '').strip() for node in el)
                counts['text_only_after_summary'] += 1
            if len(el.xpath('./p')) >= 10:
                counts['at_least_ten_paragraphs'] += 1
            counts['direct_subheadings'] += len(el.xpath('./h2[@id]|./h3[@id]|./h4[@id]'))
        counts['pages_repeating_summary'] += int(any(n > 1 for n in labels.values()))
    assert counts['direct_details'] >= len(BOXES) and counts['at_least_ten_paragraphs'] >= len(BOXES)
    return dict(files=len(files), kinds=dict(Counter(a['kind'] for a in catalog)),
                counts=dict(counts), tags=dict(groups))


def verify(stage):
    stamp = read(record('stage'))
    assert not stamp['uploaded'] and stamp['manifest_sha256'] == digest(stage/'manifest.json')
    old = read(record('before'))
    compare(old, True)
    assert old['commit'] == read(HERE/'ranked-documents-build.json')['commit']
    fixed, ordinary, dialogs = [], [], []
    checker = digest(HERE/(STEM+'.js'))
    assert old['checker'] == checker
    stat = None
    for mode, folder in [('normal', stage.parent/'normal'), ('pages', stage/'pages')]:
        row, basic = read(record(mode)), read(record('basic-'+mode))
        library = read(record('library-'+mode))
        check_library(library)
        assert library['checker'] == digest(HERE/(STEM+'-library.js'))
        assert library['port'] == row['port'] and library['commit'] == row['commit']
        dialog = read(record('dialog-'+mode))
        assert dialog['commit'] == row['commit'] and dialog['port'] == row['port']
        assert not dialog['errors'] and len(dialog['cases']) == 9
        assert dialog['checker'] == digest(HERE/'han-titles.js') and dialog['driver'] == digest(HERE/(STEM+'-search.py'))
        assert all(c['visible'] and c['focused'] and c['page'] == c['width'] for c in dialog['cases'])
        dialogs.extend(dialog['cases'])
        assert row['checker'] == checker and basic['checker'] == digest(HERE/'reading-address-passages.js')
        assert row['commit'] == basic['commit'] == stamp['regular'] == stamp['commit']
        assert row['pages'] == basic['pages'] == {s:digest(folder/'zh-cn'/(s+'.html')) for s in PAGES}
        compare(row, False)
        check_passages(basic)
        assert [r['excerpt'] for r in row['cases']] == [r['excerpt'] for r in old['cases']]
        fixed.extend(r['delta'] for r in row['cases'])
        ordinary.extend(c['delta'] for r in basic['cases'] for c in r['checks'])
        counts = inventory(folder)
        if stat is not None:
            assert stat == counts
        stat = counts
    tests = read(record('test'))
    assert tests['commit'] == stamp['commit'] and tests['tests'] == tests['pass'] and not tests['fail']
    long = read(record('long'))
    assert long['commit'] == stamp['commit'] and not long['errors']
    assert long['checker'] == digest(HERE/(STEM+'-long.js')) and long['driver'] == digest(HERE/(STEM+'-long.py'))
    assert all(digest(stage.parent/'normal'/'zh-cn'/(s+'.html')) == h for s,h in long['pages'].items())
    assert len({(r['slug'],r['index']) for r in long['cases']}) == stat['counts']['at_least_ten_paragraphs']
    assert all(r['start'] and r['ok'] and r['n'] >= 10 for r in long['cases'])
    code = read(record('code'))
    assert code['commit'] == stamp['commit'] and code['paths'] == digest(record('routes'))
    assert code['checker'] == digest(HERE/(STEM+'-routes.py'))
    assert all(digest(HERE/k) == v for k,v in code['helpers'].items())
    assert read(record('verified'))['content_commit'] == read(record('search'))['commit'] == stamp['commit']
    summary = dict(commit=stamp['commit'], inventory_per_build=stat, test_count=tests['tests'],
                   dialog_visits=len(dialogs), long_checks=len(long['cases']), long_pages=len(long['pages']),
                   answers=len(fixed), max_answer_delta=max(fixed), paragraphs=len(ordinary),
                   max_paragraph_delta=max(ordinary), driver=digest(Path(__file__)))
    write(record('summary'), summary)
    print(summary)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    cmd = parser.add_subparsers(dest='mode', required=True)
    for action in ('before', 'normal', 'pages'):
        p = cmd.add_parser(action)
        p.add_argument('cli', type=Path)
        p.add_argument('work', type=Path)
        p.add_argument('folder', type=Path)
        p.add_argument('port', type=int)
    cmd.add_parser('verify').add_argument('stage', type=Path)
    args = parser.parse_args()
    if args.mode == 'verify':
        verify(args.stage)
    else:
        exercise(args.cli, args.work, args.folder, args.mode, args.port)
