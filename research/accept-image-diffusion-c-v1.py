"""Receive C source reading/design/finite library evidence, not full-model or site acceptance."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,math,re,subprocess
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
    got=ident(r['path']);assert got['bytes']==r['bytes'] and got['sha256']==r['sha256'],r['path']
def append(p,s):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))

out=ROOT/'research/image-diffusion-c-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='ce820ca2b3e081f7388b253d275b1884538ca4f7'
acq=read('research/manifests/multimodal-image-diffusion-c-open-v1.json')
assert acq['completed'] and len(acq['files'])==28 and sum(r['bytes'] for r in acq['files'])==5531311
assert len(acq['extracted_wheel_files'])==703 and len(acq['diffusers']['wheel_matches_selected_sources'])==11
assert sum('git_blob_sha1' in r for r in acq['files'])==22
for r in acq['files']+acq['extracted_wheel_files']:verify(r)
env=read('research/manifests/multimodal-image-diffusion-c-environment-v1.json')
assert len(env['files'])==5
for r in env['files']:verify(r)
ledger=read('research/reading/multimodal-image-diffusion-c-open-v1-ledger.json')
assert len(ledger['entries'])==25 and ledger['full_text_lines']==3395 and ledger['partial_text_lines']==2401
assert ledger['full_text_files']==16 and ledger['partial_text_files']==9
for r in ledger['entries']:
    verify(r['source']);assert r['observations'] and r['lines_read']==sum(z-a+1 for a,z in r['ranges_inclusive'])
assert sum(r['lines_read'] for r in ledger['entries'])==5796
freeze=read('research/image-diffusion-c-library-freeze-v1.json')
for r in freeze['files']:verify(r)
runroot='labs/108-image-diffusion/results/c-library-first-v1'
report=read(runroot+'/report.json');checks=read(runroot+'/checks.json');structure=read(runroot+'/model-structure.json')
assert report['passed'] and report['checks']==report['checks_passed']==18
assert report['random_initialized_network_forwards']==1 and report['training_updates']==report['complete_sampling_chains']==0
assert len(list((ROOT/runroot).iterdir()))==8 and all(c['passed'] for c in checks['checks'])
for r in report['files']:verify(r)
for n in ['C_LIBRARY_PROBE_SPEC_V1.md','c-library-input-v1.json','c_library_probe.py']:
    assert (ROOT/runroot/n).read_bytes()==(ROOT/'labs/108-image-diffusion'/n).read_bytes()
y=np.load(ROOT/runroot/'random-initialized-forward.npy',allow_pickle=False)
assert y.shape==(1,3,32,32) and y.dtype==np.float32 and np.isfinite(y).all()
assert hashlib.sha256(y.tobytes()).hexdigest()==structure['output_sha256']
assert len(structure['parameters'])==328 and sum(p['count'] for p in structure['parameters'])==35746307
assert all(math.prod(p['shape'])==p['count'] for p in structure['parameters'])
times=read(runroot+'/scheduler-times.json')
assert len(times['ddim50-linspace']['mismatches'])==19 and len(times['ddim333-trailing']['mismatches'])==1
plan=read('labs/108-image-diffusion/c-plan-v1.json');jobs=plan['jobs']
assert len(jobs)==28 and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
samples=[j for j in jobs if j.get('sample_count') is not None]
assert sum(j['sample_count'] for j in samples)==802060
assert sum(j['sample_count']*j['nfe_per_sample'] for j in samples)==182607000
assert sum(math.ceil(j['sample_count']/j['batch'])*j['nfe_per_sample'] for j in samples)==2860500
assert sum(j.get('updates',0) for j in jobs)==300000
resolved=set()
while len(resolved)<len(jobs):
    nxt={j['id'] for j in jobs if set(j['depends_on'])<=resolved};assert nxt-resolved
    resolved |= nxt
assert len([j for j in jobs if j.get('external_gate')=='D_accumulation_and_exact_resume_before_full_training'])==3
assert next(j for j in jobs if j['id']=='C07-initial')['depends_on']==['C04-101']
assert plan['assets']['inception_weight_sha256'] is None and plan['assets']['actual_train_dev_counts'] is None

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
         'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md'}
prior=read('research/image-diffusion-b-acceptance-v1.json')
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
for r in preserved.values():verify(r)
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
assert (ROOT/candidate).read_bytes()==subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert subprocess.run(['git','check-ignore','-q',acq['files'][0]['path']],cwd=ROOT).returncode==0
for doc in ['labs/108-image-diffusion/C_SPEC_V1.md','labs/108-image-diffusion/ENVIRONMENT_ADDENDUM_V1.md','labs/108-image-diffusion/README.md']:
    for link in re.findall(r'\[[^\]]*\]\(([^)]+)\)',(ROOT/doc).read_text(encoding='utf-8')):
        if not link.startswith(('http:','https:','#')):assert (ROOT/doc).parent.joinpath(link.split('#')[0]).exists(),link

note='''## 2026-10-17：Lab108 C开放实现设计与有限接口

父ce820ca2b3e081f7388b253d275b1884538ca4f7，ca9014洁净，上一轮progress。固定Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5、模型267b167dc01f0e4e61923ea244e8b988f84deb80；a161fa取得28资产5531311B、wheel解压703文件，22blob/11源码-wheel对应通过；权重/图集未取。最终25文字/代码条目：16全文3395行+9局部2401行，总5796；README链接图片不冒称已看，未读范围见c-open-v1-ledger。

d1bab2先冻结4项，682f3c启动有限库检查session3411，fe20cd exit0，18项通过/8产物。一次随机初始化CPU前向实际35746307参数/328张量、六处单头SDPA；无训练/完整链/预训练权重。baece3读全报告/检查。DDIM50linspace19、333trailing1个目标错位和DDPM50trailing/fixed_large末步噪声保留为真实反例；采用组合完整1000DDPM及100/50trailing DDIM，clip/EMA另核。运行环境字段不能当安装配方：ENVIRONMENT_ADDENDUM明确NumPy1.26.4官方支持3.9—3.12，新环境选3.12并锁实际patch/wheel，旧报告不改。

C_SPEC十节21259B/SHA9445825e2b754a6bff01997a200b18c5e071de92ca6da100ddc6442f1ab16f31，28完整作业全部not_started/actual_results=null。数据binary/去重hash划分、三采样器、三种子100k训练、EMA/恢复、完整分母/FID/固定近邻子集与资源合同已写；完整执行器未实现。D累积/精确恢复external_gate待闭合。作者复读f44ee9/2dbf36、修订后035405核采用差异；来源及边界见reading/multimodal-image-diffusion-c-open-v1.md，接收见image-diffusion-c-acceptance-v1.json。

原A/B/U-Net/DDIM/评价和七节84小节候选保持，正式1612仍无；236内容+7导航/正式1611沿用旧验收。本批无新Datawhale/论文全文、代理、真实图集/生成权重/完整训练/云费/公开，无site build/browser。70be5c确认PRIVATE/main。下一步D CPU/单卡/2卡/4卡及累积/精度/通信/恢复/资源，再第8/六解答/交互/正式接入。其余多模态、17编、家族、带读、实际Datawhale阅读与完整公开范围不缩，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md',note)
p=ROOT/'research/reading/multimodal-image-diffusion-intake-design-v1.md';s=p.read_bytes().decode('utf-8')
s=s.replace('截至本轮（父fea6168a）','截至本轮（父ce820ca2）',1)
s=s.replace('B完整设计/原创材料已完成，C/D与六题仍待闭合','B完整设计/原创材料、C开放实现设计/有限接口已完成；D与六题仍待闭合',1)
s=s.replace('C/D明确历史TF代码阅读与现代可运行实现的差别。','C完整设计与有限接口检查见labs/108-image-diffusion/C_SPEC_V1.md、image-diffusion-c-acceptance-v1.json；28完整作业全未启动，完整执行器未实现。D尚待闭合CPU至多GPU/累积/恢复外部门槛。C/D明确历史TF代码阅读与现代可运行实现的差别。',1)
p.write_bytes(s.encode('utf-8'));append(p.relative_to(ROOT).as_posix(),note)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8');anchor='> 2026-10-17 Lab108 B进展：';assert s.count(anchor)==1
s=s.replace(anchor,'> 2026-10-17 Lab108 C进展：固定Diffusers/模型配置的5796行实际阅读、十节完整设计与18项有限库检查已完成；28完整作业全未启动。环境补充说明修正观测版本与新安装配方的区别。见image-diffusion-c-acceptance-v1.json；下一步D资源/多卡/恢复门槛，再第8/六解答/交互/正式1612。七节候选和现有站点保持。\n>\n'+anchor,1);p.write_bytes(s.encode('utf-8'))
p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，Lab108 C开放实现）**：Goal active。父ce820ca2b3e081f7388b253d275b1884538ca4f7，ca9014洁净，上轮progress。七节84小节候选保持，正式1612仍无；236内容+7导航及正式1611沿用验收。
>
> **下一步**先读research/image-diffusion-c-acceptance-v1.json、reading/multimodal-image-diffusion-c-open-v1.md、labs/108-image-diffusion/C_SPEC_V1.md和ENVIRONMENT_ADDENDUM_V1.md。完成D CPU/单卡/2卡/4卡、累积/精度/通信、精确恢复/资源记录，并闭合C的external_gate D_accumulation_and_exact_resume_before_full_training，再第8、六完整解答、交互/正式1612。不默认下载权重/图集/付费GPU或跑全训练；不重复旧A/B/结构/DDIM/评价/C有限检查、旧Lab106/107或指标。
>
> C固定Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5（2025-10-15），模型google/ddpm-cifar10-32/267b167dc01f0e4e61923ea244e8b988f84deb80。a161fa取得28资产5531311B、wheel703文件，22blob/11源码-wheel核对；仅代码/配置/元数据，无模型/Inception/CIFAR下载。16全文3395+9局部2401=5796行，25条观察，README图/Colab/CIFAR报告和多数库文件未读，见c-open-v1-ledger。
>
> d1bab2冻结4项，682f3c启动session3411、fe20cd exit0，c-library-first-v1八产物18检查通过；一次随机初始化CPU前向35746307参数/328张量、六单头SDPA，原始输出保存。baece3读实际报告/检查。DDIM50linspace19、333trailing1处列表/目标错位；DDPM50trailing/fixed_large末步19仍加噪声。C采用DDPM1000leading、DDIM100/50trailing；clip差异/EMA实核。无完整链/训练/预训练权重或GPU实测。
>
> C_SPEC十节21259B/SHA9445825e2b754a6bff01997a200b18c5e071de92ca6da100ddc6442f1ab16f31。28完整作业均not_started/actual_results=null；计划300000更新/38400000样本呈现/802060输出槽，全部非实测。完整C执行器未实现；数据本地SHA/真实train-dev数/Inception权重SHA为空，需实际取得后登记。C07依赖C04-101并复用step0。D跨作业门槛尚待设计。
>
> ENVIRONMENT_ADDENDUM修正B_SPEC把旧Python3.13.7/NumPy1.26.4观测直接称作可复现基础环境的过宽表述。NumPy1.26.4官方支持3.9—3.12，新建环境用CPython3.12系列，在C01/D锁patch、全部wheel与CPU/CUDA构建；旧真实报告不改。181a2a另存5页/元数据，未安装新环境。SciPy协议选择1.16.3；CPU有限检查不证明新环境/完整GPU流程兼容。
>
> B原13节设计与材料保持：B1八峰8192/2048/2048点，B2原创条纹960/240/240图；B60作业全未启动，训练器未实现。6407bf冻结5项，a5eb8b首次22检查/22产物；1440正对照及四反例、参数算术54274/50929，不是学习结果。见b-acceptance-v1，勿重跑。
>
> 七节候选保持114313B/SHA276e126e5d5f80223272a8fb041784785213fbe11f760b041379686f56a2770f；最终v6为427公式99显示/18表/26来源/5内链/零warning。正式1611保持166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。第7评价来源/两次Unicode失败、DDIM22页全图文与权重修正、原DDPM25页全图文、U-Net参数/A1旧证据沿用各acceptance。旧Datawhale图片缺口、Qwen20/42页、Lab106/107失败与D114未执行作业保持。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。70be5c确认PRIVATE/main。本批无新Datawhale/论文全文/代理、无模型权重/外部图集/完整训练/云费/公开、无site build/browser。旧1503—1514代理授权不外推16编。潜空间/流匹配、图像视频生成、统一多模态、17编/家族/带读/真实阅读和完整首版公开范围保持；持续私有commit/push，完整验收后才公开。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)
changed=sorted(mutable)+[
 'labs/108-image-diffusion/C_SPEC_V1.md','labs/108-image-diffusion/c-plan-v1.json','labs/108-image-diffusion/ENVIRONMENT_ADDENDUM_V1.md',
 'labs/108-image-diffusion/C_LIBRARY_PROBE_SPEC_V1.md','labs/108-image-diffusion/c-library-input-v1.json','labs/108-image-diffusion/c_library_probe.py',
 'research/acquire-image-diffusion-c-v1.py','research/manifests/multimodal-image-diffusion-c-open-v1.json',
 'research/manifests/multimodal-image-diffusion-c-environment-v1.json','research/record-image-diffusion-c-reading-v1.py',
 'research/reading/multimodal-image-diffusion-c-open-v1-ledger.json','research/reading/multimodal-image-diffusion-c-open-v1.md',
 'research/image-diffusion-c-library-freeze-v1.json','research/prepare-image-diffusion-c-plan-v1.py','research/accept-image-diffusion-c-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/runroot).iterdir());assert len(changed)==len(set(changed))
receipt={'scope':'C complete design, selected source reading and bounded library probe; not full model or chapter/site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','published':False,
 'private_repository_evidence':'70be5c PRIVATE/main','source_manifest':ident('research/manifests/multimodal-image-diffusion-c-open-v1.json'),
 'source_assets':28,'source_bytes':5531311,'wheel_files_verified':703,'git_blobs_verified':22,'selected_wheel_source_matches':11,
 'reading_ledger':ident('research/reading/multimodal-image-diffusion-c-open-v1-ledger.json'),
 'reading':{'full_text_files':16,'full_text_lines':3395,'partial_text_files':9,'partial_text_lines':2401,'total_file_lines':5796,'new_papers_Datawhale_full_readings':0,'linked_images_not_viewed':True},
 'environment_addendum':ident('labs/108-image-diffusion/ENVIRONMENT_ADDENDUM_V1.md'),'environment_manifest':ident('research/manifests/multimodal-image-diffusion-c-environment-v1.json'),
 'freeze':ident('research/image-diffusion-c-library-freeze-v1.json'),'frozen_files_unchanged':freeze['files'],
 'library_probe':{'start_tool':'682f3c','session':3411,'completion_tool':'fe20cd','exit_code':0,'checks':18,'files':8,
                  'report':ident(runroot+'/report.json'),'actual_output_read_tool':'baece3','saved_output_readback_finite_shape_and_hash':True,
                  'network_forwards':1,'random_weights_only':True,'full_model_sampling_chains':0,'training_updates':0,'GPU_context':False},
 'C_design':ident('labs/108-image-diffusion/C_SPEC_V1.md'),'author_reviews':['f44ee9','2dbf36','035405'],
 'plan':{'file':ident('labs/108-image-diffusion/c-plan-v1.json'),'jobs':28,'all_not_started':True,'actual_results_null':True,
         'complete_executor_implemented':False,'dependency_DAG_checked':True,'external_D_gate_pending':True,'totals':plan['totals']},
 'candidate_unchanged':ident(candidate),'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},
 'site_build_browser_new_agents_model_weights_datasets_full_training_cloud_spending':False,
 'prior_acceptance':ident('research/image-diffusion-b-acceptance-v1.json'),'prior_bound_files_preserved':list(preserved.values()),
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['D CPU/single/2/4GPU accumulation, precision, communication, exact resume and resource contracts; bind C external gate',
         'Section8/six answers/interactions/formal1612','Preserve all remaining multimodal/part17/family/guided-reading/Datawhale/public-completion scope'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(preserved),'actual_read_lines':5796,
                  'model_probe_checks':18,'C_jobs_not_started':28,'goal':'active'}))
