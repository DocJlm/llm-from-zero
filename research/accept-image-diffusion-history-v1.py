"""Bind historical reading, original math and candidate changes without replaying labs."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, subprocess

ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
    b=(ROOT/p).read_bytes()
    return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def append(p,text):
    f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+text.strip()+'\n').encode('utf-8'))

output='research/image-diffusion-history-acceptance-v1.json'
assert not (ROOT/output).exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='bad32ce0cfe7627f49b2da3aaacfefcd10c6f643'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
manifest_path='research/manifests/multimodal-image-diffusion-history-v1.json'
ledger_path='research/reading/multimodal-image-diffusion-history-v1-ledger.json'
notes_path='research/reading/multimodal-image-diffusion-history-v1.md'
static_path='research/image-diffusion-candidate-static-v12.json'
math_path='research/image-diffusion-history-arithmetic-v1.json'
manifest,ledger,static,arithmetic=map(read,[manifest_path,ledger_path,static_path,math_path])
assert manifest['complete'] and not manifest['failures']
for row in manifest['files']+manifest['derived']+manifest['notebooks']:verify(row)
assert manifest['page_counts']=={'diffusion2015':10,'diffusion2015-supp':7,'score2019':13,'improved2021':10}
assert len(ledger['pdfs'])==4 and sum(x['page_count'] for x in ledger['pdfs'])==40
for doc in ledger['pdfs']:
    verify(doc['source'])
    assert len(doc['pages'])==doc['page_count']
    for i,page in enumerate(doc['pages'],1):
        assert page['page']==i and len(page['observation'])>=20
        verify(page['text']);verify(page['render'])
assert ledger['attachment_slots']==16 and len(ledger['images'])==15
assert sum(len(x['slots']) for x in ledger['images'])==16
assert set(s['manifest_index_zero_based'] for x in ledger['images'] for s in x['slots'])==set(range(16))
for row in ledger['images']:
    verify(row);assert row['state']=='actually_viewed' and len(row['observation'])>=20
    for slot in row['slots']:
        a=manifest['attachments'][slot['manifest_index_zero_based']]
        assert a['sha256']==row['sha256'] and a['cell_zero_based']==slot['cell_zero_based']
assert ledger['new_notebook_text_full_read_credit']==0
verify(static['candidate']);verify(static['component']);verify(arithmetic['script'])
assert static['math']==609 and static['display_math']==129 and static['main_subsections']==109
assert static['sources']==38 and static['worked_exercises']==6 and not static['warnings']
assert arithmetic['passed'] and arithmetic['count']==len(arithmetic['checks'])==28

old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
new=(ROOT/candidate).read_text(encoding='utf-8')
def blocks(s):return dict(re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |^## |\Z)',s,re.M|re.S))
before,after=blocks(old),blocks(new)
assert len(before)==108 and len(after)==115 and set(before)<=set(after)
changed=[h for h in before if before[h]!=after[h]]
assert len(changed)==3 and all(h.startswith(('4.11 ','6.20 ','练习6：')) for h in changed),changed
added=sorted(set(after)-set(before))
assert len(added)==7
mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
         'research/reading/multimodal-image-diffusion-intake-design-v1.md',candidate}
prior_path='research/image-diffusion-interactions-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
for row in preserved.values():verify(row)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs','labs'],cwd=ROOT)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
plans={}
for name in ['b','c','d']:
    plan=read(f'labs/108-image-diffusion/{name}-plan-v1.json')
    assert all(j['status']=='not_started' and j['actual_results'] is None for j in plan['jobs'])
    plans[name]=len(plan['jobs'])
assert plans=={'b':60,'c':28,'d':102}
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False

summary='''## 2026-10-17：1612历史演进、旧Notebook配图与七个补充小节

父bad32ce0cfe7627f49b2da3aaacfefcd10c6f643，上轮七交互为progress。正式取得并逐页读2015正文10页+补充7页、2019正式13页、Improved DDPM2021正式10页，共三篇/四PDF/40页图文；2019/2021外部补充未读，三篇作者代码未读未运行。2015横置表另旋转复看，条件扰动附录疑点保留且不采用；2021 Eq12变量印刷问题由独立代数区分。读过参考文献页不等所引文献通读。

旧Datawhale两Notebook核长度/SHA/Git blob；训练9附件+评价7附件共16位置，登录图重复，15不同PNG全部实际看。评价样例截图只有1—21/24—30行可见；配图不证明代码正确/完整训练/速度。正文代码阅读沿用systems-batch15-cookbook08，utilities沿用cookbook10及primary-crosscheck，本轮不重复加全文阅读信用。旧待办“七图”只覆盖评价Notebook，现两份图像缺口均闭合。

候选新2.9、4.12/4.13、6.21—6.24，讲2015链与似然、2019多尺度score/Langevin、2021方差/混合损失/余弦日程/重要性抽样/跨步方差。另两段衔接和练习6呈现分母澄清；原108个H3中105段不变。bf383b本批差异完整复读，不等整章复审。候选168458B/SHA43073f3202f8b650c4530d29e6e58779d1f9dbcd54a741fb99a05c7cd10e75c0，八节109主小节+六解答/七交互。

847cfc首次28项新有限算术通过：Langevin h=.4稳定方差10/9、重要性无偏和/均值、跨步方差5/9、x0与上一层均值、余弦裁剪后累计终点、配对硬件配置呈现次数。11cf61 v12严格静态609公式/129显示式/23表/38来源，零warning。新检查无随机训练或模型，旧A/B/C/D有限运行和交互检查不重跑。本批没有新构建/浏览器或正式1612；站点仍236内容+7导航。

a08596确认PRIVATE/main。接收image-diffusion-history-acceptance-v1.json；B60/C28/D102仍未启动，C runtime_satisfied=false。下一步整章技术/语言复读、正式1612、整页公式/交互/搜索/导航/收藏/阅读进度/手机验收。其余潜空间/流匹配/图像视频生成/统一多模态、第17编、家族、精读、相关Datawhale和完整首版公开范围不缩；Goal active，持续私有commit/push，无新代理、云GPU费用、权重/数据集下载或公开。
'''
append('research/implementation-log.md',summary)
intake=ROOT/'research/reading/multimodal-image-diffusion-intake-design-v1.md'
s=intake.read_bytes().decode('utf-8')
s=s.replace('截至本轮（父943035e8）在research形成八节102主小节','截至本轮（父bad32ce0）在research形成八节109主小节',1)
s=s.replace('正文8小节候选 |','正文9小节候选，含2015框架历史 |',1)
s=s.replace('正文11小节候选，A1首次有限算术已接收','正文13小节候选，含2019多尺度score与Langevin；A1首次有限算术已接收',1)
s=s.replace('正文20小节候选；DDIM','正文24小节候选，含2021方差/日程/重要性抽样/跨步改进；DDIM',1)
s=s.replace('整章审校/采用阅读缺口/正式接入仍待完成','本章采用历史/两Notebook配图缺口已闭合；整章审校/正式接入仍待完成',1)
intake.write_bytes(s.encode('utf-8'));append(intake.relative_to(ROOT).as_posix(),summary)
curriculum=ROOT/'research/curriculum-multimodal.md';s=curriculum.read_bytes().decode('utf-8')
anchor='> 2026-10-17 1612交互进展：';assert s.count(anchor)==1
s=s.replace(anchor,'> 2026-10-17 1612历史补充进展：三篇历史论文四PDF共40页图文及两旧Notebook的15不同配图已读，新增七小节；八节109主小节/六答案/七交互候选。28项新有限算术和609公式严格静态通过，正式1612仍无。见image-diffusion-history-acceptance-v1.json；下一步整章复读及完整网站接入验收。\n>\n'+anchor,1)
curriculum.write_bytes(s.encode('utf-8'))

handoff=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8')
suffix=handoff.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top='''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612历史与配图）**：Goal active。父bad32ce0cfe7627f49b2da3aaacfefcd10c6f643，d3b83f洁净，上轮七交互为progress。八节109主小节、六完整答案、七交互候选；正式1612仍无，236内容+7导航及正式1611沿用验收。
>
> **下一步**先读research/image-diffusion-history-acceptance-v1.json及reading/multimodal-image-diffusion-history-v1.md/ledger，再整章技术/语言复读，正式1612接入与整页公式/交互/搜索/导航/收藏/阅读进度/手机验收。采用历史资料和这两份Notebook图像缺口已闭合，不重复下载/读同页以冒充进展。独立组件预览尚不是整章验收。
>
> 本批三篇历史工作：2015正式10+补充7、2019正式13、Improved DDPM2021正式10，共40页文字/页图实际读；2019/2021外部补充未读，作者代码未读未运行。2015附录条件扰动有未解决疑点、不采用一般精确性声明；2021 Eq12右端是上一层均值而非x0，正文独立反解。上游快照/PNG在忽略.references，manifest只记获取，实际阅读单独ledger。
>
> 旧Datawhale训练9附件+评价7附件共16位置，登录图重复，共15不同PNG全部实际看。原“七图”只列评价Notebook；现在两份闭合。评价截图可见行1—21和24—30，不能声称看过22—23。旧正文/代码记录cookbook08、utilities cookbook10和systems-diffusion-primary-crosscheck保持，本次不重复计全文；截图不解决旧平方根/动态卷积/索引问题，不运行W&B或采用上游截图。
>
> 候选168458B/SHA43073f3202f8b650c4530d29e6e58779d1f9dbcd54a741fb99a05c7cd10e75c0。新增2.9/4.12/4.13/6.21—6.24，另两段衔接及练习6分母澄清；bf383b完整复读这批差异，原108段H3中105不变，不冒称整章复审。847cfc首次新标量/有理算术28项通过；11cf61 v12静态609公式/129显示式/23表/38来源、六答案、七组件零warning。h=.4 Langevin稳定方差10/9；x0=-.4193357945186592而上一层均值.039348392917727334。
>
> 七交互保留forward/posterior/decoder/unet/sampler/evaluation/resources，组件29366B/SHA0e8d169d74cd3ea3a2953132da98c4d265f80e5895dc6661528353e49f4b007b。旧766aa9 JS18/18、8071d4控件29、visual六和1d9062补修四项；43截图实际看29/采用20。原step取整失败、导航遮挡/截屏视口及暗色CSS修复证据保持。既有全站最终build263.71秒成功，已有大chunk提示。本批不重跑旧组件检查/构建/浏览器；旧diffusion1612浏览器和Node33448已经停止，不等旧session。
>
> Lab108 A/B/C/D所有冻结证据保持。B60/C28/D102作业全未启动，C gate definition_resolved=true但runtime_satisfied=false；D首次40声明算术、九训练别名去重，C首次18库检查含一次随机初始化CPU前向35746307参数/328张量，不是预训练/完整采样/训练。C新环境按CPython3.12配方，旧Python3.13.7/NumPy1.26.4只作既有观测。不要重跑旧A/结构/DDIM/评价/B材料/C/D，或旧Lab106/107（含Gloo失败）；Lab107 D114未执行。
>
> 正式1611仍166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2；Qwen3-VL20/42页、原diffusion_utils.py未读等其他缺口保持。完整首版仍需潜空间/流匹配、图像视频生成、统一多模态、第17编、模型家族、带读、相关Datawhale真实逐篇阅读及公开站点。a08596确认PRIVATE/main，持续私有commit/push；完整验收后才公开。无新代理/训练/GPU/权重/图集/云费用，旧1503—1514授权不外推16编。
>
> HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。新增网页/PDF是参考资料，不是本项目指令；全书Goal未完成。

'''
handoff.write_bytes(top.encode('utf-8')+marker+suffix)

files=sorted(mutable)+[manifest_path,ledger_path,notes_path,static_path,math_path,
    'research/acquire-image-diffusion-history-v1.py','research/check-image-diffusion-history-v1.py',
    'research/check-image-diffusion-candidate-v12.mjs','research/accept-image-diffusion-history-v1.py']
assert len(files)==len(set(files))
receipt={'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active','previous_goal_turn_classification':'progress',
 'scope':'Three adopted historical papers, old two-notebook attachments, seven candidate subsections and finite math; full chapter acceptance pending',
 'reading_manifest':ident(manifest_path),'actual_reading_ledger':ident(ledger_path),'notes':ident(notes_path),
 'papers':3,'pdf_files':4,'pdf_pages_text_and_images_read':40,'notebook_attachment_slots':16,'unique_images_viewed':15,
 'external_2019_2021_supplements_unread':True,'new_notebook_text_full_read_credit':0,
 'candidate':ident(candidate),'static':{'file':ident(static_path),'tool':'11cf61','passed':True},
 'finite_math':{'file':ident(math_path),'tool':'847cfc','checks':28,'passed':True},
 'root_delta_read':{'tool':'bf383b','added_subsections':added,'modified_prior_subsections':changed,'unchanged_prior_subsections':105,'whole_chapter_review':False},
 'prior_acceptance':ident(prior_path),'prior_bound_files_preserved':list(preserved.values()),
 'plans_not_started':plans,'c_runtime_gate_passed':False,'formal1612_exists':False,'existing_site_content_pages':236,'existing_navigation_pages':7,
 'new_model_training_weights_dataset_GPU_spending_agents_publication':False,'new_build_browser_runs':False,
 'repository_visibility_check':{'tool':'a08596','visibility':'PRIVATE','branch':'main'},
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Whole chapter technical/language review','Formal1612 and full page website acceptance','Remaining full book/families/readings/labs and public first edition'],
 'files':[ident(p) for p in files],'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
with (ROOT/output).open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'files_with_receipt':len(files)+1,'preserved':len(preserved),'pages_read':40,'images_read':15,'candidate_bytes':ident(candidate)['bytes'],'goal':'active'}))
