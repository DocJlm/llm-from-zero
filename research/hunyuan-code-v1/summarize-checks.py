from pathlib import Path
import json,hashlib
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(n):return json.loads((D/n).read_bytes())
a=read('pristine-result.json');v1=read('model-check-v1.json');v2=read('model-check-v2.json');k=read('keynorm-check.json');t1=read('tokenizer-check-v1.json');t2=read('tokenizer-check-v2.json')
assert a['failure']['message']=="'DynamicCache' object has no attribute 'get_usable_length'" and v1['passed'] is False and v2['passed'] and k['passed'] and not t1['passed'] and t2['passed']
assert len(v2['checks'])==8 and len(t2['checks'])==5 and t2['pristine_initialized']
assert v2['counts']=={'forward_attempts':22,'forward_completed':21,'backward':1,'optimizer_updates':0}
for kind in ['eager','sdpa']:
 p=R/'tmp/hunyuan-code-v1'/(kind+'-cache.pt');entry=next(x for x in v2['checks'] if x['name'].startswith(kind+'_full'))
 assert hashlib.sha256(p.read_bytes()).hexdigest()==entry['checkpoint_sha256']
for label in ['acquire-v1','pristine-v1','model-v2','tokenizer-v2','keynorm-v1','acquire-training-v1']:assert read(label+'.status.json')['exit_code']==0
for label in ['model-v1','tokenizer-v1']:assert read(label+'.status.json')['exit_code']==1
total={'root_model_forward_attempts':2+v1['counts']['forward_attempts']+v2['counts']['forward_attempts']+k['forward_attempts'],'root_model_forward_completed':1+v1['counts']['forward_completed']+v2['counts']['forward_completed']+k['forward_completed'],'backward_calls':1,'additional_aux_autograd_grad_call':1,'optimizer_updates':0,'separate_direct_MoE_calls':1,'separate_direct_gate_calls':3}
assert total['root_model_forward_attempts']==31 and total['root_model_forward_completed']==29
summary={'passed':True,'model_parameters_each':138080,'counts_all_attempts_including_failures':total,'scope':'CPUrandomweights andfixed-source functions; no languageability claim orfulltraining','final_model_groups':8,'keynorm_groups':1,'final_tokenizer_groups':5,'tokenizer_cases':{'NFC_roundtrips':8,'templates_times_messages':16,'original_nonempty_renderings_same_after_safe_syntax_change':14,'native_empty_system_rejections':2,'malformed_or_truncated_zero_targets_observed':True,'save_reload_roundtrips':8},'cache_storage':{'batch':1,'kv_heads':2,'head_dim':8,'layers':4,'dtype':'float32','prefill_tokens':3,'prefill_tensor_bytes':1536,'prefill_unique_storage_bytes':1152,'after6tokens_tensor_and_unique_bytes':3072,'ideal_2owner_KV_bytes_at6tokens':1536,'not_total_process_memory':True},'compatibility_changes':['Bind unmodified v4.41.2Cache classes inside modeldiagnostic process with4.57.3utilities;notentirepinned environment','SDPA output_attentions narrow diagnostic repair passes kv_states; original failure retained','Jinja namespace syntax retains immutable sandbox; normal14renderings same; empty-system behavior still doubledSOT'],'not_applied':['tokenizer init reorder helper branch; originaltokenizer initializedsuccessfully'],'not_executed':['FlashAttention/GPU','vLLM/TRTbackends','originaltrainCLI/DeepSpeed/PEFT','largeweights','generation API','optimizerstep','full training'],'unresolved':['original0.31 learning-rate direction','full GPU/backend physicalcache','original training recipe/data/ablation']}
(D/'execution-summary.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(summary)
