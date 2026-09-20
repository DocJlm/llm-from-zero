"""Freeze identities and saved checks; never rerun upstream or arithmetic."""
from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import argparse,json

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/trust-region-primary-freeze.json'
PRODUCTS=[
 'research/trust-region-primary-acquire.py',
 'research/trust-region-primary-record.py',
 'research/trust-region-primary-arithmetic.py',
 'research/trust-region-primary-arithmetic-v1.py',
 'research/trust-region-primary-freeze.py',
 'research/manifests/trust-region-primary-acquisition.json',
 'research/manifests/trust-region-primary-blog.json',
 'research/reading/trust-region-primary-reading-ledger.json',
 'research/reading/trust-region-primary-arithmetic-design.md',
 'research/reading/trust-region-primary-arithmetic-results.json',
 'research/reading/trust-region-primary-arithmetic-results-v2.json',
 'research/reading/trust-region-primary-kl-notes.md',
 'research/reading/trust-region-primary-trpo-notes.md',
 'research/reading/trust-region-primary-figures.md',
 'research/reading/trust-region-primary-handoff.md',
]
DEPENDENCIES={
 'research/reading/rl-foundations-primary-paper-notes.md':'full notes read; original PPO/REINFORCE pages not reread',
 'research/reading/rl-foundations-primary-code-notes.md':'full notes read; original SpinningUp code not reread',
 'research/manifests/rl-foundations-primary-spinningup.json':'first 38 lines identity lookup only',
 'research/reading/grpo-primary-arithmetic-plan.md':'full fixed design read; not rerun',
 'research/reading/grpo-primary-arithmetic-review.md':'full explanation read; not rerun',
 'research/reading/grpo-primary-arithmetic.json':'full saved results read; not rerun',
}

def read(p):return json.loads((ROOT/p).read_text(encoding='utf8'))
def rec(p):
 path=(ROOT/p).resolve()
 if not path.is_relative_to(ROOT):raise ValueError('Outside workspace')
 b=path.read_bytes()
 return {'path':p,'bytes':len(b),'sha256':sha256(b).hexdigest()}
def require(c,m):
 if not c:raise ValueError(m)

def gather(objects):
 found={}
 def visit(x):
  if isinstance(x,dict):
   p=x.get('path')
   if isinstance(p,str) and p.startswith('.references/trust-region-primary/') and 'sha256' in x:
    now=rec(p)
    require(now['sha256']==x['sha256'] and now['bytes']==x['bytes'],'Source changed: '+p)
    found[p]=now
   for v in x.values():visit(v)
  elif isinstance(x,list):
   for v in x:visit(v)
 for x in objects:visit(x)
 return [found[p] for p in sorted(found)]

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--verify',action='store_true');args=parser.parse_args()
 acquisition=read('research/manifests/trust-region-primary-acquisition.json')
 blog=read('research/manifests/trust-region-primary-blog.json')
 ledger=read('research/reading/trust-region-primary-reading-ledger.json')
 require(acquisition['selected_version']=='v5','Wrong paper version')
 require([p['physical_page'] for p in ledger['pages']]==list(range(1,17)),'Page inventory')
 require(all(p['status']=='full_text_and_visual_read' and p['observation'] for p in ledger['pages']),'Missing reading observation')
 require(blog['page_display_date']=='2020/03/07','Blog date')
 dependencies=[dict(rec(p),scope=s) for p,s in DEPENDENCIES.items()]
 for source in ledger['code']:
  original=source['copied_from'];identity=rec(original['path'])
  require(identity==original,'Original author snapshot changed')
  require(identity['sha256']==source['sha256'],'Copied author snapshot differs')
  dependencies.append(dict(identity,scope=source['status'],read_lines=source['read_lines']))
 results=[]
 for version,filename,script in [(1,'research/reading/trust-region-primary-arithmetic-results.json','research/trust-region-primary-arithmetic-v1.py'),(2,'research/reading/trust-region-primary-arithmetic-results-v2.json','research/trust-region-primary-arithmetic.py')]:
  d=read(filename)
  require(d['status']=='passed' and d['check_count']==51 and all(c['passed'] for c in d['checks']),'Check outcome')
  require(len(d['checks'])==len({c['name'] for c in d['checks']})==51,'Check inventory')
  require(d['finite_difference_coordinates']==len(d['finite_differences'])==15,'FD budget')
  require(d['max_difference_error']<2e-8,'FD error')
  require(d['script_sha256']==rec(script)['sha256'],'Arithmetic script identity')
  require(d['design_sha256']==rec('research/reading/trust-region-primary-arithmetic-design.md')['sha256'],'Fixed design identity')
  results.append({'version':version,'path':filename,'check_count':51,'finite_difference_coordinates':15,'max_error':d['max_difference_error']})
 require(rec('research/reading/grpo-primary-arithmetic.json')['sha256']=='da37344ee3d3e1ccd04069dfedd09377be1b1e9ff09f2d444b38b6ea36bd4d90','GRPO dependency differs')
 products=[rec(p) for p in PRODUCTS]
 sources=gather([acquisition,blog,ledger])
 require(len(sources)==44,'Unexpected source file count')
 counts={'products':len(products),'source_files':len(sources),'dependency_files':len(dependencies)}
 if args.verify:
  packet=json.loads(OUT.read_text(encoding='utf8'))
  require(packet['schema']=='trust-region-primary-freeze-v1','Schema')
  for k,v in [('products',products),('sources',sources),('dependencies',dependencies),('counts',counts),('saved_arithmetic',results)]:require(packet[k]==v,'Frozen '+k+' differs')
  mode='verified'
 else:
  packet={'schema':'trust-region-primary-freeze-v1','created_utc':datetime.now(timezone.utc).isoformat(),'counts':counts,'products':products,'sources':sources,'dependencies':dependencies,'saved_arithmetic':results,'scope':{'paper_full_text_and_visual_pages':16,'blog_full_text':True,'code_full_files':1,'code_range_files':1,'author_writeup_full':True,'extra_high_resolution_pages':2,'upstream_execution':False,'training':False,'subagent_spawned':False},'limits':['Identity verification is not rereading or re-running experiments.','No original PPO/GRPO/GAE frozen files modified.','Author later implementation not confirmed original TRPO experiment code.','Full read claims apply only to explicitly attributed ledger scope.']}
  with OUT.open('x',encoding='utf8',newline='\n') as f:json.dump(packet,f,ensure_ascii=False,indent=2);f.write('\n')
  mode='created'
 print(json.dumps({'mode':mode,**counts,'freeze_sha256':sha256(OUT.read_bytes()).hexdigest()}))

if __name__=='__main__':main()
