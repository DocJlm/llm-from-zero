"""Check the 32 companion links, four worked examples, and two archives from the staged reader tree."""
from hashlib import sha256
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import ROOT, HERE, digest, read, write

SELF = Path(__file__).resolve()
project = import_module('catalog-edition-20261227-project')
chapters = import_module('model-chapters-20261227-final')
directory = chapters.prior
AUTHOR = chapters.SELF.with_suffix('.json')
FINAL = read(AUTHOR)
CITATIONS = read(directory.SELF.with_suffix('.json'))
assert FINAL['program'] == digest(chapters.SELF) and not FINAL['uploaded']
assert CITATIONS['program'] == digest(directory.SELF) and not CITATIONS['uploaded']


def locate(work):
    review = import_module('catalog-edition-20261227-reader')
    site, record, _ = review.locate(work)
    assert record['tests'] == 840 and record['publishing'] == 28
    assert len(read(site/'manifest.json')['release']) == 29
    return site, record


def samples(work, site, reader, record):
    script = Path('scripts/verify-sample-origins.py')
    guide = Path('labs/SAMPLE_ORIGINS.md')
    lesson = (reader/guide).read_text('utf8')
    contents = (reader/'README.md').read_text('utf8')
    assert all(']('+k.as_posix()+')' in contents for k in (script, guide))
    assert '](../'+script.as_posix()+')' in lesson
    for path in (script, guide, Path('README.md')):
        assert digest(reader/path) == digest(ROOT/path)
    proof = read(reader/'research/first-edition-review/sample-origins-20261227.json')
    assert proof['reader'] == digest(reader/script)
    release = {r['path']:r['name'] for r in read(site/'manifest.json')['release']}
    packages = []
    summary = {}
    for name, h in proof['downloads'].items():
        member = f'labs/{name}/{name}.zip'
        package = site/'release'/release[member] if member in release else site/'pages'/member
        assert digest(package) == h
        assert f'{name}.zip' in contents and f'{name}.zip' in lesson
        assert digest(reader/'docs/public'/member) == h
        packages.append(package)
        summary[member] = dict(sha256=h,bytes=package.stat().st_size,location=package.relative_to(site).as_posix())
    assert len(packages) == 2
    def run(*args):
        return subprocess.check_output([sys.executable,'-I','-B','-S','-X','utf8',reader/script,*args],cwd=work,timeout=150)
    output = run(*packages)
    assert sha256(output).hexdigest() == digest(work/'sample-origins.log') == record['actions']['sample-origins']['log']
    assert output == b''.join(run(p) for p in packages)
    raw = run('--json',*packages)
    assert raw == run('--json')
    rows = {r['package']:r for r in json.loads(raw)}
    assert set(rows) == set(proof['downloads'])
    speech, image = rows['speech-generation'], rows['cifar-native-sampling']
    assert len(speech['files']) == proof['voiceFiles'] == 29
    assert speech['generated'] == 195 and speech['represented_requests'] == 94
    assert len(speech['files']['D03-0011.flac']['wav_requests']) == 6
    assert image['displayed'] == proof['rgbPositions'] == 156
    assert image['packaged_pngs'] == 12 and image['distinct_rgb'] == 128
    write(work/'lab-pair.json',dict(manifest=record['manifest'],source=record['source'],
          reader=digest(reader/script), packages=summary, jsonDigest=sha256(raw).hexdigest(),
          text=digest(work/'sample-origins.log'), proof=digest(HERE/'sample-origins-20261227.json')))


def graph(work):
    site, record = locate(work)
    reader, _ = project.locate(work)
    # The call extracts the examples from the author source. Bind all inputs to
    # the independent checkout before evaluating either example with its ZIP.
    for name, h in FINAL['rendered']['docs'].items():
        assert digest(reader/name) == h == digest(ROOT/name)
    assert digest(reader/directory.path) == FINAL['graph']['catalog'] == digest(ROOT/directory.path)
    directory.locate = locate
    chapters.graph(work)
    found = read(work/'directory-checked.json')
    assert found == dict(FINAL['graph'],manifest=record['manifest'])
    render = read(work/'examples-checked.json')
    assert render['stagedZip'] == FINAL['rendered']['stagedZip']
    for name, row in render['articles'].items():
        for key in ('anchors','links'):
            assert row[key] == FINAL['rendered']['articles'][name][key]
    # Preserve the acquisition commit of the earlier link checks. No new HTTP
    # result is inferred from the identical links in this candidate.
    earlier = read(project.stage.receipt)['paperRoutes']
    assert earlier['source'] == project.BASE and earlier['rendered'] == found['original']
    assert earlier['program'] == digest(directory.papers.SELF)
    write(work/'paper-links.json',dict(earlier, source=project.PIN,reader=record['source'],
          manifest=record['manifest'],catalog=found['catalog'],rendered=found['original'],
          previousNetworkAt=earlier['source'],networkRechecked=False))
    samples(work, site, reader, record)


def terms(work, reader, record, titles):
    for name, filename, key, count in [
          ('paper-companions-20261227','companion-terms','reading',4),
          ('model-chapters-20261227','chapter-terms','current',8)]:
        source = HERE/(name+'.mjs')
        script = reader/source.relative_to(ROOT)
        assert digest(script) == digest(source) == FINAL[key]['script']
        subprocess.run(['node',script,work],cwd=reader,check=True)
        report = read(work/(filename+'.json'))
        assert report['index'] == titles['entry'] and report['commit'] == record['source']
        assert report['manifest'] == record['manifest'] and report['script'] == digest(script)
        assert report['rows'] == FINAL[key]['rows'] and len(report['rows']) == count
        assert all(v['rank'] == 1 for v in report['rows'])


def browsers(work, cli):
    directory.locate = locate
    directory.browser(work,cli)
    chapters.browser(work,cli)


def collect(work, result):
    manifest = result['manifest']
    values = {}
    for key, name in [('pages','directory-checked'),('examples','examples-checked'),
                      ('samples','lab-pair'),('reading','companion-terms'),('new','chapter-terms'),
                      ('directory','directory-browser'),('chapters','chapters-browser')]:
        values[key] = read(work/(name+'.json'))
        assert values[key]['manifest'] == manifest
    assert values['samples']['source'] == result['source']
    assert values['pages']['links'] == result['graph']['links']
    assert len(values['pages']['companions']) == 32
    assert len(values['examples']['articles']) == 4
    assert values['samples']['text'] == result['build']['actions']['sample-origins']['log']
    for key, count in [('directory',8), ('chapters',16)]:
        report = values[key]
        assert not report['errors'] and len(report['pictures']) == count
        assert [v['width'] for v in report['visits']] == [320,390,768,1280]
        for picture in report['pictures']:
            assert digest(work/picture['file']) == picture['sha256']
    assert values['directory']['script'] == digest(directory.js) == CITATIONS['browser']['script']
    assert values['chapters']['script'] == digest(work/'mobile-test.js') == FINAL['browser']['script']
    for visit in values['directory']['visits']:
        assert len(visit['outcomes'])==12 and visit['sizes']['second']==32 and not visit['requests']
    tables = [t for v in values['chapters']['visits'] for t in v['tables']]
    assert len(tables)==12 and sum(t['cells'] for t in tables)==180
    assert all(not t['delta'] and not t['clipped'] and not t['fragments'] for t in tables)
    rebuilt = result['search']['rebuilt']
    assert rebuilt['parts']==188 and rebuilt['documents']==9669
    return dict(program=digest(SELF), author=digest(AUTHOR), manifest=manifest, packageReadback=True,
                indexParts=rebuilt['parts'], data=values)
