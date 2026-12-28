"""Verify the records edition and check Lab106 exclusions in a separate reader repository."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import argparse
import json
import subprocess
import sys

here = Path(__file__).resolve().parent
sys.path.insert(0, str(here))
history = import_module('voice-reader-20261228')
git, root = history.git, history.ROOT
pin = history.SOURCE


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def verify_receipts():
    site = read(here/'voice-site-20261228.json')
    result = read(here/'voice-reader-20261228.json')
    build, checks = site['build'], site['checks']
    assert build['source'] == result['source'] == pin
    assert not any((site['uploaded'], build['uploaded'], result['uploaded'], result['independentCopy']))
    assert build['driver'] == digest(here/'temporary-pages.py')
    assert site['script'] == digest(here/'voice-site-20261228.py')
    assert (build['tests'], build['publishing'], build['assets']) == (872,28,29)
    assert {x['manifest'] for x in checks.values()} == {build['manifest']}
    page, session, search = (checks[k] for k in ('voice-page','voice-browser','visual-search'))
    assert session['driver'] == digest(here/'voice-site-20261228.js')
    visits = session['visits']
    assert not visits['errors'] and len(visits['cases']) == 128
    selection = read(here/'part16-voice-record/lesson.json')
    keys = {v['id'] for s in selection['samples'] for v in s['variants']}
    assert [r['width'] for r in visits['runs']] == [320,390,768,1280]
    for row in visits['runs']:
        assert {key for w,key in visits['cases'] if w == row['width']} == keys
        assert row['layout']['buttons'] >= 44 and max(row['layout']['spill'],row['layout']['page']) <= 1
        assert 1692000 < row['first'] < 2518800 and 0 < row['audio'] < 94800
        assert row['sha256'] == history.CURRENT
    version = json.loads(git(root,'show',pin+':docs/.vitepress/voice-version.json'))
    assert len(page['packages']) == 201 and page['pages'] == 560 and page['flacs'] == 0
    assert page['packages'][version['path']] == version['current'] == history.CURRENT
    assert search['queries']['first'] == search['queries']['targets'] == 92
    assert search['rebuilt']['documents'] == 9742 and search['rebuilt']['pages'] == 560
    assert search['semantic']['aligned']['sha256'] == search['rebuilt']['sourceSHA256']
    assert set(result['retiredArchives'].values()) >= {version['previous'], *version['retired']}
    assert result['current'] == git(root,'rev-parse',pin+':'+history.ZIP).decode().strip()
    assert len(result['excluded']) == result['originalBlobs'] - result['retainedBlobs'] == 32
    assert set(result['occurrences']) == set(result['excluded'])
    assert result['tree'] == git(root,'rev-parse',pin+'^{tree}').decode().strip()
    assert result['commits'] == int(git(root,'rev-list','--count',pin))
    return result


def check_objects(repo, excluded, current):
    # Check all stored objects too. Reachability by a single branch is insufficient.
    assert git(repo,'rev-parse','--is-shallow-repository').strip() == b'false'
    obj = Path(git(repo,'rev-parse','--path-format=absolute','--git-path','objects').decode().strip())
    assert not (obj/'info/alternates').exists()
    reachable = history.paths(git(repo,'rev-list','--objects','--no-object-names','--all'))
    present = history.paths(git(repo,'cat-file','--batch-all-objects','--unordered','--batch-check=%(objectname)'))
    old = excluded & (reachable | present)
    if old:
        raise ValueError(f'该库仍包含 {len(old)} 个 Lab106 历史声音或压缩包对象')
    assert current in reachable and current in present
    assert git(repo,'rev-parse','HEAD:'+history.ZIP).decode().strip() == current
    assert git(repo,'ls-tree','-r','--name-only','HEAD','--',history.MEDIA).decode().splitlines() == [
        history.MEDIA+'CREDITS.txt']
    print('Lab106 文件范围通过。仍须独立核对其余发布条件。')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--reader', type=Path)
    parser.add_argument('--replay', action='store_true')
    args = parser.parse_args()
    result = verify_receipts()
    print('站点与历史记录一致', result['source'])
    if args.replay:
        with TemporaryDirectory() as tmp:
            assert history.view(root, pin, Path(tmp).resolve()/'trial.git') == result
        print('临时历史复算一致', result['commits'], result['removed'])
    if args.reader:
        check_objects(args.reader.resolve(strict=True), set(result['excluded']), result['current'])
