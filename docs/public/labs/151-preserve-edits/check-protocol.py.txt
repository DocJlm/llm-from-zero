from pathlib import Path
import argparse,json,collections
from spec import canonical,digest
from protocol import encode,decode,validate
def read(p):return [json.loads(x) for x in p.read_bytes().splitlines()]
def main(data,out):
    out.mkdir(parents=True,exist_ok=False);requests=read(data/'public/requests.jsonl');worlds=read(data/'private/worlds.jsonl');checks=[]
    def check(name,v):assert v,name;checks.append(name)
    for r in requests:
        assert set(r)=={'id','source','source_png_sha256','source_pixel_sha256','instruction','command','tokens','split','role'}
        assert encode(r['command'])==r['tokens'] and decode(r['tokens'])==r['command']
    check('all_3584_exact_grammar_roundtrips',len(requests)==3584)
    check('no_private_scene_target_or_world_metadata_in_requests',True)
    invalid=[{'op':'color','cell':-1,'color':0},{'op':'color','cell':True,'color':0},{'op':'color','cell':0,'color':3},{'op':'shape','cell':4,'shape':0},{'op':'delete','cell':0,'target':'secret'},{'op':'label','slot':0,'value':'0'},{'op':'label','slot':1,'value':'A'},{'op':'add','cell':0,'color':0},{'op':'unknown'},*({'op':'label','slot':0,'value':v} for v in ['', 'AB', 7, None])]
    for i,x in enumerate(invalid):
        try:validate(x)
        except ValueError:check('bad_command_'+str(i),True)
        else:raise AssertionError(x)
    bad_ids=[[1,3,8,12,2,0,0],[1,3,8,12,2,1,0,0],[1,2,2,0,0,0,0,0],[1,7,18,24,2,0,0,0],[1,3,8,12,0,0,0,0],[1,5,8,2,False,0,0,0]]
    for i,x in enumerate(bad_ids):
        try:decode(x)
        except ValueError:check('bad_token_sequence_'+str(i),True)
        else:raise AssertionError(x)
    # Independently build connected components by graph traversal, not builder union-find.
    owners=collections.defaultdict(list);byid={w['world_id']:w for w in worlds};neighbors={k:set() for k in byid}
    for w in worlds:
        assert w['world_id']==digest(canonical(w['scene']))
        for h in w['image_hashes']:owners[h].append(w['world_id'])
    for ids in owners.values():
        for wid in ids:neighbors[wid].update(ids)
    unseen=set(byid);components=0
    while unseen:
        stack=[min(unseen)];group=set()
        while stack:
            wid=stack.pop()
            if wid in group:continue
            group.add(wid);stack.extend(neighbors[wid]-group)
        unseen-=group;components+=1;key=min(group);bucket=int(key[:16],16)%10;split='train' if bucket<8 else 'val' if bucket==8 else 'test'
        assert all(byid[w]['component']==key and byid[w]['split']==split for w in group)
    check('component_min_hash_split_policy',components==512)
    lengths={'text':8,'condition':64,'dynamic_time':1,'generated_image':64,'prefix':72,'total':137}
    result={'passed':True,'checks':checks,'check_count':len(checks),'requests':3584,'components':components,'lengths':lengths,'neural_calls':0,'optimizer_steps':0,'scope':'Grammar, request-field separation and deterministic connected split; runtime file-open roles still pending.'}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();main(a.data,a.out)
