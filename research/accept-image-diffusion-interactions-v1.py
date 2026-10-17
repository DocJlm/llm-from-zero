"""Receive seven UI modes and isolated-browser evidence; formal chapter remains pending."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8-sig'))
def ident(p):
 b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def append(p,s):
 f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))
out=ROOT/'research/image-diffusion-interactions-acceptance-v1.json';assert not out.exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='943035e8ecb99ec0e696333bfc08e7e5fabdcf7f'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
old=subprocess.check_output(['git','show','HEAD:'+candidate],cwd=ROOT).decode('utf-8')
new=(ROOT/candidate).read_bytes().decode('utf-8')
def prose(s):
 s=re.sub(r'^> 制作状态：[^\r\n]*\r?\n','',s,count=1,flags=re.M)
 return re.sub(r'<ImageDiffusionLab mode="[^"]+" />\r?\n\r?\n','',s)
assert prose(old)==prose(new)
static_path='research/image-diffusion-candidate-static-v11.json';static=read(static_path)
verify(static['candidate']);verify(static['component'])
assert len(static['interaction_modes'])==7 and static['math']==538 and not static['warnings']
source_path='research/image-diffusion-interaction-source-v1.json';source=read(source_path)
assert len(source['sources'])==11
for r in source['sources']+[source['output'],source['script']]:verify(r)
fixture=read('research/image-diffusion-local-preview-v1.json');assert fixture['stopped_after_checks']
artifact='output/playwright/diffusion1612/'
qa={}
for name,count in [('controls-final',29),('visual-final',6),('final-details',4)]:
 r=read(artifact+name+'.json');assert r['passed'] and len(r['checks'])==count and all(not v for v in r['diagnostics'].values())
 qa[name]={'file':ident(artifact+name+'.json'),'checks':count,'passed':True}
first=read(artifact+'controls-attempt1.json');assert not first['passed'] and len(first['checks'])==5
assert 'best prediction DOM' in first['error']
builds={}
for name in ['build','build-final']:
 text=(ROOT/artifact/(name+'.log')).read_text(encoding='utf-8-sig')
 match=re.search(r'build complete in ([0-9.]+)s\.',text);assert match,name
 assert '236 articles, 7 navigation pages' in text and '500 kB' in text
 builds[name]={'file':ident(artifact+name+'.log'),'seconds':float(match.group(1)),'exit_code':0,'completion_tool':'81f56c' if name=='build' else '213481','catalog_articles':236,'catalog_navigation':7,'large_chunk_warning_retained':True}

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
 'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md',candidate,'docs/.vitepress/theme/index.js'}
prior_path='research/image-diffusion-section8-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved'] if r['path'] not in mutable}
assert len(preserved)==276
for r in preserved.values():verify(r)
assert not (ROOT/'docs/zh-cn/course/16-multimodal/image-diffusion.md').exists()
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','docs/zh-cn','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
for name in ['b','c','d']:
 assert all(j['status']=='not_started' and j['actual_results'] is None for j in read(f'labs/108-image-diffusion/{name}-plan-v1.json')['jobs'])
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
accepted=[artifact+'final-desktop-'+m+'.png' for m in static['interaction_modes']]
accepted += [artifact+'final-mobile-'+m+'.png' for m in static['interaction_modes'] if m!='forward']
accepted += [artifact+n+'.png' for n in ['stable-mobile-forward','stable-dark-desktop-posterior','stable-dark-desktop-resources','stable-dark-mobile-decoder','stable-dark-mobile-unet','mobile-viewport-top','mobile-viewport-forward']]
assert len(accepted)==20 and all((ROOT/p).exists() for p in accepted)
viewed=[artifact+'desktop-'+m+'.png' for m in ['forward','posterior','decoder','unet']]
viewed+=read(artifact+'visual-final.json')['screenshots']+[artifact+'mobile-viewport-forward.png']+read(artifact+'final-details.json')['screenshots']
assert len(viewed)==len(set(viewed))==29

summary=f'''## 2026-10-17：1612七个交互与独立本地预览

父943035e8ecb99ec0e696333bfc08e7e5fabdcf7f，70ff6f洁净，上一轮八节/六答案为progress。新增ImageDiffusionLab七模式与计算模块、11旧源只读导出，插候选2.5/3.2/4.9/5.10/6.16/7.7/8.17。除插入与维护注外正文保持；候选154686B/SHA6d6745fbc333dc10850cf6575527c477c209c48f5c8b5042ae1564d9a8a7d0a2，最终组件29366B/SHA0e8d169d74cd3ea3a2953132da98c4d265f80e5895dc6661528353e49f4b007b。

766aa9首次JS18/18，a11e96最终v11静态538公式116显示/23表/34来源/七插入、Vue编译与链接零warning。独立tmp预览控件先五项后失败（滑块step取整），改step=any后8071d4为29项通过；补U-Net复位滚动/负零/暗色作用域，1d9062四项通过。visual-final六项布局/键盘通过；43截图中29实际图审，20最终采用，原导航遮挡与长元素截图视口问题保留，见reading/multimodal-image-diffusion-interactions-v1.md。

全站构建初版306.00秒、最终{builds['build-final']['seconds']:.2f}秒成功；236内容+7导航，大chunk提示保留。浏览器检查仅独立组件页，不代替正式1612整页/搜索/收藏/进度验收。e808e4关闭浏览器并核PID33448停本地预览，主动停止exit1不记页面失败。a7777c确认PRIVATE/main。本批无新上游全文/模型/权重/图集/训练/GPU/云费用/公开或新代理。

接收image-diffusion-interactions-acceptance-v1.json，旧276绑定文件保持，B60/C28/D102完整作业未启动、C运行门槛false。下一步采用历史资料与旧Datawhale七图视觉缺口、整章复读/正式1612/网站验收；其余多模态、17编、模型家族、带读和完整公开范围不缩，Goal active，持续私有commit/push。
'''
append('research/implementation-log.md',summary)
p=ROOT/'research/reading/multimodal-image-diffusion-intake-design-v1.md';s=p.read_bytes().decode('utf-8')
s=s.replace('截至本轮（父4642fcb0）','截至本轮（父943035e8）',1)
s=s.replace('交互及整章审校/采用阅读缺口仍待完成','七交互已实现并插入；整章审校/采用阅读缺口/正式接入仍待完成',1)
s=s.replace('当前没有正式1612、交互、整章审校或新网站构建。','当前没有正式1612或整章验收；七交互已完成独立本地预览和全站兼容构建，正式页整体验证仍待。',1)
p.write_bytes(s.encode('utf-8'));append(p.relative_to(ROOT).as_posix(),summary)
p=ROOT/'research/curriculum-multimodal.md';s=p.read_bytes().decode('utf-8');anchor='> 2026-10-17 1612第8节进展：';assert s.count(anchor)==1
s=s.replace(anchor,'> 2026-10-17 1612交互进展：七模式已接入候选，JS18项、Vue/公式静态、独立本地控件29项及布局/补修检查通过；全站构建保持236内容+7导航，正式1612仍未接入。见image-diffusion-interactions-acceptance-v1.json；下一步采用历史资料、旧Datawhale七图及整章审校，再正式页面与搜索/书签/进度/移动整页验收。\n>\n'+anchor,1);p.write_bytes(s.encode('utf-8'))
p=ROOT/'labs/108-image-diffusion/README.md';s=p.read_bytes().decode('utf-8')
s=s.replace('交互、采用资料缺口与整章审校待完成','七交互已实现并完成独立本地预览；采用资料缺口与整章审校待完成',1)
s=s.replace('下一步是交互、采用资料核查和整章接入。','七交互已插入候选并完成独立本地预览；下一步是采用资料核查和整章接入。',1)
p.write_bytes(s.encode('utf-8'))
p=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=p.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top=f'''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612七交互）**：Goal active。父943035e8ecb99ec0e696333bfc08e7e5fabdcf7f，70ff6f洁净，上轮八节/六答案为progress。八节102主小节、六完整答案、七交互候选已齐，正式1612仍无；236内容+7导航及正式1611沿用验收。
>
> **下一步**读research/image-diffusion-interactions-acceptance-v1.json和reading/multimodal-image-diffusion-interactions-v1.md。先处理采用范围内2015扩散/2019score/Improved DDPM历史来源与旧Datawhale七图视觉缺口、整章技术/语言复读，再正式1612接入，并验证整页公式/交互/搜索/导航/收藏/阅读进度/手机。独立组件预览不是整章验收。不要为了完成章节默认下载权重/图集、租GPU或跑完整训练，不重跑已接收A/B/C/D有限程序和旧Lab106/107。
>
> 候选154686B/SHA6d6745fbc333dc10850cf6575527c477c209c48f5c8b5042ae1564d9a8a7d0a2。ImageDiffusionLab七模式forward/posterior/decoder/unet/sampler/evaluation/resources分别插2.5/3.2/4.9/5.10/6.16/7.7/8.17；除七插入和维护注外上轮正文不变。组件29366B/SHA0e8d169d74cd3ea3a2953132da98c4d265f80e5895dc6661528353e49f4b007b，计算模块image-diffusion.mjs；0a8188只读导出11旧源/61829B，无新模型运行。
>
> 766aa9首次JS18/18，含256像素积分对照及槽位覆盖；a11e96最终v11静态538公式116显示/23表/34来源、七组件/Vue编译零warning。独立预览先因最优值滑块step取整失败（保留controls-attempt1），修step=any后8071d4控件29项通过。后补U-Net复位滚动/负零/暗色CSS编译选择器，1d9062四项通过；visual-final六项。43截图中实际看29，20最终采用；导航遮挡/长元素截屏问题及旧图保留，详见接收。页面/控制台/请求最终无错误。
>
> 初次全站build306.00秒、最终{builds['build-final']['seconds']:.2f}秒成功，仍236内容+7导航，已有大chunk警告保留。预览是tmp/image-diffusion-preview的独立VitePress页，fixture来源另存；e808e4已关闭浏览器diffusion1612并核命令停Node33448，server session3978主动停止exit1。无需重新等旧进程。正式1612尚不存在，本批未做新正式页搜索/书签/位置恢复验收。
>
> 上轮第8节/六题见image-diffusion-section8-acceptance-v1：102主小节+六完整解答，90a86f新答案40项有限核对；v.45双点后验p=.8807970779778824/最小MSE.7466210517582684，教学SGD raw .4/.5与EMA .49/.491。题目SGD/.9不改真实B的Adam/.999，B05初始生成不扩大为全step0去噪，round与floor区分。
>
> Lab108 A/B/C/D设计保持。D十三节/16配置/102模型作业未启动，d805e9冻结、4ce2a9首次40声明算术/八产物；九个完整训练别名去重，C gate定义已绑定但runtime_satisfied=false。D代码三局部686行/九页采用文档。C固定Diffusers0.35.2/b71269675ec1b85193107a691dd35c308e46f0a5与模型267b167dc01f0e4e61923ea244e8b988f84deb80，5796行采用阅读；682f3c/fe20cd一次随机初始化CPU前向及18库检查、35746307参数/328张量，无公开权重/完整链/训练。C28作业未启动，环境补充沿用CPython3.12新配方与旧实测观测区别。
>
> B60模型作业未启动，八峰8192/2048/2048和条纹960/240/240材料、22检查保持；54274/50929为结构算术。A1/结构/DDIM/评价/C/D所有冻结证据/原失败保持，旧Lab106/107不重跑（含Gloo失败），Lab107 D114作业未执行。正式1611仍166378B/SHAbf4875fcbb63031c62f9db364af27d7594429f688315e01d73b701196def8de2；Qwen20/42页、原diffusion_utils.py未读及Datawhale视觉缺口不冒称完成。
>
> a7777c确认PRIVATE/main；本批无新上游全文/下载、模型训练/GPU/权重/图集/云费用/公开或新代理。旧1503—1514审阅授权不外推16编。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。潜空间/流匹配、图像视频生成、统一多模态、第17编、模型家族、原文精读、相关Datawhale真实逐篇阅读及整书完整首版公开范围不缩，持续私有commit/push，完整验收后才公开。

'''
p.write_bytes(top.encode('utf-8')+marker+suffix)
changed=sorted(mutable)+[
 'docs/.vitepress/theme/components/ImageDiffusionLab.vue','docs/.vitepress/theme/utils/image-diffusion.mjs',
 'docs/.vitepress/theme/data/image-diffusion-examples.json','tests/image-diffusion.test.mjs',
 'research/export-image-diffusion-interactions-v1.py',source_path,'research/image-diffusion-local-preview-v1.json',
 'research/reading/multimodal-image-diffusion-interactions-v1.md','research/accept-image-diffusion-interactions-v1.py']
for v in range(8,12):changed += [f'research/check-image-diffusion-candidate-v{v}.mjs',f'research/image-diffusion-candidate-static-v{v}.json']
changed += sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/artifact).iterdir() if p.is_file())
assert len(changed)==len(set(changed))
receipt={'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active','previous_goal_turn_classification':'progress',
 'scope':'seven interaction modes, candidate insertion, isolated component browser checks and full existing-site builds; formal1612 pending',
 'candidate':ident(candidate),'static':ident(static_path),'prose_except_insertions_and_status_unchanged':True,
 'source_export':ident(source_path),'logic_tests':{'tool':'766aa9','command':'node --test tests/image-diffusion.test.mjs','tests':18,'passed':18,'files':[ident('tests/image-diffusion.test.mjs'),ident('docs/.vitepress/theme/utils/image-diffusion.mjs')]},
 'browser':qa,'browser_first_control_failure':ident(artifact+'controls-attempt1.json'),'preview':ident('research/image-diffusion-local-preview-v1.json'),
 'builds':builds,'screenshots_total':43,'screenshots_actually_viewed':[ident(p) for p in viewed],
 'screenshots_final_accepted':[ident(p) for p in accepted],'initial_screenshots_not_all_viewed_or_accepted':True,
 'preview_server_and_browser_stopped':True,'formal1612_exists':False,'formal_page_search_bookmark_progress_validation_pending':True,
 'new_source_full_reading_model_training_GPU_cloud_spending_publication_agents':False,
 'prior_acceptance':ident(prior_path),'prior_bound_files_preserved':list(preserved.values()),
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Adopted historical sources and old Datawhale seven-image gap','Whole-chapter review/formal1612/complete page browser validation','Remaining full book/families/readings/labs/public first edition'],
 'files':[ident(p) for p in changed],'staged_validation':{'expected_files_with_receipt':len(changed)+1,'require_index_exact_bytes':True}}
with out.open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'stage_files':len(changed)+1,'preserved':len(preserved),'screenshots_viewed':29,'screenshots_accepted':20,'formal1612':False,'goal':'active'}))
