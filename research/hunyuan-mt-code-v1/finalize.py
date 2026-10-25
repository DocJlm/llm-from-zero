from pathlib import Path
from collections import Counter
import copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
for label in ['acquire','configs','data','evaluation','training','contract','revise','content']:
    assert read(D/(label+'-v1.status.json'))['exit_code']==0,label
assert read(D/'evaluation-checks.json')['groups']==30 and read(D/'training-checks.json')['groups']==26 and read(D/'contract-checks.json')['checks']==25
content=read(D/'content-check.json');assert content['answers']==24 and content['strict_formulas']==7 and content['local_links']==15
old=read(R/'research/manifests/hunyuan-mt-primary-v1.json');world=read(R/'research/manifests/hunyuan-world-formal-v1.json')
for row in old['source_locks']+old['candidates']+[old['experiment_design']]+world['old_Lab_locks']:
    p=R/row['path'];assert p.stat().st_size==row['bytes'] and sha(p)==row['sha256'],row['path']
assert len(old['source_locks'])==202 and len(world['old_Lab_locks'])==4263
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs','package.json','package-lock.json','tests','research/hunyuan-mt-primary-v1'],cwd=R).strip()
files=read(D/'acquisition.json')['files']+read(D/'configs-acquisition.json')['files'];assert len(files)==55
for row in files:
    p=R/row['path'];raw=p.read_bytes();assert len(raw)==row['bytes'] and sha(p)==row['sha256']
    if 'git_blob' in row:assert hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==row['git_blob']
