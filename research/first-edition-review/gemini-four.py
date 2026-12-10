"""Bind the Gemini 4 chapter, graph arithmetic and browser exercise to a normal build."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write

STEM = 'gemini-four'
exercise = import_module('kimi-sparse').exercise
anchors = import_module('reading-position-render')
review = anchors.review


def verify(cli):
    inputs = [HERE/(STEM + suffix + '.json') for suffix in ('-build','-test','-index')]
    build, tests, index = map(read,inputs)
    assert tests['commit'] == build['commit'] and tests['pass'] == 618
    assert build['exit'] == tests['exit'] == tests['skipped'] == tests['fail'] == 0
    prev = read(HERE/'kimi-sparse-render.json')
    assert index['priorChecks'] + len(index['hits']) == prev['queries'] + 2
    assert index['checker'] == digest(HERE/'split-ties-index.mjs')
    assert [r['rank'] for r in index['hits'][-2:]] == [1,1]
    site = review.verify_site(anchors.dist)
    assert site['checks']['checked']['source_entries'] == prev['site']['checks']['checked']['source_entries']+5
    assert index['asset'] == read(review.SEARCH)['asset']
    assert all(index['asset'][k]==v for k,v in site['search'].items())
    math = read(review.MATH)
    assert {k:v for k,v in math.items() if k!='files'} == prev['math']
    targets = anchors.verify_index(index['asset'],math,prev['targets']['documents']+3)
    assert not targets['missing'] and not targets['multiple']
    assert digest(review.ARCHIVE)==prev['evidence'][review.ARCHIVE.relative_to(ROOT).as_posix()]
    graph = ROOT/'research/reading/gemini-december-20261210.py'
    assert json.loads(subprocess.check_output([sys.executable,'-B','-X','utf8',str(graph)]))==read(graph.with_suffix('.json'))
    ui = exercise(cli,HERE/(STEM+'.js'))
    assert [r['width'] for r in ui['runs']]==[320,390,1280] and not ui['errors']
    evidence = [*inputs, HERE/(STEM+'.js'),Path(__file__), HERE/'kimi-sparse.py',HERE/'split-ties-index.mjs',
                HERE/'search-status-build.py', review.prod.CATALOG,review.SEARCH,review.MATH,review.ARCHIVE,
                ROOT/'docs/zh-cn/models/gemini.md',ROOT/'research/manifests/gemini-december-20261210.json',
                graph,graph.with_suffix('.json'),graph.with_suffix('.md'),
                ROOT/'research/reading/easy-vibe-browser-editions-20261210.md']
    return dict(commit=build['commit'], baseline=prev['commit'], site=site, tests=tests['pass'],
                queries=index['priorChecks']+len(index['hits']), parts=index['parts'],targets=targets,
                math=prev['math'], downloads=read(review.ARCHIVE)['archives'], browser=ui,
                evidence={p.relative_to(ROOT).as_posix():digest(p) for p in evidence})


if __name__=='__main__':
    assert __debug__
    data=verify(sys.argv[1])
    write(HERE/(STEM+'-render.json'),data)
    print(data['targets']['documents'],data['queries'],data['tests'],len(data['browser']['runs']))
