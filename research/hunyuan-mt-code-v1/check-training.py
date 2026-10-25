"""Pinned preprocessing and loss functions only. No pretrained tokenizer/model or Trainer."""
from pathlib import Path
import ast,dataclasses,hashlib,json,logging,math,re,sys,types
import torch
from jinja2 import Environment
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-code-v1';torch.set_num_threads(1)
checks=[];records=[]
def check(name,condition,details=None):
    assert condition,(name,details);checks.append({'name':name,'passed':True,'details':details})
def subset(path,names,namespace):
    tree=ast.parse(path.read_text('utf8'));selected=[n for n in tree.body if isinstance(n,(ast.FunctionDef,ast.ClassDef)) and n.name in names]
    assert {n.name for n in selected}==set(names)
    module=types.ModuleType('subset_'+str(len(records)));module.__dict__.update(namespace);sys.modules[module.__name__]=module
    exec(compile(ast.Module(body=selected,type_ignores=[]),str(path),'exec'),module.__dict__)
    records.append({'path':path.relative_to(R).as_posix(),'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'nodes':[{'name':n.name,'start':n.lineno,'end':n.end_lineno} for n in selected]})
    return module
ns={'torch':torch,'json':json,'logging':logging,'Dataset':torch.utils.data.Dataset,'dataclass':dataclasses.dataclass,'IGNORE_INDEX':-100,'transformers':types.SimpleNamespace(PreTrainedTokenizer=object)}
dense=subset(C/'train/deepspeed_support/train_dense.py',['SFTDataset','DataCollatorForSupervisedDataset'],ns)
moe=subset(C/'train/deepspeed_support/train.py',['SFTDataset','DataCollatorForSupervisedDataset'],ns)
class TemplateFixtureTokenizer:
    """Real pinned Jinja + special IDs; ordinary text is per-character fixture IDs, NOT BPE."""
    def __init__(self,name):
        p=C/'hf'/name;conf=json.loads((p/'tokenizer_config.json').read_text('utf8'));spec=json.loads((p/'special_tokens_map.json').read_text('utf8'))
        self.mapping={v['content']:int(k) for k,v in conf['added_tokens_decoder'].items()};self.reverse={v:k for k,v in self.mapping.items()}
        self.eos_token=spec['eos_token']['content'];self.pad_token_id=self.mapping[spec['pad_token']['content']]
        self.template=Environment().from_string((p/'chat_template.jinja').read_text('utf8'))
        self.pattern=re.compile('('+ '|'.join(re.escape(s) for s in sorted(self.mapping,key=len,reverse=True))+')');self.chars={};self.rendered=''
    def convert_tokens_to_ids(self,s):return self.mapping.get(s,-1)
    def apply_chat_template(self,messages,**kwargs):
        self.rendered=self.template.render(messages=messages,**kwargs);out=[]
        for part in self.pattern.split(self.rendered):
            if part in self.mapping:out.append(self.mapping[part])
            else:
                for c in part:
                    if c not in self.chars:self.chars[c]=len(self.chars)+1
                    out.append(self.chars[c])
        return out
def encoded(module,tok,messages,size,maxlen=1024):
    obj=module.SFTDataset.__new__(module.SFTDataset);obj.tokenizer=tok;obj.max_seq_length=maxlen;obj.model_size=size
    return obj.encode_data({'messages':messages})
mask_rows=[]
messages=[{'role':'user','content':'Translate: keep ticket 8.'},{'role':'assistant','content':'保留通行证8。'}]
for name,size,module in [('Hy-MT2-1.8B','1.8B',dense),('Hy-MT2-7B','7B',dense),('Hy-MT2-30B-A3B','30B',moe)]:
    tok=TemplateFixtureTokenizer(name);r=encoded(module,tok,messages,size);ids=r['input_ids'];labels=r['labels'];assistant=tok.mapping['<|extra_0|>' if size=='7B' else '<｜hy_Assistant｜>'];eos=tok.mapping[tok.eos_token]
    begin=(ids==assistant).nonzero()[0].item();end=(ids==eos).nonzero()[0].item();active=(labels!=-100).nonzero().flatten().tolist()
    expected=list(range(begin+(size=='30B'),end+1))
    check(name+'_target_span',active==expected,{'start':begin,'end':end,'active':active})
    check(name+'_source_masked',bool(torch.all(labels[:begin]==-100)))
    check(name+'_EOS_supervised',labels[end].item()==eos)
    r2=encoded(module,tok,messages+messages,size);check(name+'_two_turn_spans',int((r2['labels']==eos).sum())==2)
    truncated=encoded(module,tok,messages,size,maxlen=begin);check(name+'_truncation_no_targets',int((truncated['labels']!=-100).sum())==0)
    collator=module.DataCollatorForSupervisedDataset(tok);batch=collator([r,r2]);length=len(ids)
    check(name+'_padding_label_and_attention',bool(torch.all(batch['labels'][0,length:]==-100)) and not bool(batch['attention_mask'][0,length:].any()))
    # Explicit special-token stream edge, not a claim about every real tokenizer escape policy.
    injected=[{'role':'user','content':'literal '+tok.eos_token+' before response'},{'role':'assistant','content':'reply'}]
    edge=encoded(module,tok,injected,size);check(name+'_early_EOS_zip_edge',int((edge['labels']!=-100).sum())==0)
    mask_rows.append({'model':name,'scope':'pinned template and special IDs with character fixture tokenizer','normal_rendered':tok.template.render(messages=messages,is_training=(size=='30B')),'normal_ids':ids.tolist(),'normal_labels':labels.tolist(),'target_count':len(active)})
lossmod=subset(C/'transformers-v5.6.0/src/transformers/loss/loss_utils.py',['fixed_cross_entropy','ForCausalLMLoss'],{'torch':torch,'nn':torch.nn})
logits=torch.zeros((1,4,3),requires_grad=True);labels=torch.tensor([[-100,-100,2,1]])
loss=lossmod.ForCausalLMLoss(logits,labels,vocab_size=3);loss.backward()
check('causal_shift_loss_log3',math.isclose(loss.item(),math.log(3),rel_tol=1e-6))
check('ignored_and_final_logits_zero_gradient',torch.equal(logits.grad[0,0],torch.zeros(3)) and torch.equal(logits.grad[0,3],torch.zeros(3)))
check('two_supervised_positions_nonzero_gradient',bool(logits.grad[0,1].abs().sum()>0) and bool(logits.grad[0,2].abs().sum()>0))
empty=lossmod.ForCausalLMLoss(torch.zeros((1,3,3)),torch.full((1,3),-100),vocab_size=3)
check('all_ignored_mean_loss_nonfinite',not math.isfinite(empty.item()),'guard required before training; no optimizer run')
# Parse the pinned API signature, without importing Transformers5.6 into installed4.57.3.
tree=ast.parse((C/'transformers-v5.6.0/src/transformers/tokenization_utils_base.py').read_text('utf8'));fn=next(n for n in ast.walk(tree) if isinstance(n,ast.FunctionDef) and n.name=='apply_chat_template')
defaults={arg.arg:ast.literal_eval(value) for arg,value in zip(fn.args.args[-len(fn.args.defaults):],fn.args.defaults) if isinstance(value,ast.Constant)}
check('transformers_5_6_return_dict_default_true',defaults['return_dict'] is True)
out={'passed':True,'groups':len(checks),'checks':checks,'mask_fixtures':mask_rows,'source_subsets':records,'real_model_forward':0,'tensor_loss_calls':2,'tensor_autograd_calls':1,'optimizer_updates':0,
 'tokenizer_scope':'Jinja and real special token mapping; ordinary characters use fixture IDs; no BPE, tokenizer weights or Trainer execution','GPU_runs':0,'API_calls':0}
with (D/'training-checks.json').open('x',encoding='utf8') as f:json.dump(out,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'passed':True,'groups':len(checks),'tensor_loss_calls':2,'tensor_autograd_calls':1,'model_forward':0,'optimizer_updates':0}))
