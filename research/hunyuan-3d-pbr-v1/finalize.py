from pathlib import Path
import datetime,hashlib,json,re,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists();p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
for label in ['acquisition-v1','extra-v1','pbr-check-v1','candidate-revision-v1','candidates-v1','reading-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
manifest=read(R/'research/manifests/hunyuan-3d-pbr-v1.json')
for x in manifest['files']+manifest['candidate_files']+[manifest['source_notes']]:assert lock(R/x['path'])['sha256']==x['sha256']
checks=read(D/'pbr-checks-v1.json');assert checks['status']=='passed' and len(checks['checks'])==30 and all(x['passed'] for x in checks['checks'])
for x in checks['bindings']+checks['observations']['fixture_files']:assert lock(R/x['path'])['sha256']==x['sha256']
for x in read(D/'candidate-revisions.json'):
    assert lock(R/x['previous_path'])['sha256']==x['previous_sha256']
    assert lock(R/x['new_path'])['sha256']==x['new_sha256']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes();assert (R/rel).read_bytes()==old
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old
summary='''
> **最新续作定位（混元2.1 PBR与独立带读）**：2026-10-25，Goal active，父ad16bf61。25源锁：19全文/4部分/1未读/规范1部分段落。见reading/hunyuan-3d-pbr-v1.md与hunyuan-3d-pbr-acceptance-v1.json。

> **检查与写作**：30CPU检查，2Ref/3Pose/1ImageProj真实数值前向、2autograd、0更新；原创小投影载体/reshape适配/选角记录器单列。两头V布局与逐材质计算不等价，half位置图跨层污染已给小例；未推断预训练质量。新增2.1带读、四候选32节24题/7公式/9本地链接通过，正式349+7不变。

> **直接下一与保持**：按hunyuan-3d-pbr-v1/adoption-next.md核2.5必要RomanTex/MaterialMVP/FlashVDM一手范围、写2.5带读，再完整原创实验。暂无完整设计/新Lab；主GLB/完整PBR训练未运行，4夹具不当模型媒体。World正文未读、2.5未知不补写。docs/labs与旧候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；全部家族/17方向/逐篇/公开验收继续，私有备份未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next'];entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
for src in entry['sources']:
    if src['name']=='Hunyuan3D-2.1':src['reading']='fixed_report_English_README_selected_shape_PBR_RoPE_export_read;exact_partial_full_scopes_in_manifests;complete_training_and_GLB_not_verified'
entry.update(state='shape_Paint_PBR_adopted_code_four_candidates_done_2_5_experiment_formal_pending',
    reading='reading/hunyuan-3d-pbr-v1.md',manifest='manifests/hunyuan-3d-pbr-v1.json',acceptance='hunyuan-3d-pbr-acceptance-v1.json',
    next='按hunyuan-3d-pbr-v1/adoption-next.md核2.5必要一手范围、补独立带读并完成原创实验，再世界表示。',
    pbr_source_reading_counts=manifest['reading_counts'],pbr_source_files_locked=25,pbr_CPU_checks=30,
    new_neural_calls=6,new_autograd_calls=2,new_optimizer_updates=0,code_full_read=False,formal_integration=False,
    experiment_full_design_complete=False,experiment_implemented=False,
    candidates=['hunyuan-3d-pbr-v1/candidates/'+p.name for p in sorted((D/'candidates').glob('*.md'))])
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_shape_Paint_PBR_code_done_2_5_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    before,after=frag.rsplit(token,1);frag=before+json.dumps(new,ensure_ascii=False)+after
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-pbr-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元2.1 PBR与独立带读\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_old_candidates_unchanged':True,
    'before_files_match_parent':[lock(D/'before'/p) for p in rels],'other_families_Hunyuan_entries_unchanged':True})
save(D/'maintenance-update.json',{'files':[lock(R/p) for p in rels],'old_markdown_bytes_retained':True,'inbox_scope':'3D entry and Hunyuan family state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/reading/hunyuan-3d-pbr-v1.jsonl'),lock(R/'research/reading/hunyuan-3d-pbr-v1.md'),lock(R/'research/manifests/hunyuan-3d-pbr-v1.json')]
save(R/'research/hunyuan-3d-pbr-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':parent,'goal':'active','passed_adopted_PBR_research_batch':True,'source_reading_counts':manifest['reading_counts'],
    'CPU_checks':30,'execution_counts':checks['counts'],'complete_PBR_inference_quality_or_GLB':False,
    'candidate_chapters':4,'candidate_sections':32,'candidate_answers':24,'strict_formulas':7,'local_links':9,
    'formal_content':349,'navigation':7,'new_formal_pages':0,'new_Datawhale_credit':0,'new_paper_full_read_credit':0,
    'full_experiment_design':False,'new_lab_number':None,'family_complete':False,'whole_book_complete':False,
    'public_release':False,'browser_preview_started':False,'evidence':evidence})
print(json.dumps({'passed':True,'sources':25,'CPU_checks':30,'candidates':4,'goal':'active'}))
