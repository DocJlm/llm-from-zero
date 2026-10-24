from pathlib import Path
from types import SimpleNamespace
from typing import *
from collections import defaultdict
from copy import deepcopy
import json,runpy,random
import numpy as np
import torch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
helper=runpy.run_path(str(D/'source_tools.py'));load=helper['load_top'];methods=helper['load_methods']
torch.set_num_threads(1)
executed=[];checks=[];details={}
def check(n,v):assert v,n;checks.append(n)
tok='image30/hunyuan_image_3/tokenization_hunyuan_image_3.py'
model='image30/hunyuan_image_3/modeling_hunyuan_image_3.py'
proc='image30/hunyuan_image_3/image_processor.py'
class Result(dict):
    def __getattr__(self,k):return self.get(k)
env={**globals(),'F':torch.nn.functional,'TokenizerEncodeOutput':Result,'GenerationConfig':object,'ModelOutput':object,'ALL_CACHE_NAMES':['past_key_values']}
load(tok,['default','Resolution','ResolutionGroup','ImageInfo','ImageTensor','JointImageInfo','CondImage'],env,executed)
methods(tok,'HunyuanImage3TokenizerFast',['encode_text','_check_key_number_matched','_add_image_meta_info_token','encode_sequence','parse_extra_token_pos','encode_general','apply_general_template','batch_gen_infer','pad','setup_special_tokens','get_all_ratio_token_ids','ratio_token_id'],'TokenHarness',env,executed)
TokenHarness=env['TokenHarness']
tokenizer=TokenHarness()
for name,value in {'bos':1,'eos':2,'pad':0,'boi':3,'eoi':4,'img':5,'timestep':6,'guidance':7,'timestep_r':8,'joint_img_sep':9,'cfg':10}.items():setattr(tokenizer,name+'_token_id',value)
tokenizer.size_token_id=lambda n:11
tokenizer.ratio_token_id=lambda n:12+n
tokenizer.encode=lambda s,add_special_tokens=False:[200+ord(x) for x in s]
tokenizer.decode=lambda ids:' '.join(map(str,ids))
tokenizer._shorten_text=lambda s:s
tokenizer.sequence_template='pretrain';tokenizer.answer_token='<answer>';tokenizer.end_of_answer_token='</answer>'
tokenizer.think_token='<think>';tokenizer.end_of_think_token='</think>';tokenizer.recaption_token='<recaption>';tokenizer.end_of_recaption_token='</recaption>'
tokenizer.logger=SimpleNamespace(warning=lambda *args:None)
def scene(flags=True):
    return [
      dict(type='text',tokens=[91,92]),
      dict(type='cond_joint_image',token_length=[4,2],token_height=[2,1],token_width=[2,2],add_timestep_token=True,add_image_shape_token=True,base_size=1024,ratio_idx=0),
      dict(type='text',tokens=[93]),
      dict(type='gen_image',token_length=4,token_height=2,token_width=2,add_timestep_token=True,add_guidance_token=flags,add_timestep_r_token=flags,add_image_shape_token=True,base_size=1024,ratio_idx=0)]
