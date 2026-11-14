"""Verify every ranking and input from the packaged Lab186 command line."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
NAME='notice-reranking'
LAB=ROOT/'labs/186-notice-reranking'
PUBLIC=ROOT/'docs/public/labs'/NAME/(NAME+'.zip')
files={n:LAB/n for n in ('README.md','run.py','check.py','notices.json','outputs.json')}
files.update({n:ROOT/n for n in ('LICENSE.md','THIRD_PARTY_NOTICES.md')})


def verify(path):
    with TemporaryDirectory() as tmp, ZipFile(path) as z:
        assert sorted(z.namelist())==sorted(NAME+'/'+n for n in files) and z.testzip() is None
        z.extractall(tmp)
        folder=Path(tmp)/NAME
        for name,src in files.items(): assert (folder/name).read_bytes()==src.read_bytes()
        args=[sys.executable,'-B','-X','utf8']
        actual=json.loads(subprocess.check_output(args+['check.py'],cwd=folder))
        assert len(actual)==16 and actual==json.loads((HERE/'rankings.json').read_bytes())
        for r in actual:
            cli=['--model',r['model'],'--question',r['query'],'--layout',r['layout'],'--cap',str(r['cap'])]
            out=json.loads(subprocess.check_output(args+['run.py']+cli,cwd=folder))
            assert [n['notice'] for n in out['ranked']]==r['ranking']
            assert out==json.loads(subprocess.check_output(args+['run.py']+cli,cwd=LAB))
    return dict(bytes=path.stat().st_size,sha256=sha256(path.read_bytes()).hexdigest(),members=len(files),states=len(actual))


if __name__=='__main__':
    PUBLIC.parent.mkdir(parents=True,exist_ok=True)
    with ZipFile(PUBLIC,'w') as z:
        for name,path in sorted(files.items()):
            entry=ZipInfo(NAME+'/'+name,(2026,11,14,0,0,0))
            entry.create_system=3
            entry.external_attr=0o100644<<16
            z.writestr(entry,path.read_bytes(),compress_type=ZIP_DEFLATED)
    result=verify(PUBLIC)
    (HERE/'reader.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print(result)
