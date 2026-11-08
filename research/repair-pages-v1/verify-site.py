"""Check the local production output, browser results and archive against the authored sources."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import urllib.request
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
DIST = ROOT/'docs/.vitepress/dist'
SCRATCH = ROOT/'.references/repair-pages-v1'
FRONT = 'cb6c1e44'
SLUGS = ['models/devstral','papers/devstral-agents','labs/repair-submissions']


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def main():
    build,tests,web,ui,reader = [read(n) for n in ('build','tests','browser','controls','reader')]
    build_log = (SCRATCH/'build.log').read_bytes()
    assert build['exit']==tests['exit']==0 and b'431 articles, 7 navigation pages' in build_log
    assert sha256(build_log).hexdigest()==build['sha256'] and '# pass 506' in tests['tail']
    assert not web['errors'] and len(web['layouts'])==28 and len(web['searches'])==len(web['bookmarks'])==3
    assert len(web['links'])==7 and len(ui['cases'])==24 and len(ui['attempts'])==18
    widths=[a for layout in web['layouts'] for a in layout['optionWidths']]
    assert len(widths)==24 and all(x['available']+1>=x['naturalWidth'] for x in widths)
    assert all(ui[k] for k in ('clipboard','sidebar','keyboardDisclosure','keyboardSelection'))
    assert sum(len(x['tests']) for x in ui['attempts'])==72
    rel='labs/repair-submissions/repair-submissions.zip'
    assert web['download']==Path(rel).name
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open('http://127.0.0.1:4266/llm-from-zero/'+rel,timeout=20) as response:
        assert response.status==200
        raw=response.read()
    assert raw==(SCRATCH/'browser.zip').read_bytes()==(DIST/rel).read_bytes()==(ROOT/'docs/public'/rel).read_bytes()
    assert sha256(raw).hexdigest()==reader['zip_sha256'] and reader['original']['replay_equal']
    with ZipFile(SCRATCH/'browser.zip') as z:
        assert z.testzip() is None and len(z.namelist())==reader['members']
    inputs=['docs/zh-cn/'+slug+'.md' for slug in SLUGS]+['docs/.vitepress/theme/components/RepairSubmissionLab.vue','labs/165-repair-submissions/cases.json','labs/165-repair-submissions/reference.json']
    source_hashes={}
    for src in inputs:
        frozen=subprocess.check_output(['git','show',FRONT+':'+src],cwd=ROOT)
        assert frozen==(ROOT/src).read_bytes()
        source_hashes[src]=sha256(frozen).hexdigest()
    visual=HERE/'visual'
    visual.mkdir(exist_ok=True)
    names=[Path(n).name for n in web['screenshots']]+['keyboard-320.png']
    assert len(names)==len(set(names))==7
    for name in names:
        shutil.copyfile(SCRATCH/name,visual/name)
    out={'scope':'Three pages in a local production build. No online release or model inference.',
         'frontend_commit':FRONT,'articles':431,'navigation_pages':7,'tests_passed':506,'layouts':28,'select_width_checks':len(widths),
         'issue_rule_pairs':len(ui['cases']),'displayed_diffs_checked':len(ui['attempts']),'displayed_test_records_checked':72,
         'bookmarks':len(web['bookmarks']),'searches':len(web['searches']),'links_clicked':len(web['links']),'exercises_opened':9,
         'download_bytes':len(raw),'download_sha256':reader['zip_sha256'],'package_members':reader['members'],
         'browser_errors':web['errors'],'browser_warnings':web['warnings'],'large_chunk_warning':b'larger than 500 kB' in build_log,
         'source_hashes':source_hashes,'html_hashes':{s:sha256((DIST/('zh-cn/'+s+'.html')).read_bytes()).hexdigest() for s in SLUGS},
         'screenshots':{n:sha256((visual/n).read_bytes()).hexdigest() for n in names}}
    (HERE/'acceptance.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print({k:v for k,v in out.items() if k not in ('source_hashes','html_hashes','screenshots')})


if __name__=='__main__':
    main()
