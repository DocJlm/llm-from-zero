"""Bind the production pages, browser observations and downloaded reader package."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request
import zipfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
SCRATCH = ROOT / '.references/stock-pages-v1'
DIST = ROOT / 'docs/.vitepress/dist'
SLUGS = ['models/codestral', 'papers/fill-in-middle', 'labs/stock-infilling']
FRONT = '1bee7378'


def digest(data):
    return sha256(data).hexdigest()


def get(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def main():
    build, tests, browser, controls, reader = [get(n) for n in ('build','tests','browser','controls','reader')]
    assert build['exit'] == tests['exit'] == 0 and '# pass 506' in tests['tail']
    log = (SCRATCH/'build.log').read_bytes()
    assert digest(log) == build['sha256'] and b'428 articles, 7 navigation pages' in log
    assert len(browser['layouts']) == 28 and not browser['errors']
    widths = [control for layout in browser['layouts'] for control in layout['optionWidths']]
    assert len(widths) == 36 and all(x['available']+1 >= x['naturalWidth'] for x in widths)
    assert len(browser['bookmarks']) == 3 and len(browser['searches']) == 3 and len(browser['links']) == 7
    assert len(controls['cases']) == 48 and all(controls[key] for key in ('copy','sidebar','keyboardEvent','focused'))
    assert reader['commands'][0]['predictions'] == 1152 and reader['commands'][2]['exact_replay']
    filename = browser['download']
    assert filename == 'stock-infilling.zip'
    rel = 'labs/stock-infilling/' + filename
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open('http://127.0.0.1:4265/llm-from-zero/'+rel, timeout=20) as response:
        assert response.status == 200
        raw = response.read()
    paths = [ROOT/'docs/public'/rel, DIST/rel, SCRATCH/'browser.zip']
    assert all(p.read_bytes()==raw for p in paths) and digest(raw)==reader['package_sha256']
    with zipfile.ZipFile(paths[-1]) as package:
        assert len(package.namelist())==reader['members']==12 and package.testzip() is None
    docs = {}
    for slug in SLUGS:
        src = 'docs/zh-cn/'+slug+'.md'
        raw_src = (ROOT/src).read_bytes()
        frozen = subprocess.check_output(['git','show',FRONT+':'+src],cwd=ROOT)
        assert frozen == raw_src
        html = (DIST/('zh-cn/'+slug+'.html')).read_bytes()
        docs[slug] = {'source_sha256':digest(raw_src),'html_sha256':digest(html)}
    widget = {}
    for src in ('docs/.vitepress/theme/components/StockInfillingLab.vue','docs/.vitepress/theme/data/stock-infilling.json'):
        frozen = subprocess.check_output(['git','show',FRONT+':'+src],cwd=ROOT)
        assert frozen == (ROOT/src).read_bytes()
        widget[src] = digest(frozen)
    visual = HERE/'visual'
    visual.mkdir(exist_ok=True)
    screenshots = {}
    names = [Path(n).name for n in browser['screenshots']] + ['keyboard-320.png']
    assert len(set(names)) == 7
    for name in names:
        image = SCRATCH/name
        assert image.read_bytes().startswith(bytes.fromhex('89504e470d0a1a0a'))
        shutil.copyfile(image, visual/name)
        screenshots[name] = digest(image.read_bytes())
    result = {'scope':'Three local production pages, links, download, reading controls and stock widget.',
              'frontend_commit':FRONT,'articles':428,'navigation_pages':7,'production_seconds':build['seconds'],
              'tests_passed':506,'native_select_width_checks':len(widths),'layouts':len(browser['layouts']),'bookmarks':len(browser['bookmarks']),
              'exercises_opened':9,'searches':len(browser['searches']),'links_clicked':len(browser['links']),
              'widget_cases_compared':len(controls['cases']),'console_errors':browser['errors'],
              'console_warnings':browser['warnings'],'download_sha256':digest(raw),'download_bytes':len(raw),
              'zip_members':reader['members'],'replayed_cpu_predictions':1152,'docs':docs,'widget_sources':widget,'screenshots':screenshots,
              'large_chunk_warning':b'larger than 500 kB' in log,'online_release_verified':False}
    (HERE/'acceptance.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print({k:v for k,v in result.items() if k not in ('docs','screenshots')})


if __name__ == '__main__':
    main()
