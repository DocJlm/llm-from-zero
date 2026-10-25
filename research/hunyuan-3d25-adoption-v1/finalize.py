from pathlib import Path
import json,hashlib,datetime,subprocess,re
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
for label in ['acquisition-v1','extraction-v1','render-v1','render-extra-v1','render-tables-v1','math-v1','candidates-v1','reading-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
manifest=read(R/'research/manifests/hunyuan-3d25-adoption-v1.json')
for x in manifest['files']+manifest['candidate_files']+[manifest[k] for k in ['source_notes','experiment_design','reused_standard','standard_selected_extraction','previous_2_5_reading','paper_extraction']]:
    assert lock(R/x['path'])['sha256']==x['sha256'],x['path']
maths=read(D/'math-checks.json');assert len(maths['checks'])==15 and all(x['passed'] for x in maths['checks'])
cand=read(D/'candidate-check.json')['candidates'];assert len(cand)==5 and sum(x['formulas'] for x in cand)==10 and sum(x['local_links'] for x in cand)==14
revisions=read(D/'candidate-revisions.json')
for x in revisions:
    for k in ['current','previous']:
        if x[k]:assert lock(R/x[k]['path'])['sha256']==x[k]['sha256']
assert sum(x['byte_identical_to_previous'] for x in revisions)==2
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert old==(R/rel).read_bytes()
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（混元2.5带读与原创三维实验协议）**：2026-10-25，Goal active，父ec6be4ec。RomanTex v1/MaterialMVP v2/FlashVDM v2采用范围实际读23文本页、19图页，三篇均部分阅读；glTF新读坐标/单位段与B.3，0全文/新Datawhale信用。见reading/hunyuan-3d25-adoption-v1.md与hunyuan-3d25-adoption-acceptance-v1.json。

> **写作与检查**：补2.5独立带读，五候选40节30题/10显示公式/14本地链接通过；15原创NumPy算术/反例检查，0神经/梯度/更新。实验完整协议v1已写定两视图条件、厚牌环把与星标签、材质/照明、划分、两模型及对照、CPU到多GPU预算、恢复、隔离、回读评分与包外重建；尚无实验代码/数据/新Lab，设计不等于实验验收。

> **直接下一**：按hunyuan-3d25-adoption-v1/adoption-next.md与experiment-design.md实现原创实验，先解析/评分正负对照，再12步诊断/恢复/文件与包外验证，五篇与实验共同正式集成。正式349+7不变，World正文仍未读。MaterialMVP后修订不倒填2.5；LATTICE与第三embedding未公开处不补写。无权重/安装/代理/API/GPU/费用/浏览器；旧审阅试听不扩用。全部家族/17方向/逐篇/公开验收继续，保持私有备份，未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next'];entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
for src in entry['sources']:
    if src['name']=='Hunyuan3D-2.5 report':src['reading']='all14_text_pages;8_visual_pages_reused;RomanTex_v1_MaterialMVP_v2_FlashVDM_v2_selected_pages_read;no_complete_architecture_or_code_claim'
entry.update(state='five_3D_candidates_and_original_experiment_protocol_v1_done_implementation_formal_pending',
 next='按hunyuan-3d25-adoption-v1/adoption-next.md实现原创三维实验、小规模验证及五篇正式集成，再世界表示。',
 reading='reading/hunyuan-3d25-adoption-v1.md',manifest='manifests/hunyuan-3d25-adoption-v1.json',acceptance='hunyuan-3d25-adoption-acceptance-v1.json',
 adoption_2_5_reading_counts=manifest['reading_counts'],adoption_2_5_arithmetic_checks=15,
 experiment_full_design_complete=True,experiment_design='hunyuan-3d25-adoption-v1/experiment-design.md',
 experiment_implemented=False,experiment_design_execution_validated=False,new_neural_calls=0,new_autograd_calls=0,new_optimizer_updates=0,
 candidates=['hunyuan-3d25-adoption-v1/candidates/'+p.name for p in sorted((D/'candidates').glob('*.md'))])
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_five_candidates_protocol_done_implementation_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    before,after=frag.rsplit(token,1);frag=before+json.dumps(new,ensure_ascii=False)+after
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d25-adoption-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元2.5带读与原创三维实验协议\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode())
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_old_candidates_unchanged':True,
 'before_files_match_parent':[lock(D/'before'/x) for x in rels],'other_families_and_Hunyuan_entries_unchanged':True})
save(D/'maintenance-update.json',{'files':[lock(R/x) for x in rels],'old_markdown_bytes_retained':True,'scope':'3D entry and Hunyuan family state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/('research/reading/hunyuan-3d25-adoption-v1'+ext)) for ext in ['.md','.jsonl']]+[lock(R/'research/manifests/hunyuan-3d25-adoption-v1.json'),lock(D/'experiment-design.md'),lock(D/'adoption-next.md')]
save(R/'research/hunyuan-3d25-adoption-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','passed_selected_reading_and_draft_design_batch':True,'source_reading_counts':manifest['reading_counts'],
 'new_full_paper_credit':0,'new_Datawhale_credit':0,'arithmetic_checks':15,'execution_counts':maths['counts'],
 'candidates':5,'sections':40,'answers':30,'strict_formulas':10,'local_links':14,
 'full_experiment_protocol_v1_written':True,'experiment_implemented':False,'full_experiment_acceptance':False,'new_lab_number':None,
 'formal_content':349,'navigation':7,'new_formal_pages':0,'family_complete':False,'whole_book_complete':False,
 'public_release':False,'browser_preview_started':False,'evidence':evidence})
print(json.dumps({'passed':True,'candidate_chapters':5,'math_checks':15,'experiment_protocol':'v1_written_not_implemented','goal':'active'}))
