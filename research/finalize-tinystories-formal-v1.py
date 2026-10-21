"""Finalize the bounded TinyStories site batch from actual saved evidence."""
import hashlib,json,re,subprocess
from pathlib import Path
R=Path(__file__).resolve().parents[1];O=R/'research/tinystories-formal-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
write=lambda p,v:p.write_text(json.dumps(v,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
sha=lambda b:hashlib.sha256(b).hexdigest()
def browser(name):
    text=(O/name).read_text(encoding='utf-8')
    return json.loads(text.split('### Result',1)[1].split('### Ran',1)[0].strip())
model=browser('browser-model-v2.log');paper=browser('browser-paper-v1.log');reader=browser('browser-reading-v1.log')
lab=browser('browser-lab-v1.log');finish=browser('browser-finish-v1.log');search=browser('search-results.log')
assert all(x['passed'] for x in [model,paper,reader,lab,finish])
assert len(model['published_checks'])==7 and len(paper['checks'])==21
assert reader['restored_scroll_y']==reader['bookmark_before']['scrollY']==5000
assert all(any(route in x for x in search) for route in ['/models/tinystories','/papers/tinystories','/labs/tinystories-audit'])
downloads=read(O/'downloads-v2.json');assets={Path(x['site']).name:x for x in downloads}
for item in lab['assets']:
    expected=assets[Path(item['url']).name]
    assert item['status']==200 and item['sha256']==expected['sha256'] and item['bytes']==expected['bytes']
assert sha((R/lab['downloaded']).read_bytes())==assets['tinystories-audit-v2.zip']['sha256']
assert 'TimeoutError' in (O/'browser-model-v1.log').read_text(encoding='utf-8')
assert 'Unknown related page lab-small-lm-project' in (O/'build-v1.log').read_text(encoding='utf-8')
build=(O/'build-v2.log').read_text(encoding='utf-8');assert 'build complete in 281.13s.' in build
assert 'chunks are larger than 500 kB' in build
tests=(O/'tests-v1.log').read_text(encoding='utf-8');assert '# pass 238' in tests and '# fail 0' in tests
network=(O/'browser-requests-all.log').read_text(encoding='utf-8')
codes=re.findall(r'=> \[(\d{3})\]',network);assert len(codes)==80 and set(codes)<={'200','304'}
assert 'Errors: 0, Warnings: 0' in (O/'browser-console.log').read_text(encoding='utf-8')
cleanup=read(O/'cleanup.json');assert cleanup['stopped'] and cleanup['browserClosed'] and not cleanup['port4198Listening']
screens=[]
for p in sorted((R/'output/playwright/tinystories-formal').glob('*.png')):
    screens.append({'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p.read_bytes()),'actually_viewed':True,
                    'accepted_viewport':p.name!='model-390-light.png',
                    'note':'transient sidebar animation; replaced by model-390-light-settled.png' if p.name=='model-390-light.png' else 'bounded viewport inspected, not a full-page or whole-site audit'})
assert len(screens)==18
write(O/'browser-summary.json',{'passed':True,'model':model,'paper':paper,'reader':reader,'lab':lab,'finish':finish,
    'search_result_links':search,'requests':len(codes),'status_counts':{code:codes.count(code) for code in sorted(set(codes))},
    'console_observed_errors':0,'console_observed_warnings':0,'screenshots':screens,'known_test_tool_failures':['getByLabel exact matched full wrapped label text; changed test to accessible role locator','old reference after reload; refreshed snapshot'],
    'scope':'actual production preview on three new pages and relevant reader flows; same-author bounded verification'})

note='''# TinyStories三页面、数值互动与读者包验收

2026-10-21，父提交`b13b076d6be401a75f2d3acf00e54c0c0c8314ed`。上一轮原报告/发布配置与两篇制作稿已完成，本批将其接站，不新增原论文或Datawhale全文阅读信用。

## 正式交付范围

- `docs/zh-cn/models/tinystories.md`：7节、6完整答案；参数组成、7种宽深配置、声明文件身份及用途范围。
- `docs/zh-cn/papers/tinystories.md`：8节、6完整答案；材料、GPT-4评分、重叠检查、可解释性与原文疑点。
- `docs/zh-cn/labs/tinystories-audit.md`：7节；可执行CPU练习、四项输入修改和完整后续设计。源程序、输入、提示、原CPU报告与研究协议六份科学原件保持原字节，只更新Lab README的正式入口。
- 新增`TinyStoriesLab.vue`三种正文互动：按配置数参数、改变min-max端点、逐候选位置比较存在式与次数裁剪。UI事实JSON与Lab事实表字节相同；没有预训练权重、推理或假评分。
- 模型/带读/实验目录、Pythia和Lab121/1707相关链接接通。当前180课程、21模型、31带读、36实验、1资源，合269内容+7导航；目录存在不等于整书覆盖/终审完成。

## 下载包与仓库外检查

初版20成员包保留，SHA `eb970fc034714c162d78ac40959da84b3e7ae126876b39fd29aa394636330e65`。首目录构建发现实验页把Lab121 ID误写成`lab-small-lm-project`，正确为`lab-small-language-model-project`。修正后生成v2，另补入README所指的历史阅读笔记；原记录不改成当前状态。

当前v2为21成员、70076B，SHA `e3cda9fccafa11f37ad2da42e7bb1264308956746beed55cdd79aefc9a9c4d8c`。相对v1只改变MANIFEST、SOURCES和实验页，新增1阅读笔记。包有根许可/来源说明、标准库程序/事实/例子/原结果/协议/待用提示和三篇Markdown，没有上游PDF/正文/源码/权重/词表、依赖、字体或音频。站内链接与Vue标签需要完整网站，本包不是离线整站。

实际解压到仓库外中文路径，逐成员SHA/根许可核回；默认结果与原CPU报告逐字段一致。再做参照扩为完整重复片段、零分母、去掉贪心反例、整组评分缺失四次新运行，均得到正文描述的值；重复输出目录另有一次预期拒绝。共5成功CPU进程+1拒绝，临时目录按绝对路径校界后清理。数值均为明确的原创教学输入，不是模型能力实测。

## 构建、数值与浏览器

新增5项Node数值测试覆盖14发布配置与Python原记录、教学假设、空值/零分母/浮点溢出、重复次数、Unicode空白与大小写标点。全站238测试通过。三页严格Markdown/公式/metadata及相关链接、7份当前和历史下载资产核回；两页合5公式/12答案、3处互动。目录276项ID、related、先修图检查通过。

build-v1在目录阶段失败，日志保留；修正ID后build-v2成功，281.13秒。仍有大于500kB代码块提示。本批没有为消除提示而改阈值，也没有宣称旧Inter预加载或整书性能问题已解决。

真实生产预览的浏览器核对7个发布配置、1个教学值、来源展开、21项归一化/重叠结果，12题答案逐一开合。首次测试的getByLabel exact定位超时：HTML标签关联正确，但包装标签文字包含option文本；改测试使用实际可访问角色后成功，页面实现未因此修改。另一次重载后的旧ref失效，刷新快照后继续。

桌面1365、手机390浅色/320深色，输入、结果、底部说明、代码滚动区域和大字号阅读均检查。共18张代表视口原图实际查看；其中model-390-light.png截到侧栏收起动画，保留为未采用图，等待动画结束后补拍，17张可作最终视口证据。不把视口检查写成每个页面所有像素或全部手机设备验收。

字号17→22，正文实际22px，恢复默认；收藏在“我的阅读”可见；论文书签保存5000px并在重载后回到5000px，键盘回顶成功。搜索返回三新页面及小节，点击实验§3实际落点距视口顶124.075px。六个下载URL实际fetch均200且SHA与源资产一致，另外真实点击下载ZIP并存回核SHA。采集的80网络记录为200/304，没有HTTP错误；最终采集控制台0错误/0警告，只代表本次会话范围。

## 收尾与继续范围

专用浏览器tinystoriesformal已关闭；预览PID5736的创建时间核对后停止，4198无监听；构建/测试/CLI无待poll。实际结果、脚本和失败分别保存在`../tinystories-formal-v1/`，原图在`../../output/playwright/tinystories-formal/`。

本批采用本地frontend-design与playwright技能；没有新代理，不扩用旧1503—1514独立审阅授权。B音频仍沿用用户整片听核。无模型构造/权重下载/分词/前向/训练/GPU/收费或依赖安装。Lab125六训练与288生成只属完整设计，没有执行器或结果。

下一项按模型队列从GLM既有记录与官方一手来源接读，覆盖关键演进、模型/原文与原创实验设计；其余家族、真实逐篇教程阅读、整书文案/许可/资源/性能与最终公开验收继续。当前三页面有界验收不能代表首版完成，Goal保持active，仓库继续私有备份。
'''
(R/'research/reading/tinystories-formal-v1.md').write_text(note,encoding='utf-8')

inbox_path=R/'research/model-source-inbox.json';assert inbox_path.read_bytes()==(O/'before/research/model-source-inbox.json').read_bytes()
inbox=read(inbox_path)
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='Pythia/TinyStories':return obj
        for v in obj.values():
            f=find(v)
            if f is not None:return f
    elif isinstance(obj,list):
        for v in obj:
            f=find(v)
            if f is not None:return f
family=find(inbox);assert family is not None
family['state']='pythia_formal_and_cpu_done_tinystories_model_paper_and_lab125_formal_bounded_acceptance_complete'
family['reading_records'].append('reading/tinystories-formal-v1.md')
family['next']='TinyStories模型/原文/Lab125三页、数值互动与v2读者包已完成本批有界验收。整书终审时复核最新来源与跨编覆盖；权重身份仍仅发布元数据，未进行论文训练或模型能力复现。可选完整运行不是默认云GPU任务，不以此假称家族所有材料通读。'
family['tinystories_intake']['formal_site_integrated']=True
family['tinystories_intake']['formal_paths']=['docs/zh-cn/models/tinystories.md','docs/zh-cn/papers/tinystories.md','docs/zh-cn/labs/tinystories-audit.md']
family['tinystories_intake']['formal_acceptance']='tinystories-formal-acceptance-v1.json'
write(inbox_path,inbox)

remaining=R/'research/first-edition-remaining-20261021.md'
backup=O/'before/research/first-edition-remaining-20261021.md';backup.write_bytes(remaining.read_bytes())
s=remaining.read_text(encoding='utf-8')
s=s.replace('本表保持完整首版目标','本表保持完整首版目标',1)
pos=s.index('\n')+1
s=s[:pos]+'\n> 本表2026-10-21续更：TinyStories三页、数值互动与Lab125 v2包本批验收通过，当前269内容+7导航。下一项GLM一手接读；下列历史台账/十包盘点计数仍按其原版本范围，不因本次接站重新计成全书已审。\n'+s[pos:]
s=s.replace('180课程、20模型专题、30原文带读、35实验页、1资源页、7导航页，合266内容+7导航','180课程、21模型专题、31原文带读、36实验页、1资源页、7导航页，合269内容+7导航')
s=s.replace('当前20个model入口覆盖Pythia、SmolLM','当前21个model入口覆盖Pythia、TinyStories、SmolLM')
s=s.replace('SmolVLM、Tülu/Molmo、TinyStories等分支','SmolVLM、Tülu/Molmo等分支')
s=s.replace('30个paper入口','31个paper入口')
s=s.replace('TinyStories即需先查实际报告阅读与专题缺口。','TinyStories现有27页/24图原文记录与三正式入口，采用范围和本书算术仍与论文模型结果区分。')
s=s.replace('962个JSONL台账文件可检查；旧Git文件记录格式下，本次汇总','先前盘点的962个JSONL台账文件可检查；旧Git文件记录格式下，当次汇总')
s=s.replace('当前模型资料队列只覆盖过11组，容易漏掉批准范围。本批将','早期模型资料队列只覆盖过11组，容易漏掉批准范围。上一批已将')
old='下一项主制作从TinyStories报告与小模型专题缺口接起：先核是否已有真实阅读，再读缺失的一手部分，补模型/原文/现有Lab121的对应关系。'
new='下一项主制作从GLM接起：先核已有课程与实际阅读，再调查官方一手来源、关键演进、模型/原文带读和实验设计。TinyStories本批有界验收见reading/tinystories-formal-v1.md，不重复当作待接读空白。'
assert old in s;s=s.replace(old,new);remaining.write_text(s,encoding='utf-8')

handoff=R/'HANDOFF.md';before=(O/'before/HANDOFF.md').read_bytes();assert handoff.read_bytes()==before
history=before[-12558:];assert sha(history)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
insert='''

> **最新续作定位（TinyStories三页正式交付）**：2026-10-21，Goal active，父b13b076d。模型7节/原文8节各6题、Lab125七节已接站；三处数值互动和v2可迁移包完成本批有界验收。当前180课程/21模型/31带读/36实验/1资源=269内容+7导航。见research/reading/tinystories-formal-v1.md、research/tinystories-formal-acceptance-v1.json。
>
> **实际检查**：新增5数值测试，合全站238通过；最终build-v2成功281.13秒。当前21成员70076B包，SHA e3cda9fccafa11f37ad2da42e7bb1264308956746beed55cdd79aefc9a9c4d8c。仓库外5成功CPU/1预期拒绝，六科学原件未改。浏览器7配置+1教学值/21测量结果/12答案、1365桌面与390浅320深、22px字号、收藏/5000px书签恢复/键盘回顶/搜索锚点/6下载SHA及真实ZIP下载通过。
>
> **失败与边界保留**：初build错Lab121 related ID，修正后目录276通过；v1 ZIP原样留存，v2只修伴随页/来源清单并补历史笔记。getByLabel包装文字定位超时改测试角色定位；一次旧ref按新快照恢复。18原图实看，390动画截帧1张拒用并重拍；17最终代表视口不是全页/全站像素审。80网络仅200/304，采集控制台0错误警告；大chunk仍提示，既有Inter性能项不据此宣称全解决。
>
> **直接下一步**：从research/model-source-inbox.json的GLM条目开始，先核既有课程/阅读，再官方一手原报告与发布物、关键演进、专题/带读/完整实验设计。TinyStories本批三页已接站，不重新做原文通读或旧Lab121去重实验；其可选模型执行器/六训练288生成仍仅设计，不默认下权重或租GPU。其余家族/Datawhale逐篇/整书覆盖文案许可资源性能与公开验收完整保留。
>
> **收尾**：tinystoriesformal浏览器已关，预览5736创建时间核对后停止，4198无监听；测试/构建/CLI无待poll。0新模型构造/分词/前向/训练/GPU/权重/依赖安装/收费/新代理/新原文全文信用。B听核沿用，TTS再分发与词窗等旧总审项继续。首LF/12558B历史/日志追加保持，私有持续commit/push，Goal不可complete。
>
'''.encode('utf-8')
at=before.index(b'\n')+1;handoff.write_bytes(before[:at]+insert+before[at:]);assert handoff.read_bytes().endswith(history)
log=R/'research/implementation-log.md';old=(O/'before/research/implementation-log.md').read_bytes();assert log.read_bytes()==old
log.write_bytes(old+('''

## 2026-10-21：TinyStories模型/带读/Lab125正式接站与读者包

父b13b076d6be401a75f2d3acf00e54c0c0c8314ed。三正式页7/8/7节、12完整答案，新增参数/端点/重复计数三处原创数值互动；事实JSON与原Lab一致，七宽深/14发布配置核回。Pythia、1707/Lab121和三目录互链，正式269内容+7导航。原六份科学程序/输入/协议/提示/结果字节不改，只更新Lab README入口，不新增原文或Datawhale全文信用。

新增5测试合全站238通过；首build-v1目录错Lab121 ID而失败，修正后build-v2成功281.13秒，大chunk提示仍在。v1 20成员包保留；v2 21成员70076B，SHA e3cda9fccafa11f37ad2da42e7bb1264308956746beed55cdd79aefc9a9c4d8c，仅更3成员加1历史笔记。仓库外中文路径5成功CPU+1拒绝，Manifest/许可/科学原件核回，临时目录校界后清。三页5公式、276目录图、7资产SHA静态通过。

实际浏览器核7发布+1教学参数、21测量结果、12答案开合、1365/390/320、22px字号、收藏库、5000px书签重载/键盘回顶、搜索三页/小节锚点、6下载fetch与真实ZIP下载。80网络记录仅200/304，最终采集console0错误警告；旧Inter问题不因此视为全局解决。18代表图均实看，其中390侧栏动画截帧1张拒用重拍；17最终图不冒充全页全站审。包装标签getByLabel定位超时改测试角色定位，一次reload旧ref刷新快照，原失败保留，非页面功能修复。

来源reading/tinystories-formal-v1.md、接受记录tinystories-formal-acceptance-v1.json。专用浏览器关闭，预览5736创建UTC时间核回停止，4198无监听，无待poll。0模型构造/权重/分词/前向/训练/GPU/收费/依赖安装/代理；B完整听核沿用，Lab125六训练288生成仍仅设计。模型队列与首版剩余表更新，下一GLM一手接读并继续所有家族/教程/整书终审公开门槛。Goal active，私有持续备份；首LF/历史12558B/日志原前缀保留。
''').encode('utf-8'))
acceptance={'passed':True,'date':'2026-10-21','parent_commit':'b13b076d6be401a75f2d3acf00e54c0c0c8314ed','scope':'TinyStories three-page formal integration, CPU companion and bounded production-preview acceptance, not whole first edition',
 'formal_counts':{'course':180,'model':21,'paper':31,'lab':36,'resource':1,'navigation':7},
 'node_tests':238,'new_numeric_tests':5,'build_seconds':281.13,'retained_failed_build':'research/tinystories-formal-v1/build-v1.log',
 'build_warning':'chunks larger than 500kB; not resolved','current_package':read(O/'package-v2.json'),
 'package_check':read(O/'package-check-v2/report.json'),'static':read(O/'static-v1.json'),
 'browser_summary':'research/tinystories-formal-v1/browser-summary.json','screenshots_viewed':18,'accepted_viewports':17,
 'browser_requests':len(codes),'browser_http_errors':0,'model_calls':0,'training_updates':0,'gpu_runs':0,'new_full_primary_readings':0,'new_agents':0,
 'cleanup':cleanup,'historical_tail_bytes':12558,'historical_tail_sha256':sha(history),'implementation_log_original_prefix':True,
 'remaining':['GLM and other model-family coverage','Datawhale per-file scope reconciliation and remaining actual reading','whole-book coverage/editorial/source/licensing/resource/performance acceptance','public repository and GitHub Pages only after complete first-edition acceptance'],
 'goal_status':'active','required_repository_visibility':'PRIVATE'}
write(R/'research/tinystories-formal-acceptance-v1.json',acceptance)
print(json.dumps({'recorded':True,'formal_content':269,'navigation':7,'screenshots_viewed':18,'accepted_viewports':17,'requests':len(codes),'status_counts':{x:codes.count(x) for x in set(codes)},'goal':'active'}))
