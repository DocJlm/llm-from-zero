"""Measure LLaVA-1.5's trained vision tower and projector without loading its decoder."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import sys

import numpy as np
import torch
from transformers import CLIPVisionModel, LlavaConfig
from transformers.models.llava.modeling_llava import LlavaMultiModalProjector

LAB=Path(__file__).resolve().parents[2]/'labs/100-visual-language-connectors'
sys.path.insert(0,str(LAB))
from real_model_io import load_local, prepare


def file_hash(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


@torch.inference_mode()
def run(args):
    spec,processor=load_local(args.weights)
    shard='model-00001-of-00003.safetensors'
    identity=next(r for r in spec['files'] if r['name']==shard)
    assert file_hash(args.weights/shard)==identity['sha256']
    print('Verified pretrained shard',flush=True)
    mapping=json.loads((args.weights/'model.safetensors.index.json').read_bytes())['weight_map']
    cfg=LlavaConfig.from_pretrained(args.weights,local_files_only=True)
    cfg.vision_config._attn_implementation='eager'
    torch.set_num_threads(4)
    vision=CLIPVisionModel(cfg.vision_config).eval()
    projector=LlavaMultiModalProjector(cfg).eval()
    counts={}
    with (args.weights/shard).open('rb') as stream:
        header_bytes=struct.unpack('<Q',stream.read(8))[0]
        header=json.loads(stream.read(header_bytes))
        data_start=8+header_bytes
        for prefix,module in [('vision_tower',vision),('multi_modal_projector',projector)]:
            names=[k for k in mapping if k.startswith(prefix+'.')]
            assert names and all(mapping[n]==shard for n in names)
            state=module.state_dict()
            assert set(state)=={n[len(prefix)+1:] for n in names}
            # These F16 ranges start beyond 4 GiB. Read one owned buffer at a time.
            for name in names:
                dst=state[name[len(prefix)+1:]]
                entry=header[name]
                start,stop=entry['data_offsets']
                assert entry['dtype']=='F16' and list(dst.shape)==entry['shape']
                assert stop-start==2*dst.numel() and 0<=start<stop<=identity['bytes']-data_start
                stream.seek(data_start+start)
                payload=stream.read(stop-start)
                assert len(payload)==stop-start
                values=np.frombuffer(payload,dtype='<f2').astype(np.float32).reshape(entry['shape'])
                dst.copy_(torch.from_numpy(values))
            counts[prefix]=dict(tensors=len(names),parameters=sum(p.numel() for p in module.parameters()))
            print(prefix,counts[prefix],flush=True)
    assert cfg.vision_feature_layer==-2 and cfg.vision_feature_select_strategy=='default'
    data=json.loads((LAB/'real-model-inputs/dataset.json').read_bytes())
    by_id={im['image_id']:im for im in data['images']}
    args.out.mkdir(exist_ok=False,parents=True)
    rows=[]
    saved={}
    for geometry in spec['geometry_policies']:
        single={}
        for image_id in by_id:
            example=next(x for x in data['examples'] if x['image_ids']==[image_id])
            input_row=prepare(example,by_id,processor,training=False,geometry=geometry)
            pixels=torch.as_tensor(input_row['pixel_values'])
            hs=vision(pixels,output_hidden_states=True).hidden_states[-2]
            features=hs[:,1:,:]
            mapped=projector(features)
            assert hs.shape==(1,577,1024) and mapped.shape==(1,576,4096) and input_row['image_token_count']==576
            indices=torch.tensor([0,11*24+11,575])
            vec=features[0,indices].contiguous()
            layer1=projector.linear_1(vec)
            manual=projector.linear_2(torch.nn.functional.gelu(layer1))
            check=(manual-mapped[0,indices]).abs().max().item()
            assert torch.allclose(manual,mapped[0,indices],rtol=1e-4,atol=1e-5),check
            key=geometry+'-'+image_id
            saved[key+'-vision']=vec.numpy()
            saved[key+'-projected']=mapped[0,indices].contiguous().numpy()
            saved[key+'-projected-norms']=mapped.norm(dim=-1)[0].numpy()
            single[image_id]=mapped[0].clone()
            rows.append(dict(geometry=geometry,image=image_id,input_tokens=input_row['input_length'],
                             pixels_sha256=hashlib.sha256(pixels.numpy().tobytes()).hexdigest(),
                             vision_shape=list(hs.shape),feature_shape=list(features.shape),projected_shape=list(mapped.shape),
                             selected_patch_ids=indices.tolist(),projector_rebuild_max_abs=check))
        for ex in data['diagnostics'][:2]:
            row=prepare(ex,by_id,processor,training=False,geometry=geometry)
            pixels=torch.as_tensor(row['pixel_values'])
            value=projector(vision(pixels,output_hidden_states=True).hidden_states[-2][:,1:,:])
            expected=torch.stack([single[k] for k in ex['image_ids']])
            error=(value-expected).abs().max().item()
            assert value.shape==(2,576,4096) and row['image_token_count']==1152
            # Batch and single kernels may differ: report numerical error, keep the measured slots.
            positions=np.flatnonzero(np.asarray(row['input_ids'])==32000).reshape(2,576)
            comparison=[[float((value[i]-single[k]).abs().mean()) for k in ex['image_ids']] for i in range(2)]
            assert all(int(np.argmin(diff))==i for i,diff in enumerate(comparison))
            rows.append(dict(geometry=geometry,diagnostic=ex['id'],image_order=ex['image_ids'],span_starts=positions[:,0].tolist(),
                             span_ends_exclusive=(positions[:,-1]+1).tolist(),projected_shape=list(value.shape),
                             batch_vs_single_max_abs=error,slot_mean_abs_differences=comparison))
            print(geometry,ex['id'],error,flush=True)
    np.savez_compressed(args.out/'sampled-vectors.npz',**saved)
    report=dict(revision=spec['revision'],shard=identity['name'],sha256=identity['sha256'],components=counts,threads=4,
                dtype='float32 CPU, pretrained shard weights loaded into FP32 modules',decoder_loaded=False,
                answers_generated=0,rows=rows)
    (args.out/'report.json').write_bytes((json.dumps(report,indent=2)+'\n').encode())


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ['weights','out']:p.add_argument('--'+n,type=Path,required=True)
    run(p.parse_args())
