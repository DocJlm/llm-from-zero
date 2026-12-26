"""Bind observations to the fixed all-in-rag tree. Do not run any upstream commands."""
from collections import defaultdict
from pathlib import Path
import json
import posixpath
import re
import sys

import systems_detached_media as cache
import systems_media_evidence as m

NAME = Path(__file__).stem
PREV = m.MAN/'all-in-rag-food-20261214.json'
CHECK = '8a7a6c6a854820b38848b0188623a797e5f4e74eaf78c7e75ff8c47295102780'
REPO = 'datawhalechina/all-in-rag'
COMMIT = '583a61b09869bc3afc4552289171f6ec188f2c76'
WORK = cache.cache_root()/'.references'/NAME
ZH = 'docs/chapter1/02_preparation.md'
EN = 'docs/en/chapter1/02_preparation.md'


def render(cli, work):
    from base64 import b64encode
    from importlib import import_module
    import sys
    sys.path.insert(0,str(m.D.parent/'first-edition-review'))
    drive = import_module('kimi-sparse')
    assert not work.resolve().is_relative_to(m.D.parents[1])
    work.mkdir(exist_ok=False,parents=True)
    table = dict(enumerate(m.rows(m.TABLE),1))
    images = []
    for i in [2165,2167,2185]:
        raw = m.verified(table[i])
        images.append([i,b64encode(raw).decode()])
    js = """async page=>{
      const inputs=__DATA__, dest=__DEST__, out=[]
      await page.route('**/*', route=>route.abort())
      await page.setViewportSize({width:1600,height:1080})
      for(const [id,b64] of inputs){
        await page.setContent('<meta charset="utf-8"><body style="margin:0;background:white"><img src="data:image/svg+xml;base64,'+b64+'"></body>')
        const picture=page.locator('img')
        await picture.evaluate(img=>img.decode())
        await picture.screenshot({path:dest+'/'+id+'.png'})
        out.push(id)
      }
      return {result:out}
    }"""
    script = work/'preview.js'
    script.write_text(js.replace('__DATA__',json.dumps(images)).replace('__DEST__',json.dumps(work.as_posix())),'utf8')
    assert drive.exercise(str(cli),script)['result']==[i for i,_ in images]
    for i,_ in images:
        print(i,m.picture((work/f'{i}.png').read_bytes()))


def check_links(src, paths, table):
    groups = defaultdict(list)
    aliases = {r['path']:i for i,r in table.items() if r['repository']==REPO}
    for j,line in enumerate(src.decode().splitlines(),1):
        for target in re.findall(r'!\[[^\]]*\]\(([^)]+)\)',line):
            fixed = posixpath.normpath(posixpath.join(posixpath.dirname(EN),target))
            assert fixed not in paths
            item = dict(line=j,target=target,resolved=fixed)
            if re.fullmatch(r'\.\./images/1_2_\d+\.webp', target):
                sibling = posixpath.join(posixpath.dirname(EN),'images',posixpath.basename(target))
                english = aliases[sibling]
                chinese = aliases[sibling.replace('docs/en/', 'docs/')]
                assert table[english]['blob_sha'] == table[chinese]['blob_sha']
                item.update(sibling=english, chinese=chinese)
                groups['misplaced'].append(item)
            elif target.endswith('/'):
                groups['directory'].append(item)
            else:
                groups['missing'].append(item)
    assert {r['sibling'] for r in groups['misplaced']} == set(range(2168,2182))
    assert len(groups['misplaced']) == 14
    return groups


def inspect():
    assert m.digest(PREV.read_bytes()) == CHECK
    old = m.read(PREV)['progress']
    corpus = m.Corpus()
    assert m.progress(list(old['notes']),corpus.media) == old
    ledger = NAME+'.jsonl'
    rows = m.rows(m.D/ledger)
    version, paths = m.tree(REPO)
    assert version['commit'] == COMMIT
    progress = m.progress([*old['notes'], ledger],corpus.media)
    assert len(rows)==60 and old['outside']==297 and progress['outside']==237
    assert REPO not in progress['by_repository']
    assert [r['row'] for r in rows] == sorted(r['row'] for r in rows)
    documents = {}
    def source(name):
        if name not in documents:
            documents[name] = corpus.document(REPO,name)
        return documents[name]
    known = {r['pending']:r['known'] for r in m.read(m.MAP)['matching_blobs']}
    images, mapping = {}, {}
    for note in rows:
        i = note['row']
        r = corpus.media[i]
        assert r['repository']==REPO
        m.original(r)
        oid = r['blob_sha']
        if oid not in images:
            assert 'same_as' not in note
            data = m.verified(r)
            if r['path'].endswith('.svg'):
                encoded = (WORK/'preview.js').read_text('utf8')
                from base64 import b64encode
                assert json.dumps([i,b64encode(data).decode()]) in encoded
                actual = dict(bytes=len(data),sha256=m.digest(data),encoding='SVG',
                              preview=m.picture((WORK/f'{i}.png').read_bytes()))
            else:
                actual = m.picture(data)
            images[oid] = dict(representative=i,blob=oid,**actual,locations=[])
        else:
            assert note['same_as']==images[oid]['representative']
        image = images[oid]
        assert image['bytes']==r['bytes']
        refs = []
        for link in r.get('source_references',[]):
            name = link['path']
            matches = list(m.anchors(source(name),name,r['path']))
            assert matches,(i,name)
            refs.extend(matches)
        for j in known.get(i,[]):
            previous = corpus.media[j]
            m.original(previous)
            assert previous['blob_sha']==oid and previous['bytes']==image['bytes']
        image['locations'].append(dict(row=i,refs=refs,prior=known.get(i,[])))
        mapping[i] = refs
    assert len(images)==41
    assert {v['representative'] for v in images.values() if v['encoding']=='SVG'}=={2165,2167,2185}
    paths_with_refs = sum(bool(v) for v in mapping.values())
    links = check_links(source(EN),paths,corpus.media)
    assert 'by-nc-sa/4.0/' in source('README.md').decode('utf8')
    for i,expected in [(2129,95),(2117,365),(2122,387),(2123,395)]:
        assert any(loc['path']==ZH and loc['line']==expected for loc in mapping[i])
    result = dict(previous=dict(file=PREV.name,sha256=CHECK),inputs={REPO:version},
                  sources=list(corpus.used.values()),images=list(images.values()),
                  paths_with_direct_references=paths_with_refs,
                  english_source=EN,english_relative_paths=links,
                  script=m.digest(Path(__file__).read_bytes()),table=m.digest(m.TABLE.read_bytes()),
                  helpers={Path(p.__file__).name:m.digest(Path(p.__file__).read_bytes()) for p in [m,cache]},
                  progress=progress)
    print('Objects',len(images),'with refs',paths_with_refs,'source files',len(documents),
          'english links',{k:len(v) for k,v in links.items()},'remaining',progress['by_repository'])
    (m.MAN/(NAME+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())


if __name__=='__main__':
    if not __debug__:
        raise RuntimeError('Assertions required')
    with cache.detached():
        if len(sys.argv)==2:
            render(Path(sys.argv[1]),WORK)
        elif len(sys.argv)!=1:
            raise SystemExit('Supply a local Playwright CLI file for first rendering only')
        inspect()
