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
SCRATCH = ROOT/'.references/proof-pages-v1'
FRONT = subprocess.check_output(['git','log','-1','--format=%H','--','docs/.vitepress/theme/components/ProofContractLab.vue'],cwd=ROOT,text=True).strip()
SLUGS = ['models/leanstral','papers/leanstral','labs/proof-contract']


def read(name):
    return json.loads((HERE/(name+'.json')).read_bytes())


def main():
    subprocess.run(['node',str(HERE/'check-search-index.mjs')],cwd=ROOT,check=True)
    build,tests,web,ui,reader = [read(n) for n in ('build','tests','browser','controls','reader')]
    build_log = (SCRATCH/'build.log').read_bytes()
    catalog = json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
    articles = sum(r['kind'] != 'navigation' for r in catalog)
    navigation = len(catalog) - articles
    assert build['exit']==tests['exit']==0 and f'{articles} articles, {navigation} navigation pages'.encode() in build_log
    assert b'--max-old-space-size=11264' in build_log
    config = (ROOT/'docs/.vitepress/config.mjs').read_bytes()
    assert b'buildConcurrency: 8' in config
    passed = int(next(line.removeprefix('# pass ') for line in tests['tail'] if line.startswith('# pass ')))
    assert sha256(build_log).hexdigest()==build['sha256'] and passed >= 507 and '# fail 0' in tests['tail']
    assert read('production-search')['indexedArticles']==articles
    assert not web['errors'] and len(web['layouts'])==28 and len(web['searches'])==len(web['bookmarks'])==3
    assert len(web['links'])==8 and len(ui['cases'])==10
    widths=[a for layout in web['layouts'] for a in layout['optionWidths']]
    assert len(widths)==12 and all(x['available']+1>=x['naturalWidth'] for x in widths)
    assert all(ui[k] for k in ('clipboard','sidebar','keyboardDisclosure','keyboardMode','reset'))
    assert sum(len(x['checked_files']) for x in ui['cases'])==30
    rel='labs/proof-contract/proof-contract.zip'
    assert web['download']==Path(rel).name
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open('http://127.0.0.1:4267/llm-from-zero/'+rel,timeout=20) as response:
        assert response.status==200
        raw=response.read()
    assert raw==(SCRATCH/'browser.zip').read_bytes()==(DIST/rel).read_bytes()==(ROOT/'docs/public'/rel).read_bytes()
    assert sha256(raw).hexdigest()==reader['zip_sha256'] and reader['all_comparisons_match']
    with ZipFile(SCRATCH/'browser.zip') as z:
        assert z.testzip() is None and len(z.namelist())==reader['members']
    inputs=['docs/zh-cn/'+slug+'.md' for slug in SLUGS]+['docs/.vitepress/theme/components/ProofContractLab.vue','labs/166-proof-contract/reference/result.json']
    lab=ROOT/'labs/166-proof-contract'
    inputs += [p.relative_to(ROOT).as_posix() for p in sorted((lab/'examples').glob('*.lean'))]
    inputs += [p.relative_to(ROOT).as_posix() for p in sorted((lab/'reference/logs').glob('[0-9]*.txt'))]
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
         'frontend_commit':FRONT,'build_config_sha256':sha256(config).hexdigest(),'node_old_space_MiB':11264,'build_concurrency':8,
         'articles':articles,'navigation_pages':navigation,'tests_passed':passed,'layouts':28,'select_width_checks':len(widths),
         'proof_mode_pairs':len(ui['cases']),'source_and_log_comparisons':30,
         'bookmarks':len(web['bookmarks']),'searches':len(web['searches']),'links_clicked':len(web['links']),'exercises_opened':9,
         'download_bytes':len(raw),'download_sha256':reader['zip_sha256'],'package_members':reader['members'],
         'browser_errors':web['errors'],'browser_warnings':web['warnings'],'large_chunk_warning':b'larger than 500 kB' in build_log,
         'searchable_articles':articles,'memory_plugin_sha256':sha256((ROOT/'docs/.vitepress/book-build-memory.mjs').read_bytes()).hexdigest(),
         'source_hashes':source_hashes,'html_hashes':{s:sha256((DIST/('zh-cn/'+s+'.html')).read_bytes()).hexdigest() for s in SLUGS},
         'screenshots':{n:sha256((visual/n).read_bytes()).hexdigest() for n in names}}
    (HERE/'acceptance.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
    print({k:v for k,v in out.items() if k not in ('source_hashes','html_hashes','screenshots')})


if __name__=='__main__':
    main()
