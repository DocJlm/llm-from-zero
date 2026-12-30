"""Read every staged Pages file through a loopback HTTP server and compare to the reviewed release."""
from collections import Counter
from hashlib import sha256
from http.client import HTTPConnection
from importlib import import_module
from pathlib import Path
from urllib.parse import quote
from unittest.mock import patch
import json
import sys

from part17_reader_zip import ROOT,HERE,read,write,digest

probe=import_module('reader-integrated-20261230-browser')
site=probe.site
SELF=Path(__file__).resolve()


def stream(work,root,mark,stage,port):
    payload=stage/'pages'
    skip=mark['transport']['prepared']['excluded']
    assert set(skip)=={'labs/145-expert-cache/.gitignore','labs/146-mode-boundaries/.gitignore'}
    catalog=read(root/site.earlier.CATALOG)
    routes={'zh-cn/'+item['slug']+'.html':item['link'][1:] for item in catalog}
    routes['index.html']=''
    assert len(routes)==561
    files={p.relative_to(payload).as_posix() for p in payload.rglob('*') if p.is_file()}-skip.keys()
    assert routes.keys()<=files and len(files)==6259
    conn=HTTPConnection('127.0.0.1',port,timeout=45)
    bysuffix=Counter()
    sizes=Counter()
    names=set()
    received=[]
    try:
        for i,path in enumerate(sorted(files),1):
            url='/llm-from-zero/'+quote(routes.get(path,path),safe='/@-._~')
            assert url not in names
            names.add(url)
            conn.request('GET',url,headers={'Accept-Encoding':'identity'})
            with conn.getresponse() as res:
                assert res.status==200 and not res.getheader('Location'),(path,res.status)
                assert not res.getheader('Content-Encoding') or res.getheader('Content-Encoding')=='identity'
                actual=sha256()
                size=0
                limit=(payload/path).stat().st_size
                while part:=res.read(1024**2):
                    size+=len(part)
                    assert size<=limit,path
                    actual.update(part)
                assert size==limit and digest(payload/path)==actual.hexdigest(),path
            received.append([path,size,actual.hexdigest()])
            group=Path(path).suffix
            bysuffix[group]+=1
            sizes[group]+=size
            if i%1500==0:print('served and read',i,sum(sizes.values()),flush=True)
    finally:
        conn.close()
    raw=json.dumps(received,ensure_ascii=False,separators=(',',':')).encode()
    tree=dict(files=len(received),bytes=sum(sizes.values()),sha256=sha256(raw).hexdigest())
    assert tree==mark['transport']['prepared']['tree_deployed']==mark['transport']['read_back']
    assert bysuffix['.zip']==172 and bysuffix['.html']==563 and bysuffix['.js']==1375
    assert digest(stage/'manifest.json')==mark['manifest']
    return dict(driver=digest(SELF),manifest=mark['manifest'],source=mark['source'],
                tree=tree,clean=len(routes),paths=len(names),files=bysuffix,bytes=sizes,online=False)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=site.build.change.base.reopen(sys.argv[1])
    work=view.parent
    root,mark,stage=site.locate(work,True)
    folder=work/'all-local'
    folder.mkdir(exist_ok=True)
    port=probe.http.PORT+18
    with patch.object(probe.http,'PORT',port),probe.http.serve(folder,stage/'pages'):
        result=stream(work,root,mark,stage,port)
    write(work/'served.json',result)
    print('local download tree',result['tree'],flush=True)
