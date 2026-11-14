"""Run the pinned processor and inference router on synthetic inputs without model weights."""
import ast
import hashlib
import json
import math
from pathlib import Path
import sys
from typing import List, Optional, Union

import numpy as np
import torch
import transformers
from PIL import Image
from transformers.processing_utils import ImagesKwargs
import transformers.models.siglip2.image_processing_siglip2 as siglip2_ips

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/microsoft-phi-vision-routing-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']
sys.path.insert(0,str(ROOT/'labs/183-patch-budget'))
from run import CASES, LIMITS, plan


def selected_definitions(relative, names):
    path = snapshot/relative
    meta = next(row for row in manifest['files'] if row['path']==relative)
    source = path.read_bytes()
    assert hashlib.sha256(source).hexdigest()==meta['sha256']
    tree = ast.parse(source, filename=str(path))
    tree.body = [node for node in tree.body if getattr(node,'name',None) in names]
    assert [node.name for node in tree.body] == names
    namespace = dict(globals())
    exec(compile(tree,str(path),'exec'),namespace)
    return namespace[names[-1]]


def check_vision():
    directory = 'Phi-4-reasoning-vision-15B/'
    cls = selected_definitions(directory+'modeling_phi4_visionr.py',
                               ['Siglip2ImageProcessorKwargsNoUpscale','Siglip2ImageProcessorNoUpscale'])
    config = json.loads((snapshot/directory/'preprocessor_config.json').read_bytes())
    assert (config['patch_size'],config['min_num_patches'],config['max_num_patches'])==(16,256,3600)
    processor = cls(patch_size=16,min_num_patches=256,max_num_patches=3600,do_convert_rgb=True)
    records=[]
    for name,(h,w) in CASES.items():
        for cap in LIMITS:
            # Flat colors survive bilinear resizing. For a patch-aligned unchanged
            # image, add a different RGB triplet per cell to also check row order.
            image = np.empty((h,w,3),dtype=np.uint8)
            image[:] = [0,127,255]
            expected = plan(h,w,cap)
            if expected['resized_pixels']==[h,w]:
                image[:,:,0] = (np.arange(h)[:,None]//16)%256
                image[:,:,2] = (np.arange(w)[None,:]//16)%256
                colors = image[::16,::16].reshape(-1,3)
            else:
                colors = np.array([[0,127,255]],dtype=np.uint8)
            actual = processor(images=Image.fromarray(image),max_num_patches=cap,return_tensors='np')
            shape = actual['spatial_shapes'][0].tolist()
            assert shape==[expected['rows'],expected['columns']]
            valid=expected['valid']
            pixels, mask = actual['pixel_values'][0],actual['pixel_attention_mask'][0]
            assert pixels.shape==(cap,768) and mask.shape==(cap,)
            assert (mask[:valid]==1).all() and (mask[valid:]==0).all()
            assert (pixels[valid:]==0).all()
            target = (colors.astype(np.float64)/255-.5)/.5
            error=float(np.abs(pixels[:valid].reshape(valid,256,3)-target[:,None,:]).max())
            assert error < 2e-7
            records.append(dict(case=name,cap=cap,grid=shape,valid=valid,padding=cap-valid,
                                max_channel_error=error))
    return records


def check_router():
    router = selected_definitions('Phi-3.5-MoE-instruct/modeling_phimoe.py',['sparsemixer'])
    # Include equal maxima, exact relative cutoff, negative-only scores and zeros.
    cases = [[10,9,8,7], [10,9.875,9.75,1], [1,1,1,1], [-3,-2,-1,-4],
             [0,0,-.5,-1], [0,-1,-2,-3], [8,7,6,1], [2,1.5,1,1]]
    records=[]
    for eps in (0,.01,.0625,.125):
        scores=torch.tensor(cases,dtype=torch.float64,device='cpu')
        weights, indices = router(scores,2,eps,False)
        for seq, ids, ws in zip(cases,indices.tolist(),weights.tolist(),strict=True):
            remaining=list(range(len(seq)))
            pools=[]
            for expert,weight in zip(ids,ws,strict=True):
                best=max(seq[i] for i in remaining)
                chosen=next(i for i in remaining if seq[i]==best)
                # Cross multiplication includes tied zeros (source comparison
                # 0/0 > threshold gives False). Scale uses absolute score.
                pool=[i for i in remaining if best-seq[i]<=2*eps*max(abs(seq[i]),best)]
                expected=1/sum(math.exp(seq[i]-best) for i in pool)
                assert expert==chosen and abs(weight-expected)<1e-12
                remaining.remove(chosen)
                pools.append(pool)
            records.append(dict(scores=seq,eps=eps,selected=ids,pools=pools,weights=ws))
    return records


if __name__=='__main__':
    torch.set_num_threads(1)
    result=dict(transformers=transformers.__version__,torch=torch.__version__,numpy=np.__version__,
                vision=check_vision(),router=check_router())
    (HERE/'upstream-cpu.json').write_bytes((json.dumps(result,indent=2)+'\n').encode())
    print('vision:',len(result['vision']),'router:',len(result['router']))
