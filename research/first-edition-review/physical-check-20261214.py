"""Bind a newly materialized rehearsal to physical files, previous semantic checks and HTTP reads."""
from hashlib import sha256
from importlib import import_module
import json
from pathlib import Path
import re
import sys

from part17_reader_zip import HERE,ROOT,digest,read,write

sys.path.insert(0,str(ROOT/'publishing'))
import prepare
import site_release

driver = import_module('physical-stage-20261214')
TOOLS = '1ce84a458f33a2b5dd03887a82bb82b4d7deca73'
BASE = '0f2391e63844047e88514a11c2797411c8e661af'
def compare(old, stage, query):
    prev = old/'pages'
    now = stage/'pages'
    index = read(HERE/'routes-index.json')
    stamp = old/'pages-preview.json'
    assert index['localPreview']['pages']==digest(stamp) and index['commit']==BASE
    record = read(stamp)
    assert record['commit']==BASE and not record['uploaded']
    mapped = {row['path'] for row in record['virtual']}
    def entries(path):
        return {p.relative_to(path).as_posix():p for p in prepare.payload.enumerate_files(path)}
    before = entries(prev)
    after = entries(now)
    before_rows = {k:(f.stat().st_size,digest(f)) for k,f in before.items()}
    previous = read(HERE/'routes-joined.json')
    assert digest(HERE/'routes-transport.json')==previous['inputs']['transport']
    physical = read(HERE/'routes-transport.json')['prepared']['physical']
    assert prepare.tree(before_rows)==physical
    assert record['tree']=={k:physical[k] for k in ('files','bytes')}
    assert len(mapped)==3483 and mapped<=after.keys() and not mapped&before.keys()
    older = before.keys()-after.keys()
    newer = after.keys()-before.keys()-mapped
    def scripts(names):
        values={}
        for name in names:
            if not name.endswith('.js'):
                assert re.fullmatch(r'assets/search/[a-f0-9]{32}\.json',name)
                continue
            k = re.sub(r'\.[a-zA-Z0-9_-]{8}\.js$','.js',Path(name).name)
            assert k not in values
            values[k]=name
        return values
    x,y = scripts(older),scripts(newer)
    assert x.keys()==y.keys()=={'app.js','theme.js','VPLocalSearchBox.js','ContentDirectory.js',
                               'ReadingLibrary.js','@localSearchIndexroot.js'}
    assert len(older)==len(newer)==6+query['verified']['pages']['parts']
    subst={Path(x[key]).name.encode():Path(y[key]).name.encode() for key in x}
    def rename(data):
        for a,b in subst.items():
            data=data.replace(a,b)
        return data
    for key in x:
        if key=='@localSearchIndexroot.js':
            assert digest(before[x[key]])==index['pages']['index']
            assert digest(after[y[key]])==query['indexes'][1]['asset']
        else:
            assert rename(before[x[key]].read_bytes())==after[y[key]].read_bytes(),key
    body = re.compile(rb'<main\b[^>]*>(.*?)</main>',re.S)
    main = {}
    changed = []
    for key in sorted(before.keys() & after.keys()):
        src,dest=before[key].read_bytes(),after[key].read_bytes()
        if key.startswith('zh-cn/') and key.endswith('.html'):
            assert body.search(src)[1]==body.search(dest)[1],key
            main[key]=sha256(body.search(dest)[1]).hexdigest()
        if src!=dest:
            assert key.endswith('.html') and rename(src)==dest,key
            changed.append(key)
    assert len(main)==556
    return dict(old=BASE,mapped=len(mapped),identical_main=len(main),
                main_digest=sha256(json.dumps(main,sort_keys=True).encode()).hexdigest(),
                html_only_renamed_scripts=len(changed),shared_files_identical=len(before)-len(older)-len(changed),
                script_names={name:[x[name],y[name]] for name in sorted(x)},replaced_search_shards=len(older)-len(x))


