"""Generate original finite shapes and scorer controls; no model or network use."""
from pathlib import Path
from datetime import datetime, timezone
import argparse
import hashlib
import json
import platform
import shutil
import traceback
import numpy as np
from PIL import Image, ImageDraw, __version__ as pillow_version

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
FREEZE = ROOT / 'research/latent-image-materials-freeze-v1.json'


def identity(p):
    b = p.read_bytes()
    name = p.relative_to(ROOT).as_posix() if p.is_relative_to(ROOT) else p.as_posix()
    return dict(path=name, bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def dump(p, obj):
    with p.open('x', encoding='utf-8') as f:
        json.dump(obj, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write('\n')


def render(config, shape, rgb, center, radius, detail_dx):
    # Intentionally use a direct pixel loop. The verifier uses coordinate masks.
    im = np.empty((32,32,3), dtype=np.uint8)
    cx, cy = center
    for y in range(32):
        for x in range(32):
            dx, dy = x-cx, y-cy
            inside = max(abs(dx),abs(dy)) <= radius if shape == 'square' else dx*dx+dy*dy <= radius*radius
            pixel = rgb if inside else config['image']['background']
            if inside and dx == detail_dx and -2 <= dy <= 2:
                pixel = config['image']['detail_color']
            im[y,x] = pixel
    return im


def classify(im, library, radius):
    x = np.asarray(im, dtype=np.float64)
    if x.shape != (32,32,3) or not np.isfinite(x).all() or x.min() < 0 or x.max() > 1:
        raise ValueError('scorer requires finite 32x32x3 RGB in [0,1]')
    distances = np.sqrt(np.mean((library-x)**2, axis=(1,2,3)))
    order = np.argsort(distances, kind='stable')
    first, second = int(order[0]), int(order[1])
    tied = abs(float(distances[first]-distances[second])) <= 1e-12
    accepted = not tied and float(distances[first]) <= radius
    return dict(accepted=accepted, index=first if accepted else None,
                nearest=first, distance=float(distances[first]), runner_up=float(distances[second]), tied=tied)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out', required=True)
    args = parser.parse_args()
    out = Path(args.out).resolve()
    if out.exists():
        parser.error('output already exists; choose a fresh directory')
    freeze = json.loads(FREEZE.read_bytes())
    for expected in freeze['source_files']:
        if identity(ROOT / expected['path']) != expected:
            parser.error('a frozen source has changed: '+expected['path'])
    config = json.loads((HERE / 'b-inputs-v1.json').read_bytes())
    out.mkdir(parents=True)
    checks = []
    report = dict(started_at=datetime.now(timezone.utc).isoformat(), source_freeze=identity(FREEZE),
                  environment=dict(python=platform.python_version(), numpy=np.__version__, pillow=pillow_version, device='cpu'),
                  checks=checks, passed=False, model_training=False, model_inference=False, network_access=False,
                  original_images_authored=True, generated_model_images=0)
    def check(name, condition, **evidence):
        checks.append(dict(name=name, passed=bool(condition), **evidence))
        if not condition:
            raise AssertionError(name)
    try:
        images, rows = [], []
        held = {tuple(t) for t in config['holdout_conditions']}
        for ci, color in enumerate(config['colors']):
            for si, shape in enumerate(config['shapes']):
                for pi, position in enumerate(config['positions']):
                    condition = [color['id'],shape,position['id']]
                    cid = f'c{ci}s{si}p{pi}'
                    for ji, jitter in enumerate(config['jitter_xy']):
                        for ri, radius in enumerate(config['radii']):
                            for fi, detail_dx in enumerate(config['detail_dx']):
                                variant = 4*ji+2*ri+fi
                                center = [a+b for a,b in zip(position['center_xy'],jitter)]
                                im = render(config,shape,color['rgb'],center,radius,detail_dx)
                                split = 'combination_holdout' if tuple(condition) in held else ('dev' if (ji+ri+fi)%4==0 else 'train')
                                row = dict(id=f'B/{cid}/v{variant:02d}',condition_id=cid, condition=condition,
                                           color_index=ci,shape_index=si,position_index=pi, variant=variant,
                                           jitter_index=ji,radius_index=ri,detail_index=fi, center_xy=center,radius=radius,
                                           detail_dx=detail_dx,split=split,library_row=len(rows),pixel_sha256=hashlib.sha256(im.tobytes()).hexdigest())
                                images.append(im); rows.append(row)
        images = np.stack(images)
        counts = {split:sum(r['split']==split for r in rows) for split in ['train','dev','combination_holdout']}
        check('enumerated counts and 24 complete condition supports', images.shape==(384,32,32,3) and
              counts==dict(train=216,dev=72,combination_holdout=96) and all(sum(r['condition_id']==cid for r in rows)==16 for cid in {r['condition_id'] for r in rows}), counts=counts)
        check('unique IDs and pixels across every split',len({r['id'] for r in rows})==384 and len({r['pixel_sha256'] for r in rows})==384)
        seen = {r['condition_id'] for r in rows if r['split']=='train'}
        check('18 seen conditions have12 train and4 dev;6 holdouts have16 each',len(seen)==18 and
              all(sum(r['condition_id']==cid and r['split']=='train' for r in rows)==12 and
                  sum(r['condition_id']==cid and r['split']=='dev' for r in rows)==4 for cid in seen) and
              len({r['condition_id'] for r in rows if r['split']=='combination_holdout'})==6)
        masks_ok = True
        yy,xx = np.indices((32,32))
        for im,r in zip(images,rows):
            cx,cy=r['center_xy']; dx,dy=xx-cx,yy-cy; rad=r['radius']
            mask = (np.abs(dx)<=rad)&(np.abs(dy)<=rad) if r['condition'][1]=='square' else dx**2+dy**2<=rad**2
            detail=(dx==r['detail_dx'])&(np.abs(dy)<=2)
            expected_area=([81,121] if r['shape_index']==0 else [49,81])[r['radius_index']]
            bg=np.all(im==config['image']['background'],axis=-1)
            white=np.all(im==config['image']['detail_color'],axis=-1)
            colored=np.all(im==config['colors'][r['color_index']]['rgb'],axis=-1)
            masks_ok &= bool(mask.sum()==expected_area and detail.sum()==5 and np.all(detail<=mask) and
                              np.array_equal(~bg,mask) and np.array_equal(white,detail) and np.array_equal(colored,mask&~detail))
        check('independent coordinate masks and exact areas/detail pixels',masks_ok,images_checked=384)
        floats=images.astype(np.float64)/255
        integer=images.reshape(384,-1).astype(np.float64)
        norms=np.sum(integer*integer,axis=1)
        squared=norms[:,None]+norms[None,:]-2*(integer@integer.T)
        np.fill_diagonal(squared,np.inf)
        pair=np.unravel_index(np.argmin(squared),squared.shape)
        delta=float(np.sqrt(squared[pair]/(32*32*3))/255)
        radius=delta/4
        direct=float(np.sqrt(np.mean((floats[pair[0]]-floats[pair[1]])**2)))
        check('positive separation and independently recomputed closest pair', delta>0 and abs(delta-direct)<1e-14,
              minimum_rmse=delta,acceptance_radius=radius,closest_pair_ids=[rows[i]['id'] for i in pair])
        positive=[classify(im,floats,radius) for im in floats]
        check('all384 original images classified from pixels',all(r['accepted'] and r['index']==i for i,r in enumerate(positive)),count=384)
        correct_condition=[];wrong_condition=[]
        for row,pred in zip(rows,positive):
            recognized=rows[pred['index']]['condition']
            correct_condition.append(recognized==row['condition'])
            wrong=[config['colors'][(row['color_index']+1)%3]['id'],*row['condition'][1:]]
            wrong_condition.append(recognized!=wrong)
        check('valid pixels still fail a different requested color',all(correct_condition) and all(wrong_condition),wrong_requests=384)
        a,b=floats[pair[0]],floats[pair[1]]
        controls={
            'midpoint':classify((a+b)/2,floats,radius),
            'within_radius':classify(a+(b-a)/8,floats,radius),
            'beyond_radius':classify(a+3*(b-a)/8,floats,radius),
            'blank':classify(np.broadcast_to(np.array(config['image']['background'])/255,(32,32,3)),floats,radius)}
        check('known midpoint/blank rejected and threshold direction correct',not controls['midpoint']['accepted'] and
              not controls['blank']['accepted'] and controls['within_radius']['accepted'] and not controls['beyond_radius']['accepted'],controls=controls)
        removed=[]
        for im,row in zip(floats,rows):
            broken=im.copy();cx,cy=row['center_xy']
            broken[cy-2:cy+3,cx+row['detail_dx']]=np.array(config['colors'][row['color_index']]['rgb'])/255
            removed.append(classify(broken,floats,radius)['accepted'])
        check('missing five-pixel detail rejected across all384',not any(removed),counterexamples=384)
        rejected=[]
        for name,bad in [('nan',np.full((32,32,3),np.nan)),('inf',np.full((32,32,3),np.inf)),
                         ('out_of_range',np.full((32,32,3),1.01)),('wrong_shape',np.zeros((32,32)))]:
            try: classify(bad,floats,radius)
            except ValueError: rejected.append(name)
        check('malformed scorer inputs rejected',len(rejected)==4,cases=rejected)
        # Preserve canonical originals and split-specific files; never read display copies back.
        np.save(out/'evaluation-library.npy',images,allow_pickle=False)
        split_rows={}
        for split in counts:
            indices=[i for i,r in enumerate(rows) if r['split']==split]
            np.save(out/(split+'.npy'),images[indices],allow_pickle=False)
            split_rows[split]=[dict(rows[i],split_row=j) for j,i in enumerate(indices)]
            with (out/(split+'.jsonl')).open('x',encoding='utf-8') as f:
                for r in split_rows[split]: f.write(json.dumps(r,ensure_ascii=False)+'\n')
        with (out/'evaluation-library.jsonl').open('x',encoding='utf-8') as f:
            for row in rows: f.write(json.dumps(row,ensure_ascii=False)+'\n')
        gallery=Image.new('RGB',(6*136,4*166),(248,248,248));draw=ImageDraw.Draw(gallery)
        for j in range(24):
            i=j*16; tile=Image.fromarray(images[i]).resize((128,128),Image.Resampling.NEAREST)
            x=(j%6)*136+4;y=(j//6)*166+4;gallery.paste(tile,(x,y))
            row=rows[i]; pos=['UL','UR','LL','LR'][row['position_index']]
            draw.text((x,y+131),' '.join([row['condition'][0],row['condition'][1],pos]),fill=(16,16,16))
            draw.text((x,y+144),('held' if row['split']=='combination_holdout' else 'seen')+' / v00 / authored',fill=(16,16,16))
        gallery.save(out/'contact.png')
        dump(out/'scorer-contract.json',dict(minimum_library_rmse=delta,acceptance_radius=radius,
             metric='all-coordinate RGB RMSE in [0,1]',closest_pair=[rows[i]['id'] for i in pair],
             controls=controls,generated_model_images=0))
        # Verify serialized arrays and records before reporting a successful material run.
        reloaded=np.load(out/'evaluation-library.npy',allow_pickle=False)
        check('saved canonical arrays and split order read back',np.array_equal(reloaded,images) and all(
            np.array_equal(np.load(out/(split+'.npy'),allow_pickle=False),images[[r['library_row'] for r in records]])
            for split,records in split_rows.items()))
        for p in [HERE/'b-inputs-v1.json',HERE/'B_INPUTS_V1.md',HERE/'b_materials.py',FREEZE]:
            shutil.copyfile(p,out/('source-'+p.name))
        report.update(passed=True,image_counts=counts,total_authored_images=384,minimum_library_rmse=delta,acceptance_radius=radius,
                      artifacts=[identity(p) for p in sorted(out.iterdir()) if p.is_file()])
    except Exception:
        report['failure']=traceback.format_exc()
        raise
    finally:
        report['finished_at']=datetime.now(timezone.utc).isoformat();report['check_count']=len(checks)
        dump(out/'report.json',report)
    print(json.dumps(dict(passed=report['passed'],checks=len(checks),images=384,counts=counts,output=str(out),delta=delta,radius=radius)))


if __name__=='__main__':
    main()
