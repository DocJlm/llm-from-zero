"""Receive reviewed formal1612 and real page evidence, retaining the sidebar failure."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib, json, re, subprocess, argparse

args=argparse.ArgumentParser()
args.add_argument('--build-tool',required=True)
args.add_argument('--navigation-tool',required=True)
args=args.parse_args()
ROOT=Path(__file__).resolve().parents[1]
def read(p):return json.loads((ROOT/p).read_text(encoding='utf-8'))
def ident(p):
 b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def old(p):return subprocess.check_output(['git','show','HEAD:'+p],cwd=ROOT).decode('utf-8').replace('\r\n','\n')
def append(p,s):
 f=ROOT/p;f.write_bytes(f.read_bytes()+('\n\n'+s.strip()+'\n').encode('utf-8'))

output='research/image-diffusion-formal-acceptance-v1.json';assert not (ROOT/output).exists()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()
assert parent=='78be037b51a4371befce092dfa5a9847c79e4cc7'
candidate='research/reading/multimodal-image-diffusion-course-candidate.md'
formal='docs/zh-cn/course/16-multimodal/image-diffusion.md'
previous='docs/zh-cn/course/16-multimodal/video-time-evidence.md'
layout='docs/.vitepress/theme/Layout.vue'
catalog='docs/.vitepress/theme/data/catalog.json'
static_path='research/image-diffusion-formal-static-v1.json'
static=read(static_path);verify(static['formal']);verify(static['component'])
assert static['math']==609 and static['display_math']==129 and static['sources']==38 and not static['warnings']
assert static['main_subsections']==109 and static['worked_exercises']==6 and len(static['interaction_modes'])==7
current=(ROOT/candidate).read_text(encoding='utf-8')
assert (ROOT/formal).read_text(encoding='utf-8')==re.sub(r'^> 制作状态：[^\n]*\n\n','',current,count=1,flags=re.M)
def h3(s):return dict(re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |^## |\Z)',s,re.M|re.S))
before,after=h3(old(candidate)),h3(current)
assert before.keys()==after.keys()
changed=[h for h in before if before[h]!=after[h]]
assert changed==['6.4 一次优化更新，有可以逐项检查的顺序']
assert (ROOT/previous).read_text(encoding='utf-8')==old(previous).replace('related:\n','related:\n  - course-image-diffusion\n',1)
ca={r['id']:r for r in json.loads(old(catalog))};cb={r['id']:r for r in read(catalog)}
assert len(ca)==243 and len(cb)==244 and set(cb)-set(ca)=={'course-image-diffusion'}
assert [k for k in ca if ca[k]!=cb[k]]==['course-video-time-evidence']
assert cb['course-image-diffusion']['codeLink'].endswith('/labs/108-image-diffusion/README.md')

artifact='output/playwright/diffusion1612-formal/'
qa={}
for name,expected in [('layout-attempt1',5),('interactions',9),('reading',5),('search',3),('final-navigation',9)]:
 r=read(artifact+name+'.json');assert r['passed'] and len(r['checks'])==expected,(name,len(r['checks']))
 assert all(not x for x in r['diagnostics'].values()),name
 qa[name]={'file':ident(artifact+name+'.json'),'checks':expected,'passed':True}
wide=read(artifact+'layout-attempt1.json')['checks'][3]['mobileKeyboardHorizontal'];assert len(wide)==75 and all(x['moved']>0 for x in wide)
failure=read(artifact+'mobile-navigation.json');assert not failure['passed'] and 'Timeout' in failure['error'] and len(failure['checks'])==1
visual=read(artifact+'final-visual-v2.json')
assert visual['passed'] and visual['state']['expanded']=='false' and visual['state']['sidebarRight']<=0 and visual['state']['backdropOpacity'] is None
assert all(not x for x in visual['diagnostics'].values())
stop=read(artifact+'shutdown.json');assert stop['browser_closed'] and stop['preview_stopped']
builds={}
for name,tool in [('build','bda4c8'),('build-final',args.build_tool)]:
 s=(ROOT/(artifact+name+'.log')).read_text(encoding='utf-8-sig')
 seconds=float(re.search(r'build complete in ([0-9.]+)s\.',s).group(1))
 assert '237 articles, 7 navigation pages' in s and '500 kB' in s
 builds[name]={'file':ident(artifact+name+'.log'),'seconds':seconds,'exit_code':0,'completion_tool':tool,'existing_chunk_warning':True}

mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md',
 'research/reading/multimodal-image-diffusion-intake-design-v1.md','labs/108-image-diffusion/README.md',candidate,previous,layout,catalog}
prior_path='research/image-diffusion-history-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
for row in preserved.values():verify(row)
assert not subprocess.check_output(['git','diff','--name-only','HEAD','--','labs/106-speech-generation','labs/107-video-time-evidence'],cwd=ROOT)
for name,count in [('b',60),('c',28),('d',102)]:
 jobs=read(f'labs/108-image-diffusion/{name}-plan-v1.json')['jobs']
 assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
assert read('labs/108-image-diffusion/d-bindings-v1.json')['runtime_satisfied'] is False
screens=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/artifact).glob('*.png'))
assert len(screens)==22

summary=f'''## 2026-10-17：1612正式正文、整页验收与手机同页目录修补

父78be037b51a4371befce092dfa5a9847c79e4cc7，3d8e02洁净，上轮历史补读为progress。本轮作者逐段实际复读八节109主小节、六解答和元数据（1602d9/7cd348/ed80c7/2570d2/d4208c/23302d/9916e3/971328）。修6.4梯度累积原“重复1—3步”会重复清零的歧义：窗开始清一次，各微批累加，末端unscale/clip/step；旧冻结D顺序不变，259c1b定点核对。不是独立代理审阅。

541d47去掉制作注后生成正式1612：168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70；候选168719B/SHAa24f1b319b72c93eee9eab67ff364bcd6955680e5ee868f6fd4ce335c5793591。1611仅加related回链，Lab108入口转正式。f56a37静态609公式/129显示式/23表/38来源/七交互零warning，目录237内容+7导航；完整构建275.83秒与最终{builds['build-final']['seconds']:.2f}秒均exit0，旧chunk提示保留。

正式长文浏览器：桌面1440×1000/手机390×844根宽无溢出，六答案展开后全部公式正尺寸，75处真实键盘横移；九项交互集成、22px字号、收藏刷新、scrollY20000恢复、进度Enter回顶、1611往返、实验链接和标题/新正文搜索通过。首轮手机同页侧栏不收起，d8b98f超时及截图保留；017868确认状态。锁定VitePress只watch route.path，自有Layout复用同版本sidebar control补同origin/path/query链接close，键盘返焦，不改依赖。最终导航九项回归见{args.navigation_tool}，页面/控制台/请求异常为空。首修补截图捕到关闭动画，补拍检查先因已移除backdrop而调用getComputedStyle(null)失败，保留83b813/efafc3；v2等实际动画完成后25a021/e94cb3通过，侧栏right=0、遮罩已移除。22截图全实际看，原问题/动画中截图单独标记；不是全站所有页面验收。

详情reading/multimodal-image-diffusion-course-root-review-v1.md与multimodal-image-diffusion-formal-browser-v1.md，接收image-diffusion-formal-acceptance-v1.json。浏览器diffusion1612full和预览已关闭。本轮无新模型训练/数据权重/GPU/费用/公开或新代理，B60/C28/D102与C运行门槛false保持。

下一单元按依赖推进潜表示/条件图像生成与流匹配（顺延1613起），保留图像视频生成、统一多模态、第17编、模型家族、原文带读、相关Datawhale逐篇阅读和完整首版公开范围。旧v1编号是历史设计，不回写旧验收。Goal active，持续私有commit/push，首版完整后才公开。
'''
append('research/implementation-log.md',summary)
intake=ROOT/'research/reading/multimodal-image-diffusion-intake-design-v1.md';s=intake.read_bytes().decode('utf-8')
s=s.replace('截至本轮（父bad32ce0）在research形成八节109主小节和六完整解答候选，正式页尚无','截至本轮（父78be037b）八节109主小节、六完整解答及七交互已正式接入1612并完成本地整页验收',1)
s=s.replace('拟正式路径`','正式路径`',1)
s=s.replace('本章按八节推进，下面状态不得当作八节已写完：','下表保留起步后逐批填写的历史制作状态；本章当前正式接入与验收结果见开头及末尾接收记录。',1)
s=s.replace('## 已读依据与继续队列','## 起步时的阅读依据和待查队列（历史）',1)
intake.write_bytes(s.encode('utf-8'));append(intake.relative_to(ROOT).as_posix(),summary)
curr=ROOT/'research/curriculum-multimodal.md';s=curr.read_bytes().decode('utf-8')
anchor='> 2026-10-17 1612历史补充进展：';assert s.count(anchor)==1
s=s.replace(anchor,'> 2026-10-17 1612正式接入：作者全章复读并修累积清零说明；八节109主小节/六答案/七交互正式上线到本地源码，237内容+7导航。静态/全站构建/整页公式与交互/搜索/收藏/阅读恢复/手机通过，另修手机同页目录不收起，保留原失败。见image-diffusion-formal-acceptance-v1.json。下一单元从潜表示与条件生成/流匹配继续（1613起顺延），整书尚未公开。\n>\n'+anchor,1)
curr.write_bytes(s.encode('utf-8'))
handoff=ROOT/'HANDOFF.md';marker='下方保留历史迁移记录。'.encode('utf-8');suffix=handoff.read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
top=f'''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-17，1612正式整合）**：Goal active。父78be037b51a4371befce092dfa5a9847c79e4cc7，3d8e02洁净，上轮历史补读为progress。正式1612已接入并通过本地整页检查，237内容+7导航仍只是整书阶段覆盖。
>
> **下一步**读research/image-diffusion-formal-acceptance-v1.json和reading/multimodal-image-diffusion-course-root-review-v1.md、multimodal-image-diffusion-formal-browser-v1.md。按知识依赖进入潜表示、条件图像生成/CFG、LDM/DiT与流匹配（1613起顺延，curriculum旧v1编号仅为历史设计）；先查已有实际阅读与缺口，再一手来源/推导/完整实验设计。图像视频生成、统一多模态、第17编、模型家族、带读、相关Datawhale真实逐篇阅读和完整首版公开范围均保留。不要为“交付完整设计”默认跑全训练或下载权重/图集/租GPU。
>
> 正式docs/zh-cn/course/16-multimodal/image-diffusion.md：168249B/SHA74ae489a67ee6437e33107b82f35de8794a3ff2fa35fcd7eb9c8a8057fb63e70，八节109主小节/六解答/七交互。候选168719B/SHAa24f1b319b72c93eee9eab67ff364bcd6955680e5ee868f6fd4ce335c5793591，正式仅去制作注。作者逐段全文复读八节/六题/元数据，工具见root-review；修6.4为窗口开始清零一次、各微批累加、末端unscale/clip/step，未修改旧D设计。未作新代理独立审阅。
>
> f56a37严格静态609公式/129显示式/23表/38来源/七组件零warning。初构建275.83秒，最终{builds['build-final']['seconds']:.2f}秒exit0（{args.build_tool}），旧大chunk提示保留。正式长文桌面1440×1000/手机390×844，609公式在六答案展开后全正尺寸，75条实际键盘横移，七交互操作和复制/复位、22px字号、收藏刷新、scrollY20000恢复、进度Enter回顶、1611往返/回链、Lab108链接、标题与“窗口开始前”正文搜索及6.4跳转均通过。
>
> 手机同页目录原失败d8b98f保留，017868确认去hash后aria-expanded仍true。VitePress2.0.0-alpha.16默认只watch route.path；本项目Layout.vue使用锁定内部useSidebarControl，仅补同origin/path/query、非修饰键自窗口侧栏链接close，保留router动作，键盘返焦。包未升级，node_modules未改，升级时复查此接口。最终九项回归{args.navigation_tool}覆盖同页鼠标/Enter/锚点、跨页往返、焦点和页面控件/尺寸；诊断为空。首修补截图碰到动画，补拍探针先误取已移除遮罩的style失败（83b813保留），25a021/e94cb3最终确认right=0/遮罩已移除并拍稳定图。22截图实际看，原失败/动画图单列。浏览器diffusion1612full/final及两次预览均按shutdown.json停止，无需等待旧进程。
>
> 1611正文保持，仅新增related回链；整文件现{ident(previous)['bytes']}B/SHA{ident(previous)['sha256']}，旧166378B哈希对应回链前验收。catalog仅新增1612并更新1611关系。Lab108 README转正式入口。七组件仍29366B/SHA0e8d169d74cd3ea3a2953132da98c4d265f80e5895dc6661528353e49f4b007b，未重跑旧逻辑单测/模型程序。
>
> 历史阅读保持三篇/四PDF/40页：2015正式10+补充7、2019正式13、2021正式10；2019/2021外部补充未读，作者代码未读未运行。2015条件扰动疑点不采用，2021Eq12变量错误独立反解。两旧Datawhale训练9+评价7附件位置、15不同PNG已看，评价只见1—21/24—30行；旧正文cookbook08、utilities cookbook10/primary-crosscheck，不重复记已读。不把配图当运行证据。
>
> Lab108 A/B/C/D冻结产物/原失败保持：B60/C28/D102作业未启动，C gate定义已解但runtime_satisfied=false。C一次随机初始化CPU前向/18库检查，非公开权重/完整采样/训练；D40项声明算术、九训练别名去重。新C环境按CPython3.12配方，旧3.13.7/NumPy1.26.4只记旧观察。不要重跑旧A/结构/DDIM/评价/B材料/C/D，或Lab106/107（含Gloo失败）；Lab107 D114未执行。Qwen3-VL20/42页、原diffusion_utils.py未读等其余缺口保持。
>
> 持续私有commit/push；完整首版验收后才公开仓库/Pages。无新代理、模型训练、GPU/云费、权重/图集或公开。本章本地验收不等全书完成。HANDOFF历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2保持。

'''
handoff.write_bytes(top.encode('utf-8')+marker+suffix)

files=sorted(mutable)+[formal,static_path,'research/check-image-diffusion-formal-v1.mjs',
 'research/reading/multimodal-image-diffusion-course-root-review-v1.md',
 'research/reading/multimodal-image-diffusion-formal-browser-v1.md','research/accept-image-diffusion-formal-v1.py']
files+=sorted(p.relative_to(ROOT).as_posix() for p in (ROOT/artifact).iterdir() if p.is_file())
assert len(files)==len(set(files))
receipt={'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active','previous_goal_turn_classification':'progress',
 'scope':'Formal1612 chapter and bounded local full-page acceptance; complete book/publication pending',
 'formal':ident(formal),'candidate':ident(candidate),'only_removed_status_between_candidate_and_formal':True,
 'candidate_changed_subsections':changed,'other_candidate_subsections_unchanged':114,'static':ident(static_path),
 'full_author_reread':ident('research/reading/multimodal-image-diffusion-course-root-review-v1.md'),'independent_agent_review':False,
 'builds':builds,'browser':qa,'mobile_keyboard_scrollers':75,
 'sidebar_first_failure':ident(artifact+'mobile-navigation.json'),'failure_screenshot':ident(artifact+'mobile-sidebar-after-timeout.png'),
 'sidebar_transition_capture_not_final':ident(artifact+'mobile-sidebar-fixed.png'),
 'visual_probe_first_failure':ident(artifact+'final-visual.log'),'final_stable_visual':ident(artifact+'final-visual-v2.json'),
 'sidebar_fix':ident(layout),'sidebar_locked_dependency':{'version':'2.0.0-alpha.16','files':[ident('node_modules/vitepress/dist/client/theme-default/composables/'+f+'.js') for f in ['layout','sidebar']]},
 'screenshots_actually_viewed':[ident(p) for p in screens],'browser_notes':ident('research/reading/multimodal-image-diffusion-formal-browser-v1.md'),
 'shutdown':ident(artifact+'shutdown.json'),'previous_chapter_metadata_only':ident(previous),
 'catalog':{'file':ident(catalog),'content':237,'navigation':7,'only_added':'course-image-diffusion','only_modified_existing':'course-video-time-evidence'},
 'built_html':ident('docs/.vitepress/dist/zh-cn/course/16-multimodal/image-diffusion.html'),
 'prior_acceptance':ident(prior_path),'prior_bound_files_preserved':list(preserved.values()),
 'plans_not_started':{'B':60,'C':28,'D':102},'c_runtime_gate':False,
 'new_models_training_weights_datasets_GPU_cloud_publication_agents':False,
 'repository_visibility':{'tool':'a4e7d5','visibility':'PRIVATE','branch':'main'},
 'handoff_history':{'bytes':len(suffix),'sha256':hashlib.sha256(suffix).hexdigest()},
 'next':['Latent/conditional image generation and flow matching from1613','Remaining multimodal and17/families/primary readings/Datawhale','Complete first edition acceptance before public repo/Pages'],
 'files':[ident(p) for p in files],'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}}
with (ROOT/output).open('x',encoding='utf-8') as f:json.dump(receipt,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'files_with_receipt':len(files)+1,'preserved':len(preserved),'screenshots_viewed':len(screens),'formal_bytes':ident(formal)['bytes'],'goal':'active'}))
