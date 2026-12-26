"""Link new visual notes to the fixed corpus. Only human observations belong in the ledger."""
from base64 import b64encode
from collections import defaultdict
from functools import lru_cache
from pathlib import Path
import json

import systems_media_evidence as m
import systems_detached_media as cache

REPO='datawhalechina/hello-agents'
PIN='b4aca1af44b7a492b4bfdec5aa100d556c65db54'
WORK=cache.cache_root()/'.references'/'hello-agents-views-20261226'
PREVIEW=[2215,2216,2218,2219,2238,2239,2255,2317,2360]


def render(cli, work):
    from importlib import import_module
    import sys
    sys.path.insert(0,str(m.D.parent/'first-edition-review'))
    drive = import_module('kimi-sparse')
    assert not work.resolve().is_relative_to(m.D.parents[1])
    work.mkdir(exist_ok=False,parents=True)
    table = dict(enumerate(m.rows(m.TABLE),1))
    images = []
    for i in PREVIEW:
        raw = m.verified(table[i])
        mime = {'.svg':'svg+xml','.ico':'x-icon','.png':'png'}[Path(table[i]['path']).suffix]
        images.append([i,mime,b64encode(raw).decode()])
    js = """async page=>{
      const inputs=__DATA__, dest=__DEST__, out=[]
      await page.route('**/*', route=>route.abort())
      await page.setViewportSize({width:1900,height:1080})
      for(const [id,mime,b64] of inputs){
        await page.setContent('<meta charset="utf-8"><body style="margin:0;background:white"><img src="data:image/'+mime+';base64,'+b64+'"></body>')
        const picture=page.locator('img')
        await picture.evaluate(img=>img.decode())
        if(id!==2255) await picture.evaluate(img=>{img.style.width=(img.naturalWidth<100?img.naturalWidth*4:img.naturalWidth*2)+'px'})
        await picture.screenshot({path:dest+'/'+id+'.png'})
        out.push(id)
      }
      return {result:out}
    }"""
    script = work/'preview.js'
    script.write_text(js.replace('__DATA__',json.dumps(images)).replace('__DEST__',json.dumps(work.as_posix())),'utf8')
    assert drive.exercise(str(cli),script)['result']==[i for i,_,_ in images]
    for i,_,_ in images:
        print(i,m.picture((work/f'{i}.png').read_bytes()))


class Corpus(m.Corpus):
    @lru_cache(None)
    def document(self,repo,path):
        return super().document(repo,path)


def review(program, upstream, expected, ids):
    if not __debug__:
        raise RuntimeError('Assertions required')
    previous=m.MAN/(upstream+'.json')
    assert m.digest(previous.read_bytes())==expected
    before=m.read(previous)
    version=m.tree(REPO)[0]
    assert version==before['inputs'][REPO] and version['commit']==PIN
    c=Corpus()
    files=list(before['progress']['notes'])
    assert m.progress(files,c.media)==before['progress']
    ledger=program.stem+'.jsonl'
    notes=m.rows(m.D/ledger)
    assert [v['row'] for v in notes]==sorted(ids)
    progress=m.progress(files+[ledger],c.media)
    assert before['progress']['outside']-progress['outside']==len(ids)
    groups=defaultdict(list)
    for i in sorted(ids):
        row=c.media[i]
        assert row['repository']==REPO
        m.original(row)
        groups[row['blob_sha']].append(i)
    previews=(WORK/'preview.js').read_text('utf8')
    images=[]
    prior={r['pending']:r['known'] for r in m.read(m.MAP)['matching_blobs']}
    for key,rows in groups.items():
        i=rows[0]
        item=c.media[i]
        raw=m.verified(item)
        suffix=Path(item['path']).suffix
        if suffix in ('.svg','.ico'):
            assert i in PREVIEW
            meta=dict(bytes=len(raw),sha256=m.digest(raw),encoding=suffix[1:].upper())
        else:
            meta=m.picture(raw)
        if i in PREVIEW:
            mime={'.png':'png','.svg':'svg+xml','.ico':'x-icon'}[suffix]
            assert json.dumps([i,mime,b64encode(raw).decode()]) in previews
            meta.update(preview=m.picture((WORK/f'{i}.png').read_bytes()))
        loc=[]
        for j in rows:
            r=c.media[j]
            assert r['bytes']==len(raw)
            for k in prior.get(j,[]):
                m.original(c.media[k])
                assert c.media[k]['blob_sha']==key
            refs=[]
            for source in r.get('source_references',[]):
                name=source['path']
                body=c.document(REPO,name)
                hits=list(m.anchors(body,name,r['path']))
                assert hits,(j,name)
                refs.extend(hits)
            loc.append(dict(row=j,refs=refs,prior=prior.get(j,[])))
        images.append(dict(representative=i,blob=key,locations=loc,**meta))
    result=dict(previous=dict(file=previous.name,sha256=expected),inputs={REPO:version},
                table=m.digest(m.TABLE.read_bytes()),script=m.digest(program.read_bytes()),
                helpers={Path(f).name:m.digest(Path(f).read_bytes()) for f in (__file__,m.__file__,cache.__file__)},
                images=images,progress=progress)
    return c,result


def finish(program,c,result):
    result.update(sources=list(c.used.values()))
    paths=[loc for row in result['images'] for loc in row['locations']]
    print(len(paths),'positions',len(result['images']),'images',len(c.used),'documents',
          sum(len(loc['refs']) for loc in paths),'refs',result['progress']['outside'],'outside')
    (m.MAN/(program.stem+'.json')).write_bytes((json.dumps(result,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode())


if __name__=='__main__':
    import sys
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Run with assertions enabled and a local Playwright CLI path')
    with cache.detached():
        render(Path(sys.argv[1]),WORK)
