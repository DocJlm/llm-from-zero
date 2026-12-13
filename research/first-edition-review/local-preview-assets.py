"""Exercise all deferred files on the loopback preview and compare the exact Git blob IDs."""
from collections import Counter
from hashlib import sha1,sha256
from http.client import HTTPConnection
from pathlib import Path
import subprocess
import sys
from urllib.parse import quote

from part17_reader_zip import HERE,ROOT,digest,read,write


def check(work,kind,port):
    assert kind in ["normal","pages"]
    stamp = work/(kind+"-preview.json")
    receipt = read(stamp)
    assert receipt["kind"]==kind and not receipt["deployable"] and not receipt["uploaded"]
    tree = subprocess.check_output(["git","ls-tree","-rz",receipt["commit"]+":docs/public"],cwd=ROOT)
    known = {}
    for line in tree.decode().strip("\0").split("\0"):
        info,path = line.split("\t")
        known[path] = info.split()[-1]
    assert len(known)==receipt["checkedFiles"]
    connection = HTTPConnection("127.0.0.1",port,timeout=70)
    base = "/llm-from-zero/"
    types = {".png":"image/png",".txt":"text/plain",".json":"application/json",".zip":"application/zip"}
    size = 0
    requests = Counter()
    manifest = sha256()
    paths = set()
    blocked = 0
    try:
        for item in receipt["virtual"]:
            name = item["path"]
            assert known[name]==item["git"] and name not in paths and not (work/kind/name).exists()
            paths.add(name)
            suffix = Path(name).suffix
            route = base+quote(name)
            connection.request("GET",route)
            response = connection.getresponse()
            assert response.status==200 and response.getheader("Content-Type").split(";")[0]==types[suffix],name
            assert int(response.getheader("Content-Length"))==item["bytes"]
            h = sha1(f"blob {item['bytes']}\0".encode())
            body = sha256()
            length = 0
            while chunk:=response.read(1<<18):
                h.update(chunk)
                body.update(chunk)
                length+=len(chunk)
            assert length==item["bytes"] and h.hexdigest()==known[name],name
            if suffix==".zip":
                assert body.hexdigest()==item["sha256"]
            manifest.update((body.hexdigest()+"  "+name+"\n").encode())
            requests[suffix]+=1
            size+=length
        assert requests[".png"]+requests[".txt"]+requests[".json"]==receipt["deferredChecks"]
        if kind=="pages":
            spec = read(ROOT/"scripts/pages-downloads.json")
            for item in spec["release"]+spec["history"]:
                name = item["path"]
                assert name not in paths and not (work/kind/name).exists()
                connection.request("HEAD",base+quote(name))
                response = connection.getresponse()
                assert response.status==404,(name,response.status)
                response.read()
                blocked+=1
        assert receipt["logical"]["bytes"]==size+receipt["tree"]["bytes"]
    finally:
        connection.close()
    return dict(driver=digest(Path(__file__)),commit=receipt["commit"],stamp=digest(stamp),kind=kind,port=port,
                deferred_by_suffix=requests,bytes=size,checked=len(paths),sha256_list=manifest.hexdigest(),
                excluded_head_404=blocked,local_only=True)


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("enable assertions")
    result = check(Path(sys.argv[1]),sys.argv[2],int(sys.argv[3]))
    write(Path(sys.argv[4]),result)
    print(result)
