from pathlib import Path
import copy,json,math,sys
import torch

R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;L=R/'labs/156-reservation-translation';sys.path.insert(0,str(L))
from reservation_model import architecture,Translator,token_loss,state_digest
from reservation_train import Sampler,lr_at
from reservation_infer import inputs_tensor,translate
from reservation_score import score_dataset
from reservation_io import Vocabulary,read_jsonl

torch.set_num_threads(2);torch.use_deterministic_algorithms(True);torch.manual_seed(17)
checks=[];backward_calls=0
def check(name,value):assert value,name;checks.append(name)
def rejects(name,fn):
    try:fn()
    except ValueError:checks.append(name)
    else:raise AssertionError(name)
v=Vocabulary(json.loads((L/'prepared-v2/diagnostic/vocabulary.json').read_text('utf8'))['tokens'])
model=Translator(architecture('student',len(v.tokens)));model.eval()
source=torch.tensor([[4,5,2]]);prefix=torch.tensor([[1,6,7,8]])
with torch.no_grad():
    logits=model(source,prefix)
    future=prefix.clone();future[0,3]=9;changed=model(source,future)
    check('future_target_cannot_change_past_logits',torch.equal(logits[:,:3],changed[:,:3]))
    padded=model(torch.tensor([[4,5,2,0,0]]),prefix)
    check('source_padding_ignored',torch.allclose(logits,padded,atol=2e-6,rtol=2e-6))
check('correct_shape',list(logits.shape)==[1,4,len(v.tokens)])
check('encoder_layers_initialized_independently',not torch.equal(model.encoder.layers[0].linear1.weight,model.encoder.layers[1].linear1.weight))
check('decoder_layers_initialized_independently',not torch.equal(model.decoder.layers[0].linear1.weight,model.decoder.layers[1].linear1.weight))
rejects('all_padding_input_rejected',lambda:model(torch.zeros(1,3,dtype=torch.long),prefix))
rejects('decoder_missing_BOS_rejected',lambda:model(source,torch.tensor([[4,5]])))
rejects('overlong_input_rejected',lambda:model(torch.full((1,193),4,dtype=torch.long),prefix))
rejects('invalid_generation_budget_rejected',lambda:model.generate(source,128))
rejects('sampling_requires_explicit_RNG',lambda:model.generate(source,3,sample=True))
# Analytic KL on the same three allowed tokens, with PAD/BOS excluded.
lp=torch.tensor([[[0.,0.,math.log(.2),math.log(.3),math.log(.5)]]],dtype=torch.float64,requires_grad=True)
lq=torch.tensor([[[100.,-100.,math.log(.6),math.log(.1),math.log(.3)]]],dtype=torch.float64)
loss,n=token_loss(lp,torch.tensor([[2]]),lq)
expected=sum(a*math.log(a/b) for a,b in zip([.2,.3,.5],[.6,.1,.3]))
check('reverse_KL_matches_hand_calculation',abs(float(loss.detach())-expected)<1e-12 and n==1)
loss.backward();backward_calls+=1
check('excluded_special_logits_have_zero_KL_gradient',bool(lp.grad[...,:2].eq(0).all()))
rejects('teacher_gradient_rejected',lambda:token_loss(lp,torch.tensor([[2]]),lq.requires_grad_()))
rejects('all_padding_targets_rejected',lambda:token_loss(lp,torch.tensor([[0]])))
rejects('all_minus100_targets_rejected',lambda:token_loss(lp,torch.tensor([[-100]])))
rejects('BOS_as_target_rejected',lambda:token_loss(lp,torch.tensor([[1]])))
bad=lp.detach().clone();bad[0,0,3]=float('nan');rejects('nonfinite_loss_rejected',lambda:token_loss(bad,torch.tensor([[2]])))
# Unequal-length microbatches must match global valid-token normalization.
torch.manual_seed(29);x=torch.randn(2,3,9,dtype=torch.float64,requires_grad=True);labels=torch.tensor([[4,5,2],[6,2,0]])
total,count=token_loss(x,labels);(total/count).backward();backward_calls+=1;global_grad=x.grad.clone()
y=x.detach().clone().requires_grad_()
for i in range(2):
    part,_=token_loss(y[i:i+1],labels[i:i+1]);(part/count).backward();backward_calls+=1
check('microbatch_gradient_matches_global_valid_token_mean',torch.allclose(global_grad,y.grad,atol=1e-15,rtol=1e-15))
check('padding_target_gradient_zero',bool(global_grad[1,2].eq(0).all()))
sampler=Sampler(16,118);sampler.take(11);saved=copy.deepcopy(sampler.state());expected_indices=sampler.take(25)
restored=Sampler(16,999);restored.restore(saved);check('sampler_cross_epoch_resume',restored.take(25)==expected_indices)
bad=copy.deepcopy(saved);bad['order'][0]=bad['order'][1];rejects('duplicate_sampler_index_rejected',lambda:restored.restore(bad))
check('schedule_uses_planned_total_not_stop_step',lr_at(5,12,2,.0003)==.0003*.5*(1+math.cos(math.pi*3/10)))
with torch.no_grad():model.output.weight.zero_()
ids,done=model.generate(source,5);check('real_decoder_stops_on_first_EOS',ids.tolist()==[[1,2]] and done.tolist()==[True])
check('generate_restores_eval_mode',not model.training)
model.train();model.generate(source,2);check('generate_restores_train_mode',model.training)
rows=read_jsonl(L/'data-v2/diagnostic/test/inputs.jsonl')[:2];renamed=[dict(r,id='changed-'+str(i)) for i,r in enumerate(rows)]
check('neural_inputs_independent_of_ID',torch.equal(inputs_tensor(rows,v),inputs_tensor(renamed,v)))
bad=copy.deepcopy(rows);bad[0]['truth']={};rejects('inference_truth_field_rejected',lambda:inputs_tensor(bad,v))
torch.manual_seed(17);fresh=Translator(architecture('student',len(v.tokens)))
responses=translate(fresh,v,rows,1)
truth=read_jsonl(L/'data-v2/diagnostic/test/truth.jsonl')[:2]
graded=score_dataset(rows,truth,responses)
check('budget_exhaustion_preserves_string_response_contract',all(isinstance(r['response'],str) for r in responses))
check('budget_exhausted_outputs_keep_failed_denominator',any(r['generation_status']=='budget_exhausted' for r in responses) and all(not g['joint_pass'] for g in graded))
result={'passed':True,'checks':len(checks),'cases':checks,'student_parameters':sum(p.numel() for p in model.parameters()),
 'model_calls':dict(model.calls),'budget_regression_model_calls':dict(fresh.calls),'tensor_backward_calls':backward_calls,'model_backward_calls':0,'updates':0,
 'scope':'original model masks, scalar KL, accumulation, sampling and inference contracts; no quality claim'}
(D/'core-checks-v2.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(result,ensure_ascii=False))
