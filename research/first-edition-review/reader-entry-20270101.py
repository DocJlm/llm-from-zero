"""Replay the two commands in the reader introduction from the small ZIP only."""
from pathlib import Path
from importlib import import_module
import json
import re
import sys
import subprocess
from part17_reader_zip import ROOT
from io import BytesIO
from zipfile import ZipFile
from pathlib import PurePosixPath
from tempfile import TemporaryDirectory
if not __debug__:raise ValueError('Enable assertions')
a=import_module("reader-projects-20270101")
# Resolve the exercises via the fixed author commit without a live reader view.
# Source hashes fix this test to the same four files inspected during the transfer.
def fetch(p):
    b=a.follow.git(ROOT,'show',a.follow.PIN+':'+p)
    assert a.sha(b)==EXPECTED[p]
    return b

EXPECTED={
    "README.md": "ebe2b5cd8462d99f173638cead141a7ea7200b31a86fb14b1f3f6a5cba492075",
    "docs/public/labs/first-four-labs/first-four-labs.zip": "7f35bc9dd00ce785326e120944772e13e95873b6f57442b9ec5b31b0f1b4ca43",
    "docs/public/labs/archive-checksums.txt": "638e701d9f0a043e747e27e0523e6d7ce71dd8120a9969df3383c2dc1e3fe4c8",
    "labs/01-one-parameter/train.py": "9508d6073f45d61709b461c596f35770c38140557f4c36dd702b7e550f7df0e6"
}
intro=fetch('README.md').decode('utf8')
folder='first-four-labs'
filename='docs/public/labs/'+folder+'/'+folder+'.zip'
assert filename in intro
data=fetch(filename)
commands=re.findall(r'^python (labs/01-one-parameter/train\.py --steps [45] --rate 0\.1 --input 3)$',intro,re.M)
assert len(commands)==2
assert a.sha(data) in fetch('docs/public/labs/archive-checksums.txt').decode()
res=[]
with TemporaryDirectory(dir=ROOT/'.references',prefix='quick-start-') as tmp:
 home=Path(tmp).resolve(strict=True)
 with ZipFile(BytesIO(data)) as z:
  assert z.testzip() is None and len(z.namelist())==21
  for m in z.infolist():
   q=PurePosixPath(m.filename)
   assert not q.is_absolute() and '..' not in q.parts and q.parts[0]==folder and '\\' not in m.filename
   dest=home.joinpath(*q.parts)
   assert dest.resolve().is_relative_to(home)
   if m.is_dir():continue
   dest.parent.mkdir(parents=True,exist_ok=True)
   with dest.open('xb') as f:f.write(z.read(m))
 root=home/folder
 program='labs/01-one-parameter/train.py'
 assert (root/program).read_bytes()==fetch(program)
 for steps,cmd in enumerate(commands,4):
  args=cmd.split()
  assert args==[program,'--steps',str(steps),'--rate','0.1','--input','3']
  run=lambda extra:subprocess.check_output([sys.executable,'-B','-I',*args,*extra],cwd=root,timeout=25)
  table=run([]).decode().splitlines()
  record=json.loads(run(['--json']))
  assert len(record['history'])==steps+1 and len(table)==steps+3
  for t,row in enumerate(record['history']):
   weight=2*(1-2**(-t))
   assert row==dict(step=t,weight=weight,loss=2.5*(weight-2)**2,gradient=5*(weight-2))
  assert table[-1]==f'inference: {weight:.6f} * 3 = {3*weight:.6f}'
  assert record['inference']['prediction']==3*weight and f'**{3*weight}**' in intro
  res.append([steps,weight,3*weight])
assert not home.exists()
print(sys.version.split()[0],len(data),a.sha(data),res)
