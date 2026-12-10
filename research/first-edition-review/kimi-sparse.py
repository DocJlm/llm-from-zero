"""Verify the ordinary build, search results and the new Kimi family exercise."""
from importlib import import_module
import json
from pathlib import Path
import secrets
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = 'kimi-sparse'
SCRIPT = HERE / (STEM + '.js')
anchors = import_module('reading-position-render')
review = anchors.review


def exercise(cli, script=SCRIPT):
    command = ['node', cli, '-s=kimi-' + secrets.token_hex(4)]
    try:
        subprocess.run(command + ['open', 'about:blank'], capture_output=True, check=True, timeout=90)
        result = subprocess.run(command + ['--raw', 'run-code', '--filename', str(script)],
                                capture_output=True, timeout=240)
        if result.returncode or not result.stdout.lstrip().startswith(b'{'):
            raise RuntimeError((result.stdout + result.stderr).decode('utf8', 'replace')[:3500])
        return json.loads(result.stdout)
    finally:
        subprocess.run(command + ['close'], capture_output=True, timeout=60)


def verify(cli):
    build, tests, index = [read(HERE / (STEM + suffix + '.json')) for suffix in ('-build', '-test', '-index')]
    assert build['commit'] == tests['commit'] and tests['pass'] == 618
    assert build['exit'] == tests['exit'] == tests['fail'] == tests['skipped'] == 0
    assert index['checker'] == digest(HERE / 'split-ties-index.mjs')
    new_hits = index['hits'][-2:]
    assert new_hits[0]['rank'] == 1 and new_hits[0]['q'] == '怎样从长材料里挑位置'
    assert all(1 <= row['rank'] <= 16 and row['id'].endswith('#sparse-positions') for row in new_hits)
    assert index['priorChecks'] + len(index['hits']) == 461
    prior = read(HERE / 'feedback-agreement-render.json')
    search = read(review.SEARCH)
    site = review.verify_site(anchors.dist)
    assert search['asset'] == index['asset']
    assert all(search['asset'][k] == v for k, v in site['search'].items())
    assert site['checks']['checked']['source_entries'] == prior['site']['checks']['checked']['source_entries'] + 2
    math = read(review.MATH)
    assert {k:v for k,v in math.items() if k != 'files'} == prior['math']
    targets = anchors.verify_index(search['asset'], math, prior['targets']['documents'] + 1)
    assert not targets['missing'] and not targets['multiple']
    assert digest(review.ARCHIVE) == prior['evidence'][review.ARCHIVE.relative_to(ROOT).as_posix()]
    ui = exercise(cli)
    assert [(r['width'],r['theme']) for r in ui['runs']] == [(320,'dark'),(390,'light'),(1280,'light')]
    assert not ui['errors']
    article = ROOT / 'docs/zh-cn/models/kimi-k3.md'
    manifest = ROOT / 'research/manifests/kimi-k31-pro-20261210.json'
    reading = ROOT / 'research/reading/kimi-k31-pro-20261210.py'
    replay = subprocess.check_output([sys.executable, '-B', '-X', 'utf8', str(reading)], cwd=ROOT)
    assert json.loads(replay) == read(reading.with_suffix('.json'))
    evidence = [article, manifest, reading, reading.with_suffix('.json'), reading.with_suffix('.md'),
                review.prod.CATALOG, review.MATH, review.SEARCH, review.ARCHIVE, SCRIPT, Path(__file__),
                HERE / 'split-ties-index.mjs', HERE / 'search-status-build.py',
                *(HERE / (STEM + suffix + '.json') for suffix in ('-build','-test','-index'))]
    report = dict(commit=build['commit'], baseline=prior['commit'], site=site, tests=tests['pass'],
                  targets=targets, queries=index['priorChecks'] + len(index['hits']), parts=index['parts'],
                  math={k:v for k,v in math.items() if k != 'files'}, downloads=read(review.ARCHIVE)['archives'],
                  browser=ui, evidence={p.relative_to(ROOT).as_posix():digest(p) for p in evidence})
    write(HERE / (STEM + '-render.json'), report)
    print(report['targets']['documents'], report['queries'], report['tests'], len(ui['runs']))


if __name__ == '__main__':
    assert __debug__
    verify(sys.argv[1])
