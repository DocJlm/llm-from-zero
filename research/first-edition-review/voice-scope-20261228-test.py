"""A two-file fixture checks both acceptance and rejection of one unreachable clip."""
from importlib import import_module
from tempfile import TemporaryDirectory
from pathlib import Path
if not __debug__:
 raise ValueError("Enable assertions")
s=import_module("voice-scope-20261228")
result=s.verify_receipts()
git=s.git
with TemporaryDirectory() as tmp:
 f=Path(tmp)
 git(f,'init','-q','--initial-branch=sample')
 for key in (s.history.ZIP,s.history.MEDIA+'CREDITS.txt'):
  target=f/key
  target.parent.mkdir(exist_ok=True,parents=True)
  target.write_bytes(git(s.root,'show',s.pin+':'+key))
 git(f,'-c','core.autocrlf=false','add','--','docs')
 git(f,'-c','user.name=fixture','-c','user.email=fixture@example.invalid','-c','commit.gpgsign=false','commit','-q','-m','temporary verification fixture')
 check=lambda:s.check_objects(f,set(result['excluded']),result['current'])
 check()
 oid=next(k for k,v in result['excluded'].items() if v.endswith('.flac'))
 assert git(f,'hash-object','-w','--stdin',data=git(s.root,'cat-file','blob',oid)).strip().decode()==oid
 assert oid not in s.history.paths(git(f,'rev-list','--objects','--no-object-names','--all'))
 try: check()
 except ValueError as e:
  assert ' 1 ' in str(e)
  print('detected a single unreachable file')
 else: raise RuntimeError('old blob accepted')
assert not Path(tmp).exists()
