import argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from star3d.data import verify,near_duplicate
from star3d.geometry import identity
from star3d.inputs import load_conditions
from star3d.render import to_srgb
from star3d.io import load_json,write_json,digest

def main(output):
    lab=Path(__file__).resolve().parent;data=lab/'data-diagnostic-v1';out=Path(output)
    if out.exists():raise FileExistsError(out)
    out.mkdir(parents=True);manifest=verify(data);rows=load_json(data/'truth/objects.json')['objects'];images=[];observations=[]
    for i,row in enumerate(rows):
        oid=row['object_id'];assert oid==identity(row['parameters'])
        for prior in rows[:i]:assert row['split']==prior['split'] or not near_duplicate(row['parameters'],prior['parameters'])
        for light in range(2):
            ims,poses=load_conditions(data/'public'/oid/f'L{light}')
            for vi,az in enumerate([0,45]):
                with np.load(data/'truth'/oid/f'condition-{az}.npz',allow_pickle=False) as f:
                    hdr=f['hdr'][light];expected=np.round(to_srgb(hdr/(1+hdr))*255).astype('uint8')
                    assert np.array_equal(np.round(ims[vi,:3].transpose(1,2,0)*255).astype('uint8'),expected)
                    assert np.array_equal(ims[vi,3],f['coverage']>=.5)
                assert poses[vi].shape==(16,)
        for az in [0,45,60,120,180,240,300]:
            with np.load(data/'truth'/oid/f'view-{az}.npz',allow_pickle=False) as f:
                mask=f['mask'];assert mask.any() and (~mask).any()
                assert np.isnan(f['depth'][~mask]).all() and np.isfinite(f['depth'][mask]).all()
                assert np.isfinite(f['hdr']).all() and np.isfinite(f['material']).all()
                if az==180:assert not f['star'].any()
        image=Image.open(data/'public'/oid/'L0/image-0.png').convert('RGB').resize((128,128),Image.Resampling.NEAREST)
        tile=Image.new('RGB',(160,160),(24,27,32));tile.paste(image,(16,5));draw=ImageDraw.Draw(tile)
        obj=row['parameters'];draw.text((4,136),f'{i:02d} {row["split"]} m{obj["body_metal"]} r{obj["body_rough"]}',fill='white');images.append(tile)
        pixels=np.asarray(image)/255;observations.append({'object':oid,'split':row['split'],'front_encoded_max':float(pixels.max()),'front_encoded_mean':float(pixels.mean())})
    sheet=Image.new('RGB',(640,800))
    for i,tile in enumerate(images):sheet.paste(tile,((i%4)*160,(i//4)*160))
    sheet.save(out/'all-diagnostic-fronts.png')
    result={'passed':True,'objects_checked':20,'condition_packages_checked':40,'image_mask_pairs_checked':80,'truth_views_checked':140,
      'back_star_free_objects':20,'near_duplicate_cross_split_pairs':0,'manifest_sha256':digest(data/'manifest.json'),
      'gallery_order':'all objects in frozen manifest order, front camera L0; no quality filtering','observations':observations,
      'scope':'generator contract and files, not trained-model quality'}
    write_json(out/'checks.json',result);print('20 objects / 40 input packages / 140 truth views passed')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',required=True);main(p.parse_args().output)
