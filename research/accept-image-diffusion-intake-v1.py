"""Record DDPM reading and the partial1612 draft; this is not whole-chapter acceptance."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(path):return json.loads((ROOT/path).read_text(encoding='utf-8'))
def ident(path):
 b=(ROOT/path).read_bytes();return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):
 actual=ident(r['path']);assert actual['bytes']==r['bytes'] and actual['sha256']==r['sha256'],r['path']
def append(path,text):
 p=ROOT/path;p.write_bytes(p.read_bytes()+('\n\n'+text.strip()+'\n').encode('utf-8'))

target=ROOT/'research/image-diffusion-intake-acceptance-v1.json'
assert not target.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='ac795cc70a9670a197127bc5466b2b909833acda'
previous=read('research/video-integration-acceptance-v1.json')
for r in previous['files']:verify(r)
sources=read('research/manifests/multimodal-image-diffusion-ddpm-v1.json')
readable=read('research/manifests/multimodal-image-diffusion-ddpm-readable-v1.json')
for r in sources['files']+sources['derived']:verify(r)
for r in readable['files']:verify({'path':r['output'],'bytes':r['bytes'],'sha256':r['sha256']})
failure=read('research/image-diffusion-ddpm-acquisition-failure-v1.json')
verify(failure['default_encoding_extract'])
ledger=read('research/reading/multimodal-image-diffusion-ddpm-v1-ledger.json')
assert len(ledger['entries'])==34
for r in ledger['entries']:
 verify(r['source']);assert r['observation'] and r['evidence'] and not r['execution']
 if 'pdf_page' in r:verify(r['text']);verify(r['page_image'])
assert sum(e.get('read_lines',0) for e in ledger['entries'])==1640
static=read('research/image-diffusion-candidate-static-v1.json');verify(static['candidate'])
freeze=read('research/image-diffusion-a-freeze-v1.json')
for r in freeze['records']:verify(r)
assert not freeze['actual_lab_run']
for name,n in [('a-inputs-v1.json',12),('a-reference-v1.json',12)]:
 x=read('labs/108-image-diffusion/'+name);assert len(x['cases'])==n and x['actual_results'] is None
assert len(read('labs/108-image-diffusion/a-inputs-v1.json')['rejections'])==17
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()

note='''## 2026-10-17：1612连续图像扩散的原文阅读、前三节与A材料

父ac795cc70a9670a197127bc5466b2b909833acda，7fb0c3确认洁净；上一轮已产生成果，归类progress。新取得DDPM NeurIPS2020正式12页+补充13页，全部文字/原页PNG实际读完；作者代码固定1e0dceb3b3495bbe19116a5e1b3596cd0706c543。8文件全文1279行+TPU wrapper1—235/390—515共361行局部，总1640行。34条逐页/逐文件观察见multimodal-image-diffusion-ddpm-v1-ledger.json；主/补属于同一工作两个文档，不算两种新方法。旧Datawhale台账只复查，无新增教程通读。

358876下载16资产100147764B，dd4d14默认pdftotext编码导致UTF8读失败，原脚本/错误/提取字节保留；ac56f3显式编码修复，8fcb0a本地恢复不重下载，原10代码与Git树blob SHA核合。53派生文件含坏编码原文保留，33a060另造25份去LaTeXiT/压缩空白的阅读辅助；所有原PDF/正文/图像在.references排除。根树无LICENSE，未vendor原代码、未导入TF或取权重/图集。

原文区分已知x0后验与生成反向分布、式12权重与式14简化、首步离散bin及渐进压缩概念证明。采用实现补记t=0↔数学1、fixedlarge首log、clip路径、MSE维度分母、无条件标签、U-Net中间attention、init_scale0实际1e-10、max_steps默认1e10及dummy_noise只取shape等边界，不将静态发现称为实跑。

前三节候选22977B/SHA4c31f959d9633f48cb5a2805c2892b75854738554d423970d3817d99fd3daaa6，共20小节；55d06a/10cbc4落盘后全文作者复读。c8a3bd严格静态128公式/26显示/4表/5来源/1正文内链、先修/related存在，零warning。不是完整1612或独立代理验收；完整八节、六答案、交互与B/C/D均保留。

Lab108 A_SPEC与a-inputs/a-reference为执行前材料：12正常/17拒绝，108d9b仅九条Fraction作者解析算术核对，不是Lab运行。输入SHA1ad98c71267132703b58ee86a85b45ca34d7154a735361527e77a0d1f25c9a1f、参考SHAe09fbbd6c86787d471dad2e992b3c1cf53daf80950e9d406198ad47f33c2e76d；actual_results=null。下一步按材料实现有限A计算与独立比较/CLI保护，再首次运行，继续第4节损失推导；其余历史/采样原文按intake采用队列接读，不扩成无关产品审计。

236内容+7导航/正式1611沿用上轮验收，本批没有站点构建/浏览器、新模型/媒体/训练/依赖安装/云费或子代理。全书原范围和公开验收不缩，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md',note)
append('research/reading/multimodal-image-diffusion-intake-design-v1.md',note)

p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8')
prefix='> 2026-10-17新增进展：1612连续图像扩散已完成DDPM正式正文/补充25页实际图文阅读与采用代码1640行；前三节20小节候选和Lab108 A首批执行前材料已落盘。参见image-diffusion-intake-acceptance-v1.json。正式1612尚无，八节/六题/交互/完整实验范围保持；下一步有限A实现与第4节目标推导。\n>\n'
anchor='> 2026-10-17最新执行定位：'
assert s.count(anchor)==1
s=s.replace(anchor,prefix+anchor,1);p.write_bytes(s.encode('utf-8'))

p=ROOT/'HANDOFF.md';b=p.read_bytes();marker='下方保留历史迁移记录。'.encode('utf-8');suffix=b.split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，连续图像扩散1612起步）**：Goal active。父ac795cc70a9670a197127bc5466b2b909833acda，7fb0c3洁净。1611及七交互已正式验收，236内容+7导航；本轮1612只在research形成前三节20小节候选，正式页尚无。
>
> **下一步**先读research/image-diffusion-intake-acceptance-v1.json、reading/multimodal-image-diffusion-intake-design-v1.md和primary笔记。Lab108 A_SPEC/a-inputs/a-reference已固定执行前材料（12正常/17拒绝），尚无计算实现/运行器/实际结果。实现独立计算与比较、严格输入/唯一输出目录后首次有限CPU运行，保留失败；再写第4节完整ELBO/后验KL/噪声权重/简化目标/首步解码与score关系。其他第5—8节/六完整答案/B/C/D资源设计/交互仍待完成。
>
> DDPM NeurIPS2020正式12页+补充13页（印刷13—25）全部文字/原页图已读；34条台账multimodal-image-diffusion-ddpm-v1-ledger.json。作者固定1e0dceb3b3495bbe19116a5e1b3596cd0706c543：8文件全文1279行，TPU wrapper仅1—235/390—515共361行，总1640；另一个diffusion_utils.py299行仅取得未读。不可把后缀2的阅读外推。没有TF导入/训练/权重/图集或云费。根目录无LICENSE，不vendor原代码。
>
> 下载16资产100147764B；dd4d14默认pdftotext编码失败，原脚本/错误/坏编码提取保存。8fcb0a用显式UTF8本地恢复，原代码blob SHA核合，不重下载；53派生+25阅读辅助文件均.references忽略。公式以页图为准，辅助文本只去LaTeXiT及压空白。旧Datawhale两扩散Notebook/两utilities读过的台账仅复查，本轮无新增教程通读，旧图附件视觉缺口不抹掉。
>
> 当前候选research/reading/multimodal-image-diffusion-course-candidate.md为22977B/SHA4c31f959d9633f48cb5a2805c2892b75854738554d423970d3817d99fd3daaa6；55d06a/10cbc4全文复读，c8a3bd严格静态128公式26显示/4表/5来源/零warning。原创两步beta9/25、x0=1、noise[-1,1/2]给路径[1,1/5,23/50]；后验系数20/41、var9/41、mean146/205，双点最小噪声MSE16/9、平稳高斯反向方差9/25分开。
>
> 108d9b只做九条Fraction作者解析算术核对，不能写Lab108通过。a-inputs SHA1ad98c71267132703b58ee86a85b45ca34d7154a735361527e77a0d1f25c9a1f、a-reference SHAe09fbbd6c86787d471dad2e992b3c1cf53daf80950e9d406198ad47f33c2e76d；actual_results=null。不要改参考迁就后续实现；A10是全部bin输出加解析端点/总和/对称约束，不是256个伪实测概率。
>
> 正式1611仍166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2；video-integration-acceptance-v1.json沿用，旧Lab106/107及失败不重跑。D114模型作业仍未执行，默认无完整训练/权重下载/云GPU。Qwen视频报告保持20/42页选读。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不改。
>
> 依原计划继续DDIM/必要历史原文、潜空间/流匹配、图像视频生成、统一多模态、综合证据任务、17编、模型家族、原文带读、真实Datawhale阅读及全书公开验收。旧1503—1514并行审查授权不外推新16编代理，本批未创建代理。持续私有commit/push，完整首版验收后才公开，Goal保持active。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)

files=['HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
 'labs/108-image-diffusion/A_SPEC_V1.md','labs/108-image-diffusion/a-inputs-v1.json','labs/108-image-diffusion/a-reference-v1.json',
 'research/acquire-image-diffusion-ddpm-v1.py','research/finish-image-diffusion-ddpm-v1.py',
 'research/author-image-diffusion-a-v1.py','research/check-image-diffusion-candidate-v1.mjs',
 'research/record-image-diffusion-ddpm-reading-v1.py','research/accept-image-diffusion-intake-v1.py',
 'research/image-diffusion-a-freeze-v1.json','research/image-diffusion-candidate-static-v1.json',
 'research/image-diffusion-ddpm-acquisition-failure-v1.json',
 'research/manifests/multimodal-image-diffusion-ddpm-v1.json','research/manifests/multimodal-image-diffusion-ddpm-readable-v1.json',
 'research/reading/multimodal-image-diffusion-ddpm-v1-ledger.json','research/reading/multimodal-image-diffusion-ddpm-primary-v1.md',
 'research/reading/multimodal-image-diffusion-intake-design-v1.md','research/reading/multimodal-image-diffusion-course-candidate.md']
allowed_old_changes=set(files[:3])
preserved=[r for r in previous['files'] if r['path'] not in allowed_old_changes]
for r in preserved:verify(r)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
report={'scope':'DDPM formal-source reading, partial1612 sections1-3 and authored pre-execution Lab108 A materials; not wholechapter, model/runtime or public-site acceptance',
 'date':datetime.now(timezone.utc).isoformat(),'parent':parent,'previous_goal_turn_classification':'progress','goal_status':'active','private_repo_evidence':'f01663 PRIVATE/main',
 'new_primary_work':'DDPM2020; main12 and supplement13 are two documents of one work','new_unique_Datawhale_full_readings':0,
 'source_acquisition':{'manifest':ident('research/manifests/multimodal-image-diffusion-ddpm-v1.json'),'source_files':16,'source_bytes':100147764,'derived_files':53,'readable_aids':25,
  'first_failure':ident('research/image-diffusion-ddpm-acquisition-failure-v1.json'),'recovery_tool':'8fcb0a','reading_aids_tool':'33a060'},
 'reading':{'paper_pages':12,'supplement_pages':13,'full_code_or_support_files':8,'partial_code_files':1,'lines_read':1640,'ledger':ident('research/reading/multimodal-image-diffusion-ddpm-v1-ledger.json')},
 'candidate':static['candidate'],'strict_static':static,'author_saved_text_reread_tools':['55d06a','10cbc4'],
 'A_materials':freeze,'author_fraction_check_tool':'108d9b','actual_lab_run':False,
 'formal1612_exists':False,'site_pages':{'content':236,'navigation':7},'site_build_or_browser_this_turn':False,
 'new_models_dependencies_weights_media_training_GPU_cloud_spending':False,'new_agents':0,'published':False,
 'preserved_previous_batch_files':preserved,'prior_video_acceptance':ident('research/video-integration-acceptance-v1.json'),
 'formal1611':ident('docs/zh-cn/course/16-multimodal/video-time-evidence.md'),
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'remaining':['Implement/verify frozen Lab108 A calculations and CLI before first finite runtime','Write1612 sections4-8, six answers, B/C/D complete experiment designs, interactions and author acceptance',
              'Read adopted DDIM/historical/related sources without turning cached files into reading claims','Preserve all remaining multimodal/part17/families/guided reading/Datawhale/fullbook/public-site scope'],
 'files':[ident(path) for path in files],
 'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True,'exclude_snapshots_dependencies_credentials':True}}
with target.open('x',encoding='utf-8') as f:json.dump(report,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'files_with_receipt':len(files)+1,'verified_source_assets_and_derivatives':16+53+25,'prior_files_preserved':len(preserved),
 'candidate_bytes':static['candidate']['bytes'],'main_sections':3,'subsections':20,'actual_lab_run':False},ensure_ascii=False))
