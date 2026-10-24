"""Audit every frame by an independent closed-form trajectory and pixel construction."""
from pathlib import Path
import argparse,collections,functools,json
import numpy as np
from PIL import Image,ImageSequence
from protocol import SPEC,ROOT,read_json,jsonl,file_sha,write_json,validate_public,encode,safe_path,canonical,digest
from scoring import read_png
@functools.lru_cache(maxsize=None)
def expected_background(kind,marker_color,marker_x):
    yy,xx=np.indices((32,32));sx=np.minimum(xx,31-xx)//4;sy=np.minimum(yy,31-yy)//4
    if kind==0:a=np.full((32,32,3),248,np.uint8)
    elif kind==1:a=np.repeat(np.where(sy%2==0,248,232)[:,:,None],3,axis=2).astype(np.uint8)
    elif kind==2:a=np.where((sx%2==0)[:,:,None],np.array([242,246,250]),np.array([220,228,236])).astype(np.uint8)
    else:a=np.repeat(np.where((sx+sy)%2==0,240,224)[:,:,None],3,axis=2).astype(np.uint8)
    a[0,marker_x-1:marker_x+2]=SPEC['marker_colors'][marker_color];return a
def run(data,out):
    data=Path(data).resolve();out=Path(out);out.mkdir(parents=True,exist_ok=False);manifest=read_json(data/'manifest.json');assert manifest['complete'] and manifest['version']==SPEC['version']
    hashes={}
    for rec in manifest['files']:
        p=safe_path(data,rec['path']);sha=file_sha(p);assert p.stat().st_size==rec['bytes'] and sha==rec['sha256'],rec['path'];hashes[rec['path']]=sha
    for rec in manifest['source_files']:assert file_sha(ROOT/rec['path'])==rec['sha256'],rec['path']
    actual={p.relative_to(data).as_posix() for p in data.rglob('*') if p.is_file()};assert actual=={r['path'] for r in manifest['files']}|{'manifest.json'}
    @functools.lru_cache(maxsize=None)
    def png(relative):return read_png(safe_path(data,relative))
    owners=collections.defaultdict(set);families={};worlds={};ids=set();alltruth={};clip_count=0;pixel_frames=0;mask_count=0;split_counts={};source_hashes=set();mirror_hashes=set()
    glyph=np.array([[ch=='#' for ch in line] for line in SPEC['boat_rows']]);assert int(glyph.sum())==19
    # Independently reproduce the per-color ranking rather than call family_split.
    ranks={c:sorted([(b,m) for b in range(4) for m in range(2)],key=lambda bm:digest(f"b152-split-v1:{c}:{bm[0]}:{bm[1]}".encode())) for c in range(4)}
    for split in ['train','val','test']:
        public=jsonl(data/'public'/f'{split}.jsonl');private=jsonl(data/'private'/f'targets-{split}.jsonl');assert [r['id'] for r in public]==[r['id'] for r in private]==sorted(r['id'] for r in public);split_counts[split]=len(public)
        for pub,tr in zip(public,private):
            validate_public(pub);assert pub['id'] not in ids;ids.add(pub['id']);clip_count+=1;alltruth[pub['id']]=tr
            c,b,m=tr['family'];rank=ranks[c].index((b,m));expected_split='train' if rank<6 else 'val' if rank==6 else 'test';assert split==expected_split
            world={key:tr[key] for key in ['color','background','marker_color','shape','start_id','start']}
            assert tr['world_id']=='world-'+digest(canonical(world))[:20]
            task={**world,**{key:tr[key] for key in ['horizontal','vertical','turn_frame']}}
            assert pub['id']=='b152-'+digest(canonical(task))[:20]
            family=tuple(tr['family']);families.setdefault(family,set()).add(split);worlds.setdefault(tr['world_id'],set()).add(split)
            assert [c,b,m]==[tr['color'],tr['background'],tr['marker_color']];assert tr['start']==SPEC['starts'][tr['start_id']]
            assert tr['turn_frame'] in [4,8] and tr['horizontal'] in [-1,1] and tr['vertical'] in [-1,1]
            tokens=encode(pub['text']);assert tokens[3]==(5 if tr['horizontal']<0 else 6) and tokens[6]==(9 if tr['vertical']<0 else 10)
            expected_centers=[[tr['start'][0]+tr['horizontal']*min(f,tr['turn_frame']),tr['start'][1]+tr['vertical']*max(0,f-tr['turn_frame'])] for f in range(13)]
            assert tr['centers']==expected_centers and tr['marker_x']==expected_centers[tr['turn_frame']][0]
            bg=expected_background(b,m,tr['marker_x']);assert np.array_equal(png(tr['background_frame']),bg);assert hashes[tr['background_frame']]==tr['background_sha256']
            template=glyph if tr['shape']==0 else glyph[:,::-1];assert tr['shape'] in [0,1]
            assert len(tr['target_frames'])==len(tr['target_sha256'])==13
            for f,((x,y),rel,sha) in enumerate(zip(expected_centers,tr['target_frames'],tr['target_sha256'])):
                expected=bg.copy();oy,ox=np.nonzero(template);expected[y-2+oy,x-3+ox]=SPEC['colors'][c];observed=png(rel)
                assert np.array_equal(observed,expected),(pub['id'],f);assert rel==f'frames/{sha}.png';assert hashes[rel]==sha
                assert int(np.any(observed!=bg,axis=-1).sum())==19;owners[sha].add(split);pixel_frames+=1;mask_count+=19
            assert pub['source']==tr['target_frames'][0] and pub['source_sha256']==tr['target_sha256'][0]
            assert np.array_equal(png(pub['mirror']),png(pub['source'])[:,::-1]);assert hashes[pub['mirror']]==pub['mirror_sha256'];owners[pub['mirror_sha256']].add(split)
            source_hashes.add(pub['source_sha256']);mirror_hashes.add(pub['mirror_sha256'])
    assert clip_count==2048 and split_counts==SPEC['expected_splits'] and len(worlds)==256 and len(families)==32
    assert all(len(s)==1 for s in owners.values()) and all(len(s)==1 for s in worlds.values()) and all(len(s)==1 for s in families.values())
    assert len(owners)==manifest['unique_frame_and_condition_PNGs']
    visuals=read_json(data/'visuals/index.json');gif_frames=0
    for row in visuals['examples']:
        tr=alltruth[row['id']]
        with Image.open(data/row['gif']) as gif:
            assert gif.n_frames==13
            for f,frame in enumerate(ImageSequence.Iterator(gif)):
                assert frame.info.get('duration')==100;actual=np.array(frame.convert('RGB'));expected=np.repeat(np.repeat(png(tr['target_frames'][f]),6,axis=0),6,axis=1);assert np.array_equal(actual,expected);gif_frames+=1
    report={'passed':True,'clips':clip_count,'worlds':len(worlds),'appearance_families':len(families),'splits':split_counts,'pixel_checked_frame_references':pixel_frames,'boat_pixels_per_frame':19,'unique_frame_and_condition_PNGs':len(owners),'source_image_identities':len(source_hashes),'mirrored_condition_identities':len(mirror_hashes),'cross_split_frame_or_condition_duplicates':0,'shared_background_templates':manifest['background_templates'],'background_scope':'Private reference templates intentionally shared; not model input or complete video frames','GIF_frames_decoded_and_pixel_compared':gif_frames,'GIF_full_playback_observed':False,'rule_data_not_model_quality':True,'files_hashed':len(manifest['files']),'manifest_sha256':file_sha(data/'manifest.json')}
    write_json(out/'report.json',report);print(report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--data',required=True);p.add_argument('--out',required=True);a=p.parse_args();run(a.data,a.out)
