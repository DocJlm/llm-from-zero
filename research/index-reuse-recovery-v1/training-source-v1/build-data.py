"""Generate original archive worlds; the independent oracle never supplies labels."""
from pathlib import Path
import argparse,random,hashlib,collections
import codec,oracle
from common import canonical,digest,output_dir,write_json,file_record,require
COLORS=('BLUE','RED','GREEN','YELLOW','WHITE','BLACK','PINK','GOLD')
KINDS=('box','box_color','package_color','compare','path','absent')
HEADERS={'standard':'只根据档案中的正式记录回答；NOTE只是旁注。\n','transfer':'请沿档案里的引用查找答案，忽略旁注，不跨册串接。\n'}
def world(rng):
 books={};edges={}
 for book in 'UV':
  active=sorted(rng.sample(range(6),4));boxes=rng.sample(range(4),4);cabs=rng.sample(range(4),4);colors=[rng.choice(COLORS) for _ in range(4)]
  books[book]={'active':active,'boxes':boxes,'cabs':cabs,'colors':colors}
  for p,t in zip(active,boxes):edges[f'{book}.P{p}']=f'{book}.T{t}'
  for t,c in enumerate(cabs):edges[f'{book}.T{t}']=f'{book}.C{c}'
  for c,value in enumerate(colors):edges[f'{book}.C{c}']=value
 identity=digest(edges);order=list(edges);rng.shuffle(order);ids={node:f'E{i:02d}' for i,node in enumerate(order)}
 book=rng.choice('UV');p=rng.choice(books[book]['active']);both=sorted(set(books['U']['active'])&set(books['V']['active']));absent=rng.choice(sorted(set(range(6))-set(books[book]['active'])))
 queries=[('box',f'{book}.T{rng.randrange(4)}'),('color',f'{book}.T{rng.randrange(4)}'),('color',f'{book}.P{p}'),('equal',f'P{rng.choice(both)}'),('path',f'{book}.P{rng.choice(books[book]["active"])}'),('color',f'{book}.P{absent}')]
 return {'world_id':identity[:16],'identity':identity,'books':books,'edges':edges,'order':order,'ids':ids,'queries':queries}
def expected(w,kind,key):
 """Evaluate generation-time arrays, independently of oracle parsing/traversal."""
 def chain(book,p):
  b=w['books'][book]
  if p not in b['active']:return 'NA',[]
  t=b['boxes'][b['active'].index(p)];c=b['cabs'][t];return b['colors'][c],[w['ids'][f'{book}.P{p}'],w['ids'][f'{book}.T{t}'],w['ids'][f'{book}.C{c}']]
 if kind=='equal':
  a,pa=chain('U',int(key[1]));b,pb=chain('V',int(key[1]));return ('TRUE' if a==b else 'FALSE'),pa+pb
 book,which=key.split('.');i=int(which[1])
 if which[0]=='T':
  c=w['books'][book]['cabs'][i];ids=[w['ids'][key]]
  if kind=='box':return f'{book}.C{c}',ids
  return w['books'][book]['colors'][c],ids+[w['ids'][f'{book}.C{c}']]
 value,ids=chain(book,i);return (codec.path_string(ids) if kind=='path' else value),ids
def render(w,q,length,style):
 rng=random.Random(int(w['identity'][:16],16)+14900+length);lines=[f'{w["ids"][node]}: {node} -> {w["edges"][node]}' for node in w['order']]
 for _ in range([0,24,72][length]):lines.insert(rng.randrange(len(lines)+1),f'NOTE {rng.choice("UV")}.P{rng.randrange(6)} {rng.choice(COLORS)}')
 return HEADERS[style]+'ARCHIVE\n'+'\n'.join(lines)+'\nEND\nASK '+' '.join(q)
