"""Local-only original Janus adapter. Sampling adapted from DeepSeek 78aa8ad.

Copyright (c) 2023-2024 DeepSeek. MIT notice: C_THIRD_PARTY_NOTICE.md.
Changes: explicit local assets/device, one image, float32 CFG, CPU RNG,
PNG/raw/code receipts, per-job failures. No automatic model downloads.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import os
import platform
import sys
import time
import traceback
import numpy as np
from PIL import Image
import c_plan_eval_v1 as planlib
import data_eval_v1 as material

HERE=Path(__file__).resolve().parent


def release():
    return json.loads((HERE/'c-release-v1.json').read_text(encoding='utf-8'))


def verify_file(root,entry):
    path=planlib.inside(root,entry['file'])
    if not path.is_file():raise FileNotFoundError(str(path))
    if path.stat().st_size!=entry['bytes'] or planlib.digest(path)!=entry['sha256']:
        raise ValueError('asset identity mismatch: '+entry['file'])


def audit_assets(source_dir,model_dir,require_weight=True):
    r=release()
    for entry in r['source_files']:verify_file(source_dir,entry)
    for entry in r['asset_files']:verify_file(model_dir,entry)
    config=json.loads((Path(model_dir)/'config.json').read_text(encoding='utf-8'))
    processor=json.loads((Path(model_dir)/'processor_config.json').read_text(encoding='utf-8'))
    image=json.loads((Path(model_dir)/'preprocessor_config.json').read_text(encoding='utf-8'))
    tokenizer=json.loads((Path(model_dir)/'tokenizer_config.json').read_text(encoding='utf-8'))
    if processor['sft_format']!='deepseek' or processor['num_image_tokens']!=576 or image['do_normalize'] is not False:
        raise ValueError('historical processor configuration differs')
    if tokenizer['pad_token'] is None or config['language_config']['vocab_size']!=102400:
        raise ValueError('tokenizer/vocabulary contract differs')
    if require_weight:verify_file(model_dir,r['weight'])
    return {'source_files_verified':len(r['source_files']),'asset_files_verified':len(r['asset_files']),
            'local_weight_verified':require_weight,'release_sha256':planlib.digest(HERE/'c-release-v1.json')}


def environment():
    expected={}
    for line in (HERE/'c-environment-candidate-v1.txt').read_text(encoding='utf-8').splitlines():
        if '==' in line and not line.startswith('#'):
            key,value=line.split('==');expected[key]=value
    actual={}
    for key in expected:
        try:actual[key]=importlib.metadata.version(key)
        except importlib.metadata.PackageNotFoundError:actual[key]=None
    mismatches={k:{'expected':v,'actual':actual[k]} for k,v in expected.items() if actual[k] is None or actual[k].split('+')[0]!=v}
    if sys.version_info[:2]!=(3,10):mismatches['Python']={'expected':'3.10','actual':platform.python_version()}
    return {'expected':expected,'actual':actual,'mismatches':mismatches,'validated_complete_model_environment':False}


def guided_probabilities(conditioned,unconditioned,cfg,temperature):
    import torch
    if temperature<=0:raise ValueError('temperature must be positive')
    logits=unconditioned.float()+cfg*(conditioned.float()-unconditioned.float())
    if not torch.isfinite(logits).all():raise ValueError('nonfinite logits')
    return torch.softmax(logits/temperature,dim=-1).cpu()


def autoregressive_codes(predict,embed,initial_embeds,seed,cfg=5.,temperature=1.,count=576):
    import torch
    if count<1:raise ValueError('positive code count required')
    generator=torch.Generator(device='cpu').manual_seed(seed)
    inputs=initial_embeds;past=None;codes=[]
    for step in range(count):
        logits,past=predict(inputs,past)
        if logits.ndim!=2 or logits.shape[0]!=2:raise ValueError('one conditioned/unconditioned pair required')
        probabilities=guided_probabilities(logits[0:1],logits[1:2],cfg,temperature)
        token=int(torch.multinomial(probabilities,1,generator=generator)[0,0])
        codes.append(token)
        if past is None:raise ValueError('model did not return requested cache')
        inputs=embed([token,token]).unsqueeze(1)
    return codes


def convert_decoded(raw_chw):
    raw=np.asarray(raw_chw,dtype=np.float32)
    if raw.shape!=(3,384,384) or not np.isfinite(raw).all():raise ValueError('decoded tensor shape/finiteness')
    rgb_float=(raw.transpose(1,2,0)+1)*127.5
    fraction=float(np.mean((rgb_float<0)|(rgb_float>255)))
    return np.clip(rgb_float,0,255).astype(np.uint8),fraction


class JanusLocal:
    def __init__(self,source_dir,model_dir,device,dtype):
        audit_assets(source_dir,model_dir,True)
        env=environment()
        if env['mismatches']:raise RuntimeError('candidate environment mismatch: '+json.dumps(env['mismatches']))
        os.environ['HF_HUB_OFFLINE']='1';os.environ['TRANSFORMERS_OFFLINE']='1'
        source_dir=Path(source_dir).resolve();sys.path.insert(0,str(source_dir))
        import torch
        import janus
        if not Path(janus.__file__).resolve().is_relative_to(source_dir):raise RuntimeError('wrong installed Janus imported')
        from janus.models import MultiModalityCausalLM,VLChatProcessor,VLMImageProcessor
        from janus.models.modeling_vlm import MultiModalityConfig
        from transformers import LlamaTokenizerFast
        if device=='cuda' and not torch.cuda.is_available():raise RuntimeError('CUDA unavailable')
        if dtype=='bfloat16' and (device!='cuda' or not torch.cuda.is_bf16_supported()):
            raise RuntimeError('this profile uses bf16 only on a supporting CUDA device')
        self.torch=torch;self.device=torch.device(device);self.dtype=getattr(torch,dtype);self.environment=env
        model_dir=Path(model_dir).resolve()
        pc=json.loads((model_dir/'processor_config.json').read_text(encoding='utf-8'));pc.pop('processor_class',None)
        ic=json.loads((model_dir/'preprocessor_config.json').read_text(encoding='utf-8'))
        self.processor=VLChatProcessor(image_processor=VLMImageProcessor(**ic),
             tokenizer=LlamaTokenizerFast.from_pretrained(str(model_dir),local_files_only=True),**pc)
        p=self.processor
        if (p.pad_id,p.image_start_id,p.image_end_id,p.image_id)!=(100015,100016,100593,100594):
            raise ValueError('special token roles differ')
        config=MultiModalityConfig.from_pretrained(str(model_dir),local_files_only=True)
        config.language_config._attn_implementation='eager'
        loaded=MultiModalityCausalLM.from_pretrained(str(model_dir),config=config,torch_dtype=self.dtype,
                 local_files_only=True,use_safetensors=True,low_cpu_mem_usage=True,output_loading_info=True)
        self.model,info=loaded
        self.loading_info=info
        if any(info.get(k) for k in ['missing_keys','unexpected_keys','mismatched_keys','error_msgs']):
            raise RuntimeError('checkpoint keys not fully matched: '+json.dumps(info))
        self.model=self.model.to(self.device).eval()
        self.max_positions=config.language_config.max_position_embeddings

    def q(self,job,image):
        torch=self.torch;p=self.processor
        content=job['prompt'] if image is None else '<image_placeholder>\n'+job['prompt']
        conversation=[{'role':'User','content':content},{'role':'Assistant','content':''}]
        kwargs=dict(max_new_tokens=32,do_sample=False,use_cache=True,pad_token_id=p.tokenizer.eos_token_id,
                    bos_token_id=p.tokenizer.bos_token_id,eos_token_id=p.tokenizer.eos_token_id)
        with torch.inference_mode():
            if image is None:
                prompt=p.apply_sft_template_for_multi_turn_prompts(conversation,p.sft_format,p.system_prompt)
                ids=p.tokenizer(prompt,return_tensors='pt').input_ids.to(self.device)
                if ids.shape[1]+32>self.max_positions:raise ValueError('context too long')
                output=self.model.language_model.generate(input_ids=ids,attention_mask=torch.ones_like(ids),**kwargs)
                answer_ids=output[0,ids.shape[1]:].cpu().tolist()
                detail={'text_input_tokens':ids.shape[1],'image_slots':0,'decode_policy':'strip_text_prompt_prefix'}
            else:
                prepared=p(conversations=conversation,images=[image],force_batchify=True).to(self.device,dtype=self.dtype)
                slots=int(prepared.images_seq_mask.sum())
                if slots!=576 or int(prepared.images_emb_mask.sum())!=576:raise ValueError('image feature slots differ')
                if prepared.input_ids.shape[1]+32>self.max_positions:raise ValueError('context too long')
                embeds=self.model.prepare_inputs_embeds(**prepared)
                output=self.model.language_model.generate(inputs_embeds=embeds,attention_mask=prepared.attention_mask,**kwargs)
                answer_ids=output[0].cpu().tolist()
                detail={'input_positions':prepared.input_ids.shape[1],'image_slots':slots,
                        'pixel_tensor_shape':list(prepared.pixel_values.shape),'pixel_min':float(prepared.pixel_values.min()),
                        'pixel_max':float(prepared.pixel_values.max()),'decode_policy':'author_inputs_embeds_decode_all_returned'}
        return {'raw_answer':p.tokenizer.decode(answer_ids,skip_special_tokens=True),'answer_token_ids':answer_ids,'input_detail':detail}

    def g(self,job):
        torch=self.torch;p=self.processor
        conv=[{'role':'User','content':job['prompt']},{'role':'Assistant','content':''}]
        prompt=p.apply_sft_template_for_multi_turn_prompts(conv,p.sft_format,'')+p.image_start_tag
        input_ids=p.tokenizer.encode(prompt)
        if len(input_ids)+576>self.max_positions:raise ValueError('generation context too long')
        tokens=torch.tensor([input_ids,input_ids],dtype=torch.long,device=self.device);tokens[1,1:-1]=p.pad_id
        with torch.inference_mode():
            initial=self.model.language_model.get_input_embeddings()(tokens)
            def predict(inputs,past):
                output=self.model.language_model.model(inputs_embeds=inputs,use_cache=True,past_key_values=past)
                return self.model.gen_head(output.last_hidden_state[:,-1,:]),output.past_key_values
            def embed(ids):
                return self.model.prepare_gen_img_embeds(torch.tensor(ids,device=self.device,dtype=torch.long))
            codes=autoregressive_codes(predict,embed,initial,job['rng_seed'],job['cfg'],job['temperature'],576)
            decoded=self.model.gen_vision_model.decode_code(torch.tensor([codes],device=self.device,dtype=torch.long),shape=[1,8,24,24])
            raw=decoded[0].float().cpu().numpy()
        return raw,{'image_code_ids':codes,'image_code_count':len(codes),'prompt_tokens':len(input_ids),
                    'CFG_branches':2,'guidance_scale':job['cfg'],'temperature':job['temperature']}

    def codec(self,image):
        torch=self.torch
        rgb=np.array(image.convert('RGB'),dtype=np.float32)
        tensor=torch.from_numpy(rgb).permute(2,0,1).unsqueeze(0).to(device=self.device,dtype=self.dtype)/127.5-1
        with torch.inference_mode():
            quant,loss,info=self.model.gen_vision_model.encode(tensor)
            decoded=self.model.gen_vision_model.decode(quant)
        return decoded[0].float().cpu().numpy(),{'path':'VQ encode/decode only; no language backbone','quant_shape':list(quant.shape)}


def execute(args,output):
    jobs=[j for j in planlib.load_plan(args.plan) if j['stage']==args.stage]
    if args.world_size<1 or not 0<=args.rank<args.world_size:raise ValueError('invalid worker partition')
    if args.job_id and not set(args.job_id)<={j['job_id'] for j in jobs}:raise ValueError('unknown requested retry ID')
    assigned=[j for i,j in enumerate(jobs) if i%args.world_size==args.rank and (not args.job_id or j['job_id'] in args.job_id)]
    if not assigned:raise ValueError('no assigned requests')
    model=JanusLocal(args.source_dir,args.model_dir,args.device,args.dtype)
    material.dump(output/'runtime.json',{'source_commit':release()['source_commit'],'model_revision':release()['model_revision'],
        'release_sha256':planlib.digest(HERE/'c-release-v1.json'),'runtime_code_sha256':planlib.digest(__file__),
        'environment':model.environment,'loading_info':model.loading_info,'device':args.device,'dtype':args.dtype,
        'attention_override':'eager','rank':args.rank,'world_size':args.world_size,'assigned_jobs':len(assigned),
        'plan_manifest_sha256':planlib.digest(args.plan/'manifest.json')})
    completed=0
    for job in assigned:
        directory=output/hashlib.sha256(job['job_id'].encode()).hexdigest();directory.mkdir()
        fatal=False;torch=model.torch
        if args.device=='cuda':torch.cuda.synchronize();torch.cuda.reset_peak_memory_stats()
        started=time.perf_counter()
        try:
            image=None
            if job.get('input'):
                path=planlib.inside(args.plan,job['input']['file'])
                with Image.open(path) as im:image=im.convert('RGB').copy()
            if job['task']=='Q':result=model.q(job,image)
            else:
                raw,result=model.g(job) if job['task']=='G' else model.codec(image)
                rgb,out_of_range=convert_decoded(raw)
                np.save(directory/'raw.npy',raw)
                Image.fromarray(rgb).save(directory/'native.png')
                Image.fromarray(planlib.thumbnail(rgb)).save(directory/'probe16.png')
                result.update(image_file=(directory/'native.png').relative_to(output).as_posix(),
                              image_file_sha256=planlib.digest(directory/'native.png'),native_pixel_sha256=planlib.pixel_sha(rgb),
                              raw_file=(directory/'raw.npy').relative_to(output).as_posix(),raw_sha256=planlib.digest(directory/'raw.npy'),
                              thumbnail_file=(directory/'probe16.png').relative_to(output).as_posix(),float_out_of_range_fraction=out_of_range)
            row={'job_id':job['job_id'],'status':'ok',**result}
        except Exception as error:
            row={'job_id':job['job_id'],'status':'error','reason':repr(error),'traceback':traceback.format_exc()}
            fatal=isinstance(error,(MemoryError,torch.cuda.OutOfMemoryError))
        if args.device=='cuda':torch.cuda.synchronize()
        row['elapsed_seconds']=time.perf_counter()-started
        row['peak_cuda_allocated']=torch.cuda.max_memory_allocated() if args.device=='cuda' else None
        row['peak_cuda_reserved']=torch.cuda.max_memory_reserved() if args.device=='cuda' else None
        row['peak_CPU_RSS']=None
        material.dump(directory/'record.json',row)
        with (output/'records.jsonl').open('a',encoding='utf-8') as f:f.write(json.dumps(row,ensure_ascii=False,allow_nan=False)+'\n')
        completed+=1
        if fatal:break
    material.dump(output/'completion.json',{'assigned':len(assigned),'attempted':completed,'remaining_unattempted':len(assigned)-completed,
                                          'all_assigned_attempted':completed==len(assigned)})


def main():
    p=argparse.ArgumentParser(description=__doc__);sub=p.add_subparsers(dest='command',required=True)
    a=sub.add_parser('audit');a.add_argument('--metadata-only',action='store_true')
    r=sub.add_parser('run');r.add_argument('--plan',type=Path,required=True);r.add_argument('--stage',choices=['preflight','main'],required=True)
    r.add_argument('--device',choices=['cpu','cuda'],default='cpu');r.add_argument('--dtype',choices=['float32','bfloat16'],default='float32')
    r.add_argument('--rank',type=int,default=0);r.add_argument('--world-size',type=int,default=1);r.add_argument('--job-id',nargs='+')
    for command in [a,r]:
        command.add_argument('--source-dir',type=Path,required=True);command.add_argument('--model-dir',type=Path,required=True)
        command.add_argument('--output',type=Path,required=True)
    args=p.parse_args();args.output.mkdir(parents=True,exist_ok=False)
    try:
        if args.command=='audit':
            result=audit_assets(args.source_dir,args.model_dir,not args.metadata_only);result['environment']=environment()
            result['complete_model_ready']=result['local_weight_verified'] and not result['environment']['mismatches']
            material.dump(args.output/'audit.json',result)
        else:execute(args,args.output)
    except Exception:
        material.dump(args.output/'failure.json',{'error':traceback.format_exc(),'complete_model_run':False});raise
    print(json.dumps({'command':args.command,'output':str(args.output),'status':'finished'},ensure_ascii=False))


if __name__=='__main__':main()