def check(work,old):
    stage, = work.glob('pages-*')
    build = read(work/'build.json')
    proof = read(work/'package/receipt.json')
    http,local = read(work/'http.json'),read(work/'transport.json')
    assert proof==local['prepared']
    assert build['source']==proof['commit']==http['source']==driver.REV
    assert proof['tag']==driver.PREVIEW and proof['rehearsal'] is True
    assert not (build['uploaded'] or proof['uploaded'] or local['uploaded'] or http['uploaded'])
    assert build['manifest']==proof['manifest_sha256']==digest(stage/'manifest.json')
    assert build['driver']==digest(Path(driver.__file__)) and build['monitor']==digest(Path(driver.monitor.__file__))
    assert build['code']==0 and build['log']==digest(work/'build.log') and build['samples']==digest(work/'samples.jsonl')
    assert proof['git_objects']==build['git_objects']==driver.check_source()
    assert driver.git('diff','--name-only',BASE,driver.REV,'--',*driver.INPUTS)==''
    assert driver.git('diff','--name-only',driver.REV,TOOLS,'--',*driver.INPUTS)==''
    assert driver.git('diff','--name-only',TOOLS,'--','publishing')==''
    assert proof['driver']==digest(Path(prepare.__file__)) and proof['consumer']==digest(Path(site_release.__file__))
    assert proof['packer']==digest(Path(prepare.payload.__file__))
    assert digest(work/'package'/proof['package'])==proof['gzip_sha256']
    assert proof['public']==dict(tracked=4101,included=4052,release=29,historical=20)
    assert proof['site']['local']==169 and proof['site']['remote']==29
    assert proof['trees']['release']['files']==29 and local['local_http_responses']==30
    assert local['transferred']==proof['gzip_bytes']+proof['trees']['release']['bytes']
    assert local['tests']==19 and local['lint']['version']=='1.7.12'
    for key,sha in local['files'].items():
        parent=ROOT/('.github/workflows' if key=='pages.yml' else 'publishing')
        assert digest(parent/key)==sha
    assert http['local_only'] and not http['routes']['online'] and http['routes']['transport']==proof['gzip_sha256']
    assert http['receipt']==digest(work/'package/receipt.json')
    for name,sha in http['sources'].items():
        folder=ROOT if name=='preview.config.mjs' else ROOT/'publishing' if name=='check_site.py' else HERE
        assert digest(folder/name)==sha
    tree = proof['tree_deployed']
    assert tree==http['artifacts']==local['read_back']
    assert http['routes']['checks']+http['additional']['files']==tree['files']
    assert sum(http['routes']['bytes'].values())+http['additional']['bytes']==tree['bytes']
    assert not http['browser']['errors']
    for v in http['browser']['results']:
        assert not v['different'] and len(v['shots'])==6
        assert all(digest(work/k)==h for k,h in v['shots'].items())
    query = read(HERE/'physical-search-20261214.json')
    assert query['checker']==digest(HERE/'physical-search-20261214.mjs')
    assert query['commit']==driver.REV and query['reference']==BASE and query['manifest']==build['manifest']
    assert query['total']==query['first16Identical']==query['identicalHitSets']==758
    assert len(query['targets'])==92 and not query['tiedOrderChanges']
    for mode in ('normal','pages'):
        assert query['verified']['pages']['normalized']==read(HERE/'routes-postings.json')[mode]['verified']
    diff=compare(old,stage,query)
    report=dict(stage=build,tool_revision=TOOLS,transport=local,http=http,difference=diff,
                reviewed={p.name:digest(p) for p in [Path(__file__),HERE/'physical-search-20261214.json',
                          HERE/'routes-index.json',HERE/'routes-postings.json',HERE/'routes-search.json',
                          HERE/'routes-joined.json']},local_only=True,uploaded=False)
    write(HERE/'physical-check-20261214.json',report)
    print(tree,local['tests'],diff['identical_main'],diff['html_only_renamed_scripts'])


if __name__=='__main__':
    assert __debug__
    check(*(Path(arg).resolve(strict=True) for arg in sys.argv[1:]))
