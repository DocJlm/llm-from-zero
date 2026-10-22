"""Run reviewed pinned remote M2 code with tiny random CPU weights, offline only."""
from pathlib import Path
import argparse,hashlib,importlib.util,json,os,platform,sys,traceback,types
for key in ['HF_HUB_OFFLINE','TRANSFORMERS_OFFLINE','HF_HUB_DISABLE_TELEMETRY']:os.environ[key]='1'
R=Path(__file__).resolve().parents[2];S=R/'.references/minimax-m2-primary-v1/hf'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 if not __debug__:raise RuntimeError('run without -O')
 parser=argparse.ArgumentParser();parser.add_argument('--out',type=Path,required=True);parser.add_argument('--compat-check-inputs',action='store_true');args=parser.parse_args();assert not args.out.exists();args.out.mkdir(parents=True)
 report={'passed':False,'scope':'Unmodified pinned remote code, tiny random CPU configuration;no pretrained checkpoint, no production FP8, MTP/speculative runtime or GPU.','counts':{'root_model_forwards':0,'backward_calls':0,'optimizer_steps':0},'sources':{n:sha(S/n) for n in ['configuration_minimax_m2.py','modeling_minimax_m2.py']}}
 try:
  import torch
  torch.set_num_threads(1);torch.manual_seed(137)
  source_dir=S
  if args.compat_check_inputs:
   source_dir=R/'.references/minimax-m2-code-v1/compat-4.57.3';source_dir.mkdir()
   original=(S/'modeling_minimax_m2.py').read_bytes();assert original.count(b'@check_model_inputs\n')==1
   adapted=original.replace(b'@check_model_inputs\n',b'@check_model_inputs()\n',1)
   (source_dir/'modeling_minimax_m2.py').write_bytes(adapted);(source_dir/'configuration_minimax_m2.py').write_bytes((S/'configuration_minimax_m2.py').read_bytes())
   report['compatibility_change']={'original_sha256':sha(S/'modeling_minimax_m2.py'),'adapted_sha256':sha(source_dir/'modeling_minimax_m2.py'),'only_change':'@check_model_inputs -> @check_model_inputs()','source_dir':source_dir.relative_to(R).as_posix(),'not_unmodified_upstream_pass':True};report['scope']='One explicit decorator-factory compatibility adaptation; tiny random CPU; original raw failure retained;no production/full-weight/GPU/MTP claim.'
  package=types.ModuleType('m2_audit_fixed');package.__path__=[str(source_dir)];sys.modules[package.__name__]=package
  for name in ['configuration_minimax_m2','modeling_minimax_m2']:
   full=package.__name__+'.'+name;spec=importlib.util.spec_from_file_location(full,source_dir/(name+'.py'));module=importlib.util.module_from_spec(spec);sys.modules[full]=module;spec.loader.exec_module(module)
  conf=sys.modules['m2_audit_fixed.configuration_minimax_m2'];up=sys.modules['m2_audit_fixed.modeling_minimax_m2']
  cfg=dict(vocab_size=64,hidden_size=16,intermediate_size=24,num_hidden_layers=2,num_attention_heads=4,num_key_value_heads=2,head_dim=8,rotary_dim=4,use_qk_norm=True,max_position_embeddings=32,num_local_experts=4,num_experts_per_tok=2,router_jitter_noise=0.,attention_dropout=0.,rms_norm_eps=1e-6,bos_token_id=1,eos_token_id=2,pad_token_id=0,use_mtp=True,num_mtp_modules=3,mtp_transformer_layers=1,attn_type_list=[1,1])
  c=conf.MiniMaxM2Config(**cfg);c._attn_implementation='eager';model=up.MiniMaxM2ForCausalLM(c).eval()
  def count(*unused):report['counts']['root_model_forwards']+=1
  report['counts']['completed_root_model_forwards']=0
  def completed(*unused):report['counts']['completed_root_model_forwards']+=1
  model.register_forward_pre_hook(count);model.register_forward_hook(completed)
  report['config']=cfg;report['parameter_count']=sum(p.numel() for p in model.parameters());report['parameter_tensors']=len(list(model.parameters()));report['model_has_mtp_parameter_or_module']=any('mtp' in n.lower() for n,_ in list(model.named_parameters())+list(model.named_modules()));assert not report['model_has_mtp_parameter_or_module']
  cfg2={**cfg,'use_mtp':False,'num_mtp_modules':0};c2=conf.MiniMaxM2Config(**cfg2);c2._attn_implementation='eager';without=up.MiniMaxM2ForCausalLM(c2);assert [(n,tuple(p.shape)) for n,p in model.named_parameters()]==[(n,tuple(p.shape)) for n,p in without.named_parameters()];report['MTP_flags_do_not_change_parameter_schema']=True
  route=up.MiniMaxM2SparseMoeBlock(c);logits=torch.tensor([[-2.,0.,1.,2.],[2.,1.,0.,-2.]])
  ids0,w0=route.route_tokens_to_experts(logits);route.e_score_correction_bias[0]=5.;ids,w=route.route_tokens_to_experts(logits)
  raw=torch.sigmoid(logits);refids=torch.topk(raw+route.e_score_correction_bias,2,dim=-1,sorted=False).indices;refweights=raw.gather(1,refids);refweights=refweights/refweights.sum(-1,keepdim=True)
  assert torch.equal(ids,refids) and torch.allclose(w,refweights,atol=1e-7,rtol=1e-6) and set(ids[0].tolist())!=set(ids0[0].tolist())
  assert 'e_score_correction_bias' in dict(route.named_buffers()) and 'e_score_correction_bias' not in dict(route.named_parameters()) and not route.e_score_correction_bias.requires_grad
  aux=up.load_balancing_loss_func((logits,),4,2);probs=logits.softmax(-1);auxids=probs.topk(2,dim=-1).indices;mask=torch.nn.functional.one_hot(auxids,4);manual=(mask.float().mean(0)*probs.mean(0)[None,:]).sum()*4;assert torch.allclose(aux,manual)
  report['routing']={'before_indices':ids0.tolist(),'after_indices':ids.tolist(),'after_weights':w.tolist(),'uses_raw_sigmoid_weights_not_bias_weight':True,'bias_is_non_grad_buffer':True,'auxiliary_indices':auxids.tolist(),'auxiliary_loss':aux.item(),'auxiliary_is_separate_softmax_no_bias_formula':True}
  a=model.model.layers[0].self_attn;report['qk_norm_dimensions']={'q':list(a.q_norm.weight.shape),'k':list(a.k_norm.weight.shape),'heads':4,'head_dim':8};assert list(a.q_norm.weight.shape)==[32] and list(a.k_norm.weight.shape)==[16]
  tokens=torch.tensor([[1,3,5,7,9]])
  with torch.no_grad():
   full=model(tokens,use_cache=False).logits
   changed=model(torch.tensor([[1,3,5,11,13]]),use_cache=False).logits
   causal=(full[:,:3]-changed[:,:3]).abs().max().item();assert causal<2e-6
   pref=model(tokens[:,:3],use_cache=True);past=pref.past_key_values;cache_errors=[]
   for i in [3,4]:
    step=model(tokens[:,i:i+1],past_key_values=past,use_cache=True);past=step.past_key_values;cache_errors.append((step.logits[:,0]-full[:,i]).abs().max().item())
   assert max(cache_errors)<2e-6 and past.get_seq_length()==5
   c3=conf.MiniMaxM2Config(**cfg);c3._attn_implementation='sdpa';sdpa=up.MiniMaxM2ForCausalLM(c3).eval();sdpa.load_state_dict(model.state_dict());sdpa.register_forward_pre_hook(count);sdpa.register_forward_hook(completed);sdpa_logits=sdpa(tokens,use_cache=False).logits;sdpa_error=(sdpa_logits-full).abs().max().item();assert sdpa_error<2e-6
   last=model(tokens,use_cache=False,logits_to_keep=2).logits;assert torch.allclose(last,full[:,-2:],atol=2e-6,rtol=1e-5)
  labels=tokens.clone();labels[:,:2]=-100;model.train();train=model(tokens,labels=labels,use_cache=False,output_router_logits=True)
  manual_ce=torch.nn.functional.cross_entropy(train.logits[:,:-1].reshape(-1,64),labels[:,1:].reshape(-1),ignore_index=-100)
  assert train.router_logits is not None and len(train.router_logits)==2 and torch.isfinite(train.loss)
  assert torch.allclose(train.loss,manual_ce+c.router_aux_loss_coef*train.aux_loss,atol=1e-6,rtol=1e-6)
  report['counts']['backward_calls']+=1;train.loss.backward();grads=[p.grad for p in model.parameters() if p.grad is not None];assert grads and all(torch.isfinite(g).all() for g in grads)
  assert all(b.grad is None for n,b in model.named_buffers() if 'e_score_correction_bias' in n)
  report.update(passed=True,causal_prefix_max_error=causal,cache_step_max_errors=cache_errors,cache_final_length=5,eager_sdpa_max_error=sdpa_error,logits_to_keep_matches=True,loss=train.loss.item(),manual_cross_entropy=manual_ce.item(),aux_loss=train.aux_loss.item(),grad_tensors=len(grads),router_layers_recorded=len(train.router_logits),no_optimizer_update=True)
 except Exception as e:report['error']={'type':type(e).__name__,'message':str(e),'traceback':traceback.format_exc()}
 data=(json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode();(args.out/'results.json').write_bytes(data);(args.out/'provenance.json').write_text(json.dumps({'python':platform.python_version(),'executable':sys.executable,'orig_argv':sys.orig_argv,'script_sha256':sha(Path(__file__)),'results_sha256':hashlib.sha256(data).hexdigest(),'offline_env':True},ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(report,ensure_ascii=False));return 0 if report['passed'] else 1
if __name__=='__main__':raise SystemExit(main())
