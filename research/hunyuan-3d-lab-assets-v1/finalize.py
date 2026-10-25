from pathlib import Path
import json,hashlib,datetime,subprocess,re
D=Path(__file__).resolve().parent;R=D.parents[1];L=R/'labs/154-star-surface'
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,x):
    with p.open('x',encoding='utf8') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=read(D/'start.json')['parent_commit'];assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==parent
assert not subprocess.check_output(['git','diff','--name-only',parent,'--','docs','labs/154-star-surface/star3d','package.json','package-lock.json'],cwd=R)
for label in ['mechanics-v1','mechanics-v2','control-scores-v1','field-files-v1','no-surface-v1','official-validator-v1','asset-package-v1','asset-package-v2']:
    assert read(D/(label+'.status.json'))['exit_code']==0,label
mechanics=read(L/'results/assets-mechanics-v2/checks.json');fields=read(L/'results/asset-field-checks-v1/checks.json');controls=read(L/'results/asset-controls-v1/checks.json');package=read(L/'results/asset-package-v2/checks.json')
assert mechanics['passed'] and len(mechanics['checks'])==30
assert fields['passed'] and len(fields['checks'])==10
assert controls['passed'] and controls['oracle_passes'] and controls['four_negative_controls_rejected']
assert package['passed'] and package['render_arrays_bitwise_equal'] and package['camera_light_combinations']==40
official=read(D/'official-validation.json');assert official['passed'] and official['valid_assets']==12 and official['intentional_negative_assets']==1
assert all(x['errors']==0 and x['warnings']==0 for x in official['rows'] if not x['intentional_unaligned_mutation'])
assert official['rows'][-1]['errors']==4 and read(D/'current-loader-valid-assets.json')['passed']
failure=read(L/'results/asset-no-surface-v1/failure.json');assert not failure['mesh_exported'] and not (L/'results/asset-no-surface-v1/asset.gltf').exists()
manifest=read(R/'research/manifests/hunyuan-3d-lab-assets-v1.json')
for x in manifest['new_or_changed_lab_files']+manifest['validator_files']+[manifest[k] for k in ['source_snapshot','primary_html','selected_text','validator_acquisition','notes','preserved_core_manifest']]:assert lock(R/x['path'])['sha256']==x['sha256'],x['path']
old=read(R/'research/manifests/hunyuan-3d-lab-core-v1.json')
for x in old['files']:
    if x['path']!='labs/154-star-surface/README.md':assert lock(R/x['path'])['sha256']==x['sha256'],x['path']
rels=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for rel in rels:
    prior=(D/'before'/rel).read_bytes();assert prior==(R/rel).read_bytes()
    assert subprocess.check_output(['git','show',parent+':'+rel],cwd=R)==prior
summary='''
> **最新续作定位（Lab154资产链与分项评分）**：2026-10-25，Goal active，父e10740c3。新增star3d_assets、asset_cli/view_asset：真实网格/UV/glTF、回读BVH几何与材质/新灯评分。原训练源码及500项旧文件保持；本批0神经/反传/更新。见hunyuan-3d-lab-assets-v1/adoption-next.md及Lab的AMENDMENTS_02。

> **实际检查**：当前30项mechanics（历史28另存）、10项场文件合同通过；五对解析资产中正对照通过、复制背星/薄片/灰材质/烘焙明暗均被相应门拒绝。官方glTF Validator 2.0.0-dev.3.10对12资产报0错0警告，教学star贴图UNUSED_OBJECT信息保留；坏偏移负例报4错。最新asset-package-v2在包外无truth/生成器/Torch，40组重渲染数组逐位一致，Python socket限制非OS沙箱。

> **仍须继续**：12步小模型场仍无零面，只记failure.json，不造资产。下一步逐视图C推理/共同指标、全对象分母/Wilson/多seed汇总、完整CPU验证选点与恢复/GPU合同、推理生产器队列，再五篇/实验页交互正式集成。正式349+7不变，World正文未读。新读glTF有限段与官方工具README/API包装，不计标准/论文全文或新Datawhale信用。临时取得校验器仅缓存，项目依赖未改；无代理/权重下载/API/GPU/费用/浏览器。全书/家族/公开验收继续，私有备份未公开/complete。

'''
raw=(R/rels[3]).read_bytes().decode('utf8');obj=json.loads(raw);family=next(x for x in obj['families'] if x['family']=='混元 Hunyuan')
old_state,old_next=family['state'],family['next'];entry=next(x for x in family['entries'] if x['name']=='三维与世界表示')
entry.update(state='Lab154_core_assets_and_analytic_scoring_done_full_run_formal_pending',
 next='按hunyuan-3d-lab-assets-v1/adoption-next.md补C推理/汇总/完整运行合同/生产队列并正式集成五篇与Lab154，再世界表示。',
 reading='reading/hunyuan-3d-lab-assets-v1.md',manifest='manifests/hunyuan-3d-lab-assets-v1.json',acceptance='hunyuan-3d-lab-assets-acceptance-v1.json',
 experiment_assets_implemented=True,asset_export_verified=True,asset_readback_analytic_controls_verified=True,
 experiment_implemented=False,experiment_implementation_state='core_and_assets_done_C_full_run_formal_pending',
 new_neural_calls=0,new_encoder_only_calls=0,new_query_only_calls=0,new_autograd_calls=0,new_optimizer_updates=0,
 current_asset_mechanics_checks=30,historical_asset_mechanics_checks=28,field_consumer_checks=10,
 official_validator_valid_assets=12,official_validator_negative_assets=1,analytic_positive_controls=1,analytic_negative_controls=4,
 asset_package_camera_light_combinations=40,trained_model_asset_quality_passed=False)
