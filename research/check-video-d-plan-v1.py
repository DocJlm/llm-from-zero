"""Read-only consistency checks of authored D plans, not media/model execution."""
from pathlib import Path
from collections import Counter
from fractions import Fraction
from datetime import datetime,timezone
import hashlib
import json
import argparse
import re as regex

ROOT=Path(__file__).resolve().parents[1]
LAB=ROOT/'labs/107-video-time-evidence'


def identity(path):
    b=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(),bytes=len(b),sha256=hashlib.sha256(b).hexdigest())


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--out',default='research/video-d-plan-validation-v1.json')
    args=parser.parse_args()
    if not regex.fullmatch(r'research/video-d-plan-validation-v\d+\.json',args.out):parser.error('Use a versioned receipt in research/')
    destination=ROOT/args.out
    if destination.exists():parser.error('Preserve the prior receipt')
    materials=json.loads((LAB/'d-materials-v1.json').read_text(encoding='utf-8'))
    plan=json.loads((LAB/'d-plan-v1.json').read_text(encoding='utf-8'))
    checks=[]
    def check(name,condition,detail=None):
        checks.append(dict(name=name,passed=bool(condition),detail=detail))
        if not condition: raise ValueError(name)
    sources={s['source_id']:s for s in materials['short_sources']}
    views=materials['balanced_views'];jobs=plan['jobs'];by_job={x['id']:x for x in jobs}
    check('source_view_unique_counts',len(sources)==480 and len(views)==720 and len({v['view_id'] for v in views})==720)
    families=materials['family_splits']
    check('family_partitions_disjoint_complete',len(set(sum(families.values(),[])))==120 and sorted(sum(families.values(),[]))==list(range(120)))
    source_answers=Counter(); view_answers=Counter(); phase_answers=Counter(); reverse_answers=Counter()
    for sid,s in sources.items():
        frames=s['frames'];flash=[i for i,f in enumerate(frames) if f['lamp_on']];entry=[i for i,f in enumerate(frames) if f['card_state']=='slot']
        if len(frames)!=16 or len(flash)!=1 or not entry: raise ValueError(sid)
        if [int(f['pts_tick']) for f in frames]!=list(range(16)):raise ValueError(sid+' time')
        if any(f['duration_tick']!='1' for f in frames):raise ValueError(sid+' duration')
        label='A' if flash[0]<entry[0] else ('B' if flash[0]>entry[0] else 'C')
        if label!=s['oracle']['full_order']:raise ValueError(sid+' full oracle')
        if s['family_id'] not in families[s['split']]:raise ValueError(sid+' split')
        if s['oracle']['flash_interval']!=[str(Fraction(flash[0],4)),str(Fraction(flash[0]+1,4))]:raise ValueError(sid+' interval')
        if any(s[k] is not None for k in ['rendered_rgb_sha256','media_path','media_sha256']):raise ValueError(sid+' invented media')
        if s['generation_status']!='not_started':raise ValueError(sid+' state')
        source_answers[(s['split'],label)]+=1
        if 100<=s['family_id']<108:
            rev=list(reversed(frames));rf=next(i for i,f in enumerate(rev) if f['lamp_on']);re=next(i for i,f in enumerate(rev) if f['card_state']=='slot')
            reverse_answers['A' if rf<re else ('B' if rf>re else 'C')]+=1
    check('all_source_timelines_oracles_and_missing_media_valid',True,dict((str(k),v) for k,v in source_answers.items()))
    source_splits=Counter(s['split'] for s in sources.values())
    check('raw_source_split_counts',source_splits==Counter(train=320,validation=80,test=80),dict(source_splits))
    for s in sources.values():
        g=s['geometry'];cx,cy=g['slot_center'];cw,ch=g['card_wh'];sw,sh=g['slot_wh']
        if not (0<=cx-sw/2<cx+sw/2<=96 and 0<=cy-sh/2<cy+sh/2<=64 and cw<sw and ch<sh):raise ValueError('geometry bounds')
        if not (14+cw/2<cx-sw/2 and 82-cw/2>cx+sw/2):raise ValueError('outside states overlap slot')
    check('declared_geometry_in_bounds_and_states_distinct',True)
    for v in views:
        s=sources[v['source_id']];indices=v['indices'];selected=[s['frames'][i] for i in indices]
        if len(indices)!=8 or indices!=sorted(set(indices)) or min(indices)<0 or max(indices)>15:raise ValueError(v['view_id'])
        if (v['family_id'],v['split'])!=(s['family_id'],s['split']):raise ValueError(v['view_id']+' source family')
        f=[i for i,x in enumerate(selected) if x['lamp_on']];e=[i for i,x in enumerate(selected) if x['card_state']=='slot']
        observed='C' if not f or not e or f[0]==e[0] else ('A' if f[0]<e[0] else 'B')
        if observed!=v['oracle_answer'] or len(f)!=v['expected_visible_flash_frames']:raise ValueError(v['view_id']+' visibility')
        if v['actual_input_sha256'] is not None:raise ValueError(v['view_id']+' invented tensor')
        view_answers[(v['split'],observed)]+=1;phase_answers[(indices[0],observed)]+=1
    check('view_labels_derived_from_selected_states',True,dict((str(k),v) for k,v in view_answers.items()))
    check('balanced_each_split',all(view_answers[(split,label)]==n for split,n in [('train',160),('validation',40),('test',40)] for label in 'ABC'))
    check('both_observation_phases_have_all_classes',all(phase_answers[(p,label)]==120 for p in [0,1] for label in 'ABC'))
    check('reverse_is_recomputed_not_label_flipped',reverse_answers==Counter(B=27,C=5),dict(reverse_answers))
    for s in materials['long_sources']:
        original=sources[s['insert_short_source']]
        if original['family_id']!=s['family_id'] or s['split']!='test':raise ValueError('long split')
        if s['insert_start_tick']<0 or s['insert_start_tick']+16>s['frames']:raise ValueError('long extent')
        if s['frames']!=s['fps']*s['duration_seconds']:raise ValueError('long rate')
    check('long_sources_6_holdout_and_in_bounds',len(materials['long_sources'])==6)
    expected_groups={'D01':3,'D02':3,'D03':12,'D04':4,'D05':18,'D06':6,'D07':12,'D08':9,'D09':2,'D10':3,'D11':6,'D12':36}
    check('explicit_job_counts',dict(Counter(j['group'] for j in jobs))==expected_groups and len(by_job)==114,expected_groups)
    check('all_jobs_unexecuted',all(j['status']=='not_started' and j['actual_results'] is None for j in jobs) and plan['actual_results'] is None and materials['actual_results'] is None)
    check('known_model_references',all(j['model'] in plan['models'] for j in jobs))
    check('dependencies_exist',all(j.get('depends_on') is None or j['depends_on'] in by_job for j in jobs))
    for j in jobs:
        if 'recipe' not in j:continue
        r=plan['recipes'][j['recipe']]
        if j['group']=='D09':continue
        if j['local_microbatch']*j['world_size']*j['accumulation']!=r['global_batch']:raise ValueError(j['id']+' batch')
        if r['training_examples_per_epoch']//r['global_batch']!=r['updates_per_epoch']:raise ValueError(j['id']+' updates')
        if j['planned_updates']!=r['epochs']*r['updates_per_epoch']:raise ValueError(j['id']+' total steps')
    check('training_batch_and_update_counts',True)
    d03=[j for j in jobs if j['group']=='D03']
    check('D03_output_and_call_units',sum(j['request_slots'] for j in d03)==1440 and sum(j['expected_calls'] for j in d03)==900)
    check('D04_D06_output_slots',sum(j['request_slots'] for j in jobs if j['group']=='D04')==320 and sum(j['request_slots'] for j in jobs if j['group']=='D06')==192)
    check('D05_total_model_calls',sum(j['expected_model_calls'] for j in jobs if j['group']=='D05')==66)
    check('D10_tail_preserved',all(j['examples']==32+24 and j['tail_examples']==24 and j['planned_updates']==2 for j in jobs if j['group']=='D10'))
    qwen=plan['models']['qwen3vl_2b'];adapter=qwen['adapter'];config=json.loads((ROOT/'.references/multimodal-video/qwen3vl-contract-v1/model/config.json').read_text(encoding='utf-8'))['text_config']
    width=config['hidden_size'];q=config['num_attention_heads']*config['head_dim'];v=config['num_key_value_heads']*config['head_dim']
    params=config['num_hidden_layers']*adapter['rank']*(width+q+width+v)
    check('low_rank_trainable_count_from_config',params==1605632==adapter['declared_trainable_scalars'],params)
    check('low_rank_matrix_count',config['num_hidden_layers']*2*2==adapter['trainable_matrices']==112)
    metadata=json.loads((ROOT/'.references/multimodal-video/qwen3vl-contract-v1/model-metadata.json').read_text(encoding='utf-8'))
    w=next(x for x in metadata['siblings'] if x['rfilename']==qwen['weight']['filename'])
    check('weight_declared_identity_not_downloaded',qwen['weight']['declared_bytes']==w['size']==4255140312 and qwen['weight']['upstream_lfs_sha256']==w['lfs']['sha256'] and not qwen['weight']['local_weight_verified'])
    check('qwen_loss_shift_contract',adapter['model_labels_argument'] is None and adapter['logits_to_keep']==0 and adapter['use_cache_during_training'] is False)
    kv=2*config['num_hidden_layers']*config['num_key_value_heads']*config['head_dim']*2
    check('conditional_KV_budget',kv==114688 and Fraction(kv*32768,2**30)==Fraction(7,2) and Fraction(kv*32768*4,2**30)==14,dict(bytes_per_token=kv,batch1_GiB='7/2',batch4_GiB=14))
    vm=plan['models']['videomae_tiny'];T,H,W=vm['mask_grid'];masked=int(H*W*vm['mask_ratio'])*T
    check('VideoMAE_mask_and_target_counts',T*H*W==128 and masked==96==vm['masked_tokens'] and T*H*W-masked==32==vm['visible_tokens'] and 3*vm['tubelet_size']*vm['patch_size']**2==1536==vm['decoder_num_classes'])
    check('no_implicit_download_or_spending',plan['no_default_cloud_spending'] and plan['no_default_model_weight_download'] and not plan['old_experiments_rerun'])
    for item in json.loads((ROOT/'research/manifests/multimodal-video-d-resources-v1.json').read_text(encoding='utf-8'))['files']:
        got=identity(ROOT/item['path'])
        if (got['bytes'],got['sha256'])!=(item['bytes'],item['sha256']):raise ValueError('source changed')
    check('new_four_source_assets_unchanged',True)
    report={'scope':'Design consistency only, no pixels/media/model/optimizer/DDP execution','created_at':datetime.now(timezone.utc).isoformat(),
            'checks':checks,'passed':all(x['passed'] for x in checks),'checker':identity(Path(__file__)),'files':[identity(LAB/n) for n in ['D_SPEC_V1.md','author_d_plan_v1.py','d-materials-v1.json','d-plan-v1.json']],
            'new_source_manifest':identity(ROOT/'research/manifests/multimodal-video-d-resources-v1.json'),
            'all_actual_model_results_remain_null':True,'reverse_counterfactual_reference':dict(reverse_answers)}
    with destination.open('xb') as stream:stream.write((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'passed':report['passed'],'checks':len(checks),'sources':480,'views':720,'jobs':114,'reverse_labels':dict(reverse_answers),'model_executed':False}))


if __name__=='__main__':main()
