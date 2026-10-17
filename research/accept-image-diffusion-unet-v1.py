"""Receive section5 and the saved shape calculator; never run a model or repeat prior labs."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
    now=ident(r['path']);assert all(now[k]==r[k] for k in ['bytes','sha256']),r['path']
def append(p,s):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))
def reader(b):
    return re.sub(r'^> 制作状态：[^\r\n]*\r?\n\r?\n','',b.decode('utf-8').split('---',2)[2],count=1,flags=re.M).rstrip()

out=ROOT/'research/image-diffusion-unet-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='3bb97e6f5f72f3c070e6d60683b98d457498e955'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT)
assert reader((ROOT/candidate).read_bytes()).split('## 5. ',1)[0].rstrip()==reader(old)
static=read('research/image-diffusion-candidate-static-v3.json');verify(static['candidate'])
assert static['completed_candidate_sections']==5 and static['subsections']==45 and static['math']==281 and not static['warnings']
freeze=read('research/image-diffusion-unet-layout-freeze-v1.json')
for r in freeze['files']+freeze['adopted_sources']:verify(r)
runroot='labs/108-image-diffusion/results/unet-layout-first-v1'
run=read(runroot+'/report.json');layout=read(runroot+'/layout.json')
assert run['passed'] and run['parameters']==layout['parameters']==35746307 and run['parameter_tensors']==328
assert len(run['verification']['checks'])==10 and all(r['passed'] for r in run['verification']['checks'])
assert run['time_embedding_check'] and run['authored_groupnorm_check']
assert len(list((ROOT/runroot).iterdir()))==5
for r in run['files']:verify({'path':runroot+'/'+r['name'],'bytes':r['bytes'],'sha256':r['sha256']})
for r in freeze['files']:
    name=Path(r['path']).name
    if name=='unet-layout-input-v1.json':name='input.json'
    assert (ROOT/runroot/name).read_bytes()==(ROOT/r['path']).read_bytes()

# Re-read receipts and original bytes only: none of the accepted calculators is called.
prior=read('research/image-diffusion-a-run-acceptance-v1.json')
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',candidate,
         'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md'}
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
intake=read('research/image-diffusion-intake-acceptance-v1.json')
for r in intake['preserved_previous_batch_files']:preserved[r['path']]=r
for r in preserved.values():verify(r)
for r in read('research/image-diffusion-a-implementation-freeze-v1.json')['files']:verify(r)
acq=read('research/manifests/multimodal-image-diffusion-ddpm-v1.json')
old_sources=acq['files']+acq['derived']
for r in read('research/manifests/multimodal-image-diffusion-ddpm-readable-v1.json')['files']:
    old_sources.append({'path':r['output'],'bytes':r['bytes'],'sha256':r['sha256']})
assert len(old_sources)==94
for r in old_sources:verify(r)
gn=read('research/manifests/multimodal-image-diffusion-tf115-groupnorm-v1.json')
assert len(gn['files'])==3 and sum(r['bytes'] for r in gn['files'])==45419
for r in gn['files']:verify(r)
ledger=read('research/reading/multimodal-image-diffusion-unet-v1-ledger.json')
assert ledger['entry']['lines_actually_read']==sum(b-a+1 for a,b in ledger['entry']['read_ranges_inclusive'])==249
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
assert subprocess.run(['git','check-ignore','-q','.references/multimodal-image-diffusion/tf115-groupnorm-v1/normalization.py'],cwd=ROOT).returncode==0

note='''## 2026-10-17：1612第5节与U-Net形状参数算表

父3bb97e6f5f72f3c070e6d60683b98d457498e955，980b03洁净，上一轮progress。复读已读DDPM unet/nn和CIFAR配置；新取得TensorFlow1.15固定590d6eef7e91a6a7392c8ffffb7b58f2e0c8bc6b的GroupNorm源码/许可/提交元数据三文件45419B，5383ad实际读normalization.py的1—16、159—391共249行，完整采用group_norm函数但文件局部，LICENSE仅取得。新论文/Datawhale全文0，旧DDPM唯一全文计数不增加。逐项观察见multimodal-image-diffusion-unet-v1-ledger.json。

56abd4先冻结三个作者材料/实现与四个采用源，AST后首次执行原创unet_layout.py，exit0。results/unet-layout-first-v1五文件保持：328语义变量条目、35,746,307参数，10结构/参数比较及sin/cos与另设四数两组GN核对通过。两种计数为逐变量与人工通道列表分块求和，不是独立代理或真实TF图。报告2065B/SHAf7851ed2825caf5a5aea16ba31a105bd3b7cb730aacc12c43e337a6a200da3d8；layout98523B/SHA42f5ac6117d71067d327789c024a8a88aededc6d15ee8879202cbf093be986d1。无卷积/MLP/softmax/网络前向或训练；没有重跑原A1。

第5节14小节包含NHWC输入输出、卷积、GN统计/2C、时间sin/cos与MLP、残差时间加法、下行/中间/上行12次配对、六注意力、参数计数、缓存/状态条件估算、输出方差接口和跨时间权重共享。74ae11/efaa5d全文作者复读；967a30静态v3五节45小节、281公式65显示、11表、8来源、2先修/6related、3正文内链、零warning。候选61282B/SHAfc326444f2f6e8fd1b6588927c4ea368887a31a89cd62f40e544c0da2729b58d。4ab43e原1—4读者正文保持。

范围见multimodal-image-diffusion-unet-v1.md及image-diffusion-unet-acceptance-v1.json。B=1/16/128的skip与score明确条件保存量，20P五份float32状态不冒称峰值。本批无新代理/权重/训练/云费/公开，无新site build/browser；236内容+7导航和正式1611沿用原验收。e72590确认PRIVATE/main。下一步第6节采用DDIM等一手材料、训练/EMA/恢复/采样协议与B/C/D完整设计，再7—8/六解答/交互/整章集成；其余多模态、17编、家族、带读、Datawhale和全书最终公开范围保持，Goal active。
'''
append('research/implementation-log.md',note)
append('research/reading/multimodal-image-diffusion-intake-design-v1.md',note)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8')
anchor='> 2026-10-17续作进展：';assert s.count(anchor)==1
prefix='> 2026-10-17第5节进展：1612已到第1—5节45小节候选，另立U-Net形状算表首次得到35,746,307参数并核12跳接/6注意力；这是整数形状算术，不是TF模型运行。249行GroupNorm局部阅读另记，原A1不重跑。见image-diffusion-unet-acceptance-v1.json；下一步第6节训练/采样与完整B/C/D设计。\n>\n'
p.write_bytes(s.replace(anchor,prefix+anchor,1).encode('utf-8'))

p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612第5节与U-Net形状算表）**：Goal active。父3bb97e6f5f72f3c070e6d60683b98d457498e955，980b03洁净。本轮候选五节45小节，正式1612仍无；236内容+7导航及正式1611沿用原验收。
>
> **下一步**先读research/image-diffusion-unet-acceptance-v1.json及reading/multimodal-image-diffusion-unet-v1.md。按第6节采用范围接读DDIM等采样一手材料，写训练/数据/随机数/EMA/恢复/采样协议，闭合B/C/D完整资源设计，再第7—8/六解答/交互/全章/正式页。不重复A1、形状算表、旧语音/视频Lab或指标。
>
> 56abd4先冻结3作者文件/4上游身份，再AST与unet_layout.py首轮exit0。results/unet-layout-first-v1五文件：328语义参数条目、35,746,307参数、10结构参数检查和时间嵌入/GN小数组通过；不是TensorFlow图变量导出/模型前向。report2065B/SHAf7851ed2825caf5a5aea16ba31a105bd3b7cb730aacc12c43e337a6a200da3d8；layout98523B/SHA42f5ac6117d71067d327789c024a8a88aededc6d15ee8879202cbf093be986d1。12跳接与6注意力存储均标条件估算，不是实测显存。输入/脚本/合同冻结未改。
>
> 当前候选research/reading/multimodal-image-diffusion-course-candidate.md为61282B/SHAfc326444f2f6e8fd1b6588927c4ea368887a31a89cd62f40e544c0da2729b58d。新增第5节14小节，原1—4读者正文保持；74ae11/efaa5d全文作者复读，967a30静态v3通过281公式65显示/11表/8来源/3正文内链/零warning。无独立新代理、无本批站点build/browser。
>
> DDPM固定1e0dceb3b3495bbe19116a5e1b3596cd0706c543的unet/nn及CIFAR配置复读，不增加原8全文1279行+TPU wrapper361行的唯一计数。5383ad另取TensorFlow1.15固定590d6eef7e91a6a7392c8ffffb7b58f2e0c8bc6b的源码/许可/元数据三件45419B；normalization.py实际读1—16/159—391共249行，含完整group_norm函数，但文件局部，LICENSE未全文读。新论文/Datawhale全文0，未导入TF，不vendor代码。
>
> 先前Lab108 A1见image-diffusion-a-run-acceptance-v1.json：cf680c首次12正常/17拒绝/1199字段数值结构点、961c50十CLI保护、6ec319仅保存结果独立积分。首轮23文件、保护9文件、8冻结源保持，原actual_results=null属于执行前材料，真实输出另存。A1报告SHA31812bfff0ff11bdc146a1f7192b98b4f1c7da8d24e1c857c327d981f72ea3c6。没有模型训练/权重/数据集下载/云费。
>
> DDPM正文12页+补充13页图文已读；16原资产/53派生/25阅读辅助和最初编码失败保持，diffusion_utils.py299行仍未读。旧Datawhale两Notebook图片附件视觉缺口不抹掉，Qwen视频报告仍20/42页。正式1611为166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2；Lab106/107及旧失败不重跑，D114模型作业仍未执行。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不改。潜空间/流匹配、图像视频生成、统一多模态、综合证据、17编、家族、原文带读、真实Datawhale阅读与最终完整首版公开范围保持。旧1503—1514代理授权不外推16编，本批无新代理。e72590确认PRIVATE/main；持续私有commit/push，完整验收后才公开，Goal active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)

changed=sorted(mutable)+[
 'labs/108-image-diffusion/UNET_LAYOUT_SPEC_V1.md','labs/108-image-diffusion/unet-layout-input-v1.json','labs/108-image-diffusion/unet_layout.py',
 'research/check-image-diffusion-candidate-v3.mjs','research/image-diffusion-candidate-static-v3.json','research/image-diffusion-unet-layout-freeze-v1.json',
 'research/manifests/multimodal-image-diffusion-tf115-groupnorm-v1.json','research/reading/multimodal-image-diffusion-unet-v1-ledger.json',
 'research/reading/multimodal-image-diffusion-unet-v1.md','research/accept-image-diffusion-unet-v1.py']
changed+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/runroot).iterdir() if p.is_file())
assert len(changed)==len(set(changed))
receipt={'scope':'1612 section5 author draft review and first fixed U-Net shape/parameter arithmetic; no model execution, wholechapter, independent-agent or public-site acceptance',
 'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','published':False,
 'private_repository_evidence':'e72590 PRIVATE/main','source_acquisition':{'manifest':ident('research/manifests/multimodal-image-diffusion-tf115-groupnorm-v1.json'),'files':3,'bytes':45419},
 'reading':{'new_unique_full_code_files':0,'new_unique_partial_code_files':1,'actual_new_lines_read':249,'ledger':ident('research/reading/multimodal-image-diffusion-unet-v1-ledger.json')},
 'pre_run_freeze':ident('research/image-diffusion-unet-layout-freeze-v1.json'),'frozen_author_files_unchanged':freeze['files'],
 'first_layout_run':{'tool':'56abd4','exit_code':0,'report':ident(runroot+'/report.json'),'result':ident(runroot+'/layout.json'),'files':5,'parameters':35746307,'semantic_parameter_tensors':328,'structure_parameter_checks':10,'time_and_authored_GN_checks':True,'TensorFlow_graph_or_model_execution':False},
 'candidate':static['candidate'],'static':static,'reader_sections1to4_preserved':True,'section5_author_rereads':['74ae11','efaa5d'],
 'wholechapter_complete':False,'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},'site_build_or_browser_this_turn':False,
 'new_paper_or_Datawhale_full_readings':0,'new_agents':0,'model_weights_datasets_training_cloud_spending':False,
 'prior_A1_acceptance':ident('research/image-diffusion-a-run-acceptance-v1.json'),'prior_bound_files_preserved':list(preserved.values()),'prior_DDPM_cached_files_unchanged':94,
 'formal1611_unchanged':ident('docs/zh-cn/course/16-multimodal/video-time-evidence.md'),'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Read adopted DDIM and section6 sources, write training/data/randomness/EMA/recovery/sampling protocol','Complete B/C/D CPU-to-multiGPU designs, sections7-8, six answers, interactions and formal1612 integration','Preserve remaining multimodal, part17, families, guided reading, Datawhale and full first-edition/public-site scope'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True,'exclude_upstream_snapshots_dependencies_credentials':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'prior_bound_files_preserved':len(preserved),'old_source_files_unchanged':94,'new_source_files':3,'candidate_bytes':static['candidate']['bytes'],'parameters':35746307,'goal':'active'}))
