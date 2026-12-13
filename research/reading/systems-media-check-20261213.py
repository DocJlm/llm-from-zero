"""Test the 219 to 221 merge and rejection cases. Run from the project root."""
from pathlib import Path
from collections import Counter
import json
import shutil
import sys
D = Path('research/reading')
def rows(name):
    return [json.loads(x) for x in (D/name).read_bytes().splitlines()]
def key(r):
    return r['repository'],r['path']
media=rows('systems-corpus-media-audit.jsonl')
from tempfile import TemporaryDirectory
import subprocess
script='systems-media-context-refresh.py'
before=[json.loads(x) for x in subprocess.check_output(['git','show','7bc9a764f798baca7bf57f2c0ddea6d5ae95c443:research/reading/systems-media-context-coverage.jsonl']).decode('utf8').splitlines()]
after=rows('systems-media-context-coverage.jsonl')
assert len(before)==len(after)==len(media)
changes=[(x,y) for x,y in zip(before,after) if x!=y]
assert all(key(x)==key(y) and not x['classification_complete'] and y['classification_complete'] for x,y in changes)
assert Counter(y['context_evidence']['classification_ledger'] for x,y in changes)=={
    'systems-media-context-batch221.jsonl':78,'systems-media-context-batch220.jsonl':15}
print(len(changes),Counter(y['context_evidence']['classification_ledger'] for x,y in changes))
assert all((key(x),x['reading_status'],x['reading_scope'],x['sha256'])==(key(y),y['reading_status'],y.get('read_scope'),y['sha256']) for x,y in zip(after,media))
assert all(x['classification_complete']==(x['reading_status']!='unrecorded') for x in after)
print('previous contexts unchanged',sum(1 for x,y in zip(before,after) if x['classification_complete'] and x==y))
with TemporaryDirectory(prefix='book-media-') as work:
 b=Path(work); shutil.copyfile(D/script,b/script)
 def write(f,items): (b/f).write_text(''.join(json.dumps(i)+'\n' for i in items),'utf8')
 def check(fail,msg=''):
  result=subprocess.run([sys.executable,'-B','-X','utf8',str(b/script)],capture_output=True,text=True,encoding='utf8')
  assert (result.returncode!=0)==fail and msg in result.stderr,result.stderr
  return [(b/n).read_bytes() for n in ('systems-media-context-coverage.jsonl','systems-media-context-summary.json')]
 ctx=rows('systems-media-context-batch221.jsonl')[0]
 raw=next(r for r in media if key(r)==key(ctx))
 def mini(n): (b/'systems-corpus-audit-summary.json').write_text(json.dumps(dict(media_files=n,media_no_individual_record=0)))
 a='systems-corpus-media-audit.jsonl'; c='systems-media-context-batch221.jsonl'
 mini(1);write(a,[raw]);write(c,[ctx])
 outputs=check(False)
 for f,data,msg in [(c,[ctx,ctx],'Duplicate explicit'),(a,[raw,raw],'Duplicate media'),(c,[dict(ctx,commit='1'*40)],'Wrong revision'),(c,[dict(ctx,sha256='0'*64)],'Wrong revision'),(c,[dict(ctx,classification_evidence=[])],'missing context'),(c,[dict(ctx,path='wrong')],'no matching')]:
  write(a,[raw]);write(c,[ctx]);write(f,data)
  assert outputs==check(True,msg)
  print('rejected',msg)
 write(c,[ctx]);mini(2);assert outputs==check(True,'audit counts differ')
 print('rejected stale counts; prior output unchanged')
