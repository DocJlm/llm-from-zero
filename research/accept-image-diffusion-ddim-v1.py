"""Accept the DDIM primary reading, finite scalar run and section6 draft only."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
    now=ident(r['path']);assert now['bytes']==r['bytes'] and now['sha256']==r['sha256'],r['path']
def append(p,s):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))
def reader(b):return re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n','',b.decode('utf-8').split('---',2)[2],count=1,flags=re.M).rstrip()

target=ROOT/'research/image-diffusion-ddim-acceptance-v1.json';assert not target.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='23b6615da69cc0e870b184d30fc99bff7beb46ab'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
assert reader((ROOT/candidate).read_bytes()).split('## 6. ',1)[0].rstrip()==reader(old)
static=read('research/image-diffusion-candidate-static-v4.json');verify(static['candidate'])
assert static['completed_candidate_sections']==6 and static['subsections']==65 and static['math']==392 and not static['warnings']
acq=read('research/manifests/multimodal-image-diffusion-ddim-v1.json')
assert acq['completed'] and acq['paper_pages']==22 and len(acq['files'])==15 and len(acq['derived'])==45
assert sum(r['bytes'] for r in acq['files'])==10956259 and acq['code_git_blob_hashes_verified']==11
for r in acq['files']+acq['derived']:verify(r)
ledger=read('research/reading/multimodal-image-diffusion-ddim-v1-ledger.json')
assert ledger['paper_pages_text_and_image_read']==22 and len(ledger['entries'])==33
assert ledger['full_code_or_support_files']==11 and ledger['code_or_support_lines_read']==1244
assert {r['page'] for r in ledger['entries'] if r['kind']=='paper_page'}==set(range(1,23))
for r in ledger['entries']:
    assert r['observations']
    if r['kind']=='paper_page':verify(r['text']);verify(r['image'])
    else:
        verify(r['source']);assert len((ROOT/r['source']['path']).read_text(encoding='utf-8').splitlines())==r['lines']
freeze=read('research/image-diffusion-ddim-arithmetic-freeze-v1.json')
for r in freeze['files']:verify(r)
runroot='labs/108-image-diffusion/results/ddim-arithmetic-first-v1'
run=read(runroot+'/report.json');result=read(runroot+'/result.json')
assert run['passed'] and run['checks_passed']==run['checks']==28 and run['rejections_passed']==run['rejections']==8
assert all(r['passed'] for r in result['checks']) and all(r['expected_rejection'] for r in result['expected_rejections'])
assert result['algebra']['printed_weight_fails_this_example'] and result['algebra']['KL_exact']==result['algebra']['weighted_noise_exact']=='175/288'
assert result['algebra']['correct_gamma']=='175/162'
assert len(list((ROOT/runroot).iterdir()))==5
for r in run['files']:verify({'path':runroot+'/'+r['name'],'bytes':r['bytes'],'sha256':r['sha256']})
for r in freeze['files']:
    name=Path(r['path']).name
    if name=='ddim-arithmetic-input-v1.json':name='input.json'
    assert (ROOT/runroot/name).read_bytes()==(ROOT/r['path']).read_bytes()

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,
         'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md'}
prior=read('research/image-diffusion-unet-acceptance-v1.json')
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
for r in preserved.values():verify(r)
# Cached sources are verified by identity without repeating readings or lab calculations.
old=read('research/manifests/multimodal-image-diffusion-ddpm-v1.json')
oldfiles=old['files']+old['derived']
oldfiles += [{'path':r['output'],'bytes':r['bytes'],'sha256':r['sha256']} for r in read('research/manifests/multimodal-image-diffusion-ddpm-readable-v1.json')['files']]
oldfiles += read('research/manifests/multimodal-image-diffusion-tf115-groupnorm-v1.json')['files']
assert len(oldfiles)==97
for r in oldfiles:verify(r)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert subprocess.run(['git','check-ignore','-q','.references/multimodal-image-diffusion/ddim-v1/paper-v4.pdf'],cwd=ROOT).returncode==0

note='''## 2026-10-17：DDIM完整原文阅读、有限算术与1612第6节

父23b6615da69cc0e870b184d30fc99bff7beb46ab，afc892洁净，上一轮progress。OpenReview入口验证页未绕过，采用作者arXiv2010.02502v4；DDIM代码固定e8df66cf02e457719930748b5c26e37e3126dfdd。9940fc启动、25a9de终态exit0，取得15源10956259B、45派生，11代码blob SHA核对。实际读22页全部文字/原图，13图3表及编号至67公式；11代码/支持全文1244行，33观察见ddim-v1-ledger。models/diffusion.py/自定义dataset/外链/权重不在本次通读范围，新Datawhale全文0。

重点采用修正：alpha与bar_alpha对应；原p2 Eq2下界方向、p14 Eq30缺均值差系数A²/噪声权重打印式不照抄；均值差重新推得gamma=A²(1−a_t)/(2sigma²a_t)，有限例175/162，两路KL175/288。保留正方差与不共享时间参数理想条件，不能外推共享U-Net或sigma0；C1有疑问的扩展联合/索引记法不作为已证明密度采用。正文直接定义所选子序列条件更新。

7d0626先冻结三作者文件、AST后首次运行ddim_arithmetic.py，exit0，28数值结构点/8预期拒绝通过，五文件。report911B/SHA2af72e7b509f62d01def18c12b888c4758e582b00008a0d24f68a232e0f4a87d，result12950B/SHA46195f543877326cfba7b734d3b62ac8e2ad407a783441bbe27c7d88d7cffe3a。8afa3d只读核输出，不重跑。eta0结果.55与eta1删噪声.484375不同，clip两约定.2/1.1；uniform请求333实际334次、50000/64向下整批49984都为源码表达式算术，不是上游执行或图片生成。

第6节20小节覆盖尺度、时间抽样、MSE分母、优化/EMA、恢复/验证、DDPM与DDIM、正方差权重、时间列表、clip、随机流、ODE和完整实验记录。7c3c57/506b16/3aa7ae全文复读，9afa02静态v4六节65小节、392公式87显示/16表/17来源/3正文内链、零warning。候选88753B/SHA3caea723e7b30496c343f148b21260f0763439eaf87c1af8a31ed1ae090a6a32；16ffe2确认原1—5读者正文保持。intake顶端/进度表同步为当前六节，原逐批历史保留。

详见multimodal-image-diffusion-ddim-primary-v1.md和image-diffusion-ddim-acceptance-v1.json。旧A1/U-Net/语音视频Lab及失败、94DDPM+3TF参考保持，无新代理/模型权重/数据集/训练/云费/公开；本批无site build/browser，236内容+7导航/正式1611沿用原验收。39eb05确认PRIVATE/main。下一步第7评价/排错及B/C/D完整实验设计，随后第8/六解答/交互/全章/正式1612；其余多模态、17编、家族、带读、Datawhale和最终全书公开范围不变，Goal active。
'''
append('research/implementation-log.md',note);append('research/reading/multimodal-image-diffusion-intake-design-v1.md',note)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8');anchor='> 2026-10-17第5节进展：';assert s.count(anchor)==1
prefix='> 2026-10-17第6节进展：1612候选到六节65小节；DDIM v4全部22页图文/采用11文件1244行已读，新增有限标量算术28比较/8拒绝通过，训练/EMA/恢复/DDIM跳步及损失系数自行核对。见image-diffusion-ddim-acceptance-v1.json。正式1612仍无，下一步评价与完整B/C/D设计；没有模型训练或新公开。\n>\n'
p.write_bytes(s.replace(anchor,prefix+anchor,1).encode('utf-8'))
p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612第6节/DDIM）**：Goal active。父23b6615da69cc0e870b184d30fc99bff7beb46ab，afc892洁净。本轮候选六节65小节，正式1612仍无；236内容+7导航及正式1611沿用原验收。
>
> **下一步**先读research/image-diffusion-ddim-acceptance-v1.json及reading/multimodal-image-diffusion-ddim-primary-v1.md。继续第7节评价/排错，闭合B/C/D低维/小图/开放实现/CPU至多GPU的完整实验设计，再第8/六解答/交互/全章/正式页。不要重跑已完成A1、U-Net算表、DDIM标量算术、旧语音/视频Lab或指标。
>
> DDIM采用arXiv2010.02502v4（2022-10-05），不是把摘要当正文；22页文字及原图全读，13图3表/编号至67公式。OpenReview入口出现验证页未绕过。固定作者代码e8df66cf02e457719930748b5c26e37e3126dfdd，11全文1244行（8Python1054+支持190）。15源10956259B/45派生，11blob SHA通过；33逐页/文件观察在ddim-v1-ledger。models/diffusion.py、自定义数据集实现、外链Notebook/视频/权重不在本次通读范围，新Datawhale全文0。
>
> 原p2 Eq2下界方向、p14 Eq30/32/35系数不能照抄；用A=sqrt(a_s)−sqrt(1−a_s−sigma²)*sqrt(a_t/(1−a_t))重推gamma=A²(1−a_t)/(2sigma²a_t)。有限例gamma175/162，两路KL175/288。定理保留正方差/不共享参数条件，sigma0与实际共享U-Net不能混同。C1扩展联合与索引疑点保留，不作为已证明密度采用。实际denoising源使用当前状态。
>
> 7d0626冻结三个作者材料/脚本并AST后首次ddim_arithmetic.py，exit0：28数值/结构点、8预期拒绝，results/ddim-arithmetic-first-v1五文件，未执行上游/网络。report911B/SHA2af72e7b509f62d01def18c12b888c4758e582b00008a0d24f68a232e0f4a87d；result12950B/SHA46195f543877326cfba7b734d3b62ac8e2ad407a783441bbe27c7d88d7cffe3a。输入actual_results=null仍为事前材料，真实输出另存。eta0=.55与eta1去新噪声=.484375不同；clip约定.2/1.1，列表/批数只是表达式算术。
>
> 候选research/reading/multimodal-image-diffusion-course-candidate.md为88753B/SHA3caea723e7b30496c343f148b21260f0763439eaf87c1af8a31ed1ae090a6a32，原1—5读者正文保持。第6节20小节，7c3c57/506b16/3aa7ae全文作者复读；9afa02严格静态v4通过392公式87显示/16表/17来源/3内链/零warning。intake顶端表已同步当前状态，旧批次文字仍是历史。不是整章、独立代理或网站验收。
>
> 先前U-Net算表见image-diffusion-unet-acceptance-v1.json：56abd4首次328语义条目/35,746,307参数、12skip/6attention；仅形状/整数，无TF图。先前A1见image-diffusion-a-run-acceptance-v1.json：cf680c12正常/17拒绝/1199字段点，961c50十CLI保护，6ec319保存结果独立积分。上述原冻结材料及首轮产物不重跑，真实失败保留。
>
> DDPM原正式12+补充13页全图文、8全文1279+TPU wrapper361=1640行保持；diffusion_utils.py299行仍未读。94原DDPM资产/派生/辅助及3TF资产保持；TF GroupNorm只读1—16/159—391共249行，LICENSE未全文读。旧Datawhale两Notebook图片视觉缺口、Qwen视频20/42页不抹掉。正式1611为166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2；旧Lab106/107/D114未执行模型作业状态保持。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不改。无新模型/数据集/训练/云费/代理/公开，无本批site build/browser。潜空间/流匹配、图像视频生成、统一多模态、17编/家族/带读/真实Datawhale及完整首版公开范围保持。旧1503—1514代理授权不外推16编。39eb05确认PRIVATE/main，持续私有commit/push，完整验收后才公开，Goal active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)

changed=sorted(mutable)+[
 'labs/108-image-diffusion/DDIM_ARITHMETIC_V1.md','labs/108-image-diffusion/ddim-arithmetic-input-v1.json','labs/108-image-diffusion/ddim_arithmetic.py',
 'research/acquire-image-diffusion-ddim-v1.py','research/record-image-diffusion-ddim-reading-v1.py','research/check-image-diffusion-candidate-v4.mjs',
 'research/image-diffusion-candidate-static-v4.json','research/image-diffusion-ddim-arithmetic-freeze-v1.json',
 'research/manifests/multimodal-image-diffusion-ddim-v1.json','research/reading/multimodal-image-diffusion-ddim-v1-ledger.json',
 'research/reading/multimodal-image-diffusion-ddim-primary-v1.md','research/accept-image-diffusion-ddim-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/runroot).iterdir() if p.is_file())
assert len(changed)==len(set(changed))
receipt={'scope':'DDIM full primary reading, finite scalar arithmetic and1612 section6 author draft; not model execution, wholechapter, independent-agent or public-site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','published':False,'private_repository_evidence':'39eb05 PRIVATE/main',
 'source_acquisition':{'manifest':ident('research/manifests/multimodal-image-diffusion-ddim-v1.json'),'first_run_start_tool':'9940fc','completion_tool':'25a9de','exit_code':0,'source_files':15,'source_bytes':10956259,'derived_files':45,'code_blob_hashes_checked':11},
 'reading':{'ledger':ident('research/reading/multimodal-image-diffusion-ddim-v1-ledger.json'),'pages_text_and_images':22,'figures':13,'tables':3,'full_code_or_support_files':11,'lines':1244,'entries':33,'new_unique_Datawhale_full_readings':0,'source_technical_issues_preserved_in_note':True},
 'pre_execution_freeze':ident('research/image-diffusion-ddim-arithmetic-freeze-v1.json'),'frozen_author_files_unchanged':freeze['files'],
 'first_scalar_run':{'tool':'7d0626','exit_code':0,'report':ident(runroot+'/report.json'),'result':ident(runroot+'/result.json'),'files':5,'numeric_structure_checks':28,'expected_rejections':8,'upstream_or_model_executed':False,'actual_results_review_tool':'8afa3d'},
 'candidate':static['candidate'],'static':static,'reader_sections1to5_preserved':True,'author_full_section6_rereads':['7c3c57','506b16','3aa7ae'],
 'wholechapter_complete':False,'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},'site_build_or_browser_this_turn':False,
 'new_agents':0,'model_weights_datasets_training_cloud_spending':False,'prior_unet_acceptance':ident('research/image-diffusion-unet-acceptance-v1.json'),
 'prior_bound_files_preserved':list(preserved.values()),'prior_DDPM_TF_cached_files_unchanged':97,'new_DDIM_cached_files_verified':60,
 'formal1611_unchanged':ident('docs/zh-cn/course/16-multimodal/video-time-evidence.md'),'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Write section7 evaluation and debugging with adopted primary evidence','Complete B/C/D CPU-to-multiGPU experiment designs, section8 six worked answers, interactions and formal1612 integration','Preserve all remaining multimodal/part17/families/guided-readings/Datawhale/fullbook/public-site scope'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True,'exclude_upstream_snapshots_dependencies_credentials':True}}
with target.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(preserved),'new_cached_files':60,'old_cached_files_unchanged':97,'pages_read':22,'files_read':11,'lines_read':1244,'candidate_bytes':static['candidate']['bytes'],'goal':'active'}))
