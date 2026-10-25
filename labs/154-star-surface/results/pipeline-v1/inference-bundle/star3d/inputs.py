"""Inference-safe reader: no geometry, object parameters, dataset index or truth."""
from pathlib import Path
import numpy as np
from PIL import Image
from .io import load_json,confined

def load_conditions(folder):
    folder=Path(folder);meta=load_json(folder/'input.json')
    if set(meta)!={'version','size','width','light','views'}:raise ValueError('Unexpected condition metadata')
    if meta['version']!=1 or meta['size']!=64 or meta['width']!=2.2 or len(meta['views'])!=2:raise ValueError('Invalid input contract')
    images=[];poses=[]
    for item in meta['views']:
        if set(item)!={'image','mask','camera'}:raise ValueError('Unexpected view fields')
        with Image.open(confined(folder,item['image'])) as im:img=np.asarray(im.convert('RGB'),dtype='float32')/255
        with Image.open(confined(folder,item['mask'])) as im:mask=np.asarray(im.convert('L'),dtype='float32')/255
        if img.shape!=(64,64,3) or mask.shape!=(64,64) or not np.isin(mask,[0,1]).all():raise ValueError('Bad image/mask')
        pose=np.asarray(item['camera'],dtype='float32');light=np.asarray(meta['light'],dtype='float32')
        if pose.shape!=(4,4) or light.shape!=(4,) or not np.isfinite(pose).all() or not np.isfinite(light).all():raise ValueError('Bad camera/light')
        if not np.allclose(pose[3],[0,0,0,1]) or not np.allclose(pose[:3,:3].T@pose[:3,:3],np.eye(3),atol=1e-5):raise ValueError('Non-rigid camera')
        if not np.isclose(np.linalg.det(pose[:3,:3]),1,atol=1e-5) or not np.isclose(np.linalg.norm(light[:3]),1,atol=1e-5) or light[3]<0:raise ValueError('Bad pose/light orientation')
        images.append(np.concatenate([img,mask[...,None]],axis=-1).transpose(2,0,1));poses.append(np.concatenate([pose[:3].reshape(-1),light]))
    return np.array(images),np.array(poses)
