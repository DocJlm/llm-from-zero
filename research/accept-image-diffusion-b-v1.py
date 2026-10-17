"""Accept B design and original materials only; read saved results without rerunning generators."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
    x=ident(r['path']);assert x['bytes']==r['bytes'] and x['sha256']==r['sha256'],r['path']
def append(p,s):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))

out=ROOT/'research/image-diffusion-b-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='fea6168a2f22780cc95b465b3cd84a4df50f4e25'
freeze=read('research/image-diffusion-b-materials-freeze-v1.json')
for r in freeze['files']:verify(r)
runroot='labs/108-image-diffusion/results/b-materials-first-v1'
run=read(runroot+'/report.json');checks=read(runroot+'/material-checks.json')
assert run['passed'] and run['checks']==run['checks_passed']==22
assert run['models_constructed']==run['training_updates']==run['model_sample_slots_executed']==0
assert all(c['passed'] for c in checks['checks']) and checks['actual_model_results'] is None
assert len(list((ROOT/runroot).iterdir()))==22
for r in run['files']:verify({'path':runroot+'/'+r['name'],'bytes':r['bytes'],'sha256':r['sha256']})
for name in ['B_SPEC_V1.md','b-design-v1.json','b-plan-v1.json','b_materials.py']:
    assert (ROOT/runroot/name).read_bytes()==(ROOT/'labs/108-image-diffusion'/name).read_bytes()

# Read back authoritative saved files. No RNG, model, sampler or old Lab is executed.
all_b1=[];all_b2=[];row_count=0;split_readback={}
for split,n in [('train',8192),('dev',2048),('test',2048)]:
    x=np.load(ROOT/runroot/f'b1-{split}.npy',allow_pickle=False)
    labels=np.load(ROOT/runroot/f'b1-{split}-labels.npy',allow_pickle=False)
    assert x.shape==(n,2) and x.dtype.str=='<f8' and np.isfinite(x).all()
    assert labels.dtype.str=='<i8' and labels.shape==(n,) and np.all(np.bincount(labels)==n//8)
    all_b1 += [hashlib.sha256(row.astype('<f4').tobytes()).hexdigest() for row in x]
for split,n in [('train',960),('dev',240),('test',240)]:
    x=np.load(ROOT/runroot/f'b2-{split}.npy',allow_pickle=False)
    rows=[json.loads(s) for s in (ROOT/runroot/f'b2-{split}-rows.jsonl').read_text(encoding='utf-8').splitlines()]
    assert x.shape==(n,1,16,16) and x.dtype.str=='<f4' and len(rows)==n
    for i,r in enumerate(rows):
        assert r['row']==i and r['id']==f'B2/{split}/{i:04d}'
        mode=r['mode'];start=mode%15;amplitude=.5+(r['contrast_index']+.5)/96
        assert r['start']==start and r['amplitude']==amplitude
        assert r['orientation']==('horizontal' if mode<15 else 'vertical')
        assert r['contrast_index']%6 in {'train':[1,2,4,5],'dev':[0],'test':[3]}[split]
        expected=np.asarray([[amplitude if (start<=yy<start+2 if mode<15 else start<=xx<start+2) else -1
                              for xx in range(16)] for yy in range(16)],dtype='<f4')
        assert np.array_equal(x[i,0],expected)
        sha=hashlib.sha256(x[i].tobytes()).hexdigest();assert sha==r['pixel_sha256']
        all_b2.append(sha);row_count+=1
    split_readback[split]={'rows':len(rows),'all_pixels_match_independent_coordinate_rule':True}
assert len(set(all_b1))==12288 and len(set(all_b2))==row_count==1440
plan=read('labs/108-image-diffusion/b-plan-v1.json');jobs=plan['jobs']
assert len(jobs)==60 and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
resolved=set()
while len(resolved)<len(jobs):
    next_set={j['id'] for j in jobs if set(j['depends_on'])<=resolved}
    assert next_set-resolved,'job dependency cycle or missing ID'
    resolved |= next_set
assert sum(j.get('total_diagnostic_updates',0) for j in jobs)==80
assert sum(j.get('optimizer_updates',0)*j.get('batch',0) for j in jobs)==2688000
api=read('research/manifests/multimodal-image-diffusion-b-api-v1.json')
for r in api['files']:verify(r)
assert len(api['files'])==4 and sum(r['bytes'] for r in api['files'])==362615

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
         'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md'}
prior=read('research/image-diffusion-evaluation-acceptance-v1.json')
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
for r in preserved.values():verify(r)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
assert (ROOT/candidate).read_bytes()==subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert subprocess.run(['git','check-ignore','-q',api['files'][0]['path']],cwd=ROOT).returncode==0
for doc in ['labs/108-image-diffusion/B_SPEC_V1.md','labs/108-image-diffusion/README.md']:
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',(ROOT/doc).read_text(encoding='utf-8')):
        if not link.startswith(('http:','https:','#')):assert (ROOT/doc).parent.joinpath(link.split('#')[0]).exists(),link

note='''## 2026-10-17：Lab108 B完整设计与原创材料

父fea6168a2f22780cc95b465b3cd84a4df50f4e25，2ab414洁净，上一轮progress。B_SPEC13节22053B/SHA35fe9b1f686060d1e7c88c7b37e4ee1fbcb78a60c1dd9955dbf6d223ded5aafd，固定八峰二维高斯与16×16条纹、两小网络、数据/随机流/Adam/EMA、采样/评价、精确恢复和资源合同。c19f2c/ba6488全文作者复读，冻结前澄清亮度内插/边界、模式内部塌缩判据、连接顺序和末步随机流。6407bf冻结5作者文件；不是独立代理审阅。

a5eb8b首次生成原创材料exit0，22/22有限检查、22文件2212445B，未导入Torch/构建网络/训练或模型采样。B1三划分8192/2048/2048点，B2为960/240/240图；1440正对照全识别正确、4负对照无效。参数算术54274/50929；abar_T .0003890648676820474。9c98be读完整结果并看原创联系表。保存后另按行metadata/坐标独立核全部条纹像素和SHA；没有重生成材料。

60个作业全部not_started/actual_results=null，21,000主训练更新/80恢复诊断、69,440输出槽是计划；B训练器未实现。4官方API采用部分实际查阅并缓存，不增论文/Datawhale/上游代码通读。来源和完整边界见reading/multimodal-image-diffusion-b-design-v1.md，接收见image-diffusion-b-acceptance-v1.json。

七节84小节候选及原A/U-Net/DDIM/评价全部输出保持；正式1612仍无，236内容+7导航与正式1611沿用验收，无新build/browser。下一步固定C开放实现、D CPU至多GPU完整设计，再第8/六解答/交互/正式接入。其余多模态/17编/家族/带读/真实Datawhale与整书公开范围保持；9c98be确认PRIVATE/main，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md',note)
intake=ROOT/'research/reading/multimodal-image-diffusion-intake-design-v1.md'
s=intake.read_bytes().decode('utf-8').replace('截至本轮（父e61c7b11）','截至本轮（父fea6168a）',1)
s=s.replace('完整B/C/D、六题仍待闭合','B完整设计/原创材料已完成，C/D与六题仍待闭合',1)
s=re.sub(r'B将设计可独立验证[^\r\n]+','B完整设计与原创材料已完成，见labs/108-image-diffusion/B_SPEC_V1.md和image-diffusion-b-acceptance-v1.json。八峰低维与原创条纹的材料、网络、训练/评价/恢复/预算已固定；22项材料检查通过不代表模型训练。60作业均未启动，B训练器未实现。',s,count=1)
intake.write_bytes(s.encode('utf-8'));append(intake.relative_to(ROOT).as_posix(),note)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8');anchor='> 2026-10-17第7节进展：';assert s.count(anchor)==1
s=s.replace(anchor,'> 2026-10-17 Lab108 B进展：两个原创任务的完整设计与材料已完成，首轮22项有限检查通过，60个模型/解析采样/恢复作业仍未启动。见image-diffusion-b-acceptance-v1.json；下一步C固定开放实现与D CPU至多GPU设计，再第8/六解答/交互/正式1612。七节84小节候选与现有站点保持。\n>\n'+anchor,1);p.write_bytes(s.encode('utf-8'))
p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，Lab108 B设计/原创材料）**：Goal active。父fea6168a2f22780cc95b465b3cd84a4df50f4e25，2ab414洁净，上一轮progress。七节84小节候选保持，正式1612仍无；236内容+7导航及正式1611沿用验收。
>
> **下一步**先读research/image-diffusion-b-acceptance-v1.json、reading/multimodal-image-diffusion-b-design-v1.md及labs/108-image-diffusion/B_SPEC_V1.md。继续固定C开放实现的源码/模型/数据/许可/推理训练合同，D CPU至单/多GPU、等价性/恢复/资源完整设计，再第8节、六完整解答、交互和正式1612。不默认下载权重/图集/付费GPU或执行全训练；不重复旧A1/U-Net/DDIM/评价/B材料、Lab106/107或指标。
>
> B_SPEC13节22053B/SHA35fe9b1f686060d1e7c88c7b37e4ee1fbcb78a60c1dd9955dbf6d223ded5aafd。B1八峰高斯三划分8192/2048/2048点；B2原创16×16双像素宽条纹960/240/240图，30几何模式共享、按亮度划分，不称新形状泛化。两个网络参数算术54274/50929，B训练器未实现。60作业全部not_started/actual_results=null；21,000主训练更新/80恢复诊断、69,440输出槽均为计划。
>
> 6407bf执行前冻结5作者文件，a5eb8b首次材料生成exit0，22/22检查，results/b-materials-first-v1共22文件2212445B。1440正对照识别正确，四反例无效；12解析oracle控制最大条件路径差8.88e-16、密度梯度差分差3.2321e-10。9c98be读实际结果并看原创联系表；接收时只读核保存数组/行像素身份，不重生成。没有Torch导入、网络构建、训练或模型采样。
>
> 新查四官方API采用部分：NumPy1.26 PCG64/随机兼容、Torch2.9 GroupNorm/Adam；64e008缓存4 HTML共362615B，manifest b-api-v1。不是论文/教程/上游代码全文。CPU/PyTorch2.9.1版本信息不等于GPU兼容或完整运行证据。
>
> 候选research/reading/multimodal-image-diffusion-course-candidate.md保持114313B/SHA276e126e5d5f80223272a8fb041784785213fbe11f760b041379686f56a2770f。第7节19小节作者全文复读562884/fcf48a/af1de0；5cdf09最终v6七节84小节、427公式99显示/18表/26来源/5内链/零warning。正式1611保持166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。
>
> 第7节评价来源：TTUR仅5—7页；Clean-FID15页/偏差12页全图文；代码/支持10全文1011+2局部695=1706行，42条观察。两次PDF Unicode失败及离线恢复保持，见evaluation-primary-v1/acceptance-v1。4f1452评价反例17比较4拒绝不是图像FID。原第6节DDIM22页全图文/11全文1244行/28比较8拒绝、U-Net35746307参数、A1十二正常十七拒绝/1199字段十CLI保护均沿用证据，不重跑。
>
> 原DDPM正式12+补13页已实际图文读完、8全文1279+TPU wrapper361=1640行；diffusion_utils.py299仍未读。TFGroupNorm只读249行、LICENSE未全文；旧Datawhale Notebook图片缺口、Qwen视频20/42页、Lab106/107失败和D114未执行模型作业保持。上游快照排除，不复制无许可代码，不把取得/索引当通读。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。9c98be确认PRIVATE/main。本批无新论文/Datawhale全文/代理/模型权重/外部数据集/训练/云费/公开、无site build/browser。旧1503—1514代理授权不外推16编；潜空间/流匹配、图像视频生成、统一多模态、17编/家族/带读/真实阅读和完整首版公开范围不缩。持续私有commit/push，完整验收后才公开，Goal active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)

changed=sorted(mutable)+[
 'labs/108-image-diffusion/B_SPEC_V1.md','labs/108-image-diffusion/b-design-v1.json','labs/108-image-diffusion/b-plan-v1.json','labs/108-image-diffusion/b_materials.py',
 'research/prepare-image-diffusion-b-v1.py','research/image-diffusion-b-materials-freeze-v1.json',
 'research/manifests/multimodal-image-diffusion-b-api-v1.json','research/reading/multimodal-image-diffusion-b-design-v1.md','research/accept-image-diffusion-b-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/runroot).iterdir());assert len(changed)==len(set(changed))
receipt={'scope':'B full design, original materials and finite checks; no model or wholechapter/site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress',
 'goal_status':'active','published':False,'private_repository_evidence':'9c98be PRIVATE/main',
 'pre_execution_freeze':ident('research/image-diffusion-b-materials-freeze-v1.json'),'frozen_author_files_unchanged':freeze['files'],
 'author_review_tools':['c19f2c','ba6488'],'pre_freeze_corrections':['8af06b','6407bf'],
 'first_material_run':{'tool':'a5eb8b','exit_code':0,'checks':22,'files':22,'total_bytes':2212445,
   'report':ident(runroot+'/report.json'),'material_checks':ident(runroot+'/material-checks.json'),
   'model_constructed_training_sampling':False,'actual_results_read_tool':'9c98be','original_contact_sheet_visually_viewed':True},
 'saved_file_readback':{'B1_fp32_training_rows_unique':12288,'B2_total_pixel_rows_verified':row_count,'B2':split_readback,
   'no_RNG_generator_or_model_executed':True},
 'planned_jobs':{'total':60,'all_not_started':True,'actual_results_all_null':True,'dependency_DAG_checked':True,
   'main_training_updates':21000,'diagnostic_updates':80,'main_training_example_presentations':2688000,
   'sample_slots_total':69440,'B_training_runner_implemented':False},
 'official_api_manifest':ident('research/manifests/multimodal-image-diffusion-b-api-v1.json'),
 'api_pages_cached':4,'api_reading_scope':'adopted sections only; see manifest and reading note','new_paper_Datawhale_upstream_code_full_readings':0,
 'candidate_unchanged':ident(candidate),'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},
 'site_build_browser_new_agents_weights_datasets_training_cloud_spending':False,
 'prior_acceptance':ident('research/image-diffusion-evaluation-acceptance-v1.json'),'prior_bound_files_preserved':list(preserved.values()),
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['C fixed open implementation/source/model/data/license/inference and training design',
         'D CPU-to-single/multiGPU equivalence/resume/resource design',
         'Section8, six worked answers, interactions, formal1612, remaining full-book scope'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(preserved),'saved_pixel_rows_verified':row_count,
                  'planned_jobs_not_started':60,'goal':'active'}))
