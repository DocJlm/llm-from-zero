"""Check the installed site, browser interactions and traceability of the changes after the last local reader copy."""
from importlib import import_module
from pathlib import Path
from tempfile import TemporaryDirectory
import json
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, digest, read, write

SELF = Path(__file__).resolve()
PIN = '5d8c50f7e9a79b3a886f618c66d93089470aec70'
lab = import_module('lab-directory-20261226')
qa = lab.qa
http = qa.page_check.http
inputs = import_module('temporary-pages')
proj = import_module('unified-20261227-project')
old = HERE/'unified-20261227.json'
series = HERE/'axis-inputs-20261227.json'
browser_js = HERE/(SELF.stem+'-browser.js')
index_js = SELF.with_suffix('.mjs')
lesson = 'zh-cn/course/16-multimodal/image-inputs'
intro = 'zh-cn/course/03-math-ml/numpy-shapes-axes-broadcasting'


def check_delta(work):
    # No repository is created here. Re-run byte filtering for all the changes
    # since the previous private->reader pair, including overwritten versions.
    prior = read(old)
    assert prior['increment']['private'] == proj.PIN
    assert prior['increment']['source'] == prior['source'] == '89c67a5af76aa50e7b2e1c91e2501e607f350b2c'
    h = proj.history
    raw = proj.git(ROOT, *h.RAW[:-1], proj.PIN+'..'+PIN)
    delta = h.transitions(raw)
    changed = {name for rev, rows in delta for name, *_ in rows}
    assert delta[-1][0] == PIN and len(delta) == 7 and len(changed) == 47
    assert 'START_HERE.md' in changed
    assert {p.split('/')[0] for p in changed} == {
        'START_HERE.md', 'HANDOFF.md', 'README.md', 'docs', 'tests', 'research', 'scripts'}
    assert all(mode == '100644' and after != proj.trial.ZERO
               for _, rows in delta for p, _, before, mode, after in rows)
    deny = proj.prev.source.needles(proj.prev.source.contact())
    rows_checked = []
    with TemporaryDirectory(dir=work, prefix='incoming-') as name:
        copies, stats = proj.trial.delta(Path(name), delta, {}, set())
        assert stats['field_files'] == 0 and stats['objects'] == stats['statuses'] == 51
        assert stats['new_handoffs'] == 3 and stats['members'] == 0
        assert not any(proj.prev.source.matched(p.read_bytes(), deny) for p in copies.values())
        prior_id = proj.PIN
        last = {}
        for rev, rows in delta:
            assert proj.git(ROOT, 'rev-parse', rev+'^').decode().strip() == prior_id
            prior_id = rev
            version = {}
            for p, _, before, _, after in rows:
                if p in last:
                    assert before == last[p]
                last[p] = after
                file = copies[after]
                assert (proj.trial.identify('blob', file.read_bytes()) != after) == (p == 'HANDOFF.md')
                version[p] = digest(file)
            rows_checked.append(dict(private=rev, previewFiles=version))
    assert not Path(name).exists()
    result = dict(private=PIN, previousPrivate=proj.PIN, previousReader=prior['source'],
                  priorReceipt=digest(old), paths=len(changed), stats=stats,
                  versions=rows_checked, temporaryRemoved=True, projectedCommits=False)
    write(work/'versions.json', result)
    print(stats, flush=True)


def locate(work):
    site, = work.glob('pages-*')
    build = read(work/'build.json')
    assert build['source'] == PIN and not build['uploaded']
    assert build['driver'] == digest(Path(inputs.__file__))
    assert build['manifest'] == digest(site/'manifest.json')
    assert build['tests'] == 783 and build['publishing'] == 28
    return site, build


