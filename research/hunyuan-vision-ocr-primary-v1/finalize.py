from pathlib import Path
import json,hashlib,subprocess,copy
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-vision-ocr-primary-v1'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,v):
    with p.open('x',encoding='utf8') as f:json.dump(v,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
for label in ['intake-v1','primary-v1','extraction-v4','render-ocr10-v1','render-ocr15-v1','numeric-v1','preservation-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
for label in ['supplements-v1','extraction-v2','extraction-v3']:assert read(D/(label+'.status.json'))['exit_code']==1,label
pres=read(D/'preservation-check.json');assert pres['passed']
file_log=R/'research/reading/hunyuan-vision-ocr-files-v1.jsonl';files=[json.loads(s) for s in file_log.read_text(encoding='utf8').splitlines()]
assert len(files)==16 and sum(x['status'].startswith('full_') for x in files)==15
for x in files:assert rec(R/x['path'])['sha256']==x['sha256']
for name,n in [('hunyuan-ocr10-pages-v1.jsonl',36),('hunyuan-ocr15-pages-v1.jsonl',41)]:
    rows=[json.loads(s) for s in (R/'research/reading'/name).read_text(encoding='utf8').splitlines()];assert [x['page'] for x in rows]==list(range(1,n+1))
    for x in rows:
        p=R/(x['text_path'] if 'text_path' in x else x['text']['path']); expected=x['text_sha256'] if 'text_sha256' in x else x['text']['sha256'];assert rec(p)['sha256']==expected
visual=read(D/'visual-reading-v1.json');assert len(visual['records'])==37 and visual['paper_pages']==31
for x in visual['records']:assert rec(R/x['image']['path'])['sha256']==x['image']['sha256'] and x['status']=='actually_viewed'
assert read(D/'numeric-evidence-v1.json')['passed'] and read(D/'teaching-fixtures-v1.json')['passed']
# Preserve raw acquisition records locally; publish no ephemeral challenge query state.
redactions=[];raw=C/'acquisition-private-metadata';raw.mkdir(exist_ok=False)
for name in ['acquisition-heads.json','acquisition-intake.json']:
    p=D/name;v=read(p);original=p.read_bytes();(raw/name).write_bytes(original)
    def clean(x):
        if isinstance(x,dict):
            for key,value in list(x.items()):
                if key=='final_url' and isinstance(value,str) and 'poc_token=' in value:
                    x[key]=value.split('?',1)[0];x['redirect_query_omitted']='Ephemeral environmental-verification query state; original retained only in ignored local metadata'
                else:clean(value)
        elif isinstance(x,list):
            for y in x:clean(y)
    clean(v);p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf8');redactions.append({'public_metadata':rec(p),'local_raw_metadata':rec(raw/name),'response_body_unchanged':True})
put(D/'metadata-redaction.json',redactions)
cache=[rec(p) for p in sorted(C.rglob('*')) if p.is_file()];put(D/'cache-file-index.json',cache)
identities=read(D/'acquisition-intake.json')['identities'];hf=read(C/'hf/metadata.json')['sha']
assert hf=='47644ecc4fc854efa4f505155158831f36773ee4'
reading_paths=['research/reading/hunyuan-vision-ocr-primary-v1.md','research/reading/hunyuan-vision-ocr-files-v1.jsonl','research/reading/hunyuan-ocr10-pages-v1.jsonl','research/reading/hunyuan-ocr15-pages-v1.jsonl']
lock=[rec(R/p) for p in reading_paths]+[rec(D/p) for p in ['adoption-next.md','teaching-adoption.md','visual-reading-v1.json','numeric-evidence-v1.json','teaching-fixtures-v1.json','hy2-source-gap.json']]
put(D/'final-draft-source-lock.json',lock)
manifest={'date':'2026-10-24','parent_commit':parent,'identities':identities,'HF':{'repo':'tencent/HunyuanOCR','sha':hf,'root_version':'1.5','old_subfolder':'v1.0'},'papers':[{'arxiv':'2511.19575v2',**rec(C/'papers/ocr10-v2.pdf'),'text_pages_read':36,'visual_pages':14},{'arxiv':'2607.04884v3',**rec(C/'papers/ocr15-v3.pdf'),'text_pages_read':41,'visual_pages':17}],'reading_logs':[rec(R/p) for p in reading_paths],'cache_index':rec(D/'cache-file-index.json'),'cache_file_count':len(cache),'acquisition_records':[rec(D/p) for p in ['acquisition-intake.json','acquisition-heads.json','acquisition-primary.json','acquisition-hf.json','acquisition-supplements.json']],'extraction':rec(D/'paper-extraction-v4.json'),'visual':rec(D/'visual-reading-v1.json'),'reading_is_not_acquisition':True,'unread_policy':'Cache files without explicit full/partial reading or visual record remain acquired/derived only; not credited as read. HTML challenge is not the HY2 article.','license':'OCR community license read; upstream snapshots/PDFs/images/code/weights not redistributed. Only original notes and metadata committed.','Datawhale_new_credit':0,'external_cited_paper_credit':0}
put(R/'research/manifests/hunyuan-vision-ocr-primary-v1.json',manifest)
accept={'date':'2026-10-24','parent_commit':parent,'passed':True,'scope':'Source-reading batch and arithmetic/handwritten diagnostic fixtures only; not formal-page or model acceptance','goal':'active','full_text_files':15,'partial_text_files':1,'report_text_pages':77,'report_visual_pages':31,'demo_images':5,'inspection_crops':1,'numeric':'hunyuan-vision-ocr-primary-v1/numeric-evidence-v1.json','teaching_fixtures':'hunyuan-vision-ocr-primary-v1/teaching-fixtures-v1.json','failures_retained':['primary-v1 contained a bounded PDF acquisition failure despite aggregate exit0; later acquired under raised limit','supplements-v1 exit1 after successful downloads during text decoding','extraction-v2 missing sibling pdftotext','extraction-v3 strict decode of separately encoded surrogate pair','one direct read attempted nonexistent docs/inference/benchmark.md; corrected to docs/benchmark.md and read fully'],'formal_content':333,'navigation':7,'Lab150':{'full_design':False,'implementation':False,'direction_draft':'hunyuan-vision-ocr-primary-v1/teaching-adoption.md'},'preservation':pres,'cache_files':len(cache),'new_neural_calls':0,'optimizer_updates':0,'model_weight_downloads':0,'dependency_installs':0,'GPU_runs':0,'inference_API_calls':0,'new_agents':0,'incurred_cloud_GPU_fees':0,'new_Datawhale_credit':0,'HY2_original_read':False,'old_audio_and_review_authorization_extended':False,'browser_or_preview_started':False,'next':'hunyuan-vision-ocr-primary-v1/adoption-next.md','public_release':False}
put(R/'research/hunyuan-vision-ocr-primary-acceptance-v1.json',accept)
# Preserve maintenance history, modify only current Hunyuan vision/OCR intake object.
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for p in maintenance:assert (R/p).read_bytes()==(D/'before'/p).read_bytes(),p
notice='''> **最新续作定位（混元视觉/OCR首批原文核读完成）**：2026-10-24，Goal active，父7812f87f。两版OCR报告77页文字/31页图表，15完整文件+1部分、5演示图+1裁剪已按范围核读；详reading/hunyuan-vision-ocr-primary-v1.md与hunyuan-vision-ocr-primary-acceptance-v1.json。正式333+7不变，Lab150仅采用方向草案，尚无完整设计/实现。
>
> **发现与直接下一**：Vision示例13误读10导致14pp算成17；OCR版本/草稿初始化与K、速度wall/latency口径、reward与处理器边界分别保留。HY2仍验证页，已完成有界调查，不重复阻塞。按hunyuan-vision-ocr-primary-v1/adoption-next.md核必要源码/小CPU合同→候选正文与Lab150完整设计/实现，再其他多模态/家族/Datawhale/整书验收公开。
>
> **保持**：2552旧缓存/65历史/五旧Lab/十九候选锁/145正式源/51张量均未改；新来源索引与失败记录保留。0神经/更新/GPU/推理API/权重/安装/新代理/费用，旧听核/审阅不扩。无browser/preview；持续私有备份，未公开或complete。
>

'''
p=R/'HANDOFF.md';b=p.read_bytes();pos=b.index(b'\n')+1;p.write_bytes(b[:pos]+b'\n'+notice.encode()+b[pos:])
p=R/'research/first-edition-remaining-20261021.md';b=p.read_bytes();pos=b.index(b'\n')+1;p.write_bytes(b[:pos]+b'\n'+('> 2026-10-24续更：混元视觉/OCR两版原文77页与31页图表、15完整文件/1部分已读；必要采用源码与Lab150完整设计/实现待续，正式333+7保持。HY2有界重查仍验证页。下一hunyuan-vision-ocr-primary-v1/adoption-next.md，全部既定多模态/家族/Datawhale/验收公开范围保留；Goal active，持续私有备份。\n\n').encode()+b[pos:])
p=R/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n## 2026-10-24 混元视觉/OCR原文与图表核读\n\n父7812f87f；固定Vision61895cec/OCR1ef4179e/HF47644ecc。OCR1.0 v2/1.5 v3全部77物理页文字、31原页图表、5演示图/1派生裁剪；15完整文件与1部分按台账记录。原文版本/表格口径/示例误读如实保留，算术与手写评分例通过，不是模型运行。HY2有界重查仍环境验证。未读源码/模板仍未读；Lab150只有采用方向。详reading/hunyuan-vision-ocr-primary-v1.md及对应验收JSON。旧2552缓存、65历史、五Lab、十九候选锁、145正式源、51张量保持；正式333+7。0神经/更新/GPU/API/权重/依赖安装/新代理/费用，无browser/preview，旧听核/审阅不扩。下一adoption-next.md；Goal active，私有备份，未公开。\n').encode())
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode('utf8');decoder=json.JSONDecoder();label=s.index('"family": "混元 Hunyuan"');start=s.rfind('{',0,label);old,used=decoder.raw_decode(s[start:]);end=start+used;part=s[start:end];oldentry=next(x for x in old['entries'] if x['name']=='视觉理解与OCR');entry=copy.deepcopy(oldentry)
entry.update(state='primary_reports_and_scoped_docs_read_adoption_code_and_original_lab_pending',reading='reading/hunyuan-vision-ocr-primary-v1.md',acceptance='hunyuan-vision-ocr-primary-acceptance-v1.json',next='按hunyuan-vision-ocr-primary-v1/adoption-next.md核必要采用源码、形成正文与原创Lab150完整设计/实现，再正式集成。',HY2_bounded_recheck='hunyuan-vision-ocr-primary-v1/hy2-source-gap.json',paper_text_pages=77,paper_visual_pages=31,formal_integration=False,Lab150_state='direction_draft_only_no_full_design_or_code',inference_executed=False)
entry['sources'][0]['reading']='full_README_and_four_demo_images; no_report_or_implementation_in_pinned_tree'
entry['sources'][1]['reading']='OCR1.0v2_36_and_1.5v3_41_text_pages; selected_figures_and_docs; implementation_pending'
entry['HF']={'repo':'tencent/HunyuanOCR','sha':hf,'root':'1.5','old_subfolder':'v1.0','reading':'four_configs_and_dflash_README_only; no_weights_or_execution'}
label=part.index('"name": "视觉理解与OCR"');a=part.rfind('{',0,label);_,used=decoder.raw_decode(part[a:]);b=a+used;nl='\r\n' if '\r\n' in part else '\n'
def fmt(v,indent):
    lines=json.dumps(v,ensure_ascii=False,indent=2).splitlines();return lines[0]+''.join(nl+' '*indent+x for x in lines[1:])
part=part[:a]+fmt(entry,8)+part[b:]
for key,value in [('state','language_formal_scopes_done_vision_OCR_primary_read_remaining_adoption_multimodal'),('next','先完成视觉/OCR必要源码与原创实验/正文，再其他混元多模态、其余家族、Datawhale与整书验收公开。HY2待新线索或最终刷新。'),('last_checked','2026-10-24'),('reading_records',old['reading_records']+['reading/hunyuan-vision-ocr-primary-v1.md','reading/hunyuan-vision-ocr-files-v1.jsonl','reading/hunyuan-ocr10-pages-v1.jsonl','reading/hunyuan-ocr15-pages-v1.jsonl'])]:
    k=part.rindex('"'+key+'":');a=part.index(':',k)+1
    while part[a].isspace():a+=1
    _,used=decoder.raw_decode(part[a:]);part=part[:a]+fmt(value,4)+part[a+used:]
updated=s[:start]+part+s[end:];new=json.loads(updated);prior=json.loads(s);family=next(x for x in new['families'] if x['family']=='混元 Hunyuan')
assert [x for x in family['entries'] if x['name']!='视觉理解与OCR']==[x for x in old['entries'] if x['name']!='视觉理解与OCR']
assert [x for x in new['families'] if x['family']!='混元 Hunyuan']==[x for x in prior['families'] if x['family']!='混元 Hunyuan']
assert updated[:start]==s[:start] and updated[start+len(part):]==s[end:];p.write_bytes(updated.encode())
assert (R/'research/implementation-log.md').read_bytes().startswith((D/'before/research/implementation-log.md').read_bytes())
put(D/'maintenance-preservation.json',{'passed':True,'other_families_and_Hunyuan_entries_unchanged':True,'outside_Hunyuan_raw_bytes_unchanged':True,'log_append_only':True,'files':[{'before':rec(D/'before'/p),'after':rec(R/p)} for p in maintenance]})
put(D/'completion-state.json',{'goal':'active','parent_commit':parent,'research_batch_complete':True,'entire_book_complete':False,'formal_content':333,'navigation':7,'cache_files':len(cache),'next':'adoption-next.md','live_processes':[],'private_commit_and_push':'pending_at_creation_verify_terminal_separately'})
print({'passed':True,'cache_files':len(cache),'reading_files':15,'partial':1,'text_pages':77,'visual_pages':31,'draft_lock':len(lock),'formal_content':333,'goal':'active'})
