import argparse,json
from collections import Counter
from pathlib import Path
import numpy as np
from doorway_world.io import read_json,write_json,digest
from doorway_world.inputs import load
from doorway_world.data import verify,plan,generate
def main(data,out,rebuild=False):
    root=Path(data);out=Path(out);out.mkdir(parents=True,exist_ok=False);manifest=verify(root);index=read_json(root/'truth/index.json')
    groups={};visible=[];raw_equal=0;arrays=0
    for r in index['worlds']:groups.setdefault(r['group'],[]).append(r)
    expected={r['group']:r for r in plan(index['profile'])};assert groups.keys()==expected.keys()
    for key,pair in groups.items():
        pair=sorted(pair,key=lambda r:r['branch']);assert [r['branch'] for r in pair]==[0,1]
        assert pair[0]['split']==pair[1]['split']==expected[key]['split']
        assert pair[0]['parameters']==pair[1]['parameters']==expected[key]['parameters']
        assert pair[0]['single']==pair[1]['single'] and pair[0]['dual']!=pair[1]['dual']
        single=load(root/pair[0]['single']);dual=[load(root/r['dual']) for r in pair]
        assert np.array_equal(single['images'][0],dual[0]['images'][0]) and np.array_equal(single['images'][0],dual[1]['images'][0]);raw_equal+=1
        with np.load(root/pair[0]['target'],allow_pickle=False) as a,np.load(root/pair[1]['target'],allow_pickle=False) as b:
            assert set(a.files)==set(b.files)=={'rgb','linear_rgb','depth','valid','labels','normals','box_ids','face_ids'}
            for name in a.files:
                aa,bb=a[name],b[name];assert aa.shape[0]==bb.shape[0]==26 and np.array_equal(aa[0],bb[0]);arrays+=2
                assert np.isfinite(aa).all() and np.isfinite(bb).all()
            assert a['depth'].dtype==b['depth'].dtype==np.float32 and a['linear_rgb'].dtype==b['linear_rgb'].dtype==np.float32
            assert a['valid'].all() and b['valid'].all() and not (a['labels']==2).any() and not (b['labels'][0]==2).any()
            fraction=float(np.mean(b['labels'][1]==2));assert fraction>=.01;visible.append(fraction)
            assert np.array_equal(a['rgb'][0],single['raw_images'][0]) and np.array_equal(b['rgb'][1],dual[1]['raw_images'][1])
            assert np.allclose(np.linalg.norm(a['normals'],axis=-1),1) and np.allclose(np.linalg.norm(b['normals'],axis=-1),1)
    result={'passed':True,'profile':index['profile'],'groups':len(groups),'worlds':len(index['worlds']),
            'split_pairs':dict(Counter(r['split'] for r in expected.values())),'paired_C0_equal':raw_equal,
            'finite_arrays_checked':arrays,'minimum_C1_shelf_fraction':min(visible),'manifest_sha256':digest(root/'manifest.json')}
    if rebuild:
        rebuilt=out/'rebuilt-data';generate(index['profile'],rebuilt)
        assert (root/'manifest.json').read_bytes()==(rebuilt/'manifest.json').read_bytes()
        for row in manifest['files']:assert (root/row['path']).read_bytes()==(rebuilt/row['path']).read_bytes()
        result.update(rebuilt_identical_files=len(manifest['files'])+1)
    write_json(out/'checks.json',result);print(json.dumps(result))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);p.add_argument('--rebuild',action='store_true');a=p.parse_args();main(a.data,a.out,a.rebuild)
