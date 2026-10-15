"""CPU random Qwen2-VL SFT/preference gradients using retained Lab102 input arrays."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import importlib.metadata
import json
from pathlib import Path
import shutil
import traceback

import numpy as np
import torch
import torch.nn.functional as F
import transformers
from transformers import Qwen2VLConfig,Qwen2VLForConditionalGeneration

from run import LAB,ROOT,identity,save
from training_math import per_token_logps,score,pair_loss,attach_zero


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()


def model_digest(model):
    h=hashlib.sha256()
    for name,value in model.state_dict().items():
        h.update(name.encode());h.update(str((tuple(value.shape),value.dtype)).encode());h.update(value.detach().cpu().contiguous().numpy().tobytes())
    return h.hexdigest()


def params(model):return [p for p in model.parameters() if p.requires_grad]


def gradient(model):
    ps=params(model)
    if any(p.grad is None for p in ps):raise ValueError('missing_trainable_gradient')
    result=torch.cat([p.grad.reshape(-1) for p in ps]).detach()
    if not torch.isfinite(result).all():raise ValueError('nonfinite_gradient')
    return result


def flat(model):return torch.cat([p.detach().reshape(-1) for p in params(model)])


def model_inputs(data,labels=False):
    names=['input_ids','attention_mask','position_ids']
    if len(data['pixel_values']):names+=['pixel_values','image_grid_thw']
    if labels:names+=['labels']
    return {k:torch.from_numpy(data[k]) for k in names}


def main():
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--out',required=True);args=parser.parse_args()
    out=(LAB/args.out).resolve()
    if not out.is_relative_to(LAB/'results') or out==LAB/'results' or out.exists():parser.error('--out must be a new Lab results directory')
    spec=json.loads((LAB/'tiny-spec-v1.json').read_text(encoding='utf-8'));prepared=LAB/spec['prepared']
    if sha(prepared/'report.json')!=spec['prepared_report_sha256'] or sha(prepared/'manifest.json')!=spec['prepared_manifest_sha256']:
        parser.error('prepared report or manifest identity changed')
    audit=json.loads((prepared/'report.json').read_text(encoding='utf-8'))
    if not audit['passed'] or not audit['full_matrix']:parser.error('prepared audit incomplete')
    manifest={r['path']:r for r in json.loads((prepared/'manifest.json').read_text(encoding='utf-8'))['files']}
    used={}
    def checked(path):
        actual=identity(path)
        if actual!=manifest[actual['path']]:raise ValueError('prepared file identity: '+actual['path'])
        used[actual['path']]=actual
        return path
    def read_json(path):return json.loads(checked(path).read_text(encoding='utf-8'))
    def arrays(path):
        with np.load(checked(path),allow_pickle=False) as z:return {k:z[k].copy() for k in z.files}
    environment=read_json(prepared/'environment.json')
    for name,version in environment['packages'].items():
        if importlib.metadata.version(name)!=version:raise ValueError('package changed: '+name)
    for entry in environment['source_checks']:
        if sha(Path(transformers.__file__).parent/entry['module'])!=entry['sha256']:raise ValueError('installed source changed: '+entry['module'])
    out.mkdir(parents=True);(out/'source-copy').mkdir()
    for name in ['check_tiny_model.py','training_math.py','tiny-spec-v1.json','run.py','audit.py']:shutil.copyfile(LAB/name,out/'source-copy'/name)
    report=dict(started_utc=datetime.now(timezone.utc).isoformat(),status='running',checks=[],pretrained_weights=False,
        cpu_random_model_forward=True,gpu=False,distributed_communication=False,free_generation=False,
        prepared_report=identity(prepared/'report.json'),prepared_manifest=identity(prepared/'manifest.json'),environment=environment)
    artifacts={}
    def check(name,ok,details):
        report['checks'].append(dict(id=name,passed=bool(ok),details=details));print(name,bool(ok),flush=True)
        if not ok:raise AssertionError(name)
    def retain_arrays(name,values):
        converted={k:(v.detach().cpu().numpy() if isinstance(v,torch.Tensor) else v) for k,v in values.items()}
        np.savez_compressed(out/(name+'.npz'),**converted)
    try:
        torch.set_num_threads(spec['threads']);torch.manual_seed(spec['seed']);tol=spec['tolerances']
        records=spec['sft']['ids'];solo={};preferences={};mapping={151643:0,151644:1,151645:2,151655:3,151652:4,151653:5,151656:6}
        for key in records:
            a=arrays(prepared/'solo'/key/'arrays.npz');a['labels']=a['labels_all_assistant'];solo[key]=a
        for pid in spec['preference']['ids']:
            if not next(x for x in audit['eligibility'] if x['id']==pid)['eligible_for_training']:raise ValueError('ineligible pair '+pid)
            preferences[pid]={}
            for branch in ['chosen','rejected']:
                a=arrays(prepared/'preferences'/pid/branch/'arrays.npz');a['labels']=a['labels_last_assistant'];preferences[pid][branch]=a
        all_data=list(solo.values())+[a for pair in preferences.values() for a in pair.values()]
        for token in sorted({int(t) for a in all_data for t in a['input_ids'].ravel()}):
            if token not in mapping:mapping[token]=len(mapping)
        if len(mapping)>spec['vocab_size']:raise ValueError('tiny vocabulary too small; never merge IDs')
        def remap(data):
            result={k:v.copy() for k,v in data.items()}
            for key in ['input_ids','labels']:
                result[key]=np.array([mapping[int(x)] if x!=-100 else -100 for x in data[key].ravel()],dtype=np.int64).reshape(data[key].shape)
            return result
        solo={k:remap(v) for k,v in solo.items()};preferences={k:{n:remap(a) for n,a in v.items()} for k,v in preferences.items()}
        batches={}
        for side in ['left','right']:
            folder=prepared/'batches'/('all_assistant-'+side+'-source');source=arrays(folder/'arrays.npz');trace=read_json(folder/'trace.json')
            indices=[next(i for i,r in enumerate(trace['rows']) if r['id']==key) for key in records]
            selected={k:source[k][indices] for k in ['input_ids','attention_mask','labels']};selected['position_ids']=source['position_ids'][:,indices,:]
            for key,interval in [('pixel_values','patch_interval'),('image_grid_thw','grid_interval')]:
                selected[key]=np.concatenate([source[key][slice(*trace['rows'][i][interval])] for i in indices],axis=0)
            batches[side]=remap(selected);retain_arrays('sft-input-'+side,batches[side])
        t=spec['text'];v=spec['vision']
        config=Qwen2VLConfig(text_config=dict(vocab_size=spec['vocab_size'],hidden_size=t['hidden_size'],intermediate_size=t['intermediate_size'],
            num_hidden_layers=t['layers'],num_attention_heads=t['attention_heads'],num_key_value_heads=t['kv_heads'],max_position_embeddings=2048,
            max_window_layers=1,use_cache=False,tie_word_embeddings=True,pad_token_id=0,bos_token_id=0,eos_token_id=2,
            rope_scaling=dict(rope_type='default',mrope_section=t['mrope_section'])),
            vision_config=dict(depth=v['depth'],embed_dim=v['embed_dim'],hidden_size=v['hidden_size'],mlp_ratio=v['mlp_ratio'],num_heads=v['heads'],
                in_channels=3,patch_size=v['patch_size'],spatial_patch_size=v['patch_size'],spatial_merge_size=v['merge_size'],temporal_patch_size=v['temporal_patch_size']),
            image_token_id=3,video_token_id=6,vision_start_token_id=4,vision_end_token_id=5,tie_word_embeddings=True)
        for c in [config,config.text_config,config.vision_config]:c._attn_implementation='eager'
        initial=Qwen2VLForConditionalGeneration(config).float().eval()
        for p in initial.parameters():p.requires_grad_(False)
        for p in initial.model.visual.merger.parameters():p.requires_grad_(True)
        names=[n for n,p in initial.named_parameters() if p.requires_grad]
        frozen={n:p.detach().clone() for n,p in initial.named_parameters() if not p.requires_grad}
        frozen_ok=lambda model:all(torch.equal(dict(model.named_parameters())[n].detach(),p) for n,p in frozen.items())
        check('S01_freeze_tying',bool(names) and all(n.startswith('model.visual.merger.') for n in names) and initial.lm_head.weight is initial.model.language_model.embed_tokens.weight,
              dict(trainable_names=names,trainable=sum(p.numel() for p in params(initial)),total=sum(p.numel() for p in initial.parameters()),unique_ids=len(mapping)))
        save(out/'config.json',config.to_dict());save(out/'token-map.json',{str(k):v for k,v in mapping.items()})
        model=copy.deepcopy(initial);right=batches['right'];inputs=model_inputs(right,True)
        output=model(**inputs,use_cache=False);count=int((inputs['labels'][:,1:]!=-100).sum())
        loss_sum=F.cross_entropy(output.logits[:,:-1].float().reshape(-1,spec['vocab_size']),inputs['labels'][:,1:].reshape(-1),ignore_index=-100,reduction='sum')
        check('S02_shifted_loss',count==spec['sft']['total_targets'] and torch.allclose(output.loss,loss_sum/count,atol=tol['loss_atol'],rtol=1e-6),
              dict(targets=count,model_loss=float(output.loss.detach()),manual_sum=float(loss_sum.detach())))
        with torch.no_grad():left=model(**model_inputs(batches['left']),use_cache=False).logits
        padding_errors=[];solo_errors=[]
        for row,key in enumerate(records):
            valid=output.logits[row,torch.from_numpy(right['attention_mask'][row]).bool()]
            lv=left[row,torch.from_numpy(batches['left']['attention_mask'][row]).bool()]
            padding_errors.append(float((valid-lv).abs().max().detach()))
            with torch.no_grad():sv=model(**model_inputs(solo[key]),use_cache=False).logits[0]
            solo_errors.append(float((valid-sv).abs().max().detach()));artifacts['solo_logits_'+key]=sv
        check('S03_left_right_logits',max(padding_errors)<=tol['logit_atol'],padding_errors)
        check('S04_solo_batch_logits',max(solo_errors)<=tol['logit_atol'],dict(ids=records,max_errors=solo_errors))
        output.loss.backward();full_gradient=gradient(model).clone()
        check('S05_visual_gradient',float(full_gradient.norm())>0 and all(p.grad is None for p in model.parameters() if not p.requires_grad),
              dict(norm=float(full_gradient.norm()),frozen_gradient_count=sum(p.grad is not None for p in model.parameters() if not p.requires_grad)))
        text_model=copy.deepcopy(initial);text_output=text_model(**model_inputs(solo['T01-R1'],True),use_cache=False)
        no_path=not text_output.loss.requires_grad
        attach_zero(text_output.loss,params(text_model)).backward();text_gradient=gradient(text_model)
        check('S06_text_only_zero_gradient',no_path and torch.count_nonzero(text_gradient)==0,
              dict(loss_requires_grad_before_bridge=not no_path,gradient_norm=float(text_gradient.norm()),targets=6,scope='Local zero bridge, not a DDP communication test'))
        accum=copy.deepcopy(initial);rank_models=[copy.deepcopy(initial) for _ in spec['sft']['rank_groups']];row_losses=[]
        for row,key in enumerate(records):
            x=accum(**model_inputs(solo[key],True),use_cache=False);n=int(np.sum(solo[key]['labels'][:,1:]!=-100))
            attach_zero(x.loss*n/count,params(accum)).backward();row_losses.append(dict(id=key,targets=n,mean=float(x.loss.detach())))
            rank=next(i for i,g in enumerate(spec['sft']['rank_groups']) if row in g);rm=rank_models[rank]
            z=rm(**model_inputs(solo[key],True),use_cache=False)
            attach_zero(len(rank_models)*z.loss*n/count,params(rm)).backward()
        ag=gradient(accum);rg=torch.stack([gradient(m) for m in rank_models]).mean(0)
        check('S07_target_weighted_accumulation',torch.allclose(ag,full_gradient,atol=tol['gradient_atol'],rtol=tol['gradient_rtol']),
              dict(max_error=float((ag-full_gradient).abs().max()),rows=row_losses,total_targets=count))
        check('S08_sequential_rank_average',torch.allclose(rg,full_gradient,atol=tol['gradient_atol'],rtol=tol['gradient_rtol']),
              dict(max_error=float((rg-full_gradient).abs().max()),rank_target_counts=[6,35],rank0_norm=float(gradient(rank_models[0]).norm()),world_size=2,communication=False))
        lr=spec['sft']['learning_rate'];before=flat(model).clone();optimizer=torch.optim.SGD(params(model),lr=lr,momentum=spec['sft']['momentum'])
        optimizer.step();after=flat(model).clone()
        check('S09_sgd_update',torch.any(before!=after) and frozen_ok(model) and torch.allclose(after,before-lr*full_gradient,atol=tol['sgd_atol'],rtol=tol['sgd_rtol']),
              dict(max_change=float((after-before).abs().max()),momentum=spec['sft']['momentum'],step=1,frozen_unchanged=frozen_ok(model)))
        checkpoint=dict(model=model.state_dict(),optimizer=optimizer.state_dict(),rng=torch.get_rng_state(),cursor=1,token_map=mapping,spec_sha256=sha(LAB/'tiny-spec-v1.json'))
        torch.save(checkpoint,out/'tiny-step1.pt')
        random_next=torch.rand(4)
        def next_step(m,opt):
            opt.zero_grad(set_to_none=True);z=m(**model_inputs(right,True),use_cache=False);z.loss.backward();g=gradient(m).clone();opt.step()
            return float(z.loss.detach()),g,flat(m).clone()
        continued=next_step(model,optimizer)
        restored=copy.deepcopy(initial);state=torch.load(out/'tiny-step1.pt',map_location='cpu',weights_only=True)
        restored.load_state_dict(state['model']);restored_opt=torch.optim.SGD(params(restored),lr=lr,momentum=spec['sft']['momentum']);restored_opt.load_state_dict(state['optimizer'])
        torch.set_rng_state(state['rng']);restored_random=torch.rand(4);replayed=next_step(restored,restored_opt)
        momentum_equal=all(torch.equal(a['momentum_buffer'],b['momentum_buffer']) for a,b in zip(optimizer.state.values(),restored_opt.state.values()))
        check('S10_checkpoint_next_step',state['cursor']==1 and torch.equal(random_next,restored_random) and continued[0]==replayed[0] and torch.equal(continued[1],replayed[1]) and torch.equal(continued[2],replayed[2]) and momentum_equal and frozen_ok(restored),
              dict(next_loss=continued[0],gradient_max_error=float((continued[1]-replayed[1]).abs().max()),parameter_max_error=float((continued[2]-replayed[2]).abs().max()),momentum_equal=momentum_equal,rng_equal=torch.equal(random_next,restored_random),next_cursor=2))
        artifacts.update(right_logits=output.logits,left_logits=left,sft_gradient=full_gradient,accum_gradient=ag,rank_average_gradient=rg,
            text_gradient=text_gradient,before=before,after=after,step2=continued[2],restored_step2=replayed[2])
        retain_arrays('sft-actual',artifacts)
        a=spec['arithmetic'];lp=torch.tensor([a['logps']],dtype=torch.float64,requires_grad=True);labels=torch.tensor([[-100,1,2]]);weights=torch.tensor([[0,*a['weights']]],dtype=torch.float64)
        sums={mode:score(lp,labels,weights,mode) for mode in spec['preference']['score_modes']};sums['weighted_mean'].sum().backward()
        check('A01_score_arithmetic_gradient',float(sums['sequence_sum'].detach()[0])==a['sequence_sum'] and float(sums['target_mean'].detach()[0])==a['target_mean'] and float(sums['weighted_mean'].detach()[0])==a['weighted_mean_numerator']/a['weighted_mean_denominator'] and torch.allclose(lp.grad,torch.tensor([a['weighted_gradient']],dtype=torch.float64),atol=1e-15,rtol=1e-15),
              dict(kind='authored arithmetic',scores={k:float(v.detach()[0]) for k,v in sums.items()},weighted_gradient=lp.grad.tolist()))
        reference=copy.deepcopy(initial)
        for p in reference.parameters():p.requires_grad_(False)
        reference_hash=model_digest(reference);torch.save(reference.state_dict(),out/'random-reference.pt');ref={};ref_details={}
        for pid,branches in preferences.items():
            ref[pid]={};ref_details[pid]={}
            for name,data in branches.items():
                with torch.no_grad():logits=reference(**model_inputs(data),use_cache=False).logits;logps=per_token_logps(logits,torch.from_numpy(data['labels']))
                ref[pid][name]=logps.detach();targets=int(np.sum(data['labels'][:,1:]!=-100))
                # These arrays come from the tiny model, not the encoding audit's constant fixtures.
                retain_arrays('reference-'+pid+'-'+name,dict(logits=logits,logps=logps,labels=data['labels'],input_ids=data['input_ids'],weights=data['preference_weights']))
                manual=-F.cross_entropy(logits[:,:-1].float().reshape(-1,spec['vocab_size']),torch.from_numpy(data['labels'][:,1:].reshape(-1)),ignore_index=-100,reduction='sum')
                if not torch.allclose(logps.sum(),manual,atol=tol['loss_atol'],rtol=1e-6):raise ValueError('reference shift mismatch')
                ref_details[pid][name]=dict(targets=targets,weight_sum=float(data['preference_weights'].sum()),logp_sum=float(logps.sum()),requires_grad=logps.requires_grad)
        check('P00_actual_reference',all(not v.requires_grad for pair in ref.values() for v in pair.values()) and all(p.grad is None for p in reference.parameters()),
              dict(state_sha256=reference_hash,checkpoint=identity(out/'random-reference.pt'),branches=ref_details,actual_random_forward=True,pretrained=False))
        def compute_pair(policy,pid,mode):
            scores={};ref_scores={}
            for branch,data in preferences[pid].items():
                logits=policy(**model_inputs(data),use_cache=False).logits;labels=torch.from_numpy(data['labels']);weights=torch.from_numpy(data['preference_weights'])
                scores[branch]=score(per_token_logps(logits,labels),labels,weights,mode)
                ref_scores[branch]=score(ref[pid][branch],labels,weights,mode)
            losses,margins=pair_loss(scores['chosen'],scores['rejected'],ref_scores['chosen'],ref_scores['rejected'],spec['preference']['beta'])
            return losses.sum(),dict(id=pid,margin=float(margins.detach()[0]),loss=float(losses.detach()[0]),policy={k:float(v.detach()[0]) for k,v in scores.items()},reference={k:float(v[0]) for k,v in ref_scores.items()})
        for index,mode in enumerate(spec['preference']['score_modes']):
            policy=copy.deepcopy(initial);losses=[];details=[]
            for pid in spec['preference']['ids']:
                loss,detail=compute_pair(policy,pid,mode);losses.append(loss);details.append(detail)
            global_loss=torch.stack(losses).mean();global_loss.backward();pg=gradient(policy).clone()
            check('P0'+str(index+1)+'_initial_'+mode,all(abs(d['margin'])<tol['loss_atol'] for d in details) and abs(float(global_loss.detach())-np.log(2))<tol['loss_atol'] and float(pg.norm())>0,
                  dict(mean_loss=float(global_loss.detach()),gradient_norm=float(pg.norm()),pairs=details))
            rank_grad=[]
            for group in spec['preference']['rank_groups']:
                rank=copy.deepcopy(initial)
                for pid in group:
                    loss,_=compute_pair(rank,pid,mode);(2*loss/len(spec['preference']['ids'])).backward()
                rank_grad.append(gradient(rank).clone())
            average=torch.stack(rank_grad).mean(0)
            check('P0'+str(index+4)+'_rank_'+mode,torch.allclose(average,pg,atol=tol['gradient_atol'],rtol=tol['gradient_rtol']),
                  dict(max_error=float((average-pg).abs().max()),pair_counts=[1,3],global_pair_denominator=4,communication=False))
            old=flat(policy).clone();opt=torch.optim.SGD(params(policy),lr=spec['preference']['learning_rate']);opt.step();new=flat(policy).clone()
            after_details=[]
            with torch.no_grad():
                for pid in spec['preference']['ids']:_,detail=compute_pair(policy,pid,mode);after_details.append(detail)
            check('P0'+str(index+7)+'_update_'+mode,torch.any(old!=new) and torch.allclose(new,old-spec['preference']['learning_rate']*pg,atol=tol['sgd_atol'],rtol=tol['sgd_rtol']) and frozen_ok(policy) and model_digest(reference)==reference_hash,
                  dict(max_change=float((new-old).abs().max()),reference_unchanged=True,after_pairs=after_details,semantic_quality_claim=False))
            retain_arrays('preference-'+mode,dict(gradient=pg,sequential_average_gradient=average,before=old,after=new))
        errors=[]
        def reject(name,action,expected):
            try:action();errors.append(dict(name=name,passed=False,actual='accepted'))
            except ValueError as error:errors.append(dict(name=name,passed=str(error)==expected,actual=str(error)))
        scalar=torch.tensor([0.]);reject('zero beta',lambda:pair_loss(scalar,scalar,scalar,scalar,0),'invalid_beta')
        reject('nonfinite score',lambda:pair_loss(torch.tensor([float('nan')]),scalar,scalar,scalar,0.5),'nonfinite_score')
        reject('reference gradient',lambda:pair_loss(scalar,scalar,scalar.clone().requires_grad_(),scalar,0.5),'reference_has_gradient')
        reject('zero targets',lambda:score(torch.zeros(1,2),torch.full((1,3),-100),torch.zeros(1,3),'sequence_sum'),'zero_target')
        reject('zero weight',lambda:score(torch.zeros(1,2),torch.tensor([[-100,1,2]]),torch.zeros(1,3),'weighted_mean'),'invalid_weight')
        check('P10_invalid_scores',all(x['passed'] for x in errors),errors)
        actual_names=[c['id'] for c in report['checks']]
        if sorted(actual_names)!=sorted(spec['checks']):raise ValueError('check coverage mismatch')
        report.update(status='passed',seed=spec['seed'],parameters=sum(p.numel() for p in initial.parameters()),trainable_parameters=sum(p.numel() for p in params(initial)),
                      input_scope=dict(sft_ids=records,preference_ids=spec['preference']['ids']),token_map_size=len(mapping),scope=spec['scope'])
    except Exception as error:
        report['status']='failed';report['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc());print(traceback.format_exc(),flush=True)
    report['finished_utc']=datetime.now(timezone.utc).isoformat();report['prepared_files_read']=list(used.values())
    save(out/'report.json',report);save(out/'manifest.json',dict(files=[identity(p) for p in sorted(out.rglob('*')) if p.is_file()],excludes_self=True))
    print(json.dumps(dict(status=report['status'],checks=len(report['checks']),failure=report.get('failure')),ensure_ascii=False),flush=True)
    return 0 if report['status']=='passed' else 1


if __name__=='__main__':raise SystemExit(main())
