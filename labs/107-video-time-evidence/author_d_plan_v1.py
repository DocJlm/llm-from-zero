"""Author explicit experiment registrations; does not render media or run models."""
from pathlib import Path
from fractions import Fraction
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
LAB=Path(__file__).resolve().parent


def save(name,value):
    with (LAB/name).open('xb') as stream:
        stream.write((json.dumps(value,ensure_ascii=False,indent=2)+'\n').encode())


def main():
    names=['d-materials-v1.json','d-plan-v1.json']
    if any((LAB/n).exists() for n in names): raise SystemExit('Preserve previous design registration')
    materials={'schema_version':1,'scope':'Authored design only; no new pixels, media, weights or model outputs generated',
               'actual_results':None,'fps':4,'frames_per_short_source':16,'canvas_wh':[96,64],
               'family_splits':{'train':list(range(80)),'validation':list(range(80,100)),'test':list(range(100,120))},
               'questions':{
                 'order':'仅根据提供的画面，绿灯第一次亮起是在蓝卡第一次出现在方框内之前还是之后？只输出一个大写字母：A表示之前，B表示之后，C表示画面证据不足。不要依照说明文字猜测未出现的画面。',
                 'evidence':'只根据画面判断绿灯第一次亮起与蓝卡第一次出现在方框内的先后。输出JSON，字段answer只能为A、B、C；time_texts是原样引用的输入时间标记列表。没有支持的画面时answer为C，列表为空。不要编造精确事件边界。',
                 'relevance':'这段画面是否包含蓝卡接近或位于方框内、或者绿灯亮起的可见状态？只输出A表示包含，B表示不包含。'},
               'short_sources':[],'balanced_views':[],'long_sources':[]}
    for family in range(120):
        split='train' if family<80 else 'validation' if family<100 else 'test'
        geometry={'slot_center':[44+2*(family%5),36+2*((family//5)%4)],'slot_wh':[24,18],
                  'card_wh':[8+2*(family%3),6+2*((family//3)%3)],'lamp_center':[76,12],
                  'lamp_radius':3+(family%2),'background_rgb':[15+3*(family%7),18+2*((family//7)%5),22+family%11],
                  'card_rgb':[30+5*(family%4),90+5*((family//4)%4),210],
                  'lamp_on_rgb':[20,230,60],'lamp_off_rgb':[10,40,20],'outline_rgb':[180,180,180]}
        for phase in [0,1]:
            ids=[]
            for order in [0,1]:
                source_id=f'V{4*family+2*phase+order:04d}'
                flash=(2+2*(family%3)+phase) if order==0 else (10+2*((family//3)%2)+phase)
                frames=[{'frame_id':f'{source_id}-F{i:02d}','pts_tick':str(i),'duration_tick':'1',
                         'card_state':'left' if i<8 else ('slot' if i<14 else 'right'),'lamp_on':i==flash} for i in range(16)]
                source={'source_id':source_id,'family_id':family,'split':split,'phase':phase,'geometry':geometry,
                        'time_base':[1,4],'origin_tick':'0','end_tick':'16','frames':frames,
                        'oracle':{'full_order':'A' if order==0 else 'B','entry_seconds':'2',
                                  'flash_interval':[str(Fraction(flash,4)),str(Fraction(flash+1,4))]},
                        'rendered_rgb_sha256':None,'media_path':None,'media_sha256':None,'generation_status':'not_started'}
                materials['short_sources'].append(source);ids.append(source_id)
                materials['balanced_views'].append({'view_id':f'G{family:03d}-P{phase}-O{order}',
                    'source_id':source_id,'family_id':family,'split':split,'indices':list(range(phase,16,2)),
                    'selection_policy':'phase_visible_8','oracle_answer':'A' if order==0 else 'B',
                    'expected_visible_flash_frames':1,'actual_input_sha256':None})
            hidden_order=(family+phase)%2
            materials['balanced_views'].append({'view_id':f'G{family:03d}-P{phase}-U',
                'source_id':ids[hidden_order],'family_id':family,'split':split,'indices':list(range(1-phase,16,2)),
                'selection_policy':'opposite_phase_8','oracle_answer':'C','expected_visible_flash_frames':0,'actual_input_sha256':None})
    for i,(family,anchor) in enumerate(zip(range(100,106),[8,8,232,232,456,456])):
        # Place one complete 16-frame short scene in a 480-frame neutral background.
        source_id=f'V{4*family+2*(i%2)+(i%2):04d}'
        materials['long_sources'].append({'source_id':f'L{i:02d}','family_id':family,'split':'test',
            'frames':480,'fps':4,'duration_seconds':120,'insert_short_source':source_id,'insert_start_tick':anchor,
            'outside_scene':'background and dark lamp, no card, no answer text',
            'source_mapping':'short frame i maps to long frame insert_start_tick+i',
            'rendered_rgb_sha256':None,'media_path':None,'media_sha256':None,'generation_status':'not_started'})
    model_metadata=json.loads((ROOT/'.references/multimodal-video/qwen3vl-contract-v1/model-metadata.json').read_text(encoding='utf-8'))
    weight=next(x for x in model_metadata['siblings'] if x['rfilename']=='model.safetensors')
    models={
      'qwen3vl_2b':{'model_id':'Qwen/Qwen3-VL-2B-Instruct','revision':'89644892e4d85e24eaac8bacfd4f463576704203',
        'transformers':'4.57.3','transformers_commit':'47b0e478f324b54f177ea7998a0791870fdd0324',
        'weight':{'filename':weight['rfilename'],'declared_bytes':weight['size'],'upstream_lfs_sha256':weight['lfs']['sha256'],'local_weight_verified':False},
        'license':'model-card/API declares apache-2.0; no standalone model LICENSE file in pinned repository',
        'inference':{'do_sample':False,'num_beams':1,'max_new_tokens':8,'repetition_penalty':1.,'use_cache':True,'attention_implementation':'eager',
                     'generation_eos_token_ids':[151645,151643],'pad_token_id':151643,'sampling_only_parameters':None,
                     'max_total_input_tokens':32768,'overflow':'reject_without_truncation'},
        'processor':{'do_sample_frames':False,'do_resize':False,'do_rescale':True,'do_normalize':True,'input_rgb_range':[0,255],
                     'mean':[0.5,0.5,0.5],'std':[0.5,0.5,0.5],'patch':16,'temporal_patch':2,'spatial_merge':2,
                     'save_returned_metadata':True,'require_original_frame_indices_and_fps':True,'padding_side_for_batched_generation':'left'},
        'adapter':{'target_path':'model.language_model.layers.{0..27}.self_attn.{q_proj,v_proj}',
                   'rank':8,'alpha':16,'dropout':0.,'bias':False,'A_init':'kaiming_uniform','B_init':'zero',
                   'base_all_frozen':True,'trainable_matrices':112,'declared_trainable_scalars':1605632,
                   'quantization':None,'vision_frozen':True,'base_dtype':'bfloat16 GPU or float32 numerical reference',
                   'optimizer_parameters_dtype':'float32','loss':'external shifted causal CE sum over answer and im_end only',
                   'model_labels_argument':None,'logits_to_keep':0,'use_cache_during_training':False}},
      'timesformer_tiny':{'upstream_commit':'a5ef29a7b7264baff199a30b3306ac27de901133','class':'VisionTransformer',
        'pretrained':False,'img_size':64,'patch_size':8,'in_chans':3,'num_frames':8,'num_classes':3,'embed_dim':64,'depth':2,
        'num_heads':4,'mlp_ratio':2.,'qkv_bias':True,'norm':'LayerNorm eps1e-6','attention_type':'divided_space_time',
        'all_dropout_rates':0.,'input_policy':'pad96x64 to96x96 then bilinear resize64x64 antialias; RGB/255 then (x-.5)/.5',
        'initialization':'original constructor, including all temporal_fc zero; no C3 Identity/zero override'},
      'videomae_tiny':{'upstream_commit':'14ef8d856287c94ef1f985fe30f958eb4ec2c55d','class':'PretrainVisionTransformer',
        'pretrained':False,'img_size':64,'patch_size':16,'tubelet_size':2,'num_input_frames':16,
        'encoder_embed_dim':96,'encoder_depth':2,'encoder_num_heads':4,'decoder_embed_dim':48,'decoder_depth':1,'decoder_num_heads':4,
        'decoder_num_classes':1536,'mlp_ratio':2.,'qkv_bias':True,'norm':'LayerNorm eps1e-6','all_dropout_rates':0.,
        'mask_ratio':0.75,'mask_grid':[8,4,4],'masked_tokens':96,'visible_tokens':32,
        'input_policy':'same square pad/resize as tiny classifier, then ImageNet normalization',
        'target_policy':'original RGB [0,1], per block per channel unbiased variance, sqrt(var)+1e-6; masked-only scalar mean',
        'classifier':'same pretrained encoder with all-false mask, mean all128 token outputs, new Linear96to3; decoder discarded',
        'classification_view':'repeat each of the8 selected observations twice to16; preserve duplicate source IDs and times',
        'transfer':'reuse encoder object/state exactly; no remap to a differently normalized finetune class'}
    }
    hardware=[('cpu',1),('cuda',1),('cuda',2),('cuda',4)]
    recipes={
      'timesformer':{'epochs':30,'lr':0.0003,'optimizer':'AdamW','betas':[0.9,0.999],'eps':1e-8,'weight_decay':0.01,
        'decay_policy':'ndim>=2 except explicit position/CLS tables; biases and normalization no decay',
        'gradient_clip_norm':1.,'schedule':'constant','global_microbatch':8,'global_batch':32,'accumulation':4,
        'training_examples_per_epoch':480,'updates_per_epoch':15,'precision':'float32 baseline; no TF32','checkpoint_selection':'best validation macro-F1, ties earliest epoch'},
      'qwen_lora':{'epochs':3,'lr':0.0001,'optimizer':'AdamW','betas':[0.9,0.999],'eps':1e-8,'weight_decay':0.,
        'gradient_clip_norm':1.,'schedule':'constant','global_batch':8,'local_microbatch':1,'training_examples_per_epoch':480,
        'updates_per_epoch':60,'precision':'bf16 base/autocast with fp32 adapter and optimizer; separate fp32 reference',
        'checkpoint_selection':'best validation full-denominator accuracy, ties earliest epoch'},
      'videomae_pretrain':{'epochs':20,'lr':0.0003,'optimizer':'AdamW','betas':[0.9,0.999],'eps':1e-8,'weight_decay':0.01,
        'decay_policy':'ndim>=2 except mask/position tables; biases and normalization no decay','global_microbatch':4,'global_batch':16,
        'accumulation':4,'training_examples_per_epoch':320,'updates_per_epoch':20,'gradient_clip_norm':1.,'schedule':'constant',
        'checkpoint_selection':'fixed final epoch20','mask_seed_rule':'first8 hex of SHA256(seed|epoch|source_id); validation epoch always0'},
      'videomae_classifier':{'epochs':30,'lr':0.0003,'optimizer':'AdamW','betas':[0.9,0.999],'eps':1e-8,'weight_decay':0.01,
        'decay_policy':'ndim>=2 except position tables; biases and normalization no decay','global_microbatch':4,'global_batch':16,
        'accumulation':4,'training_examples_per_epoch':480,'updates_per_epoch':30,'gradient_clip_norm':1.,'schedule':'constant',
        'checkpoint_selection':'best validation macro-F1, ties earliest epoch','train_encoder':True},
    }
    jobs=[]
    def job(group,suffix,**kwargs):
        jobs.append(dict(id=f'{group}-{suffix}',group=group,status='not_started',actual_results=None,**kwargs))
    for model in models:job('D01',model,kind='asset_environment_gate',model=model)
    for policy in ['all13','uniform_midpoint8','uniform_midpoint4']:
        job('D02',policy,kind='single_request',model='qwen3vl_2b',source='existing_B01',sampling=policy,device='cpu',threads=1,dtype='float32')
    for resolution in [[96,64],[192,128]]:
        for batch in [1,4]:
            for repeat in range(3):
                job('D03',f'{resolution[0]}x{resolution[1]}-b{batch}-r{repeat}',kind='batch_inference',model='qwen3vl_2b',
                    view_set='balanced_test120',resolution_wh=resolution,batch=batch,repeat=repeat,request_slots=120,expected_calls=120//batch,device='cuda',dtype='bfloat16')
    for policy in ['all16','even8','odd8','midpoint4']:
        job('D04',policy,kind='sampling_ablation',model='qwen3vl_2b',source_set='all_test_short_sources80',sampling=policy,request_slots=80)
    for source in materials['long_sources']:
        for policy in ['uniform64','eight_chunks_x8','coarse16_refine48']:
            job('D05',source['source_id']+'-'+policy,kind='long_video',source=source['source_id'],model='qwen3vl_2b',sampling=policy,
                total_visual_observation_slots=64,expected_model_calls=9 if policy=='coarse16_refine48' else 1)
    for condition in ['video_only','reverse_retimed','duplicate_flash','caption_true','caption_false','text_only_false_caption']:
        job('D06',condition,kind='paired_evidence_control',model='qwen3vl_2b',families=list(range(100,108)),source_count=32,request_slots=32,condition=condition)
    for device,world in hardware:
        for seed in [17,29,43]:
            job('D07',f'{device}-w{world}-s{seed}',kind='training',model='timesformer_tiny',recipe='timesformer',device=device,world_size=world,seed=seed,
                local_microbatch=8//world,accumulation=4,planned_updates=450)
    for world in [1,2,4]:
        for seed in [17,29,43]:
            job('D08',f'w{world}-s{seed}',kind='training',model='qwen3vl_2b',recipe='qwen_lora',device='cuda',world_size=world,seed=seed,
                local_microbatch=1,accumulation=8//world,planned_updates=180)
    for world in [2,4]:
        job('D09',f'w{world}',kind='fsdp2_equivalence_memory',model='qwen3vl_2b',recipe='qwen_lora',device='cuda',world_size=world,seed=17,
            epochs_override=1,planned_updates=60,reference_job='D08-w1-s17')
    for world in [1,2,4]:
        job('D10',f'w{world}',kind='resume_tail_equivalence',model='timesformer_tiny',device='cuda',world_size=world,seed=17,
            examples=56,global_microbatch=8,global_batch=32,accumulation=4,save_after_update=1,planned_updates=2,tail_examples=24)
    for source in ['L02','L03']:
        for stop in [15,60,120]:
            job('D11',f'{source}-t{stop}',kind='online_prefix',model='qwen3vl_2b',source=source,available_before_seconds=stop,
                sampling='uniform_min64_available_even',past_model_cache_reused=False)
    for device,world in hardware:
        for seed in [17,29,43]:
            prefix=f'{device}-w{world}-s{seed}'
            for stage,recipe,updates in [('pretrain','videomae_pretrain',400),('transfer','videomae_classifier',900),('scratch','videomae_classifier',900)]:
                job('D12',prefix+'-'+stage,kind='training',model='videomae_tiny',recipe=recipe,stage=stage,device=device,world_size=world,seed=seed,
                    local_microbatch=4//world,accumulation=4,planned_updates=updates,
                    depends_on=f'D12-{prefix}-pretrain' if stage=='transfer' else None)
    plan={'schema_version':1,'scope':'Design registration only; no backend launch command is executed','actual_results':None,
          'models':models,'recipes':recipes,'jobs':jobs,
          'units':'Jobs, request output slots, model calls and optimizer updates are separate; never sum as one inference count',
          'result_fields':['attempt_id','job_id','request_id','status','stage','source_asset_sha256','selected_frame_ids','selected_source_times',
                           'pixel_sha256','actual_processor_config','video_grid_thw','input_ids_sha256','input_length','visual_tokens','raw_output_ids',
                           'raw_output_text','stop_reason','parsed_answer','parser_version','error','timings','memory','oracle_coverage','metrics'],
          'result_statuses':['not_started','ineligible','running','succeeded','failed','cancelled'],
          'no_default_cloud_spending':True,'no_default_model_weight_download':True,'old_experiments_rerun':False}
    save(names[0],materials);save(names[1],plan)
    counts={g:sum(x['group']==g for x in jobs) for g in sorted({j['group'] for j in jobs})}
    print(json.dumps({'short_sources':len(materials['short_sources']),'balanced_views':len(materials['balanced_views']),'long_sources':len(materials['long_sources']),
                      'jobs':len(jobs),'groups':counts,'model_or_media_executed':False}))


if __name__=='__main__':main()
