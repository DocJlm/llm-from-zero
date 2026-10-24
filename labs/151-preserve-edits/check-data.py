from pathlib import Path
import argparse,json,collections
import numpy as np
from PIL import Image
from spec import canonical,digest,image_digest,tokens,text,GLYPHS
import oracle
def rows(path):return [json.loads(x) for x in path.read_bytes().splitlines()]
def check_data(data,out):
    out.mkdir(parents=True,exist_ok=False);manifest=json.loads((data/'manifest.json').read_bytes());assert manifest['completion_marker']
    for f in manifest['files']:
        p=data/f['path'];assert p.stat().st_size==f['bytes'] and digest(p.read_bytes())==f['sha256'],p
    requests=rows(data/'public/requests.jsonl');truth=rows(data/'private/truth.jsonl');worlds=rows(data/'private/worlds.jsonl');chains=rows(data/'public/chains.jsonl')
    req={r['id']:r for r in requests};gold={r['id']:r for r in truth};assert len(req)==len(gold)==len(requests)==len(truth)==3584
    wid={w['world_id']:w for w in worlds};assert len(wid)==512
    split_by_hash={};checked_png={};byop=collections.Counter();changed=[];same_prompt={}
    for r in requests:
        g=gold[r['id']];w=wid[g['world_id']];assert r['split']==g['split']==w['split']
        assert r['tokens']==tokens(r['command']) and len(r['tokens'])==8 and r['instruction']==text(r['command'])
        assert r['id']==digest(canonical({'source':r['source_pixel_sha256'],'tokens':r['tokens']}))
        expected=oracle.apply(g['source_scene'],r['command']);assert expected==g['target_scene']
        arrays=[]
        for path,pixhash,pnghash,state in [(r['source'],r['source_pixel_sha256'],r['source_png_sha256'],g['source_scene']),(g['target'],g['target_pixel_sha256'],g['target_png_sha256'],g['target_scene'])]:
            p=data/path;assert digest(p.read_bytes())==pnghash
            with Image.open(p) as im:assert im.mode=='RGB' and im.size==(64,64);a=np.array(im)
            assert image_digest(a.tobytes())==pixhash and np.array_equal(a,oracle.pixels(state)),path
            assert split_by_hash.setdefault(pixhash,r['split'])==r['split'],('cross_split_pixels',path)
            checked_png[path]=pixhash;arrays.append(a)
        source,target=arrays;mask=oracle.allowed(r['command']);x0,y0,x1,y1=g['allowed_rect'];m=np.zeros((64,64),bool);m[y0:y1,x0:x1]=True;assert np.array_equal(mask,m)
        diff=np.any(source!=target,axis=-1);assert diff.any() and not diff[~mask].any();changed.append(int(diff.sum()));byop[r['command']['op']]+=1
        same_prompt.setdefault(tuple(r['tokens']),set()).add(r['source_pixel_sha256'])
    for c in chains:
        a,b=req[c['first']],req[c['second']];ga,gb=gold[a['id']],gold[b['id']]
        assert b['role']=='chain_second' and a['role']=='single'
        assert ga['target_pixel_sha256']==b['source_pixel_sha256'] and ga['target_scene']==gb['source_scene']
        assert ga['world_id']==gb['world_id'] and a['split']==b['split']==c['split']
    assert len({''.join(g) for g in GLYPHS.values()})==8
    # Adversarial changes: no generator functions are used by these checks.
    first=requests[0];g=gold[first['id']];s=oracle.pixels(g['source_scene']);t=oracle.pixels(g['target_scene']);mask=oracle.allowed(first['command'])
    bad=t.copy();y,x=np.argwhere(~mask)[0];bad[y,x]=[0,0,0];assert np.any(bad[~mask]!=s[~mask])
    assert not np.array_equal(s,t)
    assert any(len(v)>1 for v in same_prompt.values())
    result={'passed':True,'requests_checked':len(requests),'worlds':512,'chains_checked':len(chains),'physical_png_checked':len(checked_png),'unique_pixel_hashes':len(split_by_hash),'world_split_counts':manifest['counts']['worlds_by_split'],'independent_pixel_reconstruction':True,'nonempty_edits':len(changed),'changed_pixels_min_max':[min(changed),max(changed)],'outside_edit_unchanged':True,'no_cross_split_pixel_hash':True,'operations':dict(byop),'same_instruction_different_sources':sum(len(v)>1 for v in same_prompt.values()),'adversarial_outside_edit_detected':True,'copy_source_not_target':True,'glyphs_distinct':8,'visual_review':'separate actual image inspection required','neural_calls':0,'optimizer_steps':0}
    (out/'result.json').write_bytes(canonical(result)+b'\n');print(json.dumps(result,ensure_ascii=False))
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--data',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();check_data(a.data,a.out)
