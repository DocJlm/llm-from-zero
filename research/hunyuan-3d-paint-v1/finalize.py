from pathlib import Path
import datetime,hashlib,json,re,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
for label in ['acquisition-v1','paint-check-v1','candidate-revision-v1','candidates-v1','reading-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
manifest=read(R/'research/manifests/hunyuan-3d-paint-v1.json')
for x in manifest['files']+manifest['reused_source']+manifest['candidate_files']+[manifest['source_notes']]:assert lock(R/x['path'])['sha256']==x['sha256']
checks=read(D/'paint-checks-v1.json');assert checks['status']=='passed' and len(checks['checks'])==36 and all(x['passed'] for x in checks['checks'])
for x in checks['bindings']:assert lock(R/x['path'])['sha256']==x['sha256']
for x in read(D/'candidate-revisions.json'):
    assert lock(R/x['previous_path'])['sha256']==x['previous_sha256']
    assert lock(R/x['new_path'])['sha256']==x['new_sha256']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（混元三平面查询与2.0 Paint）**：2026-10-25，Goal active，父ceba7e15。13新源锁中11全文/1部分/1未读，旧OSG源复用不增信用。见reading/hunyuan-3d-paint-v1.md与hunyuan-3d-paint-acceptance-v1.json。

> **检查与写作**：36CPU检查通过，59参数场解码器2顶层前向/6内部SDF/8内部MLP、1autograd、0更新；注意力/UNet记录器单列。三候选各8节6题、5公式/5本地链接通过，正式349+7不变。实际六相机、12潜通道、参考t0、Turbo10点、未启神经超分、UV顺序与平方倒数补洞已写清。

> **直接下一与保持**：按hunyuan-3d-paint-v1/adoption-next.md进2.1 PBR共享参考/3D RoPE/通道与导出，补2.5必要来源和两独立带读，再完整原创实验。暂无完整设计/新Lab；World正文未读、2.5未知不补写。docs/labs与旧三候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；全部家族/17方向/逐篇/公开验收继续，私有备份未公开/complete。

'''
# Finish validating the complete edit before touching maintenance files.
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw)
family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan');old_state=family['state'];old_next=family['next']
entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
for src in entry['sources']:
    if src['name']=='Hunyuan3D-1':src['reading']='fixed_report_English_README_selected_shape_and_plane_query_read;exact_scope_in_manifests'
    if src['name']=='Hunyuan3D-2':src['reading']='fixed_report_English_README_selected_shape_Paint_bake_read;exact_scope_in_manifests'
entry.update(state='shape_and_2_0_Paint_adopted_code_three_candidates_done_PBR_experiment_formal_pending',
    reading='reading/hunyuan-3d-paint-v1.md',manifest='manifests/hunyuan-3d-paint-v1.json',acceptance='hunyuan-3d-paint-acceptance-v1.json',
    next='按hunyuan-3d-paint-v1/adoption-next.md核2.1 PBR/RoPE/UV与2.5必要来源，补两带读并完成原创实验，再世界表示。',
    paint_selected_source_reading_counts=manifest['reading_counts'],paint_source_files_locked=13,paint_CPU_checks=36,
    new_neural_calls=2,new_autograd_calls=1,new_optimizer_updates=0,code_full_read=False,formal_integration=False,
    experiment_full_design_complete=False,experiment_implemented=False,
    candidates=['hunyuan-3d-paint-v1/candidates/'+p.name for p in sorted((D/'candidates').glob('*.md'))])
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_shape_Paint_code_done_PBR_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    before,after=frag.rsplit(token,1);frag=before+json.dumps(new,ensure_ascii=False)+after
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-paint-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元三平面查询与Paint发布实现\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_and_old_candidates_unchanged':True,
    'before_files_match_parent':[lock(D/'before'/p) for p in rels],'other_families_and_Hunyuan_entries_unchanged':True})
save(D/'maintenance-update.json',{'files':[lock(R/p) for p in rels],'old_markdown_bytes_retained':True,'inbox_scope':'3D entry and Hunyuan family state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/reading/hunyuan-3d-paint-v1.jsonl'),lock(R/'research/reading/hunyuan-3d-paint-v1.md'),lock(R/'research/manifests/hunyuan-3d-paint-v1.json')]
save(R/'research/hunyuan-3d-paint-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':parent,'goal':'active','passed_adopted_Paint_research_batch':True,'source_reading_counts':manifest['reading_counts'],'CPU_checks':36,
    'execution_counts':checks['counts'],'field_fixture_parameters':59,'complete_Paint_inference_or_quality':False,
    'candidate_chapters':3,'candidate_sections':24,'candidate_answers':18,'strict_formulas':5,'local_links':5,
    'formal_content':349,'navigation':7,'new_formal_pages':0,'new_Datawhale_credit':0,'new_paper_reading_credit':0,
    'PBR_code_complete':False,'full_experiment_design':False,'new_lab_number':None,'family_complete':False,
    'whole_book_complete':False,'public_release':False,'browser_preview_started':False,'evidence':evidence})
print(json.dumps({'passed':True,'sources':13,'CPU_checks':36,'candidates':3,'goal':'active'}))