output=tokenizer.encode_general(scene(),add_eos=False,add_pad=False)
expected=[1,91,92,3,11,12,6,5,5,5,5,9,5,5,4,93,3,11,12,6,7,8,5,5,5,5,4]
check('exact_joint_then_Gen_token_sequence',output.tokens.tolist()==expected)
check('exact_vae_slice',output.vae_image_slices==[slice(7,11)])
check('exact_vit_slice',output.vit_image_slices==[slice(12,14)])
check('joint_slice_includes_separator',output.joint_image_slices==[slice(7,14)])
check('Gen_slice_excludes_metadata',output.gen_image_slices==[slice(22,26)])
check('Gen_control_indices',output.gen_timestep_scatter_index.tolist()==[19] and output.guidance_scatter_index.tolist()==[20] and output.gen_timestep_r_scatter_index.tolist()==[21])
check('clean_Cond_timestep_index',output.cond_timestep_scatter_index.tolist()==[6])
without=tokenizer.encode_general(scene(False),add_eos=False,add_pad=False)
check('base_two_fewer_control_tokens',len(without.tokens)==25 and without.gen_image_slices==[slice(20,24)])
methods(proc,'HunyuanImage3ImageProcessor',['prepare_full_attn_slices','build_gen_image_info'],'ProcessorHarness',env,executed)
processor=env['ProcessorHarness']();processor.cond_image_type='vae_vit';processor.cond_token_attn_type='joint_full'
methods(model,'HunyuanImage3ForCausalMM',['_prepare_attention_mask_for_generation','_update_model_kwargs_for_generation','build_batch_rope_image_info'],'ModelHarness',env,executed)
harness=env['ModelHarness']();harness.image_processor=processor;harness.config=SimpleNamespace(cfg_distilled=True,use_meanflow=True,rope_type='2d');harness.device=torch.device('cpu')
def batched(out):
    return Result({k:(v.unsqueeze(0) if torch.is_tensor(v) else [v]) for k,v in out.items() if v is not None})
batch=batched(output);mask=harness._prepare_attention_mask_for_generation(batch.tokens,None,{'tokenizer_output':batch})
expected_mask=torch.tril(torch.ones(27,27,dtype=torch.bool))
for i in range(7,14):
    for j in range(7,14):expected_mask[i,j]=True
for i in range(22,26):
    for j in range(22,26):expected_mask[i,j]=True
