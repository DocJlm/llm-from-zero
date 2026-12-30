"""Probe the clean URLs of the tested local release, including the exact public-checker route list."""
from importlib import import_module
from pathlib import Path
from unittest.mock import patch
import json
import subprocess
import sys

from part17_reader_zip import ROOT,HERE,digest,read,write
probe=import_module('reader-integrated-20261230-browser')
site=probe.site
SELF=Path(__file__).resolve()


def verify(work):
    repo,mark,stage=site.locate(work,True)
    tool='publishing/check_site.py'
    assert digest(ROOT/tool)==digest(repo/tool)
    assert site.git(repo,'show',mark['source']+':'+tool)==(repo/tool).read_bytes()
    http=probe.http
    port=http.PORT+17
    holder=work/'check-local'
    holder.mkdir(exist_ok=True)
    with patch.object(http,'PORT',port),http.serve(holder,stage/'pages'):
        raw=subprocess.check_output([sys.executable,'-B','-X','utf8',tool,str(work/'package'),
                                     '--local-port',str(port)],cwd=repo,env=site.driver.prev.clean_env(),timeout=600)
    local=json.loads(raw)
    assert not local['online'] and local['origin']==f'http://127.0.0.1:{port}'
    assert local['commit']==mark['source'] and local['checker']==digest(repo/tool)
    assert local['transport']==mark['transport']['prepared']['gzip_sha256']
    assert local['tag']==site.driver.prev.PREVIEW
    counts=local['counts']
    for k,n in dict(course=180,paper=152,model=103,lab=117,resource=1,navigation=7,root=1,metadata=3,
                    search_index=1,search_part=195).items():
        assert counts[k]==n,(k,counts)
    assert counts['entry_asset']>0 and local['checks']==sum(counts.values())
    write(work/'addresses.json',dict(manifest=mark['manifest'],driver=digest(SELF),result=local))
    print('matched local addresses',counts,local['checks'],sum(local['bytes'].values()),flush=True)


if __name__=='__main__':
    if not __debug__:raise ValueError('Enable assertions')
    view,_=site.build.change.base.reopen(sys.argv[1])
    verify(view.parent)
