"""Receive the actual DiT reading and first-section batch, preserving prior evidence."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='757218ce1aad7dbd14bc030336501118c3437ce3'
OUT=ROOT/'research/dit-intake-acceptance-v1.json'
assert not OUT.exists()
def read(rel):return json.loads((ROOT/rel).read_text(encoding='utf-8'))
def ident(rel):
    b=(ROOT/rel).read_bytes()
    return {'path':rel,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
static=read('research/dit-candidate-static-v1.json');verify(static['candidate'])
assert static['subsections']==12 and static['math']==77 and static['display_math']==13
assert static['completed_sections']==1 and not static['warnings'] and static['formal_page_absent']
ledger=read('research/reading/multimodal-dit-primary-ledger-v1.json');verify(ledger['note'])
assert ledger['summary']=={'pdf_pages_read':25,'full_text_files':12,'full_text_lines':2650,'notebook_cells':7}
for p in ledger['papers']:
    verify(p['source'])
    for page in p['pages']:
        verify(page['text']);verify(page['image'])
        assert page['page_image_viewed'] and page['observation']
for f in ledger['code']:verify(f['source']);assert f['observation']
a=read('labs/110-diffusion-transformer/results/a-foundations-v1.json')
assert a['passed'] and len(a['checks'])==8 and all(c['passed'] for c in a['checks'])
assert a['script_sha256']==ident('labs/110-diffusion-transformer/a_foundations.py')['sha256']
probe=read('research/dit-execution-check-v1.json')
assert probe['passed'] and len(probe['checks'])==5 and all(c['passed'] for c in probe['checks'])
assert not probe['gpu_used'] and probe['model_runs']==probe['weight_downloads']==0
for r in probe['sources']:verify(r)
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md'}
prior_name='research/latent-image-formal-acceptance-v1.json';prior=read(prior_name)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_name)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (ROOT/'docs/zh-cn/course/16-multimodal/diffusion-transformer.md').exists()

top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1614 DiT起步）**：Goal active；父757218ce1aad7dbd14bc030336501118c3437ce3。1613已完成，本批读DiT并完成第一节，属于progress。接收research/dit-intake-acceptance-v1.json；整书未完成/未公开。
>
> **下一步直接继续1614**：核定timm的PatchEmbed/Attention/Mlp实际依赖源码，推进第2—4节及原创小任务，再后半章、Lab110 B/C/D完整设计、六答案/六交互/全章复读/正式站点验收。不要重读本批25页或重跑已有13组检查来增加次数。flow matching分后续单元，视频生成、统一多模态、17编、家族、论文博客、Datawhale逐篇阅读与完整首版公开全部保留。
>
> 候选research/reading/multimodal-dit-course-candidate.md第一节12小节，17628B/SHAeaf97ee3af15866df2ea772cbf96a5e55962c8cb301c56b4490cc9490e3eb58d；aaa2ef/233296作者复读，068ba3严格77公式/13显示式/2表/4来源通过。只有第一节，没有正式1614；正式目录仍238内容+7导航。八节/六题/Lab110合同见multimodal-dit-intake-v1.md。
>
> DiT正式ICCV11页+supp14页全部文字/页图已读；12文本2650行+Notebook7单元实际读，1ff9cf ledger。源ed81ce2229091fd4ecc9a223645f95cf379d582b，.references/multimodal-dit/primary-v1缓存不提交；两获取manifest保留acquired_not_read历史状态，当前阅读看新ledger。timm/diffusers依赖/weights/data/未采用timestep_sampler/README两图未读或未下载；Notebook输出空，未执行。Datawhale只是旧diy-llm9章记录与548–567行回看，无新增全文信用。
>
> Lab110 a_foundations.py标准库8组首次通过fad213；check-dit-execution-v1.py固定辅助代码5组CPU通过064309，Torch2.9.1+cpu/NP1.26.4/Python3.13.7，非原历史环境复现。没有DiT/VAE实例、训练、生成图或GPU。ordinary250末999对ddim250末996；零方差参数是几何平均；vb detach只针对epsilon叶输出；t0抽噪再mask；离散端点不等于连续潜密度。源probe小数值见独立报告；完整B/C/D尚未冻结。
>
> 原论文/code区别已记录：只有前三潜通道CFG，ft-MSE分析与ft-EMA最终成绩，作者JAX/TPU与PyTorch移植，final head0与identity block不同，variance值未clamp，原训练无完整resume/AMP、EMA仍更新冻结位置。原始code许可证CC BY-NC4.0，未提交上游实现；flow/SiT等没有冒记阅读。
>
> 1613正式latent-image-generation.md保持189535B/SHAb300c6d3272366c667cedea2312ebc7cfc9f4260d08574f5fa8835bbffa54d51，8节141主小节/6答案/6交互，旧768公式/154显示与构建/24图/搜索收藏等验收见latent-image-formal-acceptance-v1.json。本批不重复网站构建；无新浏览器/预览进程。1503–1514独立审阅11发现已关闭，本批不重派、不扩16xx授权。
>
> Lab109 B163/C35/D250、Lab108 B60/C28/D102均not_started/actual_results=null/runtimefalse；旧失败与所有证据保持。默认无权重/图集下载、完整训练/GPU费用。d8d379核PRIVATE，每批持续commit/push；首版完整验收后才公开仓库与Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes()
anchor='> 2026-10-18 1613正式接入：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1614 DiT起步：25页图文/12文本2650行/7单元Notebook实际已读；第一节12小节候选，77公式/13显示式严格静态，8组原创算术+5组辅助函数CPU首次通过。见dit-intake-acceptance-v1.json。下一步timm依赖/第2—4节与原创输入，再余章/Lab110完整设计/六答案/交互/正式验收；flow另篇，正式238+7不变、整书未公开。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
p=ROOT/'research/implementation-log.md'
entry='''

## 2026-10-18：1614 DiT阅读、第一节与Lab110有限起步

父757218ce1aad7dbd14bc030336501118c3437ce3，上一正式1613轮为progress。DiT ICCV11页/supp14页全部文字+页图、固定ed81ce2的12文本2650行与Notebook7单元实际读取；逐页/逐文件观察、来源SHA与未读边界单独落盘。两获取manifest保留历史状态，不把下载当阅读；旧Datawhale只回读20行，无新增通读。

第一节12小节候选17628B/SHAeaf97ee3af15866df2ea772cbf96a5e55962c8cb301c56b4490cc9490e3eb58d，aaa2ef/233296作者复读，068ba3严格77公式/13显示式/两表/4来源通过。Lab110 fad213标准库8组与064309固定扩散辅助代码CPU5组首次通过；模型/权重/数据/GPU执行0，B/C/D完整规格仍待。本批新增阅读和算术，不是原历史环境复现或正式1614验收。

接收dit-intake-acceptance-v1.json；d8d379核PRIVATE。下一步核timm依赖并写第2—4节/原创输入，继续余章与完整设计、答案/交互/正式验收；flow另篇及全书剩余范围保持。旧章节/失败/计划不变，目录238+7；无新浏览器服务或代理。持续私有commit/push，Goal active。
'''
p.write_bytes(p.read_bytes()+entry.encode('utf-8'))
names=[
'research/acquire-dit-primary-v1.py','research/acquire-dit-execution-v1.py',
'research/manifests/multimodal-dit-primary-v1.json','research/manifests/multimodal-dit-execution-v1.json',
'research/reading/multimodal-dit-primary-v1.md','research/reading/multimodal-dit-primary-ledger-v1.json',
'research/reading/multimodal-dit-intake-v1.md','research/reading/multimodal-dit-course-candidate.md',
'research/reading/multimodal-dit-intake-validation-v1.md','research/record-dit-reading-v1.py',
'research/check-dit-execution-v1.py','research/dit-execution-check-v1.json',
'research/check-dit-candidate-v1.mjs','research/dit-candidate-static-v1.json',
'labs/110-diffusion-transformer/README.md','labs/110-diffusion-transformer/a_foundations.py',
'labs/110-diffusion-transformer/results/a-foundations-v1.json','research/accept-dit-intake-v1.py']
files=sorted(set(names)|mutable)
report={'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
        'previous_goal_turn_classification':'progress','scope':'DiT primary reading, section1 candidate and finite checks only',
        'candidate':static['candidate'],'reading':ident('research/reading/multimodal-dit-primary-ledger-v1.json'),
        'static':ident('research/dit-candidate-static-v1.json'),
        'author_review':{'tools':['aaa2ef','233296'],'whole_current_candidate_read':True,'independent':False},
        'finite_checks':{'original_arithmetic':8,'upstream_helpers':5,'completion_tools':['fad213','064309']},
        'new_datawhale_full_read_credit':False,'new_model_training':False,'new_GPU_run':False,
        'formal_1614':False,'site_content_pages':238,'site_navigation_pages':7,'public_release':False,
        'pending':['timm dependencies and sections2-8','Lab110 full B/C/D designs','six answers and interactions',
                   'whole-chapter author review and formal site acceptance','remaining book and public release'],
        'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
        'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
        'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
OUT.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'accepted':True,'prior_files_preserved':len(preserved),'files_including_receipt':len(files)+1,
                  'candidate':static['candidate']},ensure_ascii=False))