inputs=b'\0'.join(r['path'].encode() for r in files)+b'\0'
ignored=subprocess.run(['git','check-ignore','-z','--stdin'],cwd=R,input=inputs,capture_output=True,check=True).stdout
assert {s.decode() for s in ignored.split(b'\0') if s}=={r['path'] for r in files}
repo_obs={
'IFMTBench/config.py':'Separate glossary gate and style/background classes; judge defaults are not proof of paper runtime.',
'IFMTBench/run_eval.py':'Composite key loader with md5 fallback and last-write wins; skip flag rebind after scoring import.',
'IFMTBench/eval/__init__.py':'Encoding marker only; no evaluation initialization logic.',
'IFMTBench/eval/scoring.py':'Missing/error rows excluded from mean; None dimensions skipped; empty composition one; zero prints N/A.',
'IFMTBench/eval/rule_validators.py':'Contains/shape checks cannot establish semantics; JSON null and empty Markdown data cases retained.',
'IFMTBench/eval/llm_judge.py':'Failed transport/parse returns None; numeric result not bounded; prompt targets constraints.',
'IFMTBench/requirements.txt':'requests/tqdm/dotenv only; dotenv no-op explicit in offline harness, not installed.',
'IFMTBench/data/sample_output.jsonl':'All five example rows only md5/response, not instruction_lang; examples not measured outputs.',
'IFMTBench/data/test_single_constraint.jsonl':'4506 parsed; semantic inspection only rows1,2,11; absent term_dict can fall back to judge.',
'IFMTBench/data/test_multi_constraint.jsonl':'2838 schema rows only, 406 unique md5; no item-level semantic reading.',
'LICENSE-IFMTBench.txt':'Lines1-45: CC-BY4.0 declaration applies to dataset; remainder not read.',
'train/README.md':'Two SFT entry families and illustrative hardware; not evidence all FCPT/RL stages open.',
'train/requirements.txt':'Minimum Transformers5.6/Torch2.10 differs from existing environment; no install.',
'train/data/example_data.jsonl':'100 rows counted; only first user/assistant pair read, not all training examples.',
'train/deepspeed_support/train.py':'MoE assistant mask starts after marker; training template flags; random-init fallback and checkpoint/dtype patches.',
'train/deepspeed_support/train_dense.py':'Dense assistant marker included; pad ignored; local weights required even though README resume guidance differs.',
'train/deepspeed_support/train_dense.sh':'4096-token/30-step full SFT demo, per-size GPU configuration and placeholder paths.',
'train/deepspeed_support/train_dense_lora.sh':'4096-token/30-step attention-projection LoRA, lr2e-4 and rank64.',
'train/deepspeed_support/train.sh':'8-GPU/50-step MoE demo; relative data path and specialized NIC settings require adaptation.',
'train/deepspeed_support/train_lora.sh':'8-GPU/200-step LoRA demo; ZeRO2 and q/k/v/o adapters, not FCPT.',
'train/deepspeed_support/ds_zero2_no_offload.json':'Stage2 auto batch configuration; fp16 false and no explicit bf16 block.',
'train/deepspeed_support/ds_zero3_no_offload.json':'Stage3 device none and gather16bit save true; not actual distributed test.',
'train/deepspeed_support/ds_zero3_offload.json':'Stage3 CPU optimizer/parameter offload, gather16bit save false.',
'train/llama_factory_support/hy_dense_1_8b_full_sft.yaml':'Full SFT,4096,one epoch,save_only_model false, eval commented.',
'train/llama_factory_support/hy_dense_1_8b_lora_sft.yaml':'LoRA rank64 alpha128,one epoch,4096, lr2e-4.',
'train/llama_factory_support/hy_v3_full_sft.yaml':'Full SFT three epochs,hy_v3_demo references missing relative example path.',
'train/llama_factory_support/hy_v3_lora_sft.yaml':'LoRA three epochs,hy_v3_translation references actual data/example path.',
'train/llama_factory_support/hy_dense_template.py':'Two dense registrations; file acknowledges7B multi-turn BOS discrepancy.',
'train/llama_factory_support/hy_v3_template.py':'Fixed no_think registration; EOS slot and stop string differ from current HF EOS spelling.',
'train/llama_factory_support/train_hy_dense.py':'Per-worker template registration and callback injection into LF run_sft.',
'train/llama_factory_support/train_hy_v3.py':'Per-worker MoE patches and run_exp wrapper; no family distillation loop.',
'train/llama_factory_support/hy_v3_patches.py':'Assumes5.8.1 conversion path in comments; router uses bias for choice and unmodified weights for normalized mixing.',
'train/llama_factory_support/dataset_info.json':'hy_v3_demo ../example_data differs from two entries using ../data/example_data.'}
scopes=[]
for row in files:
    rel=row['path'].split('.references/hunyuan-mt-code-v1/')[1];p=R/row['path'];state='full_text';extent=f'lines1-{len(p.read_text("utf8").splitlines())}';note='notes/training.md'
    if rel in repo_obs:
        obs=repo_obs[rel]
        if rel.startswith('IFMTBench/'):note='notes/evaluation.md'
        if rel in ['IFMTBench/data/test_single_constraint.jsonl','LICENSE-IFMTBench.txt','train/data/example_data.jsonl']:
            state='partial';extent={'IFMTBench/data/test_single_constraint.jsonl':'rows1,2,11 plus structural scan','LICENSE-IFMTBench.txt':'lines1-45','train/data/example_data.jsonl':'row1 plus structural scan'}[rel];note='notes/data-hf.md'
        if rel=='IFMTBench/data/test_multi_constraint.jsonl':state='structural_scan_only';extent='2838 JSON rows counted/keys inspected, not semantic reading';note='notes/data-hf.md'
    elif rel.startswith('hf/'):
        name=Path(rel).name;model=rel.split('/')[1];note='notes/data-hf.md'
        if name=='identity.json':state='identity_only';extent='commit and sibling filenames';obs='Fixed public HF revision; no weight acquisition.'
        elif name=='README.md':state='partial';extent='lines1-90';obs='Language/license metadata and series introduction; remaining usage/results not read.'
        elif name=='tokenizer_config.json':state='partial';extent='tokenizer class/BOS/EOS/PAD/max length/cleanup and named special token lookup; added-token list not individually read';obs='Different EOS/mask IDs across model sizes; huge max length sentinel is not tested capacity.'
        elif name=='config.json':obs={'Hy-MT2-1.8B':'32 layers hidden2048 Q16 KV4; tied embedding;262144 capacity field.', 'Hy-MT2-7B':'32 layers hidden4096 Q32 KV8; tied embedding;262144 capacity field.','Hy-MT2-30B-A3B':'48 layers hidden2048 Q32 KV4 head128;128 experts top8 shared1;first dense.'}[model]
        elif name=='special_tokens_map.json':obs='Full BOS/EOS/PAD spelling inspected; matches corresponding fixture template mapping.'
        elif name=='generation_config.json':obs='top_p .8 differs from README .6;7B EOS list includes extra stop ID.'
        elif name=='chat_template.jinja':obs={'Hy-MT2-1.8B':'Assistant prefix and trailing placeholder8 when not generation.','Hy-MT2-7B':'Repeated user BOS and extra0 boundary; no add_generation_prompt conditional.','Hy-MT2-30B-A3B':'no_think default; training adds think block/EOS; tools and reasoning branches read, only plain-text fixtures run.'}[model]
        else:raise AssertionError(rel)
    else:
        state='partial';note='notes/data-hf.md'
        if rel.endswith('tokenization_utils_base.py'):extent='lines2968-3149, apply_chat_template and next method header';obs='v5.6 return_dict True, explicit false returns input_ids; no full library runtime.'
        elif rel.endswith('loss_utils.py'):extent='lines1-69';obs='Causal shift and ignore_index -100; extracted two functions run on pure logits.'
        else:raise AssertionError(rel)
    scopes.append({'path':row['path'],'state':state,'extent':extent,'observation':obs,'note':'research/hunyuan-mt-code-v1/'+note})
