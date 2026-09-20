"""Static source identity/call checks plus list-only protocol counterexamples; no upstream execution."""
import ast
from hashlib import sha1,sha256
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/distillation-primary-source-probe.json'

def main():
    source=json.loads((ROOT/'research/manifests/distillation-primary-source-acquisition.json').read_text(encoding='utf-8'))
    collator=json.loads((ROOT/'research/manifests/distillation-primary-collator-acquisition.json').read_text(encoding='utf-8'))
    checks=[]
    def check(name,condition,detail=None):
        assert condition,name
        checks.append({'name':name,'passed':True,'detail':detail})
    paths={r['repository_file']:r for r in source['files']}
    for item in source['files']+[{'path':collator['source_path'],'sha256':collator['sha256'],'git_blob_sha':collator['git_blob_sha']}]:
        body=(ROOT/item['path']).read_bytes()
        check('source_identity_'+Path(item['path']).name,sha256(body).hexdigest()==item['sha256'] and sha1(b'blob '+str(len(body)).encode()+b'\0'+body).hexdigest()==item['git_blob_sha'])
    text=(ROOT/paths['trl/trainer/gkd_trainer.py']['path']).read_text(encoding='utf-8')
    cls=next(n for n in ast.parse(text).body if isinstance(n,ast.ClassDef) and n.name=='GKDTrainer')
    methods={n.name:n for n in cls.body if isinstance(n,ast.FunctionDef)}
    loss=methods['generalized_jsd_loss'];compute=methods['compute_loss'];init=methods['__init__'];generate=methods['generate_on_policy_outputs']
    defaults={arg.arg:ast.literal_eval(value) for arg,value in zip(loss.args.args[-len(loss.args.defaults):],loss.args.defaults)}
    loss_calls=[n for n in ast.walk(compute) if isinstance(n,ast.Call) and isinstance(n.func,ast.Attribute) and n.func.attr=='generalized_jsd_loss']
    keywords=[kw.arg for kw in loss_calls[0].keywords]
    check('ordinary_compute_loss_does_not_forward_temperature',len(loss_calls)==1 and 'temperature' not in keywords and defaults['temperature']==1.,{'line':loss_calls[0].lineno,'keywords':keywords,'helper_default_temperature':defaults['temperature']})
    fused_init=next(n for n in ast.walk(init) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='LigerFusedLinearJSDLoss')
    check('fused_constructor_receives_sampling_temperature',any(k.arg=='temperature' and ast.unparse(k.value)=='args.temperature' for k in fused_init.keywords),{'line':fused_init.lineno})
    check('plain_helper_has_no_T_squared',not any(isinstance(n,ast.BinOp) and isinstance(n.op,ast.Pow) for n in ast.walk(loss)))
    # Reproduce only the stated slice/mask rules with Python lists, not torch code or full model execution.
    offline_labels=[[-100]*4+[20,21,22,23],[-100]*7+[24]]
    prompt_width=7
    intended=[sum(v!=-100 for v in row) for row in offline_labels]
    cropped=[sum(v!=-100 for v in row[prompt_width:]) for row in offline_labels]
    check('variable_offline_lengths_can_drop_valid_response_targets',intended==[4,1] and cropped==[1,1],{'source_rule':'logits[:, prompts.shape[1]-1:-1]; labels[:, prompts.shape[1]:]','original_valid':intended,'after_ordinary_global_crop':cropped})
    generated=[10,11,12,20,21,0];pad=0;labels=[-100 if v==pad else v for v in generated];prompt_width=3
    ordinary=sum(v!=-100 for v in labels[prompt_width:]);fused=sum(v!=-100 for v in labels[1:])
    check('generated_labels_fused_vs_plain_prompt_scope',ordinary==2 and fused==4,{'input':generated,'prompt_width':3,'generated_labels':labels,'ordinary_targets':ordinary,'fused_targets':fused,'scope':'Caller label preparation only; no Liger kernel execution'})
    check('pad_equal_eos_removes_that_generated_id',[(-100 if x==2 else x) for x in [20,2,2]]==[20,-100,-100])
    group_mean=(1+3)/2;token_mean=(1+3+3+3)/4
    check('token_mean_not_per_sequence_mean',group_mean==2 and token_mean==2.5,{'lengths':[1,3],'per_token_divergence':[1,3],'paper_sequence_mean':group_mean,'helper_valid_token_mean':token_mean})
    check('seq_kd_and_student_sampling_are_separate_if_blocks',sum(isinstance(n,ast.If) for n in methods['training_step'].body)==2)
    report={'schema':'distillation-primary-source-probe-v1','passed':True,'check_count':len(checks),'checks':checks,
            'source_commit':source['commit'],'method_ranges':{name:[node.lineno,node.end_lineno] for name,node in methods.items()},
            'script_sha256':sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'Git blob/SHA256 identity checks, AST call arguments and own list-only mask/reduction examples. No TRL imports, model downloads, dataset loading, GPU, fused-kernel parity or Trainer end-to-end acceptance.'}
    encoded=json.dumps(report,ensure_ascii=False,indent=2)+'\n'
    if OUT.exists():assert OUT.read_text(encoding='utf-8')==encoded,'Preserve differing prior record'
    else:OUT.write_text(encoded,encoding='utf-8')
    print(json.dumps({'passed':True,'checks':len(checks),'method_ranges':report['method_ranges']},ensure_ascii=False))

if __name__=='__main__':main()
