"""Audit the physical reader rehearsal after the version table and the Lab122 page changed."""
from pathlib import Path
import sys
from PIL import Image, ImageChops
from part17_reader_zip import HERE, ROOT, digest, read, write


def main_body(file):
    raw = file.read_bytes()
    start = raw.index(b'<main')
    return raw[start:raw.index(b'</main>',start)]


def compare(before, current):
    older, = before.glob('pages-*')
    newer, = current.glob('pages-*')
    report = read(current/'download-result.json')
    query = read(current/'new-search.json')
    assert report['script'] == digest(HERE/'reader-downloads-20261214.py')
    assert report['program'] == digest(HERE/'reader-downloads-20261214.js')
    assert query['script'] == digest(HERE/'reader-search-20261214.mjs')
    assert query['current']['manifest'] == report['build']['manifest'] == digest(newer/'manifest.json')
    assert query['before']['manifest'] == digest(older/'manifest.json')
    assert query['targets'] == 92 and not query['changedTargets'] and not query['unrouted']
    assert query['empty'] == query['previouslyEmpty'] and len(query['empty']) == 3
    assert query['queries'] == 758 and len(query['deltas']) == 5
    assert all(not d['drop'] and len(d['add']) == 1 for d in query['deltas'])
    assert sum(d['first16Changed'] for d in query['deltas']) == 1
    guide = '/llm-from-zero/zh-cn/resources/#lab-package-revisions'
    pairs = '/llm-from-zero/zh-cn/labs/capability-project#pair-reader'
    assert [set(r['top']) for r in query['extra']] == [{guide},{guide,pairs},{guide},{pairs}]
    assert all(set(row['add']) <= {guide,pairs} for row in query['deltas'])
    groups = [{p.relative_to(d/'pages').as_posix() for p in (d/'pages/zh-cn').rglob('*.html')}
              for d in (older,newer)]
    assert groups[0] == groups[1] and len(groups[0]) == 556
    changed = [k for k in sorted(groups[0]) if main_body(older/'pages'/k) != main_body(newer/'pages'/k)]
    assert changed == ['zh-cn/labs/capability-project.html','zh-cn/resources/index.html']
    assert report['checks']['siteIconStatus'] == 200 and not report['checks']['errors']
    for row in report['checks']['checks']:
        assert row['paragraph'] == digest(current/('versions-'+str(row['width'])+'.png'))
        assert (current/('answer-pairs-'+str(row['width'])+'.zip')).read_bytes() == (
            ROOT/'docs/public/labs/answer-pairs/answer-pairs.zip').read_bytes()
    prior = read(HERE/'physical-check-20261214.json')['http']
    assert not report['visit']['browser']['errors']
    differences, identical = {}, 0
    for a,b in zip(prior['browser']['results'],report['visit']['browser']['results'],strict=True):
        assert all(a[k]==b[k] for k in ('width','queries','checked','dark'))
        assert a['shots'].keys() == b['shots'].keys()
        for key,h in b['shots'].items():
            assert h == digest(current/key) and a['shots'][key] == digest(before/key)
            if h == a['shots'][key]:
                identical += 1
                continue
            with Image.open(before/key) as x, Image.open(current/key) as y:
                assert x.size == y.size
                left,right = x.convert('RGB'),y.convert('RGB')
                image = ImageChops.difference(left,right)
                count = sum(a!=b for a,b in zip(left.getdata(),right.getdata(),strict=True))
                differences[key] = dict(size=x.size,pixels=count,box=image.getbbox(),ranges=image.getextrema())
    assert identical + len(differences) == 12
    report.update(search=query,changes=changed,unchanged_main=556-len(changed),same_screenshots=identical,
                  screenshot_differences=differences,prior_physical=digest(HERE/'physical-check-20261214.json'),
                  review=digest(Path(__file__)))
    write(Path(__file__).with_suffix('.json'),report)
    print('Changed pages',changed,'different screenshots',differences)


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    compare(*(Path(p).resolve(strict=True) for p in sys.argv[1:]))
