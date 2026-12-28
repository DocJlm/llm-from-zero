"""Check the staged, local-only Lab106 reader page, download, and search without shipping sound."""
from importlib import import_module
from pathlib import Path
from hashlib import sha256
import json
import subprocess
import sys

from part17_reader_zip import HERE, ROOT, digest, read, write
SELF = Path(__file__).resolve()
PIN = '7785c6a8b8bb9dc0a4a54beb8a9dc07b2585b6be'
prior = import_module('visual-scoring-site-20261228')
http = prior.http
records = HERE/'part16-voice-record'
voice = 'labs/speech-generation/speech-generation.zip'


def locate(work):
    build = read(work/'build.json')
    site, = work.glob('pages-*')
    assert build['source'] == PIN and not build['uploaded']
    assert build['tests'] == 872 and build['publishing'] == 28
    assert build['manifest'] == digest(site/'manifest.json')
    manifest = read(site/'manifest.json')
    assert not manifest['uploaded'] and len(manifest['release']) == 29
    return build, site


def browser(work, cli):
    build, site = locate(work)
    script = SELF.with_suffix('.js')
    driver = work/script.name
    lesson = read(records/'lesson.json')
    samples = {t['id']:t for t in read(records/'trials.json')['trials']}
    inputs = {}
    for case, key in [('good','D03-0011'),('bad','D03-0017')]:
        h = samples[key]['wav_sha256']
        p = ROOT/'.references/part16-voice/full/waves'/(h+'.wav')
        assert digest(p) == h
        inputs[case] = p.as_posix()
    expected = [dict(key=v['id'], id=s['id'], status=v['status'], speed=v['speed'],
                     samples=v.get('samples'), blocks=len(v.get('chunk_samples', [])))
                for s in lesson['samples'] for v in s['variants']]
    config = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/', folder=work.as_posix(),
                  samples=inputs, expected=expected)
    driver.write_text(script.read_text('utf8').replace('__CONFIG__', json.dumps(config)), 'utf8')
    with http.serve(work, site/'pages'):
        result = http.cli_run.exercise(str(cli), driver)
    assert not result['errors'], result['errors'][:4]
    assert len(result['runs']) == 4 and len(result['pictures']) == 4
    assert len(result['cases']) == len({tuple(c) for c in result['cases']}) == 128
    for row in result['runs']:
        download = work/row['download']
        assert download.name == f"voice-{row['width']}.zip"
        assert digest(download) == digest(site/'pages'/voice)
        row['sha256'] = digest(download)
    shots = {name:digest(work/name) for name in result['pictures']}
    version = subprocess.check_output(['node', str(cli), '--version']).decode().strip()
    write(work/'voice-browser.json', dict(manifest=build['manifest'], driver=digest(script),
                                          cli=version, screens=shots, visits=result))
    print(result['runs'])


def pages(work):
    build, site = locate(work)
    root = site/'pages'
    v = read(ROOT/'docs/.vitepress/voice-version.json')
    assert digest(root/voice) == v['current'] and (root/voice).stat().st_size == v['bytes']
    assert {p.name for p in (root/'labs/generated-speech').iterdir()} == {'CREDITS.txt'}
    assert not list(site.rglob('*.flac'))
    lesson = root/'zh-cn/course/16-multimodal/speech-generation-dialogue.html'
    text = lesson.read_text('utf8')
    assert '无声演示' in text and '下载这段合成音频' not in text and voice in text
    assert all(text.count('id="'+s+'"') == 1 for s in ('speech-clock','wave-requests'))
    assert 'class="katex-error"' not in text
    names = {p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names) == 560
    links = prior.runner.qa.prior.check_links(root, names)
    panels = prior.entries.audit(root)
    baseline = read(HERE/'reward-site-20261228.json')['page']['panels']['categories']
    assert text.count('用本地 WAV 试听（可选）') == 1
    baseline['course']['additional'] += 1
    assert panels['categories'] == baseline
    moves = {x['path']:x['name'] for x in read(site/'manifest.json')['release']}
    catalog = (root/'labs/archive-checksums.txt').read_text('utf8').splitlines()
    packs = {}
    for line in catalog:
        expected, name = line.split('  ')
        assert name not in packs
        if name in moves:
            assert not (root/name).exists()
            archive = site/'release'/moves[name]
        else:
            archive = root/name
        assert digest(archive) == expected
        packs[name] = expected
    assert len(catalog) == len(packs) == 201 and set(moves) <= set(packs)
    assert len(list(root.rglob('*.zip'))) == len(packs) - len(moves)
    report = dict(manifest=build['manifest'], pages=len(names), links=links, panels=panels, packages=packs,
                  lesson=digest(lesson), archive=v['current'], flacs=0)
    print(len(names),str(links)[:220])
    write(work/'voice-page.json', report)


def finish(work):
    build, site = locate(work)
    checks = {k:read(work/(k+'.json')) for k in ['voice-page','voice-browser','visual-search']}
    assert all(r['manifest'] == build['manifest'] for r in checks.values())
    assert checks['voice-browser']['driver'] == digest(SELF.with_suffix('.js'))
    assert not (work/'verified.json').exists()
    write(work/'verified.json', dict(build=build, checks=checks, script=digest(SELF), uploaded=False))


if __name__ == '__main__':
    if not __debug__:
        raise ValueError('enable assertions')
    task, folder, *other = sys.argv[1:]
    work = Path(folder).resolve(strict=True)
    if task == 'browser':
        browser(work, Path(other[0]).resolve(strict=True))
    elif task == 'pages':
        pages(work)
    elif task == 'search':
        locate(work)
        # Reuse the same catalog, section and query checks as in the previous stage.
        prior.locate = locate
        prior.search(work)
    elif task == 'finish':
        finish(work)
    else:
        raise ValueError(task)
