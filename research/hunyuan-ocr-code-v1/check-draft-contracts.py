from pathlib import Path
import ast,copy,json,hashlib,types
import torch
import torch.nn.functional as F
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-ocr-code-v1'
torch.set_num_threads(1);selected=[]
def take(path,cls,names,env):
    tree=ast.parse(path.read_text(encoding='utf8'));scope=next(x for x in tree.body if isinstance(x,ast.ClassDef) and x.name==cls) if cls else tree
    nodes=[]
    for node in scope.body:
        if isinstance(node,ast.FunctionDef) and node.name in names:
            n=copy.deepcopy(node);n.decorator_list=[];nodes.append(n);selected.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'node':(cls+'.' if cls else '')+node.name,'lines':[node.lineno,node.end_lineno]})
    assert len(nodes)==len(names)
    tree=ast.Module(body=[ast.ImportFrom(module='__future__',names=[ast.alias(name='annotations')],level=0)]+nodes,type_ignores=[])
    exec(compile(ast.fix_missing_locations(tree),str(path),'exec'),env)
capture=[]
def buildmask(fn,**kw):
    result=torch.tensor([[bool(fn(0,0,torch.tensor(i),torch.tensor(j))) for j in range(kw['KV_LEN'])] for i in range(kw['Q_LEN'])])
    capture.append({'q_len':kw['Q_LEN'],'kv_len':kw['KV_LEN'],'true_count':int(result.sum())});return result
env={'torch':torch,'F':F,'FLEX_ATTENTION_AVAILABLE':True,'create_block_mask':buildmask,'CausalLMOutputWithPast':types.SimpleNamespace}
path=C/'ocr/train/dflash_draft.py';take(path,'MYDraft',['_build_mtp_inputs','_create_flex_attention_mask','forward'],env)
take(C/'ocr/train/dflash_utils.py',None,['extract_context_feature','build_target_layer_ids'],env)
class Driver:pass
for name in ['_build_mtp_inputs','_create_flex_attention_mask','forward']:setattr(Driver,name,env[name])
obj=Driver();obj.block_size=4;obj.mask_token_id=99;obj.sample_block_num=20;obj.loss_decay_gamma=7.0
ids=torch.arange(10,20).reshape(1,-1);labels=torch.tensor([[-100,-100,12,13,14,-100,16,-100,18,19]]);cu=torch.tensor([0,5,10]);positions=torch.arange(10).reshape(1,-1)
mtp,context,mp,dense,targets,flex,global_indices,weights=obj._build_mtp_inputs(ids,positions,labels,cu)
ref_ids=[];ref_targets=[];ref_weights=[];ref_indices=[];ref_positions=[];ref_rows=[];anchors=[]
for sample_start,sample_end in [(0,5),(5,10)]:
    for anchor in range(sample_start,sample_end):
        if labels[0,anchor]==-100:continue
        block=len(anchors);anchors.append((sample_start,sample_end,anchor))
        for slot in range(4):
            target=anchor+slot;valid=target<sample_end
            ref_ids.append(int(ids[0,anchor]) if slot==0 else 99)
            ref_targets.append(int(ids[0,target]) if valid else -100)
            ref_weights.append(int(valid and slot>0 and labels[0,target]!=-100))
            ref_indices.append(target if valid else -1);ref_positions.append(target-sample_start)
