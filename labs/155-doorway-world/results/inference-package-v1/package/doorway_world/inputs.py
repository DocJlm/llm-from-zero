"""Observation-only reader. No geometry, truth, seed or split dependencies."""
import hashlib
import io
from pathlib import Path
import numpy as np
from PIL import Image
from .io import read_json,digest,confined
from .cameras import WIDTH,HEIGHT,features,validate_camera

def load(path):
    path=Path(path);obj=read_json(path)
    if set(obj)!={'format','size','units','pixel_centres','color_space','views'}:raise ValueError('Unknown observation fields')
    if obj['format']!='doorway-observation-v1' or obj['size']!=[WIDTH,HEIGHT] or obj['units']!='metres':raise ValueError('Observation contract')
    if obj['pixel_centres']!='integer' or obj['color_space']!='sRGB':raise ValueError('Pixel/color contract')
    if not isinstance(obj['views'],list) or len(obj['views']) not in [1,2]:raise ValueError('One or two actual views required')
    images=[];cameras=[];seen=set();raw_images=[]
    for v in obj['views']:
        if set(v)!={'id','rgb','sha256','K','c2w','valid'} or v['valid'] is not True:raise ValueError('Invalid view fields or flag')
        if v['id'] not in {'C0','C1'} or v['id'] in seen:raise ValueError('Duplicate/unknown view id')
        seen.add(v['id']);k,t=validate_camera(v['K'],v['c2w'])
        p=confined(path.parent,v['rgb']);raw=p.read_bytes()
        if hashlib.sha256(raw).hexdigest()!=v['sha256']:raise ValueError('Changed RGB bytes')
        with Image.open(io.BytesIO(raw)) as im:
            if im.mode!='RGB' or im.size!=(WIDTH,HEIGHT) or im.info:raise ValueError('RGB dimensions, format or metadata not supported')
            a=np.array(im,dtype=np.uint8)
        raw_images.append(a);images.append(a.transpose(2,0,1).astype('float32')/255);cameras.append(features(k,t))
    if seen not in [{'C0'},{'C0','C1'}]:raise ValueError('C0 required')
    return {'images':np.stack(images),'cameras':np.stack(cameras),'ids':[v['id'] for v in obj['views']],
            'input_hash':digest(path),'raw_images':raw_images}
