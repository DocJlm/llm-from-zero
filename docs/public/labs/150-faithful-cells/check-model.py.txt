import argparse,json,math
import torch
from common import new_dir,write_json
from codec import pack,prompt,EOS,VOCAB
from model import Model,Config,Draft,rope,attend,positions_for,supervised_loss,draft_loss
from reference import paired_rotation,attention_loop
p=argparse.ArgumentParser();p.add_argument('--out',required=True);a=p.parse_args();out=new_dir(a.out)
torch.set_num_threads(1);torch.manual_seed(150);checks=[];counts={'model_attempts':0,'model_completed':0,'vision_attempts':0,'vision_completed':0,'draft_attempts':0,'draft_completed':0,'autograd_calls':0,'finite_difference_objectives':0,'optimizer_updates':0}
def counted(module,name):
    module.register_forward_pre_hook(lambda *args:counts.__setitem__(name+'_attempts',counts[name+'_attempts']+1))
    module.register_forward_hook(lambda *args:counts.__setitem__(name+'_completed',counts[name+'_completed']+1));return module
def check(name,ok,**more):
    assert bool(ok),(name,more);checks.append({'name':name,**more})
def close(a,b,tol=2e-11):return torch.allclose(a,b,atol=tol,rtol=tol)
def rejects(name,f):
    try:f()
    except (ValueError,RuntimeError):check(name,True)
    else:raise AssertionError(name)
x=torch.randn(2,4,3,16,dtype=torch.float64);positions=torch.randint(0,9,(2,3,4))
check('rope_independent_pair_reference',close(rope(x,positions),paired_rotation(x,positions)))
check('rope_inverse',close(rope(rope(x,positions),-positions),x))
check('rope_norm',close(rope(x,positions).square().sum(-1),x.square().sum(-1)))
q=torch.randn(1,4,3,16,dtype=torch.float64);k=torch.randn(1,2,4,16,dtype=torch.float64);v=torch.randn_like(k)
allowed=torch.tensor([[[True,True,False,False],[True,True,True,False],[False]*4]])
check('GQA_attention_independent_loop',close(attend(q,k,v,allowed),attention_loop(q,k,v,allowed)))
check('all_masked_query_is_zero',torch.equal(attend(q,k,v,allowed)[:,:,2],torch.zeros_like(q[:,:,2])))
cells=[['BETA','07'],['ALFA','01'],['GAMA','12'],['NOVA','34'],['RIVA','55'],['SORA','99']]
packed=pack(cells,'READ');ids=torch.tensor([packed['ids']]);labels=torch.tensor([packed['labels']]);valid=torch.ones_like(ids,dtype=torch.bool)
pos=positions_for(ids,2);check('image_row_separator_positions',pos[0,4+20].tolist()==[24,20,0,0] and pos[0,4+21].tolist()==[25,0,1,0])
check('image_boundaries',pos[0,3].tolist()==[3,0,0,0] and pos[0,130].tolist()==[130,20,6,0])
check('text_axes_and_1D_ablation',pos[0,131].tolist()==[131]*4 and torch.equal(positions_for(ids,2,spatial=False),torch.arange(ids.shape[1])[None,:,None].expand(1,-1,4)))
model=counted(Model().double(),'model');counted(model.vision,'vision');pixels=torch.rand(1,1,48,160,dtype=torch.float64,requires_grad=True)
full=model(ids,pixels=pixels);logits=full['logits'];loss,n=supervised_loss(logits,labels)
check('vision_and_logits_shape',full['image_features'].shape==(1,128,64) and logits.shape==(1,len(packed['ids']),VOCAB))
check('supervised_shift_and_EOS',n==48 and labels[0,packed['prompt_length']-1]==ord('B')+8 and labels[0,-1]==EOS)
counts['autograd_calls']+=1;g_pixels,g_patch,g_embed=torch.autograd.grad(loss,[pixels,model.vision.patch.weight,model.embedding.weight],retain_graph=True)
check('image_pixel_gradient_finite_nonzero',torch.isfinite(g_pixels).all() and g_pixels.abs().sum()>1e-10)
check('patch_and_tied_embedding_gradients',g_patch.abs().sum()>1e-10 and g_embed.abs().sum()>1e-10)
# A coordinate selected from the maximum analytical gradient avoids a vacuous zero check.
flat=int(g_patch.abs().argmax());r,c=divmod(flat,16);original=float(model.vision.patch.weight[r,c].detach());eps=1e-5;vals=[]
for sign in [1,-1]:
    with torch.no_grad():model.vision.patch.weight[r,c]=original+sign*eps
    value=supervised_loss(model(ids,pixels=pixels.detach())['logits'],labels)[0];vals.append(float(value.detach()));counts['finite_difference_objectives']+=1
