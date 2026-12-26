"""Trace co-creation illustrations and recompute one aggregate from fixed example rows."""
from pathlib import Path
import json
import re

from systems_figure_checks_20261226 import m,cache,review,finish,REPO

SELF=Path(__file__).resolve()
PRIOR='hello-agents-metric-versions-20261226'
CHECK='ab806e7ed5afd4d42bcfdc361578564bbf046e46a4ab85e994819d54a8b34838'
SYMBOLS=cache.cache_root()/'.references'/'hello-agents-symbols-20261226'


def symbols(cli,dest):
    import sys
    from importlib import import_module
    sys.path.insert(0,str(m.D.parent/'first-edition-review'))
    drive=import_module('kimi-sparse')
    dest.mkdir(exist_ok=False)
    table=dict(enumerate(m.rows(m.TABLE),1))
    raw=m.verified(table[2216]).decode()
    allowed=['bluesky-icon','discord-icon','documentation-icon','github-icon','social-icon','x-icon']
    assert re.findall(r'<symbol id="([^"]+)"',raw)==allowed and '<script' not in raw
    js="""async page=>{
      await page.route('**/*',route=>route.abort())
      await page.setViewportSize({width:680,height:115})
      const ids=__IDS__, source=__RAW__
      const uses=ids.map((id,i)=>'<use href="#'+id+'" x="'+(i*110+7)+'" y="7" width="96" height="96" />').join('')
      await page.setContent('<meta http-equiv="Content-Security-Policy" content="default-src '+String.fromCharCode(39)+'none'+String.fromCharCode(39)+'"><div hidden>'+source+'</div><svg width="665" height="105" fill="black" color="black">'+uses+'</svg>')
      await page.screenshot({path:__OUT__})
      return {result:await page.locator('use').count()}
    }"""
    code=dest/'view.js'
    code.write_text(js.replace('__IDS__',json.dumps(allowed)).replace('__RAW__',json.dumps(raw)).replace('__OUT__',json.dumps((dest/'symbols.png').as_posix())),'utf8')
    assert drive.exercise(str(cli),code)['result']==6


def aggregate(c):
    path=c.media[2201]['path'].rsplit('/',1)[0]+'/setup_database.sql'
    rows=c.document(REPO,path).decode().splitlines()
    assert [s.split()[0] for s in rows[7:11]]==['ID','NAME','DEPARTMENT','SALARY']
    assert 'AVG(e.SALARY)' in rows[71] and 'd.NAME = e.DEPARTMENT' in rows[73]
    keys=set()
    group=[]
    for j,line in enumerate(rows,1):
        if line.startswith('INSERT INTO EMPLOYEES VALUES'):
            row=re.match(r"INSERT INTO EMPLOYEES VALUES \((\d+), '[^']+', '([^']+)', (\d+), ",line)
            assert row and row[1] not in keys
            keys.add(row[1])
            if row[2]=='IT':
                group.append((j,int(row[3])))
    assert len(keys)==10 and [j for j,_ in group]==[45,46,49,52]
    total=sum(v for _,v in group)
    assert len(group)==4 and total==59000 and total/len(group)==14750
    return dict(file=path,lines=[7,11,45,54,71,75],rows=len(keys),selected=len(group),total=total,
                mean=total//len(group),displayed_mean=14750,executed_sql=False)


def main():
    with cache.detached():
        c,result=review(SELF,PRIOR,CHECK,[i for i in range(2201,2246) if i!=2208])
        assert len(result['images'])==42
        shared,=[r for r in result['images'] if len(r['locations'])>1]
        assert [r['row'] for r in shared['locations']]==[2239,2240,2241]
        ids=[r['representative'] for r in result['images'] if not any(t['refs'] for t in r['locations'])]
        assert len(ids)==19
        raw=m.verified(c.media[2216]).decode()
        declared=re.findall(r'<symbol id="([^"]+)"',raw)
        code=(SYMBOLS/'view.js').read_text('utf8')
        assert len(declared)==6 and json.dumps(raw) in code and json.dumps(declared) in code
        result['icon_preview']=dict(ids=declared,picture=m.picture((SYMBOLS/'symbols.png').read_bytes()))
        result['without_direct_ref_representatives']=ids
    # This companion file belongs to the primary fixed cache, unlike the larger detached images.
    result['sample']=aggregate(c)
    assert len(c.used)==10
    assert 14+1+0==15
    finish(SELF,c,result)


if __name__=='__main__':
    import sys
    if not __debug__:
        raise RuntimeError('Assertions required')
    if len(sys.argv)>1:
        with cache.detached():
            symbols(Path(sys.argv[1]),SYMBOLS)
    main()
