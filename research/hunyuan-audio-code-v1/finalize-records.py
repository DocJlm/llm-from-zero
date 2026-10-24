from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-code-v1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(j,f,ensure_ascii=False,indent=2);f.write('\n')
rows=read(D/'source-identities-v3.json');assert len(rows)==41
for row in rows:
 p=R/row['path'];assert sha(p)==row['sha256'];rel=p.relative_to(C).as_posix();fam,sub=rel.split('/',1)
 repo,commit=('HunyuanVideo-Foley','df7b005b5023df2a9b73e1d66dd51d452799884e') if fam=='foley' else ('AuK','370b4d922157289d33ca19dbd566c741e67146c0')
 row['url']=f'https://github.com/Tencent-Hunyuan/{repo}/blob/{commit}/{sub}';row['raw_url']=f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{commit}/{sub}'
oldmanifest=read(R/'research/manifests/hunyuan-audio-primary-v1.json');oldby={x['path']:x for x in oldmanifest['files']}
selected=['foley/configs/hunyuanvideo-foley-xl.yaml','foley/configs/hunyuanvideo-foley-xxl.yaml','hf/foley/config.yaml','hf/auk/config.yaml','hf/auk-flash/config.yaml','foley/LICENSE','foley/NOTICE','auk/LICENSE','foley/tree.json','auk/tree.json','papers/foley-v1.pdf','papers/auk-v1.pdf']
locks=[]
for rel in selected:
 name='.references/hunyuan-audio-primary-v1/'+rel;old=oldby[name];p=R/name;assert sha(p)==old['sha256'];locks.append({'path':name,'sha256':old['sha256'],'scope':'prior identity reused; no new full-reading credit'})
save(R/'research/manifests/hunyuan-audio-code-v1.json',{'parent':read(D/'start.json')['parent_commit'],'cache_not_committed':True,'files':rows,'count':len(rows),'bytes':sum(x['bytes'] for x in rows),'full_text':37,'partial_text':4,'selected_prior_identity_locks':locks,'old_entire_cache_rehashed':False})
contracts=read(D/'cpu-contracts-v2.json');failed_index=next(i+1 for i,x in enumerate(contracts['checks']) if x['name']=='PE content duration uses word estimate, not UTF8 ratio');assert failed_index==53
save(D/'execution-accounting.json',{'v1':{'exit_code':1,'source':'check-cpu-contracts-v1.py','source_sha256':sha(D/'check-cpu-contracts-v1.py'),'traceback_assertion_index':53,'checks_before_failure':52,'small_component_forwards_completed':6,'autograd_calls_completed':4,'count_basis':'saved source control flow and terminal traceback after all six component/four autograd call sites; v1 did not emit a final JSON summary'},'v2':{'exit_code':0,'checks':63,'small_component_forwards':contracts['actual_small_component_forward_calls'],'autograd_calls':contracts['autograd_calls'],'driver_calls':contracts['stand_in_driver_calls'],'report':'cpu-contracts-v2.json'},'total_small_component_forwards':12,'total_autograd_calls':8,'total_driver_calls':{k:v*2 for k,v in contracts['stand_in_driver_calls'].items()},'optimizer_updates':0,'complete_model_forward':0,'rule_WAV_memory_roundtrips':8,'rule_WAV_saved':False,'media_listened':False,'GPU':0,'weights_downloaded':0,'new_dependencies':0,'inference_API':0,'new_agents':0,'fees':0})
maint=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for n in maint:assert (R/n).read_bytes()==(D/'before'/n).read_bytes()
block='''> **最新续作定位（混元声音采用源码与完整设计完成）**：2026-10-25，Goal active，父ee354be8。41固定源（37全文/4部分），63CPU检查、41设计预检；三候选v2各8节6题/共5公式。详reading/hunyuan-audio-code-v1.md与hunyuan-audio-code-acceptance-v1.json。
>
> **直接下一**：按hunyuan-audio-code-v1/adoption-next.md实施拟用Lab153“敲对拍点，保留背景”。768世界/6144请求、模板隔离、两组完整2000步三seed、训练采样恢复与文件联合评分已有设计；当前尚无Lab153实现目录。正式仍345+7，再接声音专题/两带读/Lab正式页及交互。
>
> **证据与边界**：两轮合计12真实小组件顶层前向/8autograd/0更新；CFM/视频读者/ODE替身另记，8规则PCM只内存回读，无新听核。Foley插值/同步/时间、AuK softmax/语义音频/CFG等价/分流默认已核；v1精确浮点比较失败保留，v2容差修正通过。旧正文/Lab与primary候选未改；无新GPU/API/权重/安装/代理/费用。旧试听审阅不扩，无新browser/preview，旧Chrome空白页关闭未知。全部家族/17方向/Datawhale/公开验收继续，私有备份，未complete。
>

'''
for n in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
 p=R/n;b=p.read_bytes();i=b.index(b'\n')+1;p.write_bytes(b[:i]+b'\r\n'+block.replace('\n','\r\n').encode()+b[i:])
