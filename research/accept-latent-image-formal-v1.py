"""Receive formal1613 after full author review, build and actual whole-page checks."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,re,subprocess
ROOT=Path(__file__).resolve().parents[1]
PARENT='254ecd8e6fb6179667c92b875a36a2c57e13cb02'
CANDIDATE='research/reading/multimodal-latent-image-course-candidate.md'
FORMAL='docs/zh-cn/course/16-multimodal/latent-image-generation.md'
PREVIOUS='docs/zh-cn/course/16-multimodal/image-diffusion.md'
CATALOG='docs/.vitepress/theme/data/catalog.json'
LAB='labs/109-latent-image-generation/'
NOTE='research/reading/multimodal-latent-image-formal-v1.md'
REVIEW='research/reading/multimodal-latent-image-author-review-full-v1.json'
OUT='research/latent-image-formal-acceptance-v1.json'
ART='output/playwright/latent1613-formal/'
def read(p):return json.loads((ROOT/p).read_bytes())
def ident(p):
    b=(ROOT/p).read_bytes();return dict(path=p,bytes=len(b),sha256=hashlib.sha256(b).hexdigest())
def verify(r):assert ident(r['path'])=={k:r[k] for k in ('path','bytes','sha256')},r['path']
def old(p):return subprocess.check_output(['git','show',PARENT+':'+p],cwd=ROOT)
def dump(p,obj):
    assert not (ROOT/p).exists(),p
    (ROOT/p).write_bytes((json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
assert not (ROOT/OUT).exists()
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT,text=True).strip()==PARENT
assert not subprocess.check_output(['git','diff','--cached','--name-only'],cwd=ROOT)
static=read('research/latent-image-formal-static-v1.json');verify(static['formal']);verify(static['component'])
assert static['math']==768 and static['display_math']==154 and static['main_subsections']==141
assert static['worked_exercises']==6 and len(static['interaction_modes'])==6 and not static['warnings']
review=read(REVIEW);verify(review['formal']);verify(review['candidate']);verify(review['prior_part'])
assert review['whole_chapter_read'] and not review['independent_review'] and review['prior_sections_unchanged']
before_candidate=ident(CANDIDATE)
candidate=(ROOT/CANDIDATE).read_bytes().decode('utf-8')
assert (ROOT/FORMAL).read_bytes().decode('utf-8')==re.sub(r'^> 制作状态：[^\n]*\n\n','',candidate,count=1,flags=re.M)
old_text=old(CANDIDATE).decode('utf-8').replace('\r\n','\n')
def sections(s):return dict(re.findall(r'^### ([^\n]+)\n(.*?)(?=^### |^## |\Z)',s,re.M|re.S))
a,b=sections(old_text),sections(candidate);assert a.keys()==b.keys()
changed=[k for k in a if a[k]!=b[k]]
assert changed==['4.12 遮住一个位置后，要重新分配允许位置的权重','5.10 两种常见强度记法，先用0和1核对','练习5：一条负号、两种强度记号和一个丢弃偏差'],changed
old_prev=old(PREVIOUS);nl=b'\r\n' if b'\r\n' in old_prev else b'\n'
assert (ROOT/PREVIOUS).read_bytes()==old_prev.replace(b'related:'+nl,b'related:'+nl+b'  - course-latent-image-generation'+nl,1)
ca={r['id']:r for r in json.loads(old(CATALOG))};cb={r['id']:r for r in read(CATALOG)}
assert len(ca)==244 and len(cb)==245 and set(cb)-set(ca)=={'course-latent-image-generation'}
assert [k for k in ca if ca[k]!=cb[k]]==['course-image-diffusion']
assert cb['course-latent-image-generation']['codeLink'].endswith('/labs/109-latent-image-generation/README.md')
build=read(ART+'build.json');assert build['returncode']==0
for r in build['sources']:verify(r)
log=(ROOT/ART/'build.log').read_text(encoding='utf-8');assert '238 articles, 7 navigation pages' in log and 'build complete' in log
qa={};shots=[]
for name,count in [('layout',5),('interactions',9),('reading',5),('search',3),('navigation',9)]:
    r=read(ART+name+'.json');assert r['passed'] and len(r['checks'])==count and not any(r['diagnostics'].values()),name
    qa[name]=dict(file=ident(ART+name+'.json'),checks=count);shots+=r.get('shots',[])
assert len(shots)==len(set(shots))==24
for p in shots:assert (ROOT/p).exists()
assert len(list((ROOT/ART).glob('*.png')))==24
wide=read(ART+'layout.json')['checks'][3]['mobileKeyboardHorizontal'];assert len(wide)==76 and all(x['moved']>0 for x in wide)
shutdown=read(ART+'shutdown.json');assert shutdown['browser_closed'] and shutdown['preview_stopped']
mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md',
         'research/reading/multimodal-latent-image-intake-v1.md',LAB+'README.md',CANDIDATE,PREVIOUS,CATALOG}
prior_path='research/latent-image-interactions-acceptance-v1.json';prior=read(prior_path)
preserved={r['path']:r for r in prior['files']+prior['prior_bound_files_preserved']+[ident(prior_path)] if r['path'] not in mutable}
for r in preserved.values():verify(r)
for path,count in [(LAB+'b-plan-v1.json',163),(LAB+'c-plan-v1.json',35),(LAB+'d-plan-v1.json',250),
                   ('labs/108-image-diffusion/b-plan-v1.json',60),('labs/108-image-diffusion/c-plan-v1.json',28),('labs/108-image-diffusion/d-plan-v1.json',102)]:
    jobs=read(path)['jobs'];assert len(jobs)==count and all(j['status']=='not_started' and j['actual_results'] is None for j in jobs)
for path in [LAB+'d-bindings-v1.json','labs/108-image-diffusion/d-bindings-v1.json']:assert not read(path)['runtime_satisfied']
marker='下方保留历史迁移记录。'.encode('utf-8');suffix=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
assert len(suffix)==12558 and hashlib.sha256(suffix).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

old_status=re.search(r'^> 制作状态：[^\n]*',candidate,re.M).group(0)
new_status='> 制作状态：本章已完成作者全章复读、正式接入与本地整页验收；正文八节、六份完整答案、六类交互和Lab109分层实验设计已接收。正式源仅移除此维护注记。完整训练、采样与资源实测未执行，完整模型执行器未实现；不能将章节与实验设计验收等同于模型复现或整书完成。'
candidate=candidate.replace(old_status,new_status,1);(ROOT/CANDIDATE).write_bytes(candidate.encode('utf-8'))
assert (ROOT/FORMAL).read_bytes().decode('utf-8')==re.sub(r'^> 制作状态：[^\n]*\n\n','',candidate,count=1,flags=re.M)
p=ROOT/LAB/'README.md';s=p.read_bytes().decode('utf-8')
assert s.count('八节与六答案已完成作者全章复读，正式整页验收进行中；')==1
s=s.replace('八节与六答案已完成作者全章复读，正式整页验收进行中；','配套正式章节已完成作者全章复读并通过本地整页验收；',1);p.write_bytes(s.encode('utf-8'))
for link in re.findall(r'\]\(([^)#]+)(?:#[^)]*)?\)',s):
    if not link.startswith('https://'):assert p.parent.joinpath(link).exists(),link
append=f'''
## 实际构建与整页验收

cda5da给出构建结果，e30c39确认会话exit0；命令{build['seconds']:.2f}秒，现有238内容+7导航。保留原大chunk提示，无本轮构建失败。浏览器实际使用构建产物的本地4183预览，初始化2a2e01无错误。

84c90c布局五项通过：六答案真实展开后桌面1440×1000与手机390×844均768公式/154显示且正尺寸，六交互无容器溢出、全页无横溢出、ID唯一；76个可见超宽元素实际以方向键横移。暗色切换正确。8782f9交互九项通过，包括六模式实际控制、空mask/坏累积和六份完整JSON真实剪贴板复制/复位。

06dac7阅读五项通过：手机字号22px无横溢出，收藏刷新保留，scrollY20000恢复到同一位置（当时13%），进度控件键盘回顶，1612前后分页及related回链、Lab109源码链接正确。9cf7a8搜索三项通过：全标题找到本章，正文“第三个键”刷新结果并命中4.12，点击后标题top约133.90px且弹层关闭。

5f5741目录九项通过：手机同页pointer/Enter关闭且键盘焦点返回、跨页往返、从页内锚点返回当前页、交互与收藏不受影响；两宽度最终768/154/六组件保持，桌面目录仍可见。全部页面异常、console warning/error、失败请求和HTTP坏响应均为空。本轮无浏览器失败，旧1612与局部1613失败记录仍保留。

24张截图全部逐张看过，覆盖桌面/手机正文、三个桌面和五个手机组件、六答案、窄屏长公式、深色、字号设置、手机页首/目录，以及三个搜索画面；它们是实际视口截图，没有通过隐藏正式页导航修饰画面。局部组件的完整截图沿用上一接收，不重复冒称模型输出。

ef5e6b关闭浏览器latent1613formal并核命令后停本次预览PID23888；012b0a会话exit1来自主动关闭，不是页面失败。f1d35b核PRIVATE。复读台账中formal_browser_pending=true是生成时阶段，当前结果以正式接收记录为准。候选仅更新维护注记，不影响已构建正式文件。

下一步推进1614起的DiT/flow matching与后续图像/视频生成、统一多模态，再继续17编、模型家族、论文博客与Datawhale逐篇阅读。完整首版公开仍未发生，Goal active；本章不再作为待补内容，已有模型实验计划继续保持未执行。
'''
p=ROOT/NOTE;p.write_bytes(p.read_bytes()+append.encode('utf-8'))
summary=f'''## 2026-10-18：1613正式章节与整页验收

父254ecd8e6fb6179667c92b875a36a2c57e13cb02，1bec68洁净，上轮交互为progress。完成4—8节与六答案复读并验证前三节哈希，1bf380整章作者台账；只补attention另一组K/V桥接、CFG s/γ与练习5记法、来源状态。正式latent-image-generation.md189535B/SHAb300c6d3272366c667cedea2312ebc7cfc9f4260d08574f5fa8835bbffa54d51，8节141主小节/6答案/6交互，92b16d静态768公式/154显示/11表/38来源。1612只加related，Lab109回链，目录238+7。

e30c39确认全站构建exit0，命令{build['seconds']:.2f}秒，保留chunk提示。84c90c布局5项/76横滚、8782f9交互9项、06dac7阅读5项、9cf7a8搜索3项、5f5741目录9项均通过且诊断空；24图全部已看。ef5e6b关闭独立预览浏览器/Node23888，012b0a主动停止exit1；f1d35b PRIVATE。本轮无新模型/上游全文/Datawhale信用/代理或云费，B163/C35/D250与runtimefalse不变。

接收latent-image-formal-acceptance-v1.json，候选仅更新维护注记，所有旧失败保留。下一步1614起DiT/flow matching及剩余多模态/17编/家族/原文/Datawhale；全书未完成未公开，Goal active，持续私有commit/push。
'''
p=ROOT/'research/implementation-log.md';p.write_bytes(p.read_bytes()+('\n\n'+summary).encode('utf-8'))
p=ROOT/'research/curriculum-multimodal.md';b=p.read_bytes();anchor='> 2026-10-18 1613交互：'.encode('utf-8');assert b.count(anchor)==1
prefix='> 2026-10-18 1613正式接入：八节141主小节/六答案/六交互，作者全章复读、严格768公式/154显示、全站构建与整页搜索/收藏/阅读恢复/目录/手机验收通过；24图已审，正式238内容+7导航。见latent-image-formal-acceptance-v1.json。下一步1614起DiT/flow matching等后续单元，整书未公开。\n>\n'.encode('utf-8')
p.write_bytes(b.replace(anchor,prefix+anchor,1))
p=ROOT/'research/reading/multimodal-latent-image-intake-v1.md';s=p.read_bytes().decode('utf-8')
latest='最新状态（2026-10-18，父254ecd8e）：1613已正式接入并通过作者全章复读、严格静态、全站构建与本地整页验收；8节141主小节/六答案/六交互，正式189535B/SHAb300c6d3272366c667cedea2312ebc7cfc9f4260d08574f5fa8835bbffa54d51。768公式/154显示，76处键盘横滚，搜索/收藏/阅读恢复/目录/手机与24图审通过，目录238+7。见`../latent-image-formal-acceptance-v1.json`。B/C/D完整设计与未运行状态保持，接续1614及全书剩余范围；Goal active。'
s,n=re.subn(r'^最新状态[^\n]+',latest,s,count=1,flags=re.M);assert n==1
s=s.replace('六交互局部已验收，整章验收仍待，不计正式全书覆盖数。','六交互与整章已验收，正式目录已增加本章；这不表示整书完成。',1)
s=s.replace('六组件已实现并通过独立本地预览，正式整页验收仍待。','六组件已实现并通过独立预览与正式整页验收。',1)
s=s.replace('作者已复读与有限核对，尚未正式接入。','作者已复读与有限核对，现已正式接入并验证答案展开。',1)
s=s.split('## 下一步的明确顺序',1)[0]+'''## 下一步的明确顺序

1. 本单元正文/实验设计/交互/整页验收已完成，保存原版本、失败与未运行边界。不要重做已有工作来增加阅读或实验次数。
2. 接续1614起DiT/flow matching、图像/视频生成和统一多模态，按本书知识负载拆篇；先核现有研究和Datawhale旧记录，再冻结采用的一手资料与Lab110及后续设计。
3. 17编、现代模型家族、论文博客带读、Datawhale逐篇真实阅读和全首版最终技术/网站验收仍须完成，不把本章接入当作整书完成。
4. 每批持续私有commit/push；全书完整验收后再公开仓库与Pages，Goal保持active。
'''
p.write_bytes(s.encode('utf-8'))
top=f'''# 《零基础入门大模型》换机交接
> **最新续作定位（2026-10-18，1613正式章节完成）**：Goal active。父254ecd8e6fb6179667c92b875a36a2c57e13cb02，1bec68洁净，上一六交互轮为progress。接收research/latent-image-formal-acceptance-v1.json。整书未完成/未公开。
>
> **下一步推进1614起的DiT/flow matching及后续多模态**：先看curriculum-multimodal与已有研究/Datawhale记录，按知识负载确定篇章及Lab110起的完整设计，再采用一手论文/源码制作；不重做1613或重跑旧算例。图像/视频生成、统一多模态、17编、家族专题、论文博客带读、Datawhale逐篇真实阅读和首版公开仍全部保留。默认无权重/图集下载、完整训练/GPU费用。
>
> 正式docs/zh-cn/course/16-multimodal/latent-image-generation.md：8节141主小节+6完整答案+6解析交互，189535B/SHAb300c6d3272366c667cedea2312ebc7cfc9f4260d08574f5fa8835bbffa54d51。92b16d严格静态768公式/154显示/11表/38来源；formal由候选只移除制作注记，候选本轮末尾只更新维护状态。1612仅新增related，旧整文件SHA对应增加前；本批新身份168284B/SHA5c12bce8c647100f1f9fe592e04790d8febef2b134dbb1f0685ae178c09faa96。正式目录238内容+7导航。
>
> 作者全章复读在reading/multimodal-latent-image-author-review-full-v1.json，前三节片段SHA保持，a58ad3/9ba711/b331ee/2e4ab5/71eafb/fcc2f3/b68190读4—8与六答案。只补4.12交互另一组K/V说明、5.10 s对应γ与练习5用词、来源状态；没有新上游/Datawhale信用或独立审阅。1503—1514独立审阅11发现早已关闭，不重派、不扩16xx授权。
>
> e30c39全站构建exit0，命令{build['seconds']:.2f}秒，原chunk提示保留。output/playwright/latent1613-formal：84c90c布局5项/76实际横滚，8782f9交互9项含六JSON剪贴板，06dac7阅读5项含22px/收藏刷新/scrollY20000恢复/进度键盘回顶/1612往返/Lab109链接，9cf7a8搜索3项含正文“第三个键”跳4.12，5f5741目录9项全部通过。24张实际视口截图均已审，所有诊断空。ef5e6b关闭浏览器latent1613formal并核命令停预览Node23888，012b0aexit1来自主动停止，无后台预览。
>
> 六交互源组件26986B/SHA4f6a1bac17aa016c84ffc4473c66ea2330f151fe4f92d6bb02ed71f9cdded941，旧局部Node11组/控件30项/图审15图保持，不重复计。Lab109 A121旧检查、材料11、B18、C修正15、D23均有限；旧C浮点初失败/获取422、局部favicon与End横滚失败保持。完整实验执行器未实现，用户要求以设计交付，不将模型未运行误记为本章未接入。
>
> Lab109 B163/C35/D250全not_started/actual_results=null，D runtimefalse、C门槛定义已闭合但实际未过。D53配置、21个B别名去重；222000完整登记含B99000、新123000，诊断12584均预算。原创384图216/72/96，缓存CPU FP32/batch1/KL存μℓ再抽；global24。C推理50k/13000规范批，数组52019200000B/空间预留58294861824B是预算。
>
> 新建B/C指标环境按ENVIRONMENT_ADDENDUM用Python3.12系列/NumPy1.26.4，实际patch/wheel待门槛；旧3.13.7有限报告保持，C历史3.8.5/Torch1.7未验证。cin256-v2 f4/64²3/VQ8192×3/context512/classes1001，权重仅HEAD1827378153B，正文0/SHA未知，无真实图集/特征器权重。Lab108 B60/C28/D102全未启动/runtimefalse，旧Gloo与1612网页失败保持。
>
> f1d35b核PRIVATE，每批持续commit/push；全书完整验收后才公开仓库/Pages。历史标记后12558B/SHA1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2不变。

'''
(ROOT/'HANDOFF.md').write_bytes(top.encode('utf-8')+marker+suffix)
new={FORMAL,NOTE,REVIEW,'research/check-latent-image-formal-v1.mjs','research/latent-image-formal-static-v1.json','research/accept-latent-image-formal-v1.py'}
new|={p.relative_to(ROOT).as_posix() for p in (ROOT/ART).iterdir() if p.is_file()}
files=sorted(mutable|new)
dump(OUT,dict(created_at=datetime.now(timezone.utc).isoformat(),parent=PARENT,goal_status='active',previous_goal_turn_classification='progress',
    scope='Formal1613 source, full author reread, build and whole-page acceptance; not complete book or model runs',
    formal=ident(FORMAL),candidate=ident(CANDIDATE),candidate_at_author_review=before_candidate,
    candidate_maintenance_only_update=dict(before=old_status,after=new_status),
    static=ident('research/latent-image-formal-static-v1.json'),author_review=ident(REVIEW),
    narrow_changed_subsections=changed,previous_page_metadata_only=True,site_content_pages=238,site_navigation_pages=7,
    build=ident(ART+'build.json'),build_completion_tool='e30c39',browser=qa,browser_tools=['84c90c','8782f9','06dac7','9cf7a8','5f5741'],
    wide_keyboard_elements=76,screenshots_human_viewed=[ident(p) for p in shots],shutdown=ident(ART+'shutdown.json'),
    private_repo_tool='f1d35b',new_independent_review=False,new_upstream_reading=False,new_datawhale_credit=False,
    old_labs_rerun=False,new_model_or_GPU_run=False,public_release=False,
    pending=['1614 and remaining multimodal units','part17, model families, primary reading and Datawhale full reading','full-edition audit and public repository/Pages'],
    handoff_history=dict(bytes=len(suffix),sha256=hashlib.sha256(suffix).hexdigest()),
    prior_bound_files_preserved=list(preserved.values()),files=[ident(p) for p in files],
    staged_validation=dict(expected_files_with_receipt=len(files)+1,require_index_exact_bytes=True)))
print(json.dumps(dict(receipt=ident(OUT),prior_preserved=len(preserved),files_with_receipt=len(files)+1)))