fs=raw.rfind('{',0,raw.index('"family": "混元 Hunyuan"'));_,fl=json.JSONDecoder().raw_decode(raw[fs:]);frag=raw[fs:fs+fl]
es=frag.rfind('{',0,frag.index('"name": "三维与世界表示"'));_,el=json.JSONDecoder().raw_decode(frag[es:])
frag=frag[:es]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n','\n        ')+frag[es+el:]
for before,after in [(old_state,'language_OCR_image_video_audio_formal_done_3D_assets_scoring_done_fullrun_formal_pending'),(old_next,entry['next'])]:
    token=json.dumps(before,ensure_ascii=False);assert token in frag;a,b=frag.rsplit(token,1);frag=a+json.dumps(after,ensure_ascii=False)+b
last=json.dumps(family['reading_records'][-1],ensure_ascii=False);pattern=re.escape(last)+r'([\r\n]+)([ ]+)\]';assert len(re.findall(pattern,frag))==1
frag=re.sub(pattern,lambda m:last+','+m[1]+'        "reading/hunyuan-3d-lab-assets-v1.md"'+m[1]+m[2]+']',frag)
newraw=raw[:fs]+frag+raw[fs+fl:];updated=json.loads(newraw)
for a,b in zip(json.loads(raw)['families'],updated['families']):
    if a['family']!='混元 Hunyuan':assert a==b
    else:
        for x,y in zip(a['entries'],b['entries']):
            if x['name']!='三维与世界表示':assert x==y
for rel in rels[:2]:
    p=R/rel;head,tail=p.read_bytes().split(b'\n',1);p.write_bytes(head+b'\n'+summary.encode()+tail)
p=R/rels[2];p.write_bytes(p.read_bytes()+('\n\n## 2026-10-25：Lab154资产链与分项评分\n\n'+summary.replace('> **','**').rstrip()+'\n').encode())
(R/rels[3]).write_bytes(newraw.encode())
save(D/'preservation-check.json',{'passed':True,'parent_commit':parent,'core_files_preserved':500,'frozen_star3d_and_docs_dependencies_unchanged':True,
 'before_matches_parent':[lock(D/'before'/x) for x in rels],'other_family_entries_unchanged':True})
save(D/'maintenance-update.json',{'files':[lock(R/x) for x in rels],'old_markdown_bytes_retained':True,'inbox_scope':'3D entry and Hunyuan state/next/reading_records'})
evidence=[lock(p) for p in sorted(D.glob('*.json'))]+[lock(R/'research/manifests/hunyuan-3d-lab-assets-v1.json'),lock(R/'research/reading/hunyuan-3d-lab-assets-v1.md'),lock(D/'asset-source-snapshot.zip'),lock(D/'adoption-next.md')]
save(R/'research/hunyuan-3d-lab-assets-acceptance-v1.json',{'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'parent_commit':parent,'goal':'active','passed_Lab154_asset_engineering_and_analytic_controls':True,
 'current_mechanics':30,'historical_mechanics':28,'field_consumer_checks':10,'positive_control':1,'negative_controls':4,
 'official_validator_version':official['validator_version'],'valid_assets_zero_errors_and_warnings':12,'intentional_negative_errors':4,
 'unfiltered_unused_star_texture_infos_retained':True,'outside_package_render_combinations_equal':40,
 'new_neural_forwards':0,'new_autograd':0,'new_optimizer_updates':0,'full_training_runs':0,
 'learned_field_has_surface':False,'trained_asset_quality_passed':False,'new_paper_full_credit':0,'new_Datawhale_credit':0,
 'formal_content':349,'navigation':7,'new_formal_pages':0,'lab_complete':False,'family_complete':False,'whole_book_complete':False,'public_release':False,'evidence':evidence})
print(json.dumps({'passed':True,'asset_checks':30,'field_checks':10,'analytic_controls':5,'new_neural':0,'goal':'active'}))