with (R/'research/implementation-log.md').open('ab') as f:f.write(('\n\n## 2026-10-25：混元声音采用源码、三候选v2与原创完整设计\n\n'+block.replace('> ','').replace('>\n','\n').rstrip()+'\n').encode('utf8'))
p=R/'research/model-source-inbox.json';old=p.read_bytes().decode('utf8');j=json.loads(old);family=next(x for x in j['families'] if x['family']=='混元 Hunyuan');entry=next(x for x in family['entries'] if x['name']=='视频与声音');before_family=json.loads(json.dumps(family,ensure_ascii=False))
entry.update({'state':'video_formal_done_audio_adopted_code_candidates_v2_and_complete_experiment_design_done_implementation_formal_pending','next':'按hunyuan-audio-code-v1/adoption-next.md实施原创Lab153，再三正文与实验正式页/交互，继续全书既定范围。','audio_primary_reading':entry['audio_reading'],'audio_reading':'reading/hunyuan-audio-code-v1.md','audio_acceptance':'hunyuan-audio-code-acceptance-v1.json','audio_adoption_next':'hunyuan-audio-code-v1/adoption-next.md','audio_experiment_design':'hunyuan-audio-code-v1/experiment-design.md','audio_experiment_implemented':False,'audio_small_component_forwards_this_batch':12,'audio_optimizer_updates_this_batch':0})
for s in entry['sources']:
 if s['name']=='HunyuanVideo-Foley':s['reading']='v1_report_and_primary_scope_read;18_adopted_code_files_16_full_2_partial;bounded_CPU_contracts;no_full_model_or_media_hearing'
 if s['name']=='AuK':s['reading']='v1_report_and_primary_scope_read;23_adopted_code_files_21_full_2_partial;bounded_CPU_contracts;no_full_model_or_media_hearing'
family['state']='language_OCR_image_video_formal_done_audio_adopted_code_design_done_implementation_formal_and_remaining_pending'
family['next']='实施原创音画时间/选择性修改Lab153完整CPU流程，再声音正式页/交互；其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收继续。'
new_records=['reading/hunyuan-audio-code-v1.md','reading/hunyuan-audio-code-files-v1.jsonl'];family['reading_records']+=new_records
# Replace only the intended object and leaf strings, retaining unrelated formatting.
a=old.rfind('{',0,old.index('"name": "视频与声音"'));_,length=json.JSONDecoder().raw_decode(old[a:]);b=a+length
lines=json.dumps(entry,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+'\r\n'+'\r\n'.join('        '+line for line in lines[1:]);new=old[:a]+replacement+old[b:]
fa=new.rfind('{',0,new.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(new[fa:]);part=new[fa:fa+fl]
for k in ['state','next']:
 needle=json.dumps(k)+': '+json.dumps(before_family[k],ensure_ascii=False);value=json.dumps(k)+': '+json.dumps(family[k],ensure_ascii=False);assert part.count(needle)==1;part=part.replace(needle,value)
needle='        "reading/hunyuan-auk-v1-pages.jsonl"\r\n';assert part.count(needle)==1
part=part.replace(needle,needle[:-2]+',\r\n'+',\r\n'.join('        '+json.dumps(x) for x in new_records)+'\r\n');new=new[:fa]+part+new[fa+fl:];assert json.loads(new)==j;p.write_bytes(new.encode())
save(D/'maintenance-update.json',{'files':[{'path':n,'before_sha256':sha(D/'before'/n),'after_sha256':sha(R/n)} for n in maint],'other_families_unchanged':True,'formal':345,'navigation':7})
print(json.dumps({'sources':41,'full':37,'partial':4,'prior_locks':len(locks),'small_component_calls':12,'maintenance_files':4}))
