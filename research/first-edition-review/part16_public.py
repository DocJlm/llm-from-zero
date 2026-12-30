"""Stream verified public material from Git, including sparse files."""
from io import BytesIO
from part11_proof import ROOT
import re, subprocess


def public_files(revision, paths):
    names=sorted(paths)
    assert len(names)==len(set(names)) and re.fullmatch('[0-9a-f]{40}',revision)
    assert all(re.fullmatch('docs/public/labs/[-a-zA-Z0-9._/]+',k) and '..' not in k and '//' not in k for k in names)
    query=''.join(f'{revision}:{key}\n' for key in names).encode()
    data=BytesIO(subprocess.check_output(['git','cat-file','--batch'],cwd=ROOT,input=query))
    for name in names:
        oid,kind,n=data.readline().split()
        assert kind==b'blob',name
        b=data.read(int(n))
        assert len(b)==int(n) and data.read(1)==b'\n'
        yield name,b
    assert data.read()==b''