check('actual_mask_equals_independent_grid_oracle',torch.equal(mask[0,0],expected_mask))
check('condition_VAE_reads_later_ViT',bool(mask[0,0,7,13]))
check('Gen_time_query_cannot_read_future_image',not bool(mask[0,0,19,22]))
check('Gen_pixel_query_reads_other_Gen_pixels',bool(mask[0,0,22,25]))
check('text_query_before_Gen_cannot_read_Gen',not bool(mask[0,0,15,22]))
check('later_eoi_reads_Gen_no_training_hole',bool(mask[0,0,26,22]))
rope_info=harness.build_batch_rope_image_info(batch,[scene()])
check('three_2D_image_ranges',rope_info==[[(slice(7,11),(2,2)),(slice(12,14),(1,2)),(slice(22,26),(2,2))]])
state={'mode':'gen_image','rope_image_info':rope_info,'tokenizer_output':batch,'image_mask':batch.gen_image_mask,'timesteps_index':batch.gen_timestep_scatter_index,'guidance_index':batch.guidance_scatter_index,'timesteps_r_index':batch.gen_timestep_r_scatter_index,'attention_mask':mask,'gen_timestep_scatter_index':batch.gen_timestep_scatter_index}
next_state=harness._update_model_kwargs_for_generation(Result(past_key_values='cache-fixture'),state)
check('next_queries_are_t_guidance_r_and_four_image_slots',next_state['position_ids'].tolist()==[[19,20,21,22,23,24,25]])
check('next_mask_query_rows_only',torch.equal(next_state['attention_mask'],mask[:,:,19:26,:]))
check('KV_cache_reference_retained',next_state['past_key_values']=='cache-fixture')
check('constant_prefix_inputs_omitted_next_step','cond_vae_images' not in next_state and 'tokenizer_output' not in next_state)
again=harness._update_model_kwargs_for_generation(Result(past_key_values='cache-fixture'),next_state)
check('later_Gen_queries_positions_fixed',torch.equal(again['position_ids'],next_state['position_ids']))
details['packing']={'tokens':expected,'slices':{'vae':[7,11],'vit':[12,14],'joint':[7,14],'gen':[22,26]},'next_queries':next_state['position_ids'].tolist(),'full_mask':mask[0,0].int().tolist(),'next_query_mask':next_state['attention_mask'][0,0].int().tolist(),'scope':'Actual packing/mask/update methods. Pretokenized text and synthetic special-token IDs; Result is a disclosed dict-like replacement for diffusers BaseOutput. Not real BPE or full generator.'}
# Actual inference wrapper: inspect batch truncation without a neural model.
batched_messages=[[{'role':'user','type':'text','content':'A'}],[{'role':'user','type':'text','content':'B'}]]
wrapped,sections=tokenizer.apply_general_template(batched_messages,sequence_template='pretrain',batchify=True,cfg_factor=1)
check('batchify_two_inputs_current_wrapper_returns_one',wrapped.tokens.shape[0]==1 and len(sections)==1)
check('batchify_keeps_first_prompt',265 in wrapped.tokens[0].tolist() and 266 not in wrapped.tokens[0].tolist())
details['batch_wrapper']={'input_samples':2,'actual_output_samples':int(wrapped.tokens.shape[0]),'reason':'apply_general_template passes prompt_list=[[]]; batch_gen_infer zips that one item with the longer kwargs list.','scope':'Synthetic text tokenizer; wrapper control-flow only.'}
# Size parser and current resolution registry.
Resolution=env['Resolution'];ResolutionGroup=env['ResolutionGroup']
group=ResolutionGroup(base_size=1024,align=16,extra_resolutions=[Resolution(x) for x in ['1024x768','1280x720','768x1024','720x1280']])
check('current_registry_37_resolutions',len(group)==37)
processor.vae_reso_group=group;processor.vae_info=SimpleNamespace(h_factor=16,w_factor=16)
square=processor.build_gen_image_info([1024,1024],True,True)
landscape=processor.build_gen_image_info('16:9');portrait=processor.build_gen_image_info('1280x720')
check('square_patch1_4096_image_tokens',square.image_token_length==4096)
check('colon_is_width_height',landscape.image_width==1280 and landscape.image_height==720)
check('x_notation_is_height_width',portrait.image_height==1280 and portrait.image_width==720)
check('GenInfo_control_flags',square.add_timestep_token and square.add_guidance_token and square.add_timestep_r_token)
details['resolution']={'count':len(group),'landscape_W_H':[landscape.image_width,landscape.image_height],'portrait_W_H':[portrait.image_width,portrait.image_height],'square_image_tokens':square.image_token_length,'patch_size':'Current config default 1 for omitted key; learned UNet projection remains, not identity.'}
# Version-specific extra ratio-slice representation.
methods(proc,'SliceVocabLogitsProcessor',['__init__','__call__'],'SliceHarness',env,executed)
ratio_types={}
for version in ['HunyuanImage-3.0','HunyuanImage-3.0-Instruct']:
    t=TokenHarness();t._sp_dict={};t.model_version=version
    t.convert_tokens_to_ids=lambda s:100+int(s[len('<img_ratio_'):-1]) if s.startswith('<img_ratio_') else 1
    t.setup_special_tokens()
    slicer=env['SliceHarness'](t.start_ratio_token_id,t.end_ratio_token_id+1,other_slices=t.ratio_token_other_slices)
    try:
        scores=slicer(None,torch.zeros(1,200));status={'output_width':scores.shape[-1]}
    except TypeError as e:status={'error_type':type(e).__name__}
    ratio_types[version]=status
check('base_extra_ratio_integer_hits_slice_TypeError',ratio_types['HunyuanImage-3.0']=={'error_type':'TypeError'})
check('instruct_extra_ratio_intervals_yield_37',ratio_types['HunyuanImage-3.0-Instruct']=={'output_width':37})
details['ratio_version_boundary']={'rows':ratio_types,'scope':'Pinned GitHub tokenizer + slicer, synthetic IDs. This identifies a specific code branch mismatch; it is not a run of the separately shipped Base HF auto_map code/checkpoint.'}
result={'passed':True,'checks':checks,'check_count':len(checks),'executed_source':executed,'details':details,'CPU_only':True,'neural_forwards':0,'autograd_calls':0,'optimizer_steps':0,'weights':0,'new_dependencies':0,'full_model_or_real_tokenizer_run':False}
with (D/'image30-packing-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(checks),'neural_forwards':0,'full_model_or_real_tokenizer_run':False})
