"""Find literal references to reader pages in a fixed set of maintenance notes."""
import argparse
from pathlib import Path
from collections import Counter,defaultdict
import hashlib,sys,subprocess,re,json
PIN='8c338fe4a45e65bb25ebebfa406c66bdd781e636'
if not __debug__:
 raise SystemExit('enable assertions')
ROOT=Path(__file__).resolve().parents[2]
args=argparse.ArgumentParser(description=__doc__)
cmd=args.add_mutually_exclusive_group()
cmd.add_argument('--write',action='store_true')
cmd.add_argument('--find',metavar='SLUG')
cmd.add_argument('--list',choices=['exact','prior','name','none'])
config=args.parse_args()
HERE=ROOT/'research/first-edition-review'
def git(*args,data=None):
 return subprocess.check_output(['git','--no-replace-objects','--no-optional-locks',*args],cwd=ROOT,input=data)
def cat(path):
 return git('show',PIN+':'+path)
book=json.loads(cat('docs/.vitepress/theme/data/catalog.json'))
paths={'docs/zh-cn/'+r['slug']+'.md':r for r in book if r['kind']!='navigation'}

def blobs(keys):
 proc=subprocess.Popen(['git','--no-replace-objects','cat-file','--batch'],cwd=ROOT,stdin=subprocess.PIPE,stdout=subprocess.PIPE)
 try:
  for h in keys:
   proc.stdin.write(h.encode()+b'\n');proc.stdin.flush()
   key,typ,size=proc.stdout.readline().split()
   assert key.decode()==h and typ==b'blob'
   body=proc.stdout.read(int(size))
   assert len(body)==int(size) and proc.stdout.read(1)==b'\n'
   yield h,body
 finally:
  proc.stdin.close();assert proc.wait()==0
q=git('log','--format=@%H','--raw','--no-renames','--no-abbrev',PIN,'--','docs/zh-cn')
chain=defaultdict(list)
for line in q.decode().splitlines():
 if line.startswith('@'):rev=line[1:]
 if not line.startswith(':'):continue
 meta,name=line.split('\t',1)
 src,kind,old,h,flag=meta.split()
 if name in paths and flag!='D':chain[name].append((rev,h))
current={}
for row in git('ls-tree','-rz',PIN,'--','docs/zh-cn').split(b'\0')[:-1]:
 meta,path=row.decode().split('\t',1)
 if path in paths:current[path]=meta.split()[-1]
assert paths.keys()==chain.keys()==current.keys() and len(current)==553
assert all(chain[path][0][1]==h for path,h in current.items())
records={}
for entry in git('ls-tree','-rz',PIN,'--','research').split(b'\0')[:-1]:
 meta,name=entry.decode().split('\t',1)
 if not name.lower().endswith('.md'):continue
 if name in {'research/PROJECT.md','research/first-edition-review/README.md','research/first-edition-remaining-20261021.md','research/reading/README.md'}:continue
 if name.startswith('research/reading/') or name.startswith('research/first-edition-review/') or name.count('/')==1 or re.search(r'(review|audit|reread|recap|acceptance|feedback|followup|manual|validation|check[-.]|runbook|report|signoff|chapter|verify|proofread|reviewer|reviewing|reading|quality|delivery)',name,re.I):
  records[name]=meta.split()[-1]
docs={h:[] for versions in chain.values() for r,h in versions}
for k,v in chain.items():
 for i,(r,h) in enumerate(v):docs[h].append((k,i))
lookup=defaultdict(set)
digests={}
for oid,b in blobs(docs):
 digests[oid]=hashlib.sha256(b).hexdigest()
 for k,i in docs[oid]:
  lookup[digests[oid]].add((k,i))
  lookup[oid].add((k,i))

marks=defaultdict(lambda:defaultdict(list))
idx=defaultdict(list)
for name,h in records.items():idx[h].append(name)
hashes=re.compile(r'(?<![0-9a-fA-F])[a-fA-F0-9]{64}(?![0-9a-fA-F])|(?<![0-9a-fA-F])[a-fA-F0-9]{40}(?![0-9a-fA-F])')
designated=re.compile(r'(?:^|[^a-zA-Z0-9_-])(?:docs/zh-cn/|zh-cn/|/llm-from-zero/zh-cn/)?((?:models|papers|labs|course|resources)/[a-z0-9_-]+(?:/[a-z0-9_-]+)?\.md)(?=[^a-zA-Z0-9_.-]|$)')
for h,raw in blobs(idx):
 lines=raw.decode('utf-8-sig',errors='strict').splitlines()
 for i,s in enumerate(lines,1):
  hit=set()
  for token in hashes.findall(s):
   for k,version in lookup.get(token.lower(),[]):hit.add((k,version))
  for path in designated.findall(s):
   k='docs/zh-cn/'+path
   if k in paths and not any(a==k for a,_ in hit):hit.add((k,-1))
  for k,v in hit:
   for name in idx[h]:marks[k][name].append((i,v))
def evidence(key):
 v={number for records in marks[key].values() for line,number in records}
 return 'exact' if 0 in v else 'prior' if v-{-1} else 'name' if v else 'none'


def report():
 counts=defaultdict(Counter)
 notes=sorted(records)
 by_note={k:i for i,k in enumerate(notes)}
 rows={}
 seen=set()
 trace=hashlib.sha256()
 for key in sorted(paths):
  slug=paths[key]['slug']
  strength=evidence(key)
  counts[paths[key]['kind']][strength]+=1
  # Return one lead in the small index. The CLI lists all matching lines.
  refs=sorted((v if v>=0 else len(chain[key]),name,line,v)
              for name,lines in marks[key].items() for line,v in set(lines))
  row=[strength,digests[current[key]],len(refs)]
  if refs:
   _,note,line,v=refs[0]
   seen.add(note)
   row.extend([by_note[note],line])
  rows[slug]=row
  if config.list==strength:
   print(slug)
  if config.find==slug:
   print(key,current[key],row[:3])
  for _,note,line,v in refs:
   rev,h=chain[key][v] if v>=0 else ('-','-')
   trace.update(f'{key}\t{note}\t{line}\t{rev}\t{h}\n'.encode())
   if config.find==slug:
    print(f'{note}:{line}',rev,h)
 if config.find is not None and config.find not in rows:
  raise SystemExit('Use a complete catalog slug')
 return dict(author=PIN,versions=sum(map(len,chain.values())),notes=len(records),
             distinctBlobs=len(docs),matchDigest=trace.hexdigest(),counts=counts,
             leads={str(by_note[n]):n for n in sorted(seen)},pages=rows)


result=report()
output=Path(__file__).with_suffix('.json')
def encode(obj):
 return json.dumps(obj,ensure_ascii=False,separators=(',',':'))
raw=('{\n'+',\n'.join('  '+encode(k)+': '+(encode(v) if k not in ('pages','leads') else
      '{\n'+',\n'.join('    '+encode(a)+': '+encode(b) for a,b in v.items())+'\n  }')
      for k,v in result.items())+'\n}\n').encode('utf-8')
if config.write:
 output.write_bytes(raw)
else:
 assert json.loads(output.read_bytes())==result
print(encode(result['counts']),len(raw),result['matchDigest'])
