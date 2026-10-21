"""Save the bounded GLM-130B reading/draft/CPU checkpoint; keep the edition open."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-primary-v1'
read=lambda p:json.loads(p.read_bytes())
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()
assert parent=='6868c8e4c209f7fb3e630a1b4d05e2abdbda1394'
reports={name:read(O/path) for name,path in [('primary','primary-check.json'),('gradient','gradient-check-v1/report.json'),('static','static-v1/report.json'),('planned_material','planned-material-check.json')]}
assert all(x['passed'] for x in reports.values())
manifest=read(R/'research/manifests/glm130b-primary-v1.json')
for row in manifest['cache_inventory']:
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
for row in reports['static']['rows']:assert sha((R/row['file']).read_bytes())==row['sha256']
old={name:(O/'before'/name).read_bytes() for name in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']}
for name,b in old.items():assert (R/name).read_bytes()==b,name
tail=old['HANDOFF.md'][-12558:]
assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (R/'research/glm130b-primary-acceptance-v1.json').exists()

inbox=read(R/'research/model-source-inbox.json')
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='GLM':return obj
        for v in obj.values():
            x=find(v)
            if x is not None:return x
    elif isinstance(obj,list):
        for v in obj:
            x=find(v)
            if x is not None:return x
family=find(inbox);assert family is not None
assert not any(x['name']=='GLM-130B' for x in family['entries'])
family['entries'].insert(2,{'name':'GLM-130B','url':'https://arxiv.org/abs/2210.02414v2','repository':'zai-org/GLM-130B','revision':'212215c54f8a9da2deed51455868305235664370',
 'state':'full_56_pages_21_figures_21_tables_read_15_repository_text_files_and_selected_code_API_scopes_read_draft_not_formal',
 'paper_draft':'research/glm130b-primary-v1/paper-candidate.md','lab':'labs/127-glm130b-gradient-shrink','acceptance':'glm130b-primary-acceptance-v1.json',
 'unread':'15 linked images, TensorBoard raw events, other repository/SAT/CUDA code; no pretrained weights or model training'})
family['state']='original_glm_formal_done_glm130b_primary_draft_cpu_design_done_pending_formal_and_family_extension'
family['next']='GLM-130B 56页/21图21表、固定训练日志/源码指定范围、八节六题带读稿和Lab127 CPU标量/完整单多卡设计已完成本批检查。先接GLM-130B正式带读/实验两页、梯度与实际更新互动及读者包，再继续官方ChatGLM、GLM-4/现代GLM-5原报告及家族专题。原GLM已正式接站；Lab127主9+可选9训练均仅设计，未创建模型。'
family['reading_records'].extend(['reading/glm130b-primary-v1.md','reading/glm130b-v2-pages.jsonl','reading/glm130b-primary-files-v1.jsonl'])
family['last_checked']='2026-10-21'
serialized=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8')
prior=old['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):serialized=serialized.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(serialized)

name='research/first-edition-remaining-20261021.md';s=old[name].decode('utf-8')
a='> 本表2026-10-21续更：原始GLM带读/实验两页、两处交互与Lab126 v2包本批验收通过，当前271内容+7导航。下一项GLM后续演进与模型专题；下列历史台账/十包盘点计数仍按其原版本范围，不因本次接站重新计成全书已审。'
b='> 本表2026-10-21续更：GLM-130B 56页/21图21表、固定训练日志与源码指定范围、带读稿和Lab127 CPU机制/完整设计已完成本批检查，尚未正式接站。当前仍271内容+7导航；下一项GLM-130B带读/实验两页、互动与读者包，再继续家族演进。下列历史台账/十包盘点计数保持原版本范围。'
assert s.count(a)==1;s=s.replace(a,b,1)
a='下一项继续GLM-130B、官方ChatGLM/GLM-4和现代GLM-5原报告/发布物，形成家族演进专题。'
b='下一项将GLM-130B八节六题带读稿与Lab127接成正式两页、梯度/更新互动及读者包并验收（本批阅读与CPU检查见reading/glm130b-primary-v1.md）。随后继续官方ChatGLM/GLM-4和现代GLM-5原报告/发布物，形成家族演进专题。GLM-130B新增1篇全文；Lab127主9与可选9个训练均仅设计，不是130B模型复现。'
assert s.count(a)==1;s=s.replace(a,b,1);(R/name).write_bytes(s.encode('utf-8'))

insert='''

> **最新续作定位（GLM-130B全文与Lab127制作稿）**：2026-10-21，Goal active，父6868c8e4。原报告2210.02414v2的56页/21图21表已读，31页32PNG实际查看；固定仓库15文字文件全文、2源码区段及2API区段，15外链图与TensorBoard事件未读。带读稿8节6答案/4公式、Lab127 CPU标量机制与完整单四卡设计落盘，尚未接站。见research/reading/glm130b-primary-v1.md与glm130b-primary-acceptance-v1.json。
>
> **实际检查**：148缓存SHA、23HTTP来源、56逐页/19文件区段台账；CPU每标准运行24反向/13标量更新。EGS保持前向但SGD/Adam/共享历史/裁剪/衰减/绑定梯度不同，FP16先溢出反例仍inf。v1保留，v2补超大整数/文件名碰撞检查、数值不变；解析式、仓库外2成功/9预期拒绝通过。4Markdown4严格公式14本地目标及现有ID通过；既有公开材料14文件/15902、4098、2000计数与SHA核回，没有重跑旧研究。
>
> **原文限定**：EGS不全程0.1，数据与lr/恢复点多次调整；95%token/30%序列/15%位置分母不同。MIP早期任务暴露不自动证明测试样本泄漏，MRPC/ReCoRD文档冲突未知。INT4仅主要线性权重、FP16激活/反量化，原文区间和示例TP等不一致保留；显存/加载/长序列OOM分别解释。p48错位表用原裁剪图核。主检查首次猜错source-lock文件名日志保留，修实际-v1路径通过。
>
> **直接下一步**：research/glm130b-primary-v1/paper-candidate.md与labs/127-glm130b-gradient-shrink制作正式带读/实验两页、前向/梯度/参数更新互动及可迁移包，再build/仓库外/桌面手机验收。当前正式271内容+7导航不变。之后官方ChatGLM、GLM-4/现代GLM-5原报告、家族专题及完整其他目标。不要重读已记全文或把旧现代README/API当技术报告。
>
> **真实边界与收尾**：主9FP32+可选9FP16仅完整设计，901376参数/16P14422016B为计划算术，模型执行器未创建；0模型训练/权重/分词/GPU/依赖安装/收费/新代理，本批0站点build/browser。无预览或待poll，B音频用户听核沿用，Inter/大chunk/TTS词窗再分发等整书余项保留。上游ignored，首LF/历史12558B/日志追加保持，持续私有commit/push，Goal不可complete。
>
'''.encode('utf-8')
before=old['HANDOFF.md'];i=before.index(b'\n')+1
(R/'HANDOFF.md').write_bytes(before[:i]+insert+before[i:]);assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-21：GLM-130B原文、训练历史与Lab127梯度机制

父6868c8e4c209f7fb3e630a1b4d05e2abdbda1394。新增1论文全文2210.02414v2，56页/全部21图21表、31不同页32PNG实际查看；固定仓库212215c的15文件文字全文、2代码区段、Torch2.9两API区段。19文件/56逐页具体台账，15外链图和TensorBoard事件未读，SAT/CUDA未读未执行；23HTTP来源/148缓存SHA核回，上游ignored。

原GLM二维位置到130B一维RoPE、DeepNorm具体系数、三种分母、TP/PP/DP与气泡/HFU/MFU分清；训练日志中EGS/lr/材料/恢复点变化和矛盾保留。MIP任务暴露不自动等同测试样本泄漏，MRPC/ReCoRD冲突未知。量化覆盖、scale/反量化、加载峰值和长序列OOM、论文区间与固定示例不一致分别解释；评测口径/许可不可互换。p48表错位以原裁剪图核回；native pdftotext路径不存在不妨碍既有提取，首来源检查误用source-lock.json，改实际-v1后通过，原失败日志保留。

8节6答案4公式带读稿、Lab127原创CPU自动求导/优化器程序与六节研究协议完成，尚未正式接站，仍271内容+7导航。标准运行24反向13标量更新，SGD/Adam/历史矩/绑定梯度/裁剪/衰减/半精度溢出逐项核；v1原件保留，v2输入保护改变且数值一致。解析式、仓库外2成功9拒绝通过；4Markdown4严格公式14本地目标/现有ID有效。既有公开材料14文件身份与15902/4098/2000计数核回，不算新语义通读。

研究计划为解绑输入输出的小型补空模型901376参数，16P14422016B元素载荷；主FP32三条件×三seed9运行，可选FP16另9，所有模型训练未执行/执行器未建。每窗口64段、2000窗口，真实D冻结后计算；CPU短程、单GPU预检、Linux/CUDA/NCCL四卡的损失归约/恢复/失败/跳步合同完整。无权重/分词器/新依赖/上游代码执行/模型训练/GPU/收费/新代理；本批无build/browser，旧244测试不冒充本批重跑。

见reading/glm130b-primary-v1.md、glm130b-primary-acceptance-v1.json。下一先正式GLM-130B带读/实验两页、梯度更新互动/包及验收，再官方ChatGLM/GLM-4/现代GLM-5和完整家族/阅读/整书目标。B听核沿用，无预览/待poll；首LF/12558B历史/日志前缀保持，私有持续同步，Goal active。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(old['research/implementation-log.md']+append)
acceptance={'passed':True,'date':'2026-10-21','parent_commit':parent,
 'scope':'same-author GLM-130B primary reading, paper draft, scalar CPU mechanism and full future study design; not formal site or family acceptance',
 'new_full_papers':1,'paper_pages':56,'numbered_figures':21,'numbered_tables':21,'visually_viewed_pages':31,'viewed_png_files':32,
 'full_repository_text_files':15,'selected_code_files':2,'selected_API_sections':2,'unviewed_linked_images':15,'raw_tensorboard_events_read':False,
 'cache_files_verified':len(manifest['cache_inventory']),'checks':reports,'formal_content':271,'navigation':7,'draft_site_integrated':False,
 'canonical_scalar_backward_calls':24,'canonical_scalar_optimizer_steps':13,'planned_primary_model_runs':9,'planned_optional_fp16_model_runs':9,
 'model_training_updates':0,'models_constructed':0,'gpu_runs':0,'weights_downloaded':0,'new_agents':0,'site_builds':0,'browser_checks':0,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_original_prefix':True,
 'retained_failed_check':'research/glm130b-primary-v1/primary-check.log','retained_old_CPU_results':'labs/127-glm130b-gradient-shrink/results/cpu-v1/',
 'next':'Formalize the GLM-130B paper and Lab127 pages, gradient/update interaction and portable reader package; then continue the complete model-family and first-edition scope.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(R/'research/glm130b-primary-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'cache_files':len(manifest['cache_inventory']),'formal_content':271,'navigation':7,'goal_status':'active','historical_tail_preserved':True,'log_prefix_preserved':True}))
