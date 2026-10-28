"""Paired synthetic questions. Answers are produced separately by oracle.py."""
import random
from common import digest,require
def matches(value,predicate):
 a=bool(value&2);b=bool(value&1)
 return [a,b,a and b,a!=b][predicate]
def encode(zones,query,predicate):return [1,3,*[12+v for v in zones[0]],5,4,*[12+v for v in zones[1]],5,6,3+query,8+predicate,7]
def generate(config):
 rng=random.Random(config['seed']);seen=set();pairs=set();problems=[];worlds=[];attempts=0
 for split in config['splits']:
  for n in split['N']:
   for predicate in range(4):
    for change in config['changes']:
     for query in range(2):
      for _ in range(split['worlds_per_cell']//4):
       while True:
        attempts+=1;require(attempts<100000,'generation attempts exceeded')
        zones=[[rng.randrange(4) for _ in range(n)] for _ in range(2)]
        changed_zone=query if change=='relevant' else 1-query;shop=rng.randrange(n);old=zones[changed_zone][shop]
        choices=[v for v in range(4) if matches(v,predicate)!=matches(old,predicate)] if change=='relevant' else [v for v in range(4) if v!=old]
        updated=[z[:] for z in zones];updated[changed_zone][shop]=rng.choice(choices)
        variants=[encode(zones,query,predicate),encode(updated,query,predicate)];hashes=[digest(t) for t in variants];pair=digest(sorted(hashes))
        if len(set(hashes))==2 and all(h not in seen for h in hashes) and pair not in pairs:break
       seen.update(hashes);pairs.add(pair);wid=f'w{len(worlds):04d}';ids=[wid+'-0',wid+'-1']
       worlds.append({'id':wid,'split':split['name'],'N':n,'predicate':predicate,'change':change,'query_zone':query,
        'changed_zone':changed_zone,'changed_shop':shop,'ids':ids,'pair_sha256':pair})
       for variant,tokens in enumerate(variants):
        problems.append({'id':ids[variant],'world':wid,'split':split['name'],'variant':variant,'tokens':tokens,'input_sha256':hashes[variant]})
 return problems,worlds,{'seed':config['seed'],'attempts':attempts,'duplicate_attempts':attempts-len(worlds),'worlds':len(worlds),'examples':len(problems)}
