"""Minimal file-only asset viewer. Does not import the generator or neural model."""
import argparse
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw
from star3d_assets.gltf import load,query
from star3d_assets.spatial import TriangleIndex
from star3d.render import camera,rays,shade,to_srgb,EVAL_CAMERAS,EVAL_LIGHTS
from star3d.io import write_json,digest

def render(path,output):
    output=Path(output)
    if output.exists():raise FileExistsError(output)
    asset=load(path);index=TriangleIndex(asset['vertices'],asset['faces']);frames=[];depths=[];masks=[];labels=[]
    for az,el in EVAL_CAMERAS:
        o,d=rays(camera(az,el),64);hit,depth,faces,bary=index.rays(o,d,cull=True);v,n=query(asset,faces[hit],bary[hit]);lights=[]
        label=np.zeros(4096);label[hit]=v[:,5]
        for light in EVAL_LIGHTS:
            pixels=np.zeros((4096,3));pixels[hit]=shade(n,-d[hit],light,v[:,:3],v[:,3],v[:,4]);lights.append(pixels.reshape(64,64,3))
        frames.append(lights);depths.append(depth.reshape(64,64));masks.append(hit.reshape(64,64));labels.append(label.reshape(64,64))
    output.mkdir(parents=True);np.savez_compressed(output/'render.npz',hdr=np.array(frames),depth=np.array(depths),mask=np.array(masks),star=np.array(labels))
    sheet=Image.new('RGB',(4*192,3*216),(22,26,32));draw=ImageDraw.Draw(sheet)
    for row,view in enumerate([0,2,4]):
        for li in range(4):
            hdr=frames[view][li];png=np.round(to_srgb(hdr/(1+hdr))*255).astype('uint8')
            sheet.paste(Image.fromarray(png).resize((192,192),Image.Resampling.NEAREST),(li*192,row*216));draw.text((li*192+4,row*216+198),f'az{EVAL_CAMERAS[view][0]} light{li}',fill='white')
    sheet.save(output/'views.png')
    write_json(output/'render.json',{'asset_sha256':digest(path),'view_count':10,'light_count':4,'size':64,'truth_required':False,'neural_model_loaded':False,'source':'loaded glTF/bin/PNG only'})
    print('Rendered 10 cameras x 4 lights from exported files')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--asset',required=True);p.add_argument('--output',required=True);a=p.parse_args();render(a.asset,a.output)
