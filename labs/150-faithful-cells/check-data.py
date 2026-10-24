from pathlib import Path
import argparse,hashlib,collections,json
from PIL import Image
from common import new_dir,read_json,read_rows,write_json,sha
from oracle import visible,expected_text,expected_pixels,canonical_hash
from glyphs import ROWS
p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();root=Path(a.data);out=new_dir(a.out)
manifest=read_json(root/'manifest.json')
for f in manifest['files']:assert sha(root/f['path'])==f['sha256'] and (root/f['path']).stat().st_size==f['bytes']
assert len(ROWS)==36 and len({''.join(v) for v in ROWS.values()})==36
assert all(len(rows)==7 and all(len(r)==5 and set(r)<={'0','1'} for r in rows) for rows in ROWS.values())
ws=read_json(root/'private/worlds.json');worlds={x['world']:x for x in ws};assert len(worlds)==512
labels={'ALFA','BETA','GAMA','DELT','NOVA','LUMA','RIVA','SORA'}
for w in ws:
    assert len(w['cells'])==6 and len({c[0] for c in w['cells']})==6
    assert all(c[0] in labels and len(c[1])==2 and c[1].isascii() and c[1].isdigit() for c in w['cells'])
    assert canonical_hash(w['cells'])==w['world']
assert collections.Counter(w['split'] for w in ws)=={'train':320,'validation':64,'test':128}
seen_images={};seen_ids=set();counts={};normal={};changed=[];leading=0;pairing={}
for split,expected in [('train',3856),('validation',776),('test',3080)]:
    public=read_rows(root/'public'/f'{split}.jsonl');private=read_rows(root/'private'/f'{split}.jsonl');answers={v['request_id']:v for v in private}
    assert len(public)==len(private)==len(answers)==expected;counts[split]=len(public)
    for row in public:
        assert set(row)=={'request_id','image','pixel_sha256','mode'} and row['mode'] in ['READ','CELLS']
        ident=row['request_id'];assert ident not in seen_ids;seen_ids.add(ident)
        assert canonical_hash([row['pixel_sha256'],row['mode']])==ident
        ref=answers[ident];world=worlds.get(ref['world']);control=ref['control']
        if world:
            assert world['split']==split and control is None and ref['operation']['kind']==ref['variant']
            cells=visible(world['cells'],ref['operation'])
            if ref['variant']=='word-edit':assert cells[ref['operation']['index']][0] not in labels
        else:
            assert ref['variant']=='no-text' and type(control) is int and 0<=control<16
            assert split==('train' if control<8 else 'validation' if control<12 else 'test');cells=[[None,None] for _ in range(6)]
        assert ref['cells']==cells and ref['answer']==expected_text(cells,row['mode'])
        leading+=sum(1 for _,q in cells if q is not None and q.startswith('0'))
        key=(ref['world'],ref['variant'],ref['style'],control)
        pairing.setdefault(key,set()).add(row['mode'])
        if row['pixel_sha256'] in seen_images:
            assert seen_images[row['pixel_sha256']]==(split,key)
            continue
        seen_images[row['pixel_sha256']]=(split,key)
        assert row['image']=='public/images/'+row['pixel_sha256']+'.png'
        with Image.open(root/row['image']) as image:
            assert image.mode=='L' and image.size==(160,48);actual=image.tobytes()
        assert hashlib.sha256(actual).hexdigest()==row['pixel_sha256']
        assert actual==expected_pixels(cells,ref['style'],control),(ident,'pixels')
        if world and ref['variant']=='normal':normal[(ref['world'],ref['style'])]=actual
        elif world:changed.append((ref,actual))
for ref,actual in changed:
    before=normal[(ref['world'],ref['style'])];diff=[i for i,(x,y) in enumerate(zip(before,actual)) if x!=y];assert diff
    cell=ref['operation']['index'];r,c=divmod(cell,3)
    assert all(8+48*c<x%160<56+48*c and 8+16*r<x//160<24+16*r for x in diff)
assert len(seen_images)==3856 and len(seen_ids)==7712 and len(changed)==3200 and leading>0
assert all(v=={'READ','CELLS'} for v in pairing.values()) and len(pairing)==3856
result={'passed':True,'manifest_files':len(manifest['files']),'unique_glyphs':36,'worlds':512,'unique_images':3856,'independent_pixel_comparisons':3856,'tasks':7712,'independent_answer_comparisons':7712,'changed_images_confined_to_one_cell':len(changed),'leading_zero_cells_across_tasks':leading,'split_tasks':counts,'all_worlds_and_images_stay_in_split':True,'model_calls':0,'manual_visual_check':'separate; not implied by this program'}
write_json(out/'result.json',result);print(result)
