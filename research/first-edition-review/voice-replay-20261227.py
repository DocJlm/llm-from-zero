"""Check the voice lookup in the offline site, independent of any model inference."""
from importlib import import_module
from pathlib import Path
import json
import subprocess
import sys
from part17_reader_zip import HERE, ROOT, digest, read, write

SELF = Path(__file__).resolve()
checks = import_module('acoustic-step-20261227')
past = import_module('counted-answers-20261227')
new = SELF.with_suffix('.mjs')
driver = SELF.with_name(SELF.stem+'-browser.js')
sample = 'docs/public/labs/generated-speech'
owner = checks.owner


def locate(work):
    site, = work.glob('pages-*')
    build = read(work/'build.json')
    assert not build['uploaded'] and build['driver'] == digest(Path(owner.__file__))
    assert build['manifest'] == digest(site/'manifest.json')
    assert (build['tests'],build['publishing'],build['assets']) == (833,28,29)
    owner.confirm(build['source'])
    return site,build


checks.locate = locate


def graph(work):
    site,build = locate(work)
    root = site/'pages'
    names = {p.relative_to(root).with_suffix('').as_posix() for p in (root/'zh-cn').rglob('*.html')}
    assert len(names) == 560
    links = checks.qa.prior.check_links(root,names)
    nav = checks.qa.walk_site(root)
    assert (nav['from_first'],nav['courses'],nav['adjacent'],nav['parts']) == (553,180,179,17)
    files,refs = checks.lab.archives(site)
    assert len(files) == len(refs) == 200
    slug = 'zh-cn/course/16-multimodal/speech-generation-dialogue.html'
    data = (root/slug).read_text('utf8')
    assert data.count('id="wave-requests"') == 1 and 'katex-error' not in data
    assert 'D03-0011' in data and 'D02-0019' in data and 'D02-0131' in data
    assert data.count('class="wave-lookup"') == 1 and 'find_runs.py' in data
    assets = {f.name:digest(f) for f in (root/'labs/generated-speech').glob('*.flac')}
    assert len(assets) == 29 and assets == {f.name:digest(f) for f in (ROOT/sample).glob('*.flac')}
    past_source = read(HERE/'revised-links-20261227.json')
    catalog = ROOT/'docs/.vitepress/theme/data/catalog.json'
    assert digest(catalog) == past_source['catalog']
    assert sum(len(r['sources']) for r in read(catalog) if r['kind']=='model') == 467
    write(work/'lookup-graph.json',dict(manifest=build['manifest'],pages=len(names),links=links,nav=nav,
                                      downloads=len(files),flac=assets,catalog=digest(catalog),html=digest(root/slug)))
    print(len(names),links,nav,len(files),len(assets),flush=True)


def search(work):
    _,build = locate(work)
    past.search(work)
    subprocess.run(['node',new,work],check=True,cwd=ROOT)
    current = read(work/'voice-sections.json')
    assert current['manifest'] == build['manifest'] and current['script'] == digest(new)
    assert current['index'] == read(work/'steps-search.json')['titles']['entry']
    assert len(current['rows']) == 4 and all(r['rank'] == 1 for r in current['rows'])


def browser(work,cli):
    site,build = locate(work)
    http = checks.http
    full = ROOT/'.references/part16-voice/full/waves'
    trials = read(HERE/'part16-voice-record/trials.json')['trials']
    rows = {r['id']:r for r in trials if r['status']=='generated'}
    def wav(id):
        r = rows[id]
        path = full/(r['wav_sha256']+'.wav')
        assert digest(path) == r['wav_sha256']
        return path
    copy = work/'renamed.wav'
    copy.write_bytes(wav('D03-0011').read_bytes())
    altered = bytearray(copy.read_bytes())
    altered[-1] ^= 1
    change = work/'D03-0011.wav'
    change.write_bytes(altered)
    paths = [copy,ROOT/sample/'D03-0011.flac',wav('D02-0002'),wav('D02-0005'),
             wav(max(rows,key=lambda k:rows[k]['samples'])),change]
    inputs = [dict(file=p.as_posix(),hash=digest(p),bytes=p.stat().st_size) for p in paths]
    big = work/'too-large.wav'
    with big.open('wb') as stream:
        stream.truncate(8*1024*1024+1)
    config = dict(base=f'http://127.0.0.1:{http.PORT}/llm-from-zero/',folder=work.as_posix(),inputs=inputs,big=big.as_posix())
    script = work/'lookup.js'
    script.write_text(driver.read_text('utf8').replace('__CONFIG__',json.dumps(config)),'utf8')
    with http.serve(work,site/'pages'):
        result = http.cli_run.exercise(str(cli),script)
    assert not result['errors'], result['errors'][:4]
    assert [v['width'] for v in result['visits']] == [320,390,768,1280]
    for v in result['visits']:
        assert not v['requests'] and v['clear'] and v['example'] and v['reject'] and v['limit']
        assert len(v['files']) == 5 and all(x['overflow']<=1 for x in v['files'])
    assert [p['width'] for p in result['pictures']] == [320,320,390,768,1280]
    assert all(p['hit'] for p in result['pictures'] if p['width']==320)
    for pic in result['pictures']:
        pic['sha256'] = digest(work/pic['file'])
    result.update(manifest=build['manifest'],script=digest(driver),inputs=[{k:r[k] for k in ('hash','bytes')} for r in inputs])
    write(work/'lookup-browser.json',result)
    print([(v['width'],len(v['files'])) for v in result['visits']],flush=True)


def finish(work):
    _,build = locate(work)
    result = dict(build=build,program=digest(SELF),uploaded=False)
    for key,name in [('graph','lookup-graph'),('search','steps-search'),('previous','area-sections'),
                     ('added','voice-sections'),('browser','lookup-browser')]:
        part = read(work/(name+'.json'))
        assert part['manifest'] == build['manifest']
        result[key] = part
    assert result['browser']['script'] == digest(driver) and result['added']['script'] == digest(new)
    assert result['previous']['script'] == digest(past.app)
    for item in result['browser']['pictures']:
        assert digest(work/item['file']) == item['sha256']
    assert all(digest(work/(k+'.log')) == v['log'] for k,v in build['logs'].items())
    write(work/'lookup-ok.json',result)
    (work/'lookup-ok.json').replace(work/'verified.json')


if __name__ == '__main__':
    if not __debug__: raise RuntimeError('Enable assertions')
    {'graph':graph,'search':search,'browser':browser,'finish':finish}[sys.argv[1]](*[Path(v).resolve(strict=True) for v in sys.argv[2:]])
