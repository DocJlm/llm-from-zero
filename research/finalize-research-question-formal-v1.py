from pathlib import Path
import hashlib,json,re,socket,subprocess
ROOT=Path(__file__).resolve().parents[1]
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
def new(p,s):
    with (ROOT/p).open('xb') as f:f.write(s.encode('utf-8') if isinstance(s,str) else s)
def prepend(p,text):
    b=raw(p);at=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:at]+b'\n'+text.encode()+b[at:])
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip();assert parent=='c3376d70a27d223c0ad3c4927cd8e813c57a624e'
static=obj('research/research-question-formal-static-v1.json');assert static['passed']
assert '# tests 172' in raw('research/research-question-build-v1/tests.stdout').decode()
assert all(x['exit_code']==0 for x in obj('research/research-question-build-v1/report.json'))
for x in obj('research/research-question-build-v1/inputs.json'):assert sha(raw(x['path']))==x['sha256'],x['path']
browser='output/playwright/research1701-formal/'
phases=['init','widgets-v2','reading','search','navigation','downloads','surface','scroll-ends']
for phase in phases:assert obj(browser+phase+'.json')['passed'],phase
assert obj(browser+'widgets.json')['passed'] is False
assert all(not v for v in obj(browser+'scroll-ends.json')['diagnostics'].values())
html=raw('docs/.vitepress/dist/zh-cn/course/17-independent-research/formulating-research-questions.html').decode()
ids=re.findall(r'<section class="rq-lab"[^>]*aria-labelledby="([^"]+)"',html);assert ids==obj(browser+'init.json')['counts']['ids']
for a in obj('research/research-question-formal-v1/downloads.json'):
    assert sha(raw('docs/public'+a['site']))==a['sha256'];assert sha(raw('docs/.vitepress/dist'+a['site']))==a['sha256']
