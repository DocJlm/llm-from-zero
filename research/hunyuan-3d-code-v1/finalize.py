from pathlib import Path
import datetime,hashlib,json,re,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    assert not p.exists(),p
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n','utf8')
parent=read(D/'start.json')['parent_commit']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs'],cwd=R)
for label in ['acquisition-v1','extra-v1','configs-v1','geometry-extra-v2','geometry-check-v1','candidate-revision-v1','candidates-v1','reading-v1']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
manifest=read(R/'research/manifests/hunyuan-3d-code-v1.json')
for x in manifest['files']+manifest['prior_cache_licenses_now_read']+manifest['candidate_files']+manifest['reading_notes']:
    assert lock(R/x['path'])['sha256']==x['sha256'],x['path']
checks=read(D/'geometry-checks-v1.json');assert checks['status']=='passed' and len(checks['checks'])==54 and all(x['passed'] for x in checks['checks'])
for b in checks['bindings']:
    assert lock(R/'.references/hunyuan-3d-code-v1'/b['path'])['sha256']==b['sha256']
for x in read(D/'candidate-revisions.json'):
    assert lock(R/'research/hunyuan-3d-primary-v1/candidates'/x['path'])['sha256']==x['previous_sha256']
    assert lock(D/'candidates'/x['path'])['sha256']==x['new_sha256']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    old=(D/'before'/rel).read_bytes()
    assert (R/rel).read_bytes()==old,rel
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==old,rel
summary='''
> **最新续作定位（混元三维形状源码与三候选）**：2026-10-25，Goal active，父1c893ba3。56新源锁中36直接全文/2映射全文、10直接部分/2映射部分、4未读/2仅身份；另3旧许可完成范围映射。见reading/hunyuan-3d-code-v1.md与hunyuan-3d-code-acceptance-v1.json。

> **检查与写作**：54CPU检查通过，5真实小组件顶层前向、3autograd、0优化更新；参考/MC记录器单列，没有完整模型/网格生成。家族与2.0候选v2、新1.0带读各8节6题，5公式/5本地链接通过；正式349+7不变。Lite/Std、三种归一化、4096/DINOLarge、MoE与Flow正向/终点零步长、MC端点差异已记录。

> **直接下一与保持**：按hunyuan-3d-code-v1/adoption-next.md补1.0三平面查询、2.0 Paint及2.1 PBR/RoPE/UV必要链，再2.1/2.5独立带读与完整原创实验。当前无完整实验设计/新Lab；World正文未读、2.5未知不补写。docs/labs和旧候选保持；0权重/安装/API/GPU/代理/费用/新Datawhale信用，无browser/preview。旧审阅试听不扩；其余家族/17方向/逐篇阅读/公开验收继续，私有备份未公开/complete。

'''
# Prepare the inbox transformation completely before writing the maintenance files.
p=R/rels[3];raw=p.read_bytes().decode('utf8');obj=json.loads(raw)
family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan');old_state=family['state'];old_next=family['next']
entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
for src in entry['sources']:
    if src['name'] in ['Hunyuan3D-1','Hunyuan3D-2','Hunyuan3D-2.1']:
        src['reading']='fixed_report_English_README_and_selected_shape_code_read;full_partial_scopes_in_code_manifest;texture_pending'
entry.update(state='shape_source_contracts_and_three_candidates_done_texture_full_experiment_formal_pending',
    reading='reading/hunyuan-3d-code-v1.md',manifest='manifests/hunyuan-3d-code-v1.json',acceptance='hunyuan-3d-code-acceptance-v1.json',
    next='按hunyuan-3d-code-v1/adoption-next.md补三平面查询与Paint/PBR/RoPE/UV必要链，完成2.1/2.5带读及完整原创实验，再世界表示。',
    code_full_read=False,selected_source_reading_counts=manifest['reading_counts_new_cache'],source_files_locked=56,
    shape_CPU_checks=54,new_neural_calls=5,new_autograd_calls=3,new_optimizer_updates=0,
    formal_integration=False,experiment_full_design_complete=False,experiment_implemented=False,new_Datawhale_credit=0,
    candidates=['hunyuan-3d-code-v1/candidates/'+p.name for p in sorted((D/'candidates').glob('*.md'))])
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for old,new in [(old_state,'language_OCR_image_video_audio_formal_done_3D_shape_code_done_texture_pending'),(old_next,entry['next'])]:
    token=json.dumps(old,ensure_ascii=False);assert token in frag
    front,back=frag.rsplit(token,1);frag=front+json.dumps(new,ensure_ascii=False)+back
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]'
assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-code-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for ae,be in zip(a['entries'],b['entries']):
            if ae['name']!='三维与世界表示':assert ae==be
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：混元三维形状代码与独立历史带读\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode('utf8'))
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'docs_labs_unchanged':True,
    'old_candidates_unchanged':True,'before_files_match_parent':[lock(D/'before'/p) for p in rels],
    'other_families_and_other_Hunyuan_entries_unchanged':True,'new_Datawhale_credit':0})
save(D/'maintenance-update.json',{'files':[lock(R/p) for p in rels],'old_markdown_bytes_retained':True,'inbox_scope':'3D entry and Hunyuan family state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/reading/hunyuan-3d-code-v1.jsonl'),lock(R/'research/reading/hunyuan-3d-code-v1.md'),lock(R/'research/manifests/hunyuan-3d-code-v1.json')]
save(R/'research/hunyuan-3d-code-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
    'parent_commit':parent,'goal':'active','passed_shape_research_batch':True,'new_cache_files':56,
    'source_reading_counts':manifest['reading_counts_new_cache'],'prior_cache_licenses_read':3,'new_Datawhale_credit':0,
    'CPU_checks':54,'execution_counts':checks['counts'],'complete_model_or_mesh_generation':False,'candidate_chapters':3,
    'candidate_sections':24,'candidate_answers':18,'strict_formulas':5,'local_links':5,'formal_content':349,'navigation':7,
    'new_formal_pages':0,'world2_full_paper_read':False,'remaining_independent_paper_candidates':['2.1','2.5'],
    'full_experiment_design':False,'new_lab_number':None,'texture_code_complete':False,'family_complete':False,
    'browser_preview_started':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'source_files':56,'CPU_checks':54,'candidates':3,'goal':'active'}))
