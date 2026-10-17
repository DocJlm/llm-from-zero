"""Receive section7, actual source readings and finite statistical examples, not full chapter/model metrics."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
    x=ident(r['path']);assert x['bytes']==r['bytes'] and x['sha256']==r['sha256'],r['path']
def append(p,s):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))
def reader(b):return re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n','',b.decode('utf-8').split('---',2)[2],count=1,flags=re.M).rstrip()

out=ROOT/'research/image-diffusion-evaluation-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip();assert parent=='e61c7b11fc2d359c5b44806c25812d74dae51f92'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
assert reader((ROOT/candidate).read_bytes()).split('## 7. ',1)[0].rstrip()==reader(old)
static=read('research/image-diffusion-candidate-static-v6.json');verify(static['candidate'])
assert static['completed_candidate_sections']==7 and static['subsections']==84 and static['math']==427 and not static['warnings']
acq=read('research/manifests/multimodal-image-diffusion-evaluation-v1.json')
assert acq['completed'] and len(acq['files'])==22 and len(acq['derived'])==82 and sum(r['bytes'] for r in acq['files'])==9879115
assert acq['paper_pages']=={'ttur':12,'clean':15,'bias':12} and acq['code_blob_hashes_checked']==12
for r in acq['files']+acq['derived']:verify(r)
for r in acq['recovery']['failures_preserved']:verify(r)
first=read('research/image-diffusion-evaluation-acquisition-failure-v1.json');second=read('research/image-diffusion-evaluation-unicode-recovery-failure-v1.json')
verify(first['script']);verify(first['raw_extraction']);verify(second['script'])
assert first['exit_code']==second['exit_code']==1
aid=acq['unicode_reading_aids'][0];verify(aid['raw']);verify(aid['reading_copy'])
assert aid['adjacent_pairs_combined']==9 and len(aid['unmatched_units_visibly_escaped'])==2 and aid['characters_silently_dropped']==0
assert (ROOT/aid['reading_copy']['path']).read_text(encoding='utf-8').count('[PDF-U+')==2
ledger=read('research/reading/multimodal-image-diffusion-evaluation-v1-ledger.json')
assert len(ledger['entries'])==42 and ledger['full_file_lines']==1011 and ledger['partial_file_lines']==695
assert ledger['full_code_or_support_files']==10 and ledger['partial_code_or_support_files']==2
for r in ledger['entries']:
    assert r['observations']
    if r['kind']=='paper_page':verify(r['text']);verify(r['image'])
    else:
        verify(r['source']);assert r['lines_read']==sum(b-a+1 for a,b in r['ranges_inclusive'])
assert ledger['paper_scope']['ttur']['read_pages']==[5,6,7]
assert ledger['paper_scope']['clean']['read_pages']==list(range(1,16)) and ledger['paper_scope']['bias']['read_pages']==list(range(1,13))
freeze=read('research/image-diffusion-evaluation-arithmetic-freeze-v1.json')
for r in freeze['files']:verify(r)
runroot='labs/108-image-diffusion/results/evaluation-arithmetic-first-v1'
run=read(runroot+'/report.json');result=read(runroot+'/result.json')
assert run['passed'] and run['checks']==run['checks_passed']==17 and run['rejections']==run['rejections_passed']==4
assert all(c['passed'] for c in result['checks']) and all(c['expected_rejection'] for c in result['expected_rejections'])
assert result['moment_gaussian_distance']==0 and result['empirical_w2_squared']=='1'
assert result['batch_example']['average_batch_distance']=='15/7' and result['batch_example']['merged_variance']=='8/7'
assert len(list((ROOT/runroot).iterdir()))==5
for r in run['files']:verify({'path':runroot+'/'+r['name'],'bytes':r['bytes'],'sha256':r['sha256']})
for r in freeze['files']:
    n=Path(r['path']).name
    if n=='evaluation-arithmetic-input-v1.json':n='input.json'
    assert (ROOT/runroot/n).read_bytes()==(ROOT/r['path']).read_bytes()

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md'}
prior=read('research/image-diffusion-ddim-acceptance-v1.json')
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
for r in preserved.values():verify(r)
oldm=read('research/manifests/multimodal-image-diffusion-ddpm-v1.json');oldfiles=oldm['files']+oldm['derived']
oldfiles += [{'path':r['output'],'bytes':r['bytes'],'sha256':r['sha256']} for r in read('research/manifests/multimodal-image-diffusion-ddpm-readable-v1.json')['files']]
oldfiles += read('research/manifests/multimodal-image-diffusion-tf115-groupnorm-v1.json')['files']
ddim=read('research/manifests/multimodal-image-diffusion-ddim-v1.json');oldfiles += ddim['files']+ddim['derived'];assert len(oldfiles)==157
for r in oldfiles:verify(r)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert subprocess.run(['git','check-ignore','-q','.references/multimodal-image-diffusion/evaluation-v1/clean.pdf'],cwd=ROOT).returncode==0

note='''## 2026-10-17：1612第7节与评价原始资料/有限反例

父e61c7b11fc2d359c5b44806c25812d74dae51f92，9160be洁净，上一轮progress。TTUR正式12页只读5—7图文，Clean-FID v3全部15页、FID偏差v3全部12页图文读完；新全文2/局部1，不把取得39页说成全读。10源码/支持全文1011行+2局部695行，总1706；a5a93b记录42逐页/文件观察。固定TTUR ec6561000644ef798b4a358846b1aee481332045、Clean e88c4d6269a4bbf04c04deeb578475b57719acee。

22原资产9879115B、82派生、12blob核对。4f6df4/4484fd首次取得后UTF8提取失败；e8258a严格UTF16修复也失败，5c2310修正初诊：9相邻代理对+2被$隔开的单元，不是10有效对。1f6818离线完成，保留原文本、两失败和两旧脚本，另立阅读副本9对合并/2可见占位，bd762f/8798cb按第3/5页原图核含义，无重下载、无猜字。失败范围见两个evaluation acquisition/recovery failure JSON。

4f1452执行前冻结3作者文件、AST后首次评价反例算术exit0：17数值/结构比较、4拒绝通过，五产物；bfce2e只读完整结果。八点分布同均值/协方差使高斯距离0而经验W2平方1；平均批次距离15/7与全组自身0不同；M2合并、有限均值平方偏差与A/B覆盖分开。未执行图像FID/Inception/CLIP或上游代码。

第7节19小节完成，562884/fcf48a/af1de0全文复读。初静态v5保留；仅把负值排错行限定为FID后，5cdf09最终v6七节84小节、427公式99显示/18表/26来源/5内链、零warning。候选114313B/SHA276e126e5d5f80223272a8fb041784785213fbe11f760b041379686f56a2770f。技术范围见multimodal-image-diffusion-evaluation-primary-v1.md；接收见image-diffusion-evaluation-acceptance-v1.json。

无新Datawhale全文/代理/权重/数据集/训练/云费/公开，无site build/browser，236内容+7导航和正式1611保持；0200c5确认PRIVATE/main。下一步冻结B低维/原创小图完整合同，再完成C开放实现/D CPU至多GPU设计、第8/六完整答案/交互/正式1612，不重复旧有限算例。其余多模态/17编/家族/带读/真实Datawhale和最终完整公开范围不变，Goal active。
'''
append('research/implementation-log.md',note);append('research/reading/multimodal-image-diffusion-intake-design-v1.md',note)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8');anchor='> 2026-10-17第6节进展：';assert s.count(anchor)==1
prefix='> 2026-10-17第7节进展：1612候选到七节84小节；评价原文Clean-FID15页/偏差12页全图文、TTUR5—7页局部，以及1706行采用代码/支持已读。有限评价反例17比较/4拒绝通过，不是真实图像指标。见image-diffusion-evaluation-acceptance-v1.json；下一步B/C/D完整实验与第8/六解答/交互。正式1612仍无。\n>\n'
p.write_bytes(s.replace(anchor,prefix+anchor,1).encode('utf-8'))
p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612第7节评价）**：Goal active。父e61c7b11fc2d359c5b44806c25812d74dae51f92，9160be洁净。本轮候选七节84小节，正式1612仍无；236内容+7导航及正式1611沿用原验收。
>
> **下一步**先读research/image-diffusion-evaluation-acceptance-v1.json及reading/multimodal-image-diffusion-evaluation-primary-v1.md。优先冻结B已知低维/原创小图的任务、数据/网络、优化/EMA/恢复、评价和预算，再完成C固定开放实现/D CPU至多GPU全部设计、第8/六完整解答/交互/整章正式接入。不重复A1/U-Net/DDIM/评价反例、旧语音视频Lab或指标；不默认下载权重/数据或跑云训练。
>
> 候选research/reading/multimodal-image-diffusion-course-candidate.md为114313B/SHA276e126e5d5f80223272a8fb041784785213fbe11f760b041379686f56a2770f。第7节19小节覆盖FID定义/矩阵根/矩近似反例/参照与前处理/偏差/误差条/全局统计/IS-KID边界/复制/资源/排错；562884/fcf48a/af1de0全文作者复读。初v5保留，负值排错仅限定FID后5cdf09最终v6通过427公式99显示/18表/26来源/5内链/零warning。原1—6读者正文保持；非整章或独立代理验收。
>
> 新评价阅读：TTUR正式12页仅5—7图文；Clean-FID arXiv2104.11222v3全部15页；FID偏差1911.07023v3全部12页。新全文2/局部1，30页实际图文。TTUR代码ec6561000644ef798b4a358846b1aee481332045，Clean e88c4d6269a4bbf04c04deeb578475b57719acee；10全文1011+2局部695=1706行。Clean fid.py只读1—344/507—570/576—602/645—724/896—1063；TTURLICENSE只1—12/201。42观察在evaluation-v1-ledger。没有底层Inception/CLIP模型阅读或运行。
>
> evaluation-v1取得22源9879115B、82派生、12blob SHA通过。4484fd首次UTF8解码失败，e8258a首次修复严格UTF16失败；5c2310确认9相邻有效代理对+2被$隔开的单元，纠正原10对初判。1f6818离线完成，无重下载；原all.txt101036B/SHA5cedda8095cf519e713691361c4e88e82288503bb4173b6726d96e2d4d4808e9不改，另立可读副本合并9对、两单元可见转义，按原图读，两个失败JSON/旧脚本保持。39页提取不等39页通读。
>
> 4f1452冻结EVALUATION_ARITHMETIC/输入/脚本三个作者文件、AST后首次有限算术exit0，17比较/4拒绝，results/evaluation-arithmetic-first-v1五文件；bfce2e只读核实际结果。输入actual_results=null是事前材料，真实产物另存。两八点高斯距离0/经验W2平方1，平均批次距离15/7而全组0。不是图像FID、训练或模型质量实验。
>
> 原DDIM第6节/22页全图文/11全文1244行/28比较8拒绝见image-diffusion-ddim-acceptance-v1.json；p14漏A²的权重修正与sigma0/共享参数条件保持。原U-Net35,746,307参数见unet-acceptance；A1十二正常十七拒绝/1199字段、十CLI保护/独立积分见a-run-acceptance。上述已接收有限程序与输出不重跑。
>
> 原DDPM正式12+补13页全图文，8全文1279+TPU wrapper361=1640行；diffusion_utils.py299行仍未读。DDPM94+TF3+DDIM60=157原缓存身份保持；TFGroupNorm只读249行，LICENSE未全文。旧Datawhale两Notebook图片缺口、Qwen视频20/42页、Lab106/107失败与D114未执行模型作业保持。正式1611为166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不改。本批无新Datawhale全文/代理/权重/数据集/训练/云费/公开，无site build/browser。潜空间/流匹配、图像视频生成、统一多模态、17编/家族/带读/Datawhale与完整首版公开范围保持。旧1503—1514代理授权不外推16编。0200c5确认PRIVATE/main；持续私有commit/push，完整验收后才公开，Goal active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)
changed=sorted(mutable)+[
 'labs/108-image-diffusion/EVALUATION_ARITHMETIC_V1.md','labs/108-image-diffusion/evaluation-arithmetic-input-v1.json','labs/108-image-diffusion/evaluation_arithmetic.py',
 'research/acquire-image-diffusion-evaluation-v1.py','research/finish-image-diffusion-evaluation-v1.py','research/finish-image-diffusion-evaluation-v2.py',
 'research/image-diffusion-evaluation-acquisition-failure-v1.json','research/image-diffusion-evaluation-unicode-recovery-failure-v1.json',
 'research/record-image-diffusion-evaluation-reading-v1.py','research/manifests/multimodal-image-diffusion-evaluation-v1.json',
 'research/reading/multimodal-image-diffusion-evaluation-v1-ledger.json','research/reading/multimodal-image-diffusion-evaluation-primary-v1.md',
 'research/check-image-diffusion-candidate-v5.mjs','research/check-image-diffusion-candidate-v6.mjs','research/image-diffusion-candidate-static-v5.json','research/image-diffusion-candidate-static-v6.json',
 'research/image-diffusion-evaluation-arithmetic-freeze-v1.json','research/accept-image-diffusion-evaluation-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/runroot).iterdir() if p.is_file());assert len(changed)==len(set(changed))
receipt={'scope':'1612 section7 author draft, evaluation primary readings and finite one-dimensional counterexamples; no image-metric/model/wholechapter/independent-agent/public-site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','published':False,'private_repository_evidence':'0200c5 PRIVATE/main',
 'source_acquisition':{'manifest':ident('research/manifests/multimodal-image-diffusion-evaluation-v1.json'),'source_files':22,'source_bytes':9879115,'derived_files':82,'total_rendered_pages':39,'code_blobs_checked':12,'initial_failure_tools':['4484fd','e8258a'],'offline_recovery_tool':'1f6818','both_failures_preserved':True,'unicode_pairs_combined':9,'unmatched_units_visibly_escaped':2,'unicode_visual_checks':['bd762f','8798cb']},
 'reading':{'ledger':ident('research/reading/multimodal-image-diffusion-evaluation-v1-ledger.json'),'scope':ledger['paper_scope'],'new_full_works':2,'new_partial_works':1,'actual_pages_read':30,'full_files':10,'full_lines':1011,'partial_files':2,'partial_lines':695,'entries':42,'new_Datawhale_full_readings':0},
 'pre_execution_freeze':ident('research/image-diffusion-evaluation-arithmetic-freeze-v1.json'),'frozen_author_files_unchanged':freeze['files'],
 'first_arithmetic_run':{'tool':'4f1452','exit_code':0,'report':ident(runroot+'/report.json'),'result':ident(runroot+'/result.json'),'files':5,'numeric_structure_checks':17,'expected_rejections':4,'upstream_or_model_or_image_metric_executed':False,'actual_result_review_tool':'bfce2e'},
 'candidate':static['candidate'],'static':static,'reader_sections1to6_preserved':True,'author_full_section7_rereads':['562884','fcf48a','af1de0'],'post_review_change':'Negative-value debugging row explicitly says FID, preserving KID finite-negative distinction; v5 kept, finalv6 passed.',
 'wholechapter_complete':False,'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},'site_build_or_browser_this_turn':False,'new_agents':0,'model_weights_datasets_training_cloud_spending':False,
 'prior_ddim_acceptance':ident('research/image-diffusion-ddim-acceptance-v1.json'),'prior_bound_files_preserved':list(preserved.values()),'prior_cached_sources_unchanged':157,'new_cached_files_verified':104,
 'formal1611_unchanged':ident('docs/zh-cn/course/16-multimodal/video-time-evidence.md'),'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Freeze complete B low-dimensional/original-small-image learning, data/network/training/EMA/recovery/evaluation budgets','Complete C fixed open implementation and D CPU-to-multiGPU designs, section8/six full answers/interactions/formal1612','Preserve remaining multimodal, part17, families, guided-readings, Datawhale and complete-publication scope'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True,'exclude_upstream_snapshots_dependencies_credentials':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(preserved),'old_cached_files_unchanged':157,'new_cached_files_verified':104,'actual_pages_read':30,'candidate_bytes':static['candidate']['bytes'],'goal':'active'}))
