"""Compare every local Pages route to the reviewed bytes without duplicating the site on disk."""
from importlib import import_module
from pathlib import Path
from collections import Counter
import sys
import re
from part17_reader_zip import HERE,digest,read,write

transport=import_module("preview-transport")


def check(work,stem,port):
    assert 1024<port<65536 and re.fullmatch("[a-z0-9-]+",stem)
    verified=read(HERE/(stem+"-checked.json"))
    assert port==read(HERE/(stem+"-assets-pages.json"))["port"]
    proof,rows,_,zips=transport.inventory(work,stem)
    assert proof["commit"]==verified["commit"] and not proof["uploaded"]
    assert proof["site"]["files"]==len(rows) and proof["site"]["remote"]==len(zips)
    routes=transport.check_site.page_paths()
    assert routes.keys()<=rows.keys()
    assert len({target for kind,target in routes.values()})==len(routes)
    kinds=Counter(kind for kind,target in routes.values())
    for key,(_,value) in rows.items():
        if re.fullmatch(r"assets/search/[a-f0-9]{32}\.json",key):
            assert key==f"assets/search/{value[:32]}.json"
            kinds["search_part"]+=1
        if re.fullmatch(r"assets/chunks/@localSearchIndexroot\.[^/]+\.js",key):
            kinds["search_index"]+=1
    assert kinds["search_part"] and kinds["search_index"]==1 and kinds["root"]==1
    print("Reading",len(rows),proof["site"]["bytes"],flush=True)
    via_http=transport.remaining(port,rows,{})
    assert via_http["bytes"]==proof["site"]["bytes"] and via_http["files"]==len(rows)
    return dict(commit=proof["commit"],port=port,local_only=True,uploaded=False,packaged=False,
                driver=digest(Path(__file__)),inputs=proof,clean_and_search=kinds,reader=via_http,
                scope="Loopback GETs for every clean page path and every other asset with size and SHA-256. No tar, restore, remote Release or Pages check.")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    result=check(Path(sys.argv[1]).resolve(strict=True),sys.argv[2],int(sys.argv[3]))
    write(HERE/(sys.argv[2]+"-http.json"),result)
    print(result["reader"])