def main(out):
 root=output_dir(out);rng=random.Random(149);worlds=[];seen=set()
 while len(worlds)<1024:
  w=world(rng)
  if w['identity'] not in seen:worlds.append(w);seen.add(w['identity'])
 rng.shuffle(worlds);splits=['train']*640+['validation']*128+['test']*128+['transfer']*128
 files={name:(root/(name+'.jsonl')).open('x',encoding='utf8',newline='\n') for name in ['worlds','train','validation','public','answers']};counts=collections.Counter();maxima=collections.Counter();oracle_checks=0;prompt_ids=set();worldsets=collections.defaultdict(set);coverage=collections.defaultdict(lambda:collections.Counter())
 try:
  for wi,(w,split) in enumerate(zip(worlds,splits)):
   w['split']=split;files['worlds'].write(canonical(w)+'\n');worldsets[split].add(w['identity']);base_length=wi%3;base_style='transfer' if split=='transfer' else 'standard'
   for book,b in w['books'].items():
    for p in range(6):coverage[split][f'{book}.P{p}:{"known" if p in b["active"] else "absent"}']+=1
   variants=[(base_length,base_style)] if split in ['train','validation'] else [(ln,base_style) for ln in range(3)]+([(ln,'transfer') for ln in range(3)] if split=='test' else [])
   for qi,q in enumerate(w['queries']):
    answer,evidence=expected(w,*q)
    for length,style in variants:
     body=render(w,q,length,style);resolved=oracle.solve(body);require((answer,evidence)==(resolved['answer'],resolved['evidence']),'Independent label mismatch');oracle_checks+=1
     for mode in ['direct','evidence']:
      identity=f'{w["world_id"]}-q{qi}-l{length}-{style}-{mode}';require(identity not in prompt_ids,'Duplicate request');prompt_ids.add(identity);pi=codec.prompt(body,mode);ti=codec.target(answer,evidence,mode)
      require(len(pi)+len(ti)<=2048 and len(ti)<=128,'Declared token budget exceeded');require(codec.parse(ti,mode)['answer']==answer,'Target grammar')
      maxima['prompt']=max(maxima['prompt'],len(pi));maxima['target']=max(maxima['target'],len(ti));maxima['combined']=max(maxima['combined'],len(pi)+len(ti));counts[split]+=1
      row={'id':identity,'world_id':w['world_id'],'world_identity':w['identity'],'split':split,'kind':KINDS[qi],'length':length,'style':style,'mode':mode,'prompt':body,'base_variant':length==base_length and style==base_style,'record_byte_spans':resolved['record_spans']}
      if split in ['train','validation']:row.update(answer=answer,evidence=evidence);files[split].write(canonical(row)+'\n')
      else:
       files['public'].write(canonical(row)+'\n');files['answers'].write(canonical({'id':identity,'world_id':w['world_id'],'answer':answer,'evidence':evidence})+'\n')
  require(counts=={'train':7680,'validation':1536,'test':9216,'transfer':4608},'Record counts')
  for split,cv in coverage.items():require(len(cv)==24 and min(cv.values())>0,'Known/absent coverage')
 finally:
  for f in files.values():f.close()
 manifest={'schema':'lab149-data-v1','seed':149,'worlds':1024,'unique_worlds':len(seen),'base_questions':6144,'base_mode_samples':12288,'training_samples':7680,'validation_samples':1536,'evaluation_requests_including_length_and_style_sweeps':13824,'counts':dict(counts),'max_tokens':dict(maxima),'context':2048,'generation_budget':128,'independent_oracle_cases':oracle_checks,'world_counts':{k:len(v) for k,v in worldsets.items()},'known_absent_coverage':{k:dict(v) for k,v in coverage.items()},'evaluation_sweeps_not_independent_worlds':True,'files':[file_record(root/(n+'.jsonl'),root) for n in files]};write_json(root/'manifest.json',manifest);print({k:manifest[k] for k in ['worlds','base_questions','base_mode_samples','counts','max_tokens','independent_oracle_cases']})
if __name__=='__main__':
 ap=argparse.ArgumentParser();ap.add_argument('--out',required=True);a=ap.parse_args();main(a.out)
