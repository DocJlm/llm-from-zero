"""Actual tiny random Qwen2-VL forward/backward; never loads pretrained weights."""
import argparse
import copy
from datetime import datetime,timezone
import hashlib
import json
from pathlib import Path
import shutil
import traceback

import numpy as np
import torch
import torch.nn.functional as F
from transformers import Qwen2VLConfig,Qwen2VLForConditionalGeneration

LAB=Path(__file__).resolve().parent


def load_npz(path):
    with np.load(path,allow_pickle=False) as data:return {k:data[k].copy() for k in data.files}


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--prepared',default='results/model-inputs-v1')
    parser.add_argument('--output',required=True);args=parser.parse_args()
    prepared=(LAB/args.prepared).resolve();output=(LAB/args.output).resolve()
    if not output.is_relative_to(LAB/'results') or output==LAB/'results':parser.error('Output must be under lab results/.')
    if output.exists():parser.error('Output exists.')
    prepared_report=json.loads((prepared/'report.json').read_text(encoding='utf-8'))
    if prepared_report['status']!='passed':parser.error('Prepared input run did not pass.')
    output.mkdir(parents=True);shutil.copyfile(__file__,output/'source-copy.py')
    checks=[];report=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='running',checks=checks,
        pretrained_weights=False,gpu_used=False,distributed_communication=False,model_generation=False)
    def check(name,condition,detail):
        checks.append(dict(name=name,passed=bool(condition),detail=detail));assert condition,name
    try:
        torch.set_num_threads(1);torch.manual_seed(20261015)
        stem='p50176-single_vs_history-'
        right=load_npz(prepared/'batches'/(stem+'training_all.npz'))
        left=load_npz(prepared/'batches'/(stem+'training_left_check.npz'))
        boundaries=json.loads((prepared/'batches'/(stem+'training_all.json')).read_text(encoding='utf-8'))['samples']
        token_map={151643:0,151644:1,151645:2,151655:3,151652:4,151653:5,151656:6}
        for value in sorted(set(right['input_ids'].ravel().tolist())):
            if value not in token_map:token_map[value]=len(token_map)
        assert max(token_map.values())<256
        def remap(values):
            return np.array([token_map[int(x)] if x!=-100 else -100 for x in values.ravel()],dtype=np.int64).reshape(values.shape)
        for data in [right,left]:
            data['input_ids']=remap(data['input_ids']);data['labels']=remap(data['labels'])
        config=Qwen2VLConfig(text_config=dict(vocab_size=256,hidden_size=16,intermediate_size=32,
            num_hidden_layers=1,num_attention_heads=2,num_key_value_heads=1,max_position_embeddings=2048,
            max_window_layers=1,use_cache=False,tie_word_embeddings=True,pad_token_id=0,bos_token_id=0,eos_token_id=2,
            rope_scaling=dict(rope_type='default',mrope_section=[1,1,2])),
            vision_config=dict(depth=1,embed_dim=8,hidden_size=16,mlp_ratio=2,num_heads=2,
                in_channels=3,patch_size=14,spatial_patch_size=14,spatial_merge_size=2,temporal_patch_size=2),
            image_token_id=3,video_token_id=6,vision_start_token_id=4,vision_end_token_id=5,
            tie_word_embeddings=True)
        config._attn_implementation='eager';config.text_config._attn_implementation='eager';config.vision_config._attn_implementation='eager'
        model=Qwen2VLForConditionalGeneration(config).float().eval()
        for p in model.parameters():p.requires_grad_(False)
        for p in model.model.visual.merger.parameters():p.requires_grad_(True)
        model.model.visual.merger.train()
        initial=copy.deepcopy(model)
        trainable=[(n,p) for n,p in model.named_parameters() if p.requires_grad]
        frozen_before={n:p.detach().clone() for n,p in model.named_parameters() if not p.requires_grad}
        check('only_merger_trainable',all(n.startswith('model.visual.merger.') for n,p in trainable) and bool(trainable),
            dict(names=[n for n,p in trainable],trainable_parameters=sum(p.numel() for n,p in trainable)))
        check('tied_embedding_head',model.lm_head.weight is model.model.language_model.embed_tokens.weight,
              'Random tiny config preserves tying; this is not pretrained weight inspection.')
        def tensors(data,with_labels=True):
            names=['input_ids','attention_mask','pixel_values','image_grid_thw','position_ids']
            if with_labels:names.append('labels')
            return {k:torch.from_numpy(data[k]) for k in names}
        inputs=tensors(right);actual=model(**inputs,use_cache=False)
        count=int((inputs['labels'][:,1:]!=-100).sum())
        numerator=F.cross_entropy(actual.logits[:,:-1].float().reshape(-1,256),inputs['labels'][:,1:].reshape(-1),ignore_index=-100,reduction='sum')
        check('model_loss_matches_shifted_sum',torch.allclose(actual.loss,numerator/count,rtol=1e-6,atol=1e-7),
            dict(model_loss=float(actual.loss.detach()),manual_sum=float(numerator.detach()),effective_targets=count))
        with torch.no_grad():other=model(**tensors(left,False),use_cache=False)
        differences=[]
        for row in range(2):
            a=actual.logits[row,inputs['attention_mask'][row].bool()]
            b=other.logits[row,torch.from_numpy(left['attention_mask'][row]).bool()]
            differences.append(float((a-b).abs().max().detach()))
        check('left_right_valid_logits',max(differences)<2e-6,dict(max_per_row=differences))
        actual.loss.backward()
        ref_grad=torch.cat([p.grad.reshape(-1) for n,p in trainable])
        check('merger_receives_gradient',bool(torch.isfinite(ref_grad).all()) and float(ref_grad.norm())>0,
            dict(norm=float(ref_grad.norm()),elements=ref_grad.numel()))
        check('frozen_parameters_have_no_gradient',all(p.grad is None for p in model.parameters() if not p.requires_grad),
              'Frozen language model still carried the input gradient back to the merger.')
        rank_gradients=[];rank_rows=[]
        for row,boundary in enumerate(boundaries):
            rank_model=copy.deepcopy(initial);start,end=boundary['patch_interval'];gs,ge=boundary['grid_interval']
            data={k:v[row:row+1] for k,v in right.items() if k in ('input_ids','attention_mask','labels')}
            data.update(pixel_values=right['pixel_values'][start:end],image_grid_thw=right['image_grid_thw'][gs:ge],
                        position_ids=right['position_ids'][:,row:row+1])
            rank_output=rank_model(**tensors(data),use_cache=False)
            local_count=int((data['labels'][:,1:]!=-100).sum())
            scaled=2*rank_output.loss*local_count/count
            scaled.backward()
            rank_gradients.append(torch.cat([p.grad.reshape(-1) for p in rank_model.parameters() if p.requires_grad]))
            rank_rows.append(dict(simulated_rank=row,targets=local_count,local_mean=float(rank_output.loss.detach()),
                                  backward_scale=2*local_count/count))
        average=torch.stack(rank_gradients).mean(0)
        error=float((average-ref_grad).abs().max())
        check('sequential_rank_gradient_weighting',torch.allclose(average,ref_grad,atol=2e-6,rtol=2e-5),
            dict(max_absolute_error=error,rows=rank_rows,scope='Two sequential CPU copies; no DDP or communication executed.'))
        check('unequal_target_counts_exercised',rank_rows[0]['targets']!=rank_rows[1]['targets'],
              dict(counts=[r['targets'] for r in rank_rows],policy='all_assistants',global_targets=count))
        before=torch.cat([p.detach().reshape(-1) for n,p in trainable]).clone()
        optimizer=torch.optim.SGD([p for n,p in trainable],lr=0.01);optimizer.step()
        after=torch.cat([p.detach().reshape(-1) for n,p in trainable]).clone()
        check('one_sgd_update',bool(torch.any(before!=after)) and torch.allclose(after,before-0.01*ref_grad,atol=1e-7,rtol=1e-6),
            dict(max_change=float((after-before).abs().max()),learning_rate=0.01,scope='One random tiny mechanism update; not20-step pretrained adaptation.'))
        check('frozen_parameters_unchanged',all(torch.equal(dict(model.named_parameters())[n].detach(),p) for n,p in frozen_before.items()),
              len(frozen_before))
        np.savez_compressed(output/'actual-arrays.npz',right_logits=actual.logits.detach().numpy(),left_logits=other.logits.numpy(),
            merger_gradient=ref_grad.numpy(),simulated_average_gradient=average.numpy(),before=before.numpy(),after=after.numpy())
        (output/'config.json').write_text(json.dumps(config.to_dict(),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
        report.update(status='passed',torch=torch.__version__,seed=20261015,parameters=sum(p.numel() for p in model.parameters()),
            token_map={str(k):v for k,v in token_map.items()},scope='Injective remapping of actual prepared IDs into256-entry random vocabulary, same image geometry/positions/labels; no semantic capability inference.',
            inputs=[identity(prepared/'batches'/(stem+name),LAB) for name in ['training_all.npz','training_all.json','training_left_check.npz']])
    except Exception as error:
        report['status']='failed';report['failure']=dict(type=type(error).__name__,message=str(error),traceback=traceback.format_exc())
    (output/'report.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (output/'manifest.json').write_text(json.dumps(dict(files=[identity(p,LAB) for p in sorted(output.iterdir()) if p.is_file()]),
        ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(dict(status=report['status'],checks=len(checks),failure=report.get('failure'),report=str(output/'report.json')),ensure_ascii=False))
    return 0 if report['status']=='passed' else 1


def identity(path,root):
    data=path.read_bytes();return dict(path=path.relative_to(root).as_posix(),bytes=len(data),sha256=hashlib.sha256(data).hexdigest())


if __name__=='__main__':raise SystemExit(main())