counts=dict(Counter(r['state'] for r in scopes));assert counts=={'full_text':40,'partial':11,'structural_scan_only':1,'identity_only':3},counts
preservation={'passed':True,'old_source_locks':202,'old_lab_files':4263,'old_candidates':4,'old_experiment_design':True,'docs_labs_dependencies_tests_unchanged':True}
save(D/'source-check.json',{'passed':True,'new_sources':55,'old_sources':202,'combined':257,'reading_counts':counts,'preservation':preservation})
manifest={'version':'hunyuan-mt-code-v1','parent_commit':parent,'files':files,'source_locks':old['source_locks']+files,'reading_scopes':scopes,'reading_counts':counts,'new_full_papers':0,'new_Datawhale_credit':0,
 'candidates':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],'experiment_design':lock(D/'experiment-design.md'),'protocol':lock(D/'protocol_contract.py'),'notes':[lock(p) for p in sorted((D/'notes').glob('*.md'))],
 'checks':{'evaluation':30,'training':26,'original_contract':25,'total':81,'mock_judge_calls':9,'real_API_calls':0,'tensor_loss_calls':2,'tensor_autograd_calls':1,'model_forward':0,'optimizer_updates':0},
 'preservation':preservation,'formal_content':361,'navigation':7,'new_formal_pages':0,'new_lab':False,'weights_downloaded':0,'GPU_runs':0,'dependency_installs':0,'whole_book_complete':False,'public_release':False}
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:assert (D/'before'/rel).read_bytes()==(R/rel).read_bytes()==subprocess.check_output(['git','show',parent+':'+rel],cwd=R)
raw=(R/rels[3]).read_bytes().decode('utf8');original=json.loads(raw);family=next(f for f in original['families'] if f['family']=='混元 Hunyuan');entry=copy.deepcopy(next(e for e in family['entries'] if e['name']=='翻译与专用模型'))
entry['primary_acceptance']=entry['acceptance'];entry.update(state='adopted_code_checked_protocol_ready_original_lab_pending',reading='reading/hunyuan-mt-code-v1.md',manifest='manifests/hunyuan-mt-code-v1.json',acceptance='hunyuan-mt-code-acceptance-v1.json',next='按hunyuan-mt-code-v1/adoption-next.md直接实施原创预约通知数据/独立语义评分/小模型诊断与恢复，再四候选正式整合。')
entry['code_adoption']={'source_files':55,'reading_counts':counts,'checks':81,'mock_judge_calls':9,'tensor_loss_calls':2,'tensor_autograd_calls':1,'model_forward':0,'optimizer_updates':0,'original_contract_implemented':True,'full_semantic_scorer':False,'new_lab':False,'formal_integration':False,'data_rows_structurally_scanned':7344,'unique_md5':1081}
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "翻译与专用模型"'));_,el=json.JSONDecoder().raw_decode(frag[es:]);frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for a,b in [(family['state'],'language_multimodal_formal_done_translation_code_adopted_original_lab_pending'),(family['next'],entry['next'])]:
    token=json.dumps(a,ensure_ascii=False);front,back=frag.rsplit(token,1);frag=front+json.dumps(b,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-mt-code-v1.md"'+m[1]+m[2]+']',frag);newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
assert {k:v for k,v in original.items() if k!='families'}=={k:v for k,v in updated.items() if k!='families'}
for a,b in zip(original['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='翻译与专用模型':assert ae==be
        for k in a.keys()-{'state','next','entries','reading_records'}:assert a[k]==b[k]
summary='''
> **最新续作定位（混元翻译代码采用与评分合同）**：2026-10-25，Goal active，父d1ac704e。55新缓存/40全文文件11部分1仅数据结构扫描3身份；无新论文/Datawhale信用。三HF配置/模板与固定评测/SFT入口已采用，详reading/hunyuan-mt-code-v1.md及对应acceptance。

> **实际检查**：30评分路径+26模板mask/loss+25原创合同，共81组；9模拟裁判、0真实API，2纯logits loss/1tensor backward、0神经模型/更新。7344行结构扫描对应1081个md5，未冒称逐条语义通读。skip、缺失分母、None合成与模板版本边界已复现；合同保留评分未知上下界。三篇修订/一代保持的四候选v2共24答案7公式15链接通过。

> **直接下一与边界**：按hunyuan-mt-code-v1/adoption-next.md直接实施原创预约通知数据/独立语义评分/教师学生和恢复；协议v2已有身份/JSON/得分界限原型，尚无语义AST/新Lab/训练。正式361+7、旧202源锁/Lab4263文件/4候选/旧设计/依赖保持。完整BPE、LF/DeepSpeed/GPU未跑，无权重/安装/费用/代理/试听/浏览器。全家族17方向/Datawhale逐篇与整书公开验收继续，私有备份，未公开/complete。

'''
save(R/'research/manifests/hunyuan-mt-code-v1.json',manifest)
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode('utf8')+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元翻译代码采用与评分合同\n\n'+summary.replace('> **','**').rstrip()+'\n').encode('utf8'))
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'maintenance-update.json',{'passed':True,'files':[lock(R/rel) for rel in rels],'other_families_and_entries_preserved':True})
save(R/'research/hunyuan-mt-code-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal':'active','parent_commit':parent,'passed_code_adoption_batch':True,'formal_acceptance':False,
 'new_sources':55,'reading_counts':counts,'checks':manifest['checks'],'data_rows':7344,'unique_md5':1081,'candidates':4,'changed_candidates':3,'sections':32,'answers':24,'formulas':7,'local_links':15,
 'preservation':preservation,'formal_content':361,'navigation':7,'new_lab':False,'full_BPE_executed':False,'Trainer_LF_DeepSpeed_executed':False,'new_full_papers':0,'new_Datawhale_credit':0,'whole_book_complete':False,'public_release':False,'old_authorization_extended':False,
 'evidence':[lock(R/'research/manifests/hunyuan-mt-code-v1.json'),lock(R/'research/reading/hunyuan-mt-code-v1.md'),lock(D/'adoption-next.md')]+[lock(p) for p in sorted(D.glob('*.json'))]})
print(json.dumps({'passed':True,'new_sources':55,'reading_counts':counts,'checks':81,'formal_content':361,'goal':'active'}))
