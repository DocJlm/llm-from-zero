"""Enumerate structural families first; deterministic selection, then choose worlds."""
from collections import Counter,defaultdict
from itertools import combinations_with_replacement,product
from pathlib import Path
import argparse,hashlib,heapq,json,random,time
from common import VERSION,INTERVALS,canonical,digest,family_hash,file_info,write_json,write_rows

COUNTS={'train':4096,'validation':512,'test':512,'length_ood':256,'combination_ood':256}
DIAGNOSTIC={'train':32,'validation':16,'test':16,'length_ood':8,'combination_ood':8}
TYPES=tuple((low,high,marked)for low,high in INTERVALS for marked in [False,True])

def truth(values,types,T,K):return sum(values)<=T and sum(v for v,t in zip(values,types)if t[2])>=K
def possible_worlds(types):return product(*(range(t[0],t[1]+1)for t in types))
def resolved(types,T,K):
    L=sum(t[0]for t in types);U=sum(t[1]for t in types)
    LM=sum(t[0]for t in types if t[2]);UM=sum(t[1]for t in types if t[2])
    if U<=T and LM>=K:return True
    if UM<K or L+max(0,K-LM)>T:return False
    return None
def public(types,T,K,id,order=None,names=None):
    order=list(range(len(types)))if order is None else order
    return {'id':id,'version':VERSION,'boxes':[{'name':names[j]if names else '盒'+str(j+1),'interval':list(types[i][:2]),'marked':types[i][2]}for j,i in enumerate(order)],'total_limit':T,'marked_minimum':K}
def private(id,values,order=None):return {'id':id,'values':list(values)if order is None else[values[i]for i in order]}

def contrasts(seed):
    rng=random.Random(seed+159000);inputs=[];worlds=[];pairs=[];reserved=set()
    plans=[('opposite_world',8),('threshold',4),('marked',4),('permutation_names',4),('budget',4)]
    for kind,count in plans:
        for _ in range(count):
            for attempt in range(100000):
                n=rng.randrange(3,6);types=tuple(rng.choice(TYPES)for _ in range(n));T=rng.randrange(2*n+1);K=rng.randrange(2*n+1)
                if resolved(types,T,K)is not None:continue
                a_id=f'BQ-PAIR-{len(pairs):02d}-A';b_id=a_id[:-1]+'B'
                a=public(types,T,K,a_id);ha=family_hash(a)
                if ha in reserved:continue
                candidates=list(possible_worlds(types));va=rng.choice(candidates);b=public(types,T,K,b_id);vb=va
                if kind=='opposite_world':
                    choices=[w for w in candidates if truth(w,types,T,K)!=truth(va,types,T,K)];vb=rng.choice(choices)
                elif kind=='threshold':
                    edits=[]
                    for field,base in [('total_limit',T),('marked_minimum',K)]:
                        for v in [base-1,base+1]:
                            if 0<=v<=2*n:
                                nt=v if field=='total_limit'else T;nk=v if field=='marked_minimum'else K
                                if truth(va,types,nt,nk)!=truth(va,types,T,K):edits.append((field,v))
                    if not edits:continue
                    field,value=rng.choice(edits);b[field]=value
                elif kind=='marked':
                    edits=[]
                    for i in range(n):
                        temp=types[:i]+((types[i][0],types[i][1],not types[i][2]),)+types[i+1:]
                        if truth(va,temp,T,K)!=truth(va,types,T,K):edits.append(i)
                    if not edits:continue
                    i=rng.choice(edits);b['boxes'][i]['marked']=not b['boxes'][i]['marked']
                elif kind=='permutation_names':
                    order=list(range(n));rng.shuffle(order)
                    if order==list(range(n)):continue
                    b=public(types,T,K,b_id,order,['新箱'+str(j+1)for j in range(n)]);vb=tuple(va[i]for i in order)
                hb=family_hash(b)
                if hb in reserved:continue
                reserved.update([ha,hb]);inputs.extend([a,b]);worlds.extend([private(a_id,va),private(b_id,vb)])
                pairs.append({'pair_id':a_id[:-2],'kind':kind,'left_id':a_id,'right_id':b_id,
                              'query_budgets':[0,6]if kind=='budget'else[6,6],
                              'left_family':ha,'right_family':hb})
                break
            else:raise RuntimeError('contrast quota unavailable: '+kind)
    return inputs,worlds,pairs,reserved