with torch.no_grad():model.vision.patch.weight[r,c]=original
finite=(vals[0]-vals[1])/(2*eps)
check('vision_patch_finite_difference',abs(finite-float(g_patch[r,c]))<2e-7,analytic=float(g_patch[r,c]),finite_difference=finite)
# Cross-entropy gradient from softmax minus one-hot, independently normalized.
probe=torch.randn(1,4,VOCAB,dtype=torch.float64,requires_grad=True);lab=torch.tensor([[-100,17,20,EOS]]);ce,nc=supervised_loss(probe,lab)
counts['autograd_calls']+=1;gradient=torch.autograd.grad(ce,probe)[0];ref=torch.zeros_like(probe)
for t in [1,2,3]:ref[0,t]=probe[0,t].softmax(-1);ref[0,t,lab[0,t]]-=1
ref/=3;check('CE_independent_gradient_and_denominator',close(gradient,ref) and nc==3)
check('CE_zero_supervision_explicit_skip',supervised_loss(probe,torch.full_like(lab,-100))==(None,0))
with torch.no_grad():
    features=full['image_features'].detach();modified=ids.clone();modified[0,-5:]=ord('X')+8
    future=model(modified,image_features=features)
    check('future_text_does_not_change_prefix',close(future['logits'][:,:-5],logits[:,:-5]))
    other=model(ids,pixels=1-pixels.detach())
    check('pixel_changes_reach_answer_logits',(other['logits'][:,packed['prompt_length']-1:]-logits[:,packed['prompt_length']-1:]).abs().max()>1e-7)
    cache=None;pieces=[];states=[[] for _ in range(4)];bounds=[0,1,3,15,80,151,181,ids.shape[1]]
    for left,right in zip(bounds,bounds[1:]):
        result=model(ids[:,left:right],image_features=features,cache=cache);cache=result['cache'];pieces.append(result['logits'])
        for i in range(4):states[i].append(result['states'][i])
    check('chunked_prefill_logits',close(torch.cat(pieces,1),logits))
    for i in range(4):
        check('chunked_layer_'+str(i),close(torch.cat(states[i],1),full['states'][i]))
        check('chunked_KV_'+str(i),all(close(a,b) for a,b in zip(cache['layers'][i],full['cache']['layers'][i])))
    batch=model(ids.repeat(2,1),pixels=torch.cat([pixels.detach(),1-pixels.detach()],0))
    check('batch_request_isolation',close(batch['logits'][:1],logits) and close(batch['logits'][1:],other['logits']))
    padded=torch.cat([ids,torch.tensor([[0,0,0]])],1);pv=torch.cat([valid,torch.zeros(1,3,dtype=torch.bool)],1);pad=model(padded,valid=pv,image_features=features)
    check('right_padding_does_not_change_outputs',close(pad['logits'][:,:ids.shape[1]],logits) and torch.equal(pad['logits'][:,-3:],torch.zeros_like(pad['logits'][:,-3:])))
    model1=counted(Model(Config(merge=1,max_length=1024)).double(),'model');counted(model1.vision,'vision')
    p1=torch.tensor([prompt('READ',1)]);ab=model1(p1,pixels=pixels.detach());check('merge1_executes_full_494_features',ab['image_features'].shape==(1,494,64) and ab['logits'].shape[1]==517)
