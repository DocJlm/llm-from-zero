"""Accept DiT sections5-7, finite cost arithmetic, and two tutorial-image reading gaps."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='1bd505d3066da30a8356fe032e4ee5ca4adac5a7'
CANDIDATE='research/reading/multimodal-dit-course-candidate.md'
OUT=ROOT/'research/dit-section7-acceptance-v1.json'
assert not OUT.exists()
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
static=read('research/dit-section7-static-v2.json');verify(static['candidate'])
assert (static['completed_sections'],static['subsections'],static['math'],static['display_math'])==(7,92,396,66)
assert static['sources']==17 and static['tables']==7 and not static['warnings'] and static['formal_page_absent']
old=subprocess.check_output(['git','show',PARENT+':'+CANDIDATE],cwd=ROOT).decode('utf-8')
new=(ROOT/CANDIDATE).read_text(encoding='utf-8')
assert old.split('\n## 1.',1)[1].rstrip('\n')==new.split('\n## 1.',1)[1].split('\n## 5.',1)[0].rstrip('\n')
correction=read('research/dit-section7-wording-correction-v1.json');verify(correction['after'])
restored=new
for change in reversed(correction['changes']):
    assert restored.count(change['after'])==1
    restored=restored.replace(change['after'],change['before'],1)
restored_bytes=restored.encode('utf-8')
assert len(restored_bytes)==correction['before']['bytes'] and hashlib.sha256(restored_bytes).hexdigest()==correction['before']['sha256']
assert read('research/dit-section7-static-v1.json')['candidate']==correction['before']
ledger=read('research/reading/multimodal-dit-scaling-ledger-v1.json');verify(ledger['note'])
assert ledger['new_image_files_viewed']==2 and not ledger['new_full_tutorial_read_credit'] and not ledger['new_full_paper_read_credit']
for item in ledger['images']+ledger['metadata_only']:verify(item['source'])
verify(ledger['tutorial_revisit']['source'])
budget=read('research/dit-budget-check-v1.json')
assert budget['passed'] and len(budget['checks'])==10 and all(c['passed'] for c in budget['checks'])
assert budget['model_instances']==budget['training_updates']==0 and not budget['gpu_used']
assert budget['script_sha256']==ident('research/check-dit-budget-v1.py')['sha256']
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         CANDIDATE,'research/reading/multimodal-dit-intake-v1.md','labs/110-diffusion-transformer/README.md'}
prior_name='research/dit-section4-acceptance-v1.json';prior=read(prior_name)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_name)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (ROOT/'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()
lab=ROOT/'labs/110-diffusion-transformer/README.md'
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',lab.read_text(encoding='utf-8')):
    if not link.startswith('https://'):assert (lab.parent/link).exists(),link

top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1614 DiT前七节）**：Goal active；父1bd505d3066da30a8356fe032e4ee5ca4adac5a7，055ecd洁净。上轮与本轮均progress。接收research/dit-section7-acceptance-v1.json；整书未完成/未公开。
>
> **下一步优先Lab110原创材料及B/C/D完整设计**：固定具体任务/划分/评分，U-Net与DiT同目标/同更新和同预算对照，patch/深宽/条件/初始化；实际表示路径说清、不能借用Lab109尚未运行的权重当现成输入。C冻结原作者VAE/权重/依赖/评测器/参考统计与可得性门槛，D闭合CPU到多GPU/累积/EMA/随机恢复/资源。随后第8节、六答案、六交互、全章复读及正式站点验收。不要继续用阅读/算术次数替代这些完整设计。
>
> 候选reading/multimodal-dit-course-candidate.md前七节92小节，91627B/SHA8269f363241bd9fba7286b21ddaf23d43ce17e860d4cf04eae78eb8ef95dce39；9b0a3d严格396公式/66显示/7表/17来源。d43bd7/bfbdd3/fabc05新第5—7节作者全文复读；第6节仅改“少量展示”与仅双CFG丢空半边两句，修前91591B及静态v1可由correction记录精确重建。前四节正文不变，正式1614仍无，站点238内容+7导航。
>
> 869fbe标准库预算10组首次通过，4a6d0d读回。XL2trainable674834720/主要MAC118621421568，512主要MAC524538298368；按作者29.05/118.64同预算40万→97943步，未知FID=null。50K/W4/b32/S250实际计划50048、391轮、CFG分支25024000/API全rank391000，解码50048计分50000。五份FP32参数状态+两位置表13499053696B只是数组预算；未实例模型/训练/GPU，本轮旧25组有限检查和旧3步演示未重跑。
>
> Datawhale diy-llm第9章已有940行文字旧通读；本轮只回看548–570/938与实际看9.5两张图。e6fd91按原3afe8d3快照下载两PNG并核旧blob，e5ba96新ledger；只关闭这两图缺口，其他图片未计已读。arXiv仅题名/作者/版本/摘要核查：2305.18619为Likelihood-Based Diffusion Language Models；旧参考文献2305.13048误指RWKV，已记纠正。两PDF未获取/未通读；不是新全文教程/论文信用。
>
> 既有源：DiT正式11+supp14全图文、ed81ce2229091fd4ecc9a223645f95cf379d582b的12文本2650行/Notebook7单元已读。timm1.0.22官方78c3724f4545c0067d0b4d2f7df6337196be01ce选定依赖7全文1001行/2局部325行已读，7已装源码逐字节匹配；非原作者历史lock。缓存.references不提交，原代码未修改，README两展示图/未采用timestep_sampler/diffusers实际依赖/weights/data未补读或未下载。
>
> 旧组件FP64失败34ffbb保留：先10项过、整网时间嵌入float32与double冲突；851db5仅补2项FP32，3次固定数组SGD头→门→分支，非完整任务训练。原前三通道CFG只适用所核C4协议，小C2不可照搬；非整除尺寸须前置拒绝。旧8原创+5扩散辅助及全部报告保持。
>
> 1613正式与整页验收保持，Lab109 B163/C35/D250、Lab108 B60/C28/D102均未启动/null/runtimefalse；旧失败保留。1503–1514独立审阅已关闭，不重派、不扩16xx授权。本轮无前端改动/全站重建/浏览器进程。flow matching后续独立单元、视频/统一多模态、17编、家族、论文博客、Datawhale逐篇与全书公开完整范围保持。
>
> 持续私有commit/push，首版完整验收后才公开仓库与Pages；默认无权重/图集/完整训练/GPU费用。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes();anchor='> 2026-10-18 1614前四节：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1614前七节：92小节/396公式/66显示/17来源，标准库10组预算首次通过；补看Datawhale9.5两图并核错引，不新增全文信用。作者复读后两句CFG语义修正，旧静态可重建。见dit-section7-acceptance-v1.json。下一步优先Lab110原创材料及完整B/C/D，再第8/答案/交互/正式验收；正式238+7不变。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
p=ROOT/'research/reading/multimodal-dit-intake-v1.md';s=p.read_text(encoding='utf-8')
latest='> 2026-10-18最新进展：前七节92小节，396公式/66显示/7表/17来源静态通过；10组新预算算术通过，Datawhale9.5两图补看/错引核实，未新增全文信用。见`multimodal-dit-scaling-teaching-v1.md`及`../dit-section7-acceptance-v1.json`。下一步先完成Lab110具体原创材料和B/C/D完整设计，再第8/六答案/交互/正式验收；以下原始合同保留范围。'
s,n=re.subn(r'^> 2026-10-18最新进展：[^\n]+',latest,s,count=1,flags=re.M);assert n==1
s=s.split('## 下一步',1)[0]+'''## 下一步

1. 前七节与实际来源/有限证据已形成，转Lab110具体原创材料、划分与评分合同；需要能区分局部结构、远距离关系和条件遵循的任务，精确选择与输入先冻结。
2. 完成B的U-Net/DiT同目标、同更新及同预算对照、patch/深宽/条件/初始化；明确真实表示路径，不能把其他Lab尚未运行的权重当已存在输入。C固定原作者VAE/权重/依赖/评测器/参考统计，D完成CPU至多GPU、累积/EMA/随机恢复/资源门槛。所有完整运行保持not_started/null，除非确有执行证据。
3. 将完整设计接入第8节与读者入口，再六份完整答案、六交互、全章复读、正式页和网站验收。已有25组旧有限检查、10组新预算与3次微型更新不重复运行来增加次数。
4. flow matching另开后续单元；视频/统一多模态、17编、家族、论文博客、Datawhale逐篇及全首版公开不遗漏。持续私有commit/push，Goal active。
'''
p.write_text(s,encoding='utf-8',newline='\n')
p=ROOT/'research/implementation-log.md'
entry='''

## 2026-10-18：1614 DiT第5—7节与预算/图像补读

父1bd505d3066da30a8356fe032e4ee5ca4adac5a7，055ecd洁净，上轮为progress。第5节14/第6节16/第7节13小节新增，当前前七节92小节91627B/SHA8269f363241bd9fba7286b21ddaf23d43ce17e860d4cf04eae78eb8ef95dce39，前四节正文保持。d43bd7/bfbdd3/fabc05全文作者复读后只修两句CFG语义；cb8a6d静态v1保持、9b0a3d v2严格396公式/66显示/7表/17来源通过，修前原字节可重建。

869fbe标准库10组预算首次通过，无模型/训练/采样器/GPU。e6fd91按原3afe8d3固定下载Datawhale9.5两图、核旧blob并实际查看，e5ba96 ledger；仅元数据/摘要查明原参考文献2305.13048实际是RWKV，正文2305.18619才是所引扩散语言工作。两PDF无全文阅读，旧教程不新增通读计数，其余图像缺口保持。

接收dit-section7-acceptance-v1.json。下一步优先Lab110原创材料与完整B/C/D、再第8/六答案/六交互/正式验收，不以更多研究次数替代完整设计。正式238+7、全部旧失败/未运行计划保持，无新浏览器。持续私有push，Goal active，整书未完成未公开。
'''
p.write_bytes(p.read_bytes()+entry.encode('utf-8'))
files=sorted(mutable|{
'research/acquire-dit-scaling-teaching-v1.py','research/manifests/multimodal-dit-scaling-teaching-v1.json',
'research/check-dit-budget-v1.py','research/dit-budget-check-v1.json',
'research/check-dit-section7-v1.mjs','research/check-dit-section7-v2.mjs',
'research/dit-section7-static-v1.json','research/dit-section7-static-v2.json',
'research/dit-section7-wording-correction-v1.json',
'research/reading/multimodal-dit-scaling-teaching-v1.md','research/reading/multimodal-dit-scaling-ledger-v1.json',
'research/record-dit-scaling-reading-v1.py','research/accept-dit-section7-v1.py'})
review=[]
for section,tool in [(5,'d43bd7'),(6,'bfbdd3'),(7,'fabc05')]:
    chunk=new.split(f'\n## {section}.',1)[1]
    if section<7:chunk=chunk.split(f'\n## {section+1}.',1)[0]
    review.append({'section':section,'full_read_tool':tool,'current_fragment_sha256':hashlib.sha256(chunk.encode()).hexdigest(),
                   'narrow_post_read_corrections_reviewed':section==6,'correction_tool':'9b0a3d' if section==6 else None})
report={'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
        'previous_goal_turn_classification':'progress','scope':'DiT first7 candidate sections, finite budgets, two tutorial images',
        'candidate':static['candidate'],'static':ident('research/dit-section7-static-v2.json'),
        'prior_sections1_4_body_unchanged':True,'author_review':review,'independent_review':False,
        'wording_correction':ident('research/dit-section7-wording-correction-v1.json'),
        'reading':ident('research/reading/multimodal-dit-scaling-ledger-v1.json'),
        'finite_checks':{'new_standard_library_checks':10,'old_checks_rerun':False,'new_model_instances':0,'new_training_updates':0},
        'new_datawhale_visual_files_read':2,'new_full_tutorial_read_credit':False,'new_full_paper_read_credit':False,
        'full_model_training':False,'new_GPU_run':False,'formal_1614':False,
        'site_content_pages':238,'site_navigation_pages':7,'public_release':False,
        'pending':['Lab110 original inputs and complete B/C/D designs','section8 and six full answers','six interactions',
                   'full chapter author review and formal site acceptance','remaining book and public release'],
        'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
        'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
        'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'accepted':True,'prior_files_preserved':len(preserved),'files_including_receipt':len(files)+1,
                  'candidate':static['candidate']},ensure_ascii=False))
