"""Save deterministic CPU observations. Existing output files are never overwritten."""
from pathlib import Path
import argparse
import json
import platform
import torch
from mechanisms import (merge_rgb, TinyVision, frame_audio, project_audio, tied_kv,
    pack_kv, unpack_kv, causal_attention, CacheLayer, kv_budget, parameter_counts)
from oracles import (pixels_direct, vision_direct, audio_direct, tied_direct,
                     attention_direct, coordinate_image, head_fixture)


def error(a,b):
    return (a-b).abs().max().item()


def observations():
    torch.set_num_threads(1)
    image=coordinate_image()
    patches,xy=merge_rgb(image)
    reflected=image.reshape(3,2,6,2,6).flip(4).reshape(3,12,12)
    reflected_patches,_=merge_rgb(reflected)
    spatial_weight=torch.arange(108,dtype=torch.float64)
    vision=TinyVision()
    p=torch.cat((patches/2200,torch.zeros(1,108,dtype=torch.float64)))
    coords=torch.cat((xy,torch.tensor([[-1,-1]])))
    embeddings,valid=vision(p,coords)
    visual={"input_shape":list(image.shape),"patches_shape":list(patches.shape),
            "large_patch_xy":xy.tolist(),"first_patch_first_12":patches[0,:12].tolist(),
            "pixel_index_oracle_max_error":error(patches,pixels_direct(image,6)),
            "mean_pool_difference":error(patches.mean(-1),reflected_patches.mean(-1)),
            "spatial_projection_difference":error(patches@spatial_weight,reflected_patches@spatial_weight),
            "input_chain_oracle_max_error":error(embeddings,vision_direct(p,coords,vision)),
            "padding_embedding_l1":embeddings[-1].abs().sum().item(),
            "all_embedding_shape":list(embeddings.shape),"valid_embedding_shape":list(embeddings[valid].shape),
            "first_valid_embedding":embeddings[0].tolist()}

    wave=torch.sin(torch.arange(641,dtype=torch.float64)*.03)
    wave[640]+=.2
    frames,mask=frame_audio([wave,torch.arange(17,dtype=torch.float64)/20])
    projection=torch.sin(torch.arange(1920,dtype=torch.float64).reshape(640,3)*.017)/640
    audio_vectors=project_audio(frames,projection)
    audio={"sampling_rate_hz":16000,"samples_per_frame":640,"frame_duration_ms":40,
           "original_lengths":[641,17],"frames_shape":list(frames.shape),"valid_mask":mask.tolist(),
           "valid_vectors":audio_vectors[mask].tolist(),
           "scalar_projection_oracle_max_error":error(audio_vectors,audio_direct(frames,projection)),
           "last_partial_frame_nonzero_values":frames[0,1,:3].tolist(),
           "thirty_seconds_frames":(30*16000+639)//640}

    raw,scale,pos,query=head_fixture()
    k,v=tied_kv(raw,scale,pos)
    packed=pack_kv(k,v)
    kr,vr=unpack_kv(packed,scale)
    ko,vo=tied_direct(raw,scale,pos)
    output=causal_attention(query,kr,vr)
    # Compare gradients through reconstruction with an independently expressed full path.
    differentiable=raw.clone().requires_grad_()
    dk,dv=tied_kv(differentiable,scale,pos)
    rk,rv=unpack_kv(pack_kv(dk,dv),scale)
    causal_attention(query,rk,rv).square().sum().backward()
    independent=raw.clone().requires_grad_()
    ok,ov=tied_direct(independent,scale,pos)
    attention_direct(query,ok,ov).square().sum().backward()
    kv={"sequence_length":5,"head_width":16,"rotary_fraction":.25,"positions":pos.tolist(),
        "rotated_coordinates":[0,1,8,9],"key_value_max_difference":error(k,v),
        "reconstructed_key_max_error":error(kr,ko),"attention_oracle_max_error":error(output,attention_direct(query,ko,vo)),
        "raw_gradient_oracle_max_error":error(differentiable.grad,independent.grad),
        "wrong_final_key_equals_value_output_error":error(output,causal_attention(query,v,v)),
        "last_output":output[-1].tolist(),"full_k_plus_v_payload_bytes":(k.numel()+v.numel())*8,
        "compact_payload_bytes":packed.numel()*8,"compact_storage_bytes":packed.untyped_storage().nbytes(),
        "value_view_logical_bytes":vr.numel()*8,"value_view_backing_storage_bytes":vr.untyped_storage().nbytes(),
        "value_clone_storage_bytes":vr.clone().untyped_storage().nbytes(),
        "returned_full_key_storage_bytes":kr.untyped_storage().nbytes(),
        "compact_plus_returned_key_bytes":packed.untyped_storage().nbytes()+kr.untyped_storage().nbytes(),
        "scope":"Named tensor payloads and backing storage only, not process peak; scatter/autograd may hold other intermediates."}

    specs={
        "E2B":(28,7,12,3,1,1,512,False),
        "E4B":(35,7,20,4,2,2,512,False),
        "12B":(40,8,40,8,8,1,1024,True),
        "26B-A4B":(25,5,25,5,8,2,1024,True),
        "31B":(50,10,50,10,16,4,1024,True)}
    resources={}
    for name,(ll,gl,lo,go,lh,gh,window,tied) in specs.items():
        all_layers=[CacheLayer(lh,256,window)]*ll+[CacheLayer(gh,512,None,tied)]*gl
        owners=[CacheLayer(lh,256,window)]*lo+[CacheLayer(gh,512,None,tied)]*go
        options=dict(batch=1,length=32768,bytes_per_element=2)
        resources[name]={
            "full_length_all_layers_two_tensors":kv_budget(all_layers,**options,retain_local_only=False,compact_global=False),
            "window_and_shared_owners_two_tensors":kv_budget(owners,**options,retain_local_only=True,compact_global=False),
            "window_shared_owners_and_compact_global":kv_budget(owners,**options,retain_local_only=True,compact_global=True)}
    return {"scope":"Original synthetic CPU tensors; not a pretrained Gemma run or hardware benchmark.",
            "python":platform.python_version(),"torch":torch.__version__,"dtype":"float64",
            "visual":visual,"audio":audio,"kv":kv,"parameter_formulas":parameter_counts(),
            "resource_conditions":{"batch":1,"sequence_tokens":32768,"bytes_per_element":2,
                "units":"bytes and GiB=bytes/2**30","excluded":"weights, metadata, quantization scales, input encoders, activations, temporary workspaces, allocator"},
            "resource_formula_results":resources}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output',type=Path,default=Path(__file__).resolve().parent/'results'/'observed.json')
    args=parser.parse_args()
    output=args.output.resolve()
    if output.exists():
        parser.error(f"refusing to overwrite existing output: {output}")
    result=observations()
    output.parent.mkdir(parents=True,exist_ok=True)
    with output.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(result,stream,ensure_ascii=False,indent=2,allow_nan=False)
        stream.write('\n')
    print(f"Saved original CPU observations: {output}")
    print(f"KV oracle error {result['kv']['attention_oracle_max_error']:.3e}; gradient error {result['kv']['raw_gradient_oracle_max_error']:.3e}")


if __name__=='__main__':
    main()