for block,(sample_start,sample_end,anchor) in enumerate(anchors):
    for slot in range(4):ref_rows.append([sample_start<=k<anchor if k<10 else (k-10)//4==block for k in range(10+len(ref_ids))])
assert mtp.tolist()==[ref_ids] and targets.tolist()==[ref_targets]
assert weights.tolist()==[ref_weights] and global_indices.tolist()==[ref_indices]
assert mp.tolist()==[ref_positions] and context.tolist()==[[0,1,2,3,4,0,1,2,3,4]]
assert dense.tolist()==[ref_rows] and flex.tolist()==ref_rows
assert not weights[0,::4].any()
# Mask cutoffs require same sample and positions strictly before anchor, even for padding slots.
assert all(not dense[0,b*4,anchor] for b,(_,_,anchor) in enumerate(anchors))
rows=[{'name':'independent_block_labels_weights_positions','blocks':len(anchors),'slots':len(ref_ids),'valid_weighted_slots':sum(ref_weights)},{'name':'dense_and_flex_predicate_reference','query_key_pairs':len(ref_ids)*(10+len(ref_ids))}]
orig=mtp.clone();altered=ids.clone();altered[0,3]=88
new=obj._build_mtp_inputs(altered,positions,labels,cu)
# Altering a supervised future token changes only its labels and its own anchor input,
# not the earlier block's masked query slots or allowed target context.
assert new[0][0,:4].tolist()==orig[0,:4].tolist() and new[4][0,1]==88 and torch.equal(new[3],dense)
rows.append({'name':'future_label_is_not_exposed_in_earlier_block_query'})
obj.sample_block_num=2;torch.manual_seed(150);sub=obj._build_mtp_inputs(ids,positions,labels,cu)
assert sub[0].shape[1]==16 and sub[7][0,::4].sum()==0;obj.sample_block_num=20
rows.append({'name':'anchor_subsampling_is_per_sample','blocks':4})
# An empty sample contributes context positions but no blocks; all-empty behavior is recorded.
empty_labels=torch.full_like(labels,-100);empty=obj._build_mtp_inputs(ids,positions,empty_labels,cu)
assert empty[0].shape==(1,0) and empty[1].shape==(1,4,0)
rows.append({'name':'all_masked_source_returns_special_empty_shape','mtp':list(empty[0].shape),'context':list(empty[1].shape)})
bad=obj._build_mtp_inputs(ids,positions,labels,torch.zeros(1,1,10,10))
assert bad[0].numel()==0
rows.append({'name':'native_4D_collator_mask_not_cu_seqlens','observed_mtp_tokens':0,'scope':'Selected builder receives 4D input unchanged; not a complete launcher execution'})
# Exercise the real source forward/loss with transparent fixtures in place of neural target/draft.
class Target:
    def __init__(self):self.model=types.SimpleNamespace(embed_tokens=lambda x:torch.zeros(*x.shape,2));self.lm_head=lambda x:x;self.eval_calls=0
    def eval(self):self.eval_calls+=1
    def __call__(self,**kw):return types.SimpleNamespace(hidden_states=[torch.zeros(1,10,2),torch.zeros(1,10,2)])
class Draft:
    target_layer_ids=[0]
    def __init__(self,logits):self.logits=logits;self.masks=[]
    def __call__(self,**kw):self.masks.append(kw['attention_mask']);return self.logits
logits=(torch.arange(len(ref_ids)*24,dtype=torch.float32).reshape(1,len(ref_ids),24)%17/7).requires_grad_();obj.target_model=Target();obj.draft_model=Draft(logits)
out=obj.forward(input_ids=ids,attention_mask=cu,position_ids=positions,labels=labels)
weighted=0.;denom=0.;correct=0
for i,(target,weight) in enumerate(zip(ref_targets,ref_weights)):
    if weight:
        w=math_weight=float(torch.exp(torch.tensor(-max(i%4-1,0)/7)))
        weighted=weighted+w*(-logits[0,i,target]+torch.logsumexp(logits[0,i],dim=-1));denom+=w
        correct+=int(logits[0,i].argmax()==target)
expected=weighted/(denom+1e-6);assert torch.allclose(out.loss['loss'],expected,atol=1e-6)
assert abs(float(out.loss['accuracy'])-correct/(sum(ref_weights)+1e-6))<1e-7
g=torch.autograd.grad(out.loss['loss'],logits,retain_graph=True)[0];gr=torch.autograd.grad(expected,logits)[0]
assert torch.allclose(g,gr,atol=1e-6);assert all(not g[0,i].any() for i,w in enumerate(ref_weights) if not w)
rows.append({'name':'actual_forward_weighted_CE_and_gradient_vs_explicit_slots','loss':float(expected.detach()),'denominator_before_epsilon':denom,'valid_accuracy_count':sum(ref_weights),'gradient_max_error':float((g-gr).abs().max())})
env['FLEX_ATTENTION_AVAILABLE']=False
fallback=obj.forward(input_ids=ids,attention_mask=cu,position_ids=positions,labels=labels)
assert obj.draft_model.masks[-1] is None
rows.append({'name':'fallback_dense_mask_not_passed_to_draft','captured_draft_attention_mask':None,'scope':'Actual driver control flow with fixture draft; full engine outcome not claimed'})
result={'passed':True,'checks':rows,'selected_source_nodes':selected,'mask_predicate_calls':capture,'adaptations':['Full target and draft replaced by deterministic transparent fixtures only in driver/loss check','create_block_mask captures and exhaustively enumerates the source predicate; no FlexAttention kernel executed','AST selected reviewed methods, annotation/decorator stripping only'],'accounting':{'source_driver_calls':2,'fixture_target_calls':2,'fixture_draft_calls':2,'neural_target_or_draft_calls':0,'autograd_calls':2,'optimizer_updates':0,'GPU_runs':0,'model_weights_downloaded':0},'unresolved':'Real training launcher native class names/position data/cu_seqlens integration; sliced-logit decay offsets and full inference acceptance/caching remain to be checked before adoption.'}
with (D/'draft-contracts-v1.json').open('x',encoding='utf8') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print({'passed':True,'checks':len(rows),'blocks':len(anchors),'slots':len(ref_ids),'accounting':result['accounting']})
