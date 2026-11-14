"""Capture two labelled attention layers and verify CLS readout on original RGB fixtures."""
import argparse
import hashlib
import json
from pathlib import Path

import numpy as np
from PIL import Image
import torch
from transformers import ViTForImageClassification, ViTImageProcessor

LAB = Path(__file__).resolve().parents[2]/'labs/97-image-inputs'
WEIGHTS = {'model.safetensors':'1cea07110a4a47edc51420b2dda6f3b8b58e7256e8f44b4ea6aa9696162ccb5d',
           'config.json':'abdf73cc4ce79495a83f32a8c9265daa7a1363f5a3efa4704c88a6e7f45ad19d',
           'preprocessor_config.json':'90d1ae427c27d2b9dcb01f6a62ba96aa67aac2de1697c59cd212055b5035c4a2'}


def difference(a,b):
    d=(a-b).abs()
    ok=b.abs()>=1e-6
    return dict(max_abs=d.max().item(),max_rel=(d[ok]/b[ok].abs()).max().item() if ok.any() else None,
                below_floor=int((~ok).sum()), agrees=torch.allclose(a,b,atol=1e-5,rtol=1e-4))


@torch.inference_mode()
def run(args):
    for name,expected in WEIGHTS.items():
        with (args.weights/name).open('rb') as stream:
            assert hashlib.file_digest(stream,'sha256').hexdigest()==expected,name
    args.out.mkdir(parents=True,exist_ok=False)
    torch.set_num_threads(1)
    model,loading=ViTForImageClassification.from_pretrained(args.weights,local_files_only=True,use_safetensors=True,
        weights_only=True,attn_implementation='eager',dtype=torch.float32,output_loading_info=True)
    assert not any(loading.get(k) for k in ['missing_keys','unexpected_keys','mismatched_keys','error_msgs'])
    model.eval()
    processor=ViTImageProcessor.from_pretrained(args.weights,local_files_only=True,do_resize=True,
        resample=Image.Resampling.BILINEAR,do_rescale=True,rescale_factor=1/255,do_normalize=True,
        image_mean=[.5]*3,image_std=[.5]*3,do_convert_rgb=False)
    saved={}
    def hook(name, attention=False):
        def capture(module,inputs,value):
            saved[name]=(value[1] if attention else value).detach()
        return capture
    modules=dict(patch_projection=model.vit.embeddings.patch_embeddings.projection,embeddings=model.vit.embeddings,
                 block_0=model.vit.encoder.layer[0],block_11=model.vit.encoder.layer[11],final_layernorm=model.vit.layernorm,
                 attention_0=model.vit.encoder.layer[0].attention.attention,
                 attention_11=model.vit.encoder.layer[11].attention.attention)
    handles=[m.register_forward_hook(hook(k,k.startswith('attention'))) for k,m in modules.items()]
    rows=[]
    def capture(name,x,h,w):
        saved.clear()
        y=model(pixel_values=x,interpolate_pos_encoding=(h,w)!=(224,224)).logits
        cls=saved['final_layernorm'][:,0,:]
        length=1+(h//16)*(w//16)
        assert saved['embeddings'].shape==(1,length,768)
        assert torch.equal(y,model.classifier(cls))
        scores={}
        for k in ['attention_0','attention_11']:
            mat=saved[k]
            deviation=(mat.sum(-1)-1).abs().max().item()
            assert mat.shape==(1,12,length,length) and mat.min()>=0 and deviation<=1e-5
            scores[k]=dict(max_row_sum_error=deviation,head_0_cls_self=mat[0,0,0,0].item(),
                           head_0_cls_to_patches=mat[0,0,0,1:].tolist())
        bundle={k:t.numpy() for k,t in dict(saved,pixels=x,cls=cls,logits=y).items()}
        assert all(np.isfinite(t).all() for t in bundle.values())
        file=args.out/(name+'.npz')
        np.savez_compressed(file,**bundle)
        with file.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
        row=dict(name=name,height=h,width=w,length=length,top5_ids=torch.argsort(y[0],descending=True,stable=True)[:5].tolist(),
                 attention=scores,npz_sha256=digest,pixels_sha256=hashlib.sha256(x.numpy().tobytes()).hexdigest())
        rows.append(row)
        return cls.clone(),y.clone()
    try:
        images=[]
        for n,digest in [('grid','9510bb0214b92e6b6e219a0ad1979b6cd7066dd4c004ca57f56efc51cf55d315'),('kernel','be58aca1d008e94253dfdd3f35b58e4a607da4137947f870d6ec04306a47e35d')]:
            f=LAB/'fixtures'/(n+'.png')
            assert hashlib.sha256(f.read_bytes()).hexdigest()==digest
            with Image.open(f) as im:
                assert im.mode=='RGB'
                images.append((n,np.array(im,copy=True)))
        for h,w in [(224,224),(224,336),(448,448)]:
            inputs=[processor(images=a,size={'height':h,'width':w},input_data_format='channels_last',
                              data_format='channels_first',return_tensors='pt').pixel_values for _,a in images]
            for (name,_),x in zip(images,inputs):
                cls,y=capture(f'{name}-{h}x{w}',x,h,w);row=rows[-1]
                def forward(z):
                    seq=model.vit(pixel_values=z,interpolate_pos_encoding=(h,w)!=(224,224)).last_hidden_state
                    return seq[:1,0,:],model.classifier(seq[:1,0,:])
                for tag,z in [('repeat',x),('batch2',torch.cat([x,inputs[1 if name=='grid' else 0]]))]:
                    c2,y2=forward(z)
                    row[tag]=dict(cls=difference(c2,cls),logits=difference(y2,y),
                                  top5_ids=torch.argsort(y2[0],descending=True,stable=True)[:5].tolist())
                if name=='grid' and h==w==224:
                    changed=x.clone()
                    changed[:,:,96:112,96:112]=0
                    c2,y2=capture('grid-neutral-patch-r6-c6',changed,h,w)
                    rows[-1]['change']=dict(patch=[6,6],cls_max_abs=(c2-cls).abs().max().item(),
                                            logit_max_abs=(y2-y).abs().max().item())
    finally:
        for handle in handles:handle.remove()
    (args.out/'observations.json').write_bytes((json.dumps(dict(weights=WEIGHTS,rows=rows),indent=2)+'\n').encode())
    print([(r['name'],r['length']) for r in rows])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--weights',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    run(p.parse_args())