def graph(work):
    site, build = locate(work)
    root = site/'pages'
    names = {p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names) == 560
    links = qa.prior.check_links(root, names)
    nav = qa.walk_site(root)
    assert nav['from_first'] == 553 and nav['courses'] == 180 and nav['parts'] == 17
    files, refs = lab.archives(site)
    assert len(files) == len(refs) == 200
    a, b = [(root/(k+'.html')).read_text('utf8') for k in [intro, lesson]]
    assert '/llm-from-zero/'+lesson+'#flip-image-axis' in lab.urls(a)
    assert b.count('id="flip-image-axis"') == 1 and 'katex-error' not in a+b
    assert '用十二个像素核对水平翻转' in b
    assert 'imgaug.readthedocs.io' in b
    result = dict(links=links, nav=nav, archives=len(files), manifest=build['manifest'],
                  html={k:digest(root/(k+'.html')) for k in (lesson, intro)})
    write(work/'axis-graph.json', result)
    print(links, flush=True)


def search(work):
    _, build = locate(work)
    for filename in ('tool-queues-20261226-titles.mjs', 'tool-queues-20261226.mjs',
                     'lab-directory-20261226.mjs', index_js.name):
        subprocess.run(['node', HERE/filename, work], cwd=ROOT, check=True)
    titles, rebuilt, queries, sections = [read(work/(k+'.json')) for k in
        ('catalog-title-check', 'rebuilt-search', 'checked-queries', 'axis-sections')]
    assert not titles['exceptions'] and titles['pages'] == rebuilt['pages'] == 560
    assert titles['entry'] == rebuilt['entry'] == queries['info']['index'] == sections['index']
    assert queries['first'] == queries['targets'] == 92 and len(queries['empty']) == 3
    assert all(r['manifest'] == build['manifest'] for r in [titles, rebuilt, queries['info'], sections])
    assert not queries['changed'] and len(sections['rows']) == 6
    write(work/'axis-search.json', dict(manifest=build['manifest'], titles=titles, rebuilt=rebuilt,
                                         queries=queries, sections=sections))


def browser(work, cli):
    site, build = locate(work)
    widths = [[320, 22], [390, 17], [768, 22], [1280, 17]]
    expected = {k:{m:t['results'][m]['samples'] for m in ('one', 'raw', 'batch')}
                for k, t in read(series)['trials'].items() if k in ('rgb', 'rgba')}
    conf = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',
                folder=work.as_posix(), expected=expected, widths=widths)
    script = work/'axis-check.js'
    script.write_text(browser_js.read_text('utf8').replace('__CONFIG__',json.dumps(conf)), 'utf8')
    with http.serve(work, site/'pages'):
        results = http.cli_run.exercise(str(cli), script)
    assert not results['errors'], results['errors'][:4]
    assert [[v['width'],v['font']] for v in results['visits']] == widths
    assert all(v['positions'] == 72 and v['maxOverflow'] <= 1 for v in results['visits'])
    assert len(results['pictures']) == 8
    for pic in results['pictures']:
        pic['sha256'] = digest(work/pic['file'])
    results.update(manifest=build['manifest'], program=digest(browser_js), experiment=digest(series))
    write(work/'axis-browser.json', results)
    print(results['visits'], flush=True)


def finish(work):
    _, build = locate(work)
    result = dict(build=build, program=digest(SELF), versions=read(work/'versions.json'), uploaded=False)
    assert result['versions']['private'] == PIN
    for key in ['graph','browser','search']:
        row = read(work/('axis-'+key+'.json'))
        assert row['manifest'] == build['manifest']
        result[key] = row
    for k, v in build['logs'].items():
        assert digest(work/(k+'.log')) == v['log']
    assert result['browser']['program'] == digest(browser_js)
    assert result['browser']['experiment'] == digest(series)
    assert read(series)['program'] == digest(series.with_suffix('.py'))
    assert result['search']['sections']['script'] == digest(index_js)
    for pic in result['browser']['pictures']:
        assert digest(work/pic['file']) == pic['sha256']
    write(work/'checked.json', result)
    (work/'checked.json').replace(work/'verified.json')


if __name__ == '__main__':
    if not __debug__:
        raise RuntimeError('Enable assertions')
    args = [Path(s).resolve(strict=True) for s in sys.argv[2:]]
    {'versions':check_delta, 'graph':graph, 'browser':browser, 'search':search,
     'finish':finish}[sys.argv[1]](*args)