def generate(out,seed=17):
    start=time.perf_counter();out=Path(out);out.mkdir(exist_ok=False,parents=True)
    ci,cw,cp,reserved=contrasts(seed)
    quotas={s:{'resolved_false':n//8,'resolved_true':n//8,'mixed_false':n*3//8,'mixed_true':n*3//8}for s,n in COUNTS.items()}
    pools=defaultdict(list);available=Counter();enumerated=Counter();excluded=0
    for n in [3,4,5,6]:
        for type_ids in combinations_with_replacement(range(len(TYPES)),n):
            types=tuple(TYPES[i]for i in type_ids)
            # JSON canonical order is independent of presentation order and the sampling seed.
            sorted_boxes=sorted([*t]for t in types)
            L=sum(t[0]for t in types);U=sum(t[1]for t in types)
            LM=sum(t[0]for t in types if t[2]);UM=sum(t[1]for t in types if t[2])
            broad=sum(t[:2]==(0,2)for t in types)
            for T,K in product(range(2*n+1),repeat=2):
                raw=canonical({'boxes':sorted_boxes,'total_limit':T,'marked_minimum':K}).encode()
                hb=hashlib.sha256(raw).digest();family=hb.hex();enumerated[str(n)]+=1
                if family in reserved:excluded+=1;continue
                split='length_ood'if n==6 else'combination_ood'if broad>=3 else['train']*8+['validation','test']
                if isinstance(split,list):split=split[int.from_bytes(hb[:4],'big')%10]
                state=True if U<=T and LM>=K else False if UM<K or L+max(0,K-LM)>T else None
                label=bool(hb[4]&1)if state is None else state
                category=('mixed_'if state is None else'resolved_')+str(label).lower()
                key=(split,category);available[(split,category,n)]+=1
                rank=int.from_bytes(hashlib.sha256(str(seed).encode()+b':'+hb).digest(),'big')
                item=(-rank,family,type_ids,T,K,label);heap=pools[key];quota=quotas[split][category]
                if len(heap)<quota:heapq.heappush(heap,item)
                elif item>heap[0]:heapq.heapreplace(heap,item)
        print('enumerated n='+str(n)+' families='+str(enumerated[str(n)]),flush=True)
    availability=[{'split':s,'category':cat,'n':n,'available_families':v}for(s,cat,n),v in sorted(available.items())]
    write_json(out/'availability.json',{'enumerated_by_n':dict(enumerated),'reserved_contrast_families':len(reserved),
               'excluded_reserved_families':excluded,'available':availability,'quotas':quotas,'selection':'lowest seed-hash rank in each split/category; one world per unique family'})
    for s,cats in quotas.items():
        for cat,count in cats.items():
            if len(pools[(s,cat)])!=count:raise RuntimeError(f'insufficient families {s}/{cat}')
    family_seen=set(reserved);stats={}
    for split,count in COUNTS.items():
        selected=sorted((x for cat in quotas[split]for x in pools[(split,cat)]),key=lambda x:(-x[0],x[1]))
        inputs=[];worlds=[];groups=[];bucket_counts=Counter()
        for index,(_,family,type_ids,T,K,label)in enumerate(selected):
            assert family not in family_seen;family_seen.add(family)
            types=tuple(TYPES[i]for i in type_ids);choices=[w for w in possible_worlds(types)if truth(w,types,T,K)==label]
            rng=random.Random(int(digest({'seed':seed,'family':family,'purpose':'world-and-order'}),16))
            values=rng.choice(choices);order=list(range(len(types)));rng.shuffle(order)
            id=f'BQ-{split.upper()}-{index:04d}';row=public(types,T,K,id,order);world=private(id,values,order)
            assert family_hash(row)==family
            status=resolved(types,T,K);cat=('mixed_'if status is None else'resolved_')+str(label).lower()
            group={'id':id,'family_hash':family,'n':len(types),'ambiguous_boxes':sum(t[0]!=t[1]for t in types),
                   'initial_support':'UNRESOLVED'if status is None else'PASS'if status else'FAIL','truth':label}
            inputs.append(row);worlds.append(world);groups.append(group);bucket_counts[cat]+=1
        assert len(inputs)==count and dict(bucket_counts)==quotas[split]
        for name,rows in [('inputs',inputs),('worlds',worlds),('groups',groups)]:write_rows(out/'full'/split/(name+'.jsonl'),rows)
        # Diagnostic is a true subset with the same four label/support proportions.
        dsize=DIAGNOSTIC[split];dquota={'resolved_false':dsize//8,'resolved_true':dsize//8,'mixed_false':3*dsize//8,'mixed_true':3*dsize//8}
        kept=[];used=Counter()
        for i,g in enumerate(groups):
            cat=('mixed_'if g['initial_support']=='UNRESOLVED'else'resolved_')+str(g['truth']).lower()
            if used[cat]<dquota[cat]:kept.append(i);used[cat]+=1
        assert len(kept)==dsize
        for name,rows in [('inputs',inputs),('worlds',worlds),('groups',groups)]:write_rows(out/'diagnostic'/split/(name+'.jsonl'),[rows[i]for i in kept])
        stats[split]={'count':count,'categories':dict(bucket_counts),'diagnostic_count':dsize,'by_n':dict(Counter(str(g['n'])for g in groups))}
    write_rows(out/'interventions/inputs.jsonl',ci);write_rows(out/'interventions/worlds.jsonl',cw);write_json(out/'interventions/pairs.json',cp)
    files=[{'path':p.relative_to(out).as_posix(),**file_info(p)}for p in sorted(out.rglob('*'))if p.is_file()]
    manifest={'version':VERSION,'seed':seed,'full_count':sum(COUNTS.values()),'diagnostic_count':sum(DIAGNOSTIC.values()),
              'intervention_pairs':24,'intervention_rows':48,'split_counts':stats,'cross_split_family_overlap':0,
              'source':'original finite boxes, no upstream dataset','neural_calls':0,'files':files}
    write_json(out/'manifest.json',manifest)
    print(json.dumps({'full_count':5632,'diagnostic_count':80,'intervention_pairs':24,'files_before_manifest':len(files),'seconds':time.perf_counter()-start},ensure_ascii=False))

if __name__=='__main__':
    parser=argparse.ArgumentParser();parser.add_argument('--out',required=True);parser.add_argument('--seed',type=int,default=17)
    args=parser.parse_args();generate(args.out,args.seed)