rejects('merge1_small_budget_rejected',lambda:Config(merge=1).validate())
rejects('missing_image_features_rejected',lambda:model(ids))
rejects('out_of_range_pixel_rejected',lambda:model(ids,pixels=pixels.detach()+2))
rejects('invalid_token_rejected',lambda:model(torch.tensor([[136]])))
# Full teacher sequence includes EOS. Draft predicts at the same positions, no shift.
model.requires_grad_(False);draft=counted(Draft(model).double(),'draft');teacher_ids=torch.cat([ids,torch.tensor([[EOS]])],1);tv=torch.ones_like(teacher_ids,dtype=torch.bool)
with torch.no_grad():teacher=model(teacher_ids,pixels=pixels.detach())
anchors=torch.tensor([[packed['prompt_length'],packed['prompt_length']+4]])
supervised=torch.arange(teacher_ids.shape[1])[None,:]>=packed['prompt_length']
dlog=draft(model,teacher_ids,teacher['states'],tv,anchors);dl,meta=draft_loss(dlog,teacher_ids,supervised,anchors)
check('draft_shape_weights_and_same_position_labels',dlog.shape==(1,2,4,VOCAB) and meta['valid_slots']==6 and abs(meta['weight_sum']-2*(1+math.exp(-.5)+math.exp(-1)))<1e-12)
counts['autograd_calls']+=1;dg=torch.autograd.grad(dl,[draft.mask,draft.fc.weight])
check('draft_gradients_without_target_gradient',all(torch.isfinite(g).all() and g.abs().sum()>1e-10 for g in dg) and all(p.grad is None for p in model.parameters()))
with torch.no_grad():
    single=draft(model,teacher_ids,teacher['states'],tv,anchors[:,:1]);check('different_anchor_blocks_isolated',close(single[:,0],dlog[:,0]))
    altered=[x.clone() for x in teacher['states']]
    for x in altered:x[:,int(anchors.max()):]+=1000
    leak=draft(model,teacher_ids,altered,tv,anchors);check('future_target_states_cannot_leak',close(leak,dlog))
    newids=teacher_ids.clone();newids[:,int(anchors.max())+1:]=ord('Z')+8
    future_ids=draft(model,newids,teacher['states'],tv,anchors);check('future_labels_not_draft_inputs',close(future_ids,dlog))
    end=torch.tensor([[teacher_ids.shape[1]-2]]);endlog=draft(model,teacher_ids,teacher['states'],tv,end);end_loss,endmeta=draft_loss(endlog,teacher_ids,supervised,end)
    check('draft_EOS_supervision_included',endmeta['valid_slots']==1 and end_loss is not None)
    empty=draft_loss(endlog,teacher_ids,torch.zeros_like(supervised),end);check('draft_zero_valid_explicit_skip',empty[0] is None and empty[1]['valid_slots']==0)
rejects('duplicate_anchors_rejected',lambda:draft(model,teacher_ids,teacher['states'],tv,torch.tensor([[151,151]])))
total=sum(p.numel() for p in model.parameters());parts={name:sum(p.numel() for p in child.parameters()) for name,child in model.named_children()}
result={'passed':True,'checks_count':len(checks),'checks':checks,'accounting':counts,'parameters':{'target_total':total,'target_parts':parts,'draft_additional':sum(p.numel() for p in draft.parameters()),'merge1_target_total':sum(p.numel() for p in model1.parameters())},'dtype':'float64 CPU diagnostic','full_training_or_generation_recovery':False,'quality_or_speed_claim':False}
write_json(out/'result.json',result);print({'passed':True,'checks':len(checks),'parameters':result['parameters'],'accounting':counts})