assert obj('research/research-question-package-v1/validation.json')['passed']
assert len(list((ROOT/browser).glob('*.png')))==16
with socket.socket() as s:assert s.connect_ex(('127.0.0.1',4190))!=0
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
old='docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md'
assert raw(old).replace(b'  - course-formulating-research-questions\n',b'',1)==subprocess.check_output(['git','show','HEAD:'+old],cwd=ROOT)
srcdir=ROOT/'research/research-question-formal-v1/final-source';srcdir.mkdir(exist_ok=False)
for p in ['docs/.vitepress/theme/components/ResearchQuestionLab.vue','docs/.vitepress/theme/utils/research-question.mjs','docs/.vitepress/theme/data/research-question-examples.json','tests/research-question.test.mjs']:(srcdir/Path(p).name).write_bytes(raw(p))
p=ROOT/'README.md';b=p.read_bytes();assert b.count('246 篇内容页'.encode())==1;p.write_bytes(b.replace('246 篇内容页'.encode(),'248 篇内容页'.encode()))
prefix='''> **最新续作定位（1701与Lab115已正式接入）**：2026-10-19，Goal active，父c3376d70。新ResearchQuestionLab两模式显示逐题/父材料权重及Q6超时/未运行/完成两种结局，50cbd0九项Node与四次Python纯函数对照通过。正式1701为28155B/SHA55ffcf66e951ad17db58872ae5647c3013e6b10602f4fd11a8e4c311762caa3b，八节34小节、25公式6显示、六题解、2来源、2互动；Lab115七节。正文除互动/related/状态外与前轮一致，正式目录248内容+7导航。
>
> **实际验收**：7e893a严格静态与链接通过；bffbd1全站172测试及约223秒生产build成功，大chunk提示保留。439ca4原ZIP九成员身份与仓库外新目录一次隔离Python命令通过；f81398浏览器下载三件SHA一致。5efd33 SSR/公式/两组件，846eff权重四状态/独立复位/键盘操作，797a6e六答案/字号/收藏与6000位置重开/1618往返，55569e标题正文搜索锚点，a9c537目录/手机菜单/命令滚动，e41759两组件390px/暗色320px/JSON和公式键盘滚动，c12271表格右端与暗色结果均过。16图实看，最终0错误0警告。
>
> **原失败保留**：135253准备脚本遇到旧1618混合换行，v2按目标related行换行续做，无重写旧正文；cf2367测试getByLabel精确文本含嵌套option导致等待，c888be核浏览器组合框可访问名称正确，v2改为getByRole后通过，没有为此改产品。原脚本、诊断与输出不覆盖。见research-question-formal-v1.md及formal-acceptance-v1.json。
>
> **直接继续1702**：按research/curriculum-independent-research.md进入“从一篇论文追到它真正提供的证据”，先复用已读原文建立主张—方法—图表—实现版本的可回查例子，再按采用需要接读新来源。1701正式化与Lab115旧矩阵不再列为待首次做。1703—1710、三综合项目、家族、原文正式带读、Datawhale逐篇与全书验收/完整公开保持；B原听核问题pending、不重复问，TTS再分发审计待。
>
> **运行与同步**：预览2526已Ctrl+C结束ee124d，浏览器d1a6a9关闭，1f984f核4190端口关。无待poll、新模型/权重/GPU/代理/依赖安装/云费用/公开站。新包运行只是作者计数，真实模型研究卡仍design_only。上轮本轮progress，持续私有commit/push；HANDOFF按首个LF加前缀，历史后缀12558B固定，课程前缀、日志追加。
>

'''
prepend('HANDOFF.md',prefix)
prepend('research/curriculum-independent-research.md','''> **1701正式接入进展**：2026-10-19，父c3376d70。1701八节/六题/两互动及Lab115七节和下载包已接入，172全站测试、生产build和必要浏览器检查通过，正式248+7；有限范围见reading/research-question-formal-v1.md。直接进入1702文献证据链，以下其余单元仍是待制作设计，不把本批当整编完成。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
new('research/reading/research-question-intake-v2.md','''# 1701正式接入后的接续位置

2026-10-19，父c3376d70。1701与Lab115正式页、两互动、前后章/目录/下载、生产build和本批浏览器验收已完成；不要继续重复这一章的旧矩阵。正式课程八节34小节、25公式6显示、六答案，两个新组件标题使浏览器h3为36。站点248内容+7导航。

来源正文未新增。两互动采用Lab115冻结作者题表，四次Python纯函数对照与九项新Node测试，全站共172项通过。仓库外ZIP一次实际命令只核打包可用，无模型。真实研究卡仍design_only/actual_results=null。原计数代码、输入和首次结果不改。

本批浏览器查正文与标题搜索、实际锚点、两互动四状态/权重/来源展开、复位互不影响、键盘选择、六解答、收藏/6000位置刷新/阅读列表/设置、1618往返、实验目录/手机菜单、实际下载SHA、390px无页面横溢、320px暗色对比9.8及本地表格/JSON/公式滚动。16截图实际看过，表格用键盘可达最右权重列。工具报告和源身份见research/research-question-formal-acceptance-v1.json。

首次准备脚本的混合换行假设失败、getByLabel整标签文本与可访问名称区别导致的测试等待均保留；恢复从实际失败点继续，没有伪造重跑成功或因此改正文。生产构建保留大chunk提示，浏览器诊断空。预览2526和浏览器关闭，4190已关；无待poll句柄。

下一步直接按curriculum-independent-research进入1702：用已读论文演示如何区分主张、支持条件、图表分母、附录/实现/版本，建立可回查文献对照，不仅给搜索列表。1703—1710、完整训练/适配/助手三项目、模型家族、原文正式栏目、Datawhale真实逐篇通读、全书技术和时效审校、完整公开与线上验收仍在Goal内。

B原音频听核问题仍pending、不重复问，公开前系统TTS产物再分发审计待。当前无授权扩展新独立代理，不默认实际大权重/GPU/付费运行。继续每批私有同步；首版验收前不公开站点。
''')
notes='''
## 本批实际收尾

bffbd1生产构建成功（222.63秒）与172全站测试通过；构建的大chunk提示原样保留。5efd33实际25公式、两组件ID和六答案，SSR v-0/v-1与HTML一致。cf2367第一次getByLabel exact定位失败，c888be可访问性快照明确combobox名称为平均对象/Q6状态，原label文本则包含option；改检查器为getByRole，846eff八组互动/来源/复位/键盘检查通过，无产品改动。

797a6e六题展开/字号22px/收藏/6000像素阅读位置刷新/阅读列表/回顶/1618往返，55569e标题及正文唯一锚点搜索和目录，a9c537实验/手机目录及长命令键盘横滚，f81398三下载SHA均过。e41759两组件390px无页面溢出、320px结果和按钮对比9.80、表格/JSON/公式键盘滚动；c12271进一步按方向键滚到表格最右端304/304，权重末列可见。16截图全部实际查看，正常。最终诊断0错误0警告，无失败请求或HTTP错误。

d1a6a9关闭浏览器，ee124d主动Ctrl+C停止本批2526预览；1f984f核4190关闭。没有新模型执行、GPU、云费用、代理或公开站。正式接入仅本章范围，Goal active。进入1702，不再把1701或Lab115列成待首次完成。
'''
with (ROOT/'research/reading/research-question-formal-v1.md').open('ab') as f:f.write(notes.encode())
log='''
## 2026-10-19 — 1701权重/状态互动、正式章与Lab115站点接入

父c3376d70，上轮本轮progress。新ResearchQuestionLab/有理数工具/冻结作者输入，50cbd0四Python纯函数对照和9 Node检查通过；无旧Lab矩阵重跑。按setup顶层useId处理SSR/label，Context7只读Vue官方useId与可访问性片段，不计论文/Datawhale。正式1701两互动插入外正文保持；新Lab115七节5481ba完整读回。7e893a25严格公式/六答案/链接通过，目录248+7。

135253准备脚本在旧1618 related混合换行失败，保留v1/失败json；v2从断点按该行换行继续，旧正文不改。下载ZIP9成员保许可，439ca4仓库外一次实际隔离Python作者计数通过，f81398浏览器三文件SHA一致。bffbd1全站172测试和222.63秒生产构建成功，原大chunk提示保留。

5efd33生产SSR/25公式/两组件通过。cf2367 getByLabel exact含嵌套option匹配失败，c888be核浏览器可访问组合框名称正确，846eff改检查器getByRole后8组通过，不改产品。797a6e六答案/字号/收藏/6000位置重开/阅读列表/回顶/1618互链，55569e正文与标题搜索/锚点/目录，a9c537实验与手机菜单/长命令滚动均过。e41759两组件390px/暗色320px对比9.8/表格JSON公式键盘，c12271表格末列304/304右端实达；16图实看，最终控制台/网络全空。d1a6a9关浏览器、ee124d主动停2526预览，1f984f4190关闭。

本批无模型/权重/GPU/云费用/依赖安装/新代理/公开部署，研究卡仍design_only；原B听核问题pending、不重复问，TTS再分发审计待。下一步1702文献证据链与之后全书范围，Goal active。原repo仍PRIVATE，持续私有commit/push，首版验收前不公开；历史12558B后缀固定，课程前缀、日志追加。
'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode())
files=set()
for args in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:files.update(p for p in subprocess.check_output(args,cwd=ROOT).decode().split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'accepted_scope':'1701 and Lab115 local formal integration, two teaching widgets, download packaging and bounded production-site checks; not entire book acceptance','goal_status':'active','previous_turn':'progress','current_turn':'progress','formal_content':248,'navigation':7,'static':static,'new_node_tests':9,'all_node_tests':172,'python_pure_oracles':4,'new_reader_zip_cli':1,'old_lab_matrix_rerun':False,'browser_passed_phases':phases,'ssr_ids':ids,'screenshots_viewed':16,'preserved_failures':['research/research-question-formal-v1/preparation-first-failure.json',browser+'widgets.json'],'actual_models':False,'preview_port_closed':4190,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),'pending':['1702 and remaining independent-research units/projects','model families and formal original-source readings','Datawhale actual full reading and whole-book acceptance/publication','existing B audio listening reply and TTS redistribution audit'],'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
new('research/research-question-formal-acceptance-v1.json',json.dumps(receipt,ensure_ascii=False,indent=2)+'\n');print(json.dumps({'files':len(files),'goal':'active','content_pages':248,'screenshots_viewed':16,'all_node_tests':172}))
