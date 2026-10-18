"""Record a bounded chapter acceptance, preserving prior history and failed checks."""
from pathlib import Path
import hashlib,json,re,socket,subprocess
ROOT=Path(__file__).resolve().parents[1]
def read(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def record(p):b=read(p);return {'path':p,'bytes':len(b),'sha256':sha(b)}
def obj(p):return json.loads(read(p))
def new(p,text):
    with (ROOT/p).open('xb') as f:f.write(text.encode('utf-8'))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip();assert parent=='9541d056fe9401e03f87e812150e05812d6fa5c7'
static=obj('research/evidence-formal-static-v2.json');assert static['passed']
build=obj('research/evidence-formal-build-v1/report.json');assert all(x['exit_code']==0 for x in build)
assert '# tests 163' in read('research/evidence-formal-build-v1/tests.stdout').decode('utf-8')
for item in obj('research/evidence-formal-build-v1/inputs.json'):assert sha(read(item['path']))==item['sha256'],item['path']
browser='output/playwright/evidence1618-formal/'
accepted=['init','widgets','downloads-v2','reading-followup','search','navigation','surface','final-state','visual-followup','visual-natural']
for phase in accepted:assert obj(browser+phase+'.json')['passed'],phase
reading=obj(browser+'reading.json');assert len(reading['checks'])==2 and reading['checks'][1]['favoritePersists']
html=read('docs/.vitepress/dist/zh-cn/course/16-multimodal/multimodal-evidence-assistant.html').decode('utf-8')
ssr_ids=re.findall(r'<section class="en-lab"[^>]*aria-labelledby="([^"]+)"',html)
assert ssr_ids==obj(browser+'init.json')['counts']['ids']
assert 'id="_8-亲自留下一个能回看的笔记"' in html
for item in obj('research/evidence-formal-audit-v1/site-assets.json'):
    assert sha(read('docs/public'+item['site']))==item['sha256']
    assert sha(read('docs/.vitepress/dist'+item['site']))==item['sha256']
for old in ['research/reading/multimodal-evidence-course-candidate.md','research/reading/multimodal-evidence-intake-design-v1.md','labs/114-multimodal-evidence/MODEL_EXPERIMENT_DESIGN_V1.md']:
    assert read(old)==subprocess.check_output(['git','show','HEAD:'+old],cwd=ROOT)
with socket.socket() as s:assert s.connect_ex(('127.0.0.1',4189))!=0,'preview still listening'

intro='''> **最新续作定位（1618与Lab114已正式接入并完成本批站点检查）**：2026-10-19，Goal active，父9541d056。完整读回八节94小节后修正ASR来源、准备层/模型层状态、prepared对象和保存重试边界。正式1618为90422B/SHA18a5f4d1715f7b75871ebffda2c66e557ae82efc938bbd7170b818bc0727fdb0，102公式36显示11来源六交互；Lab114七节。目录现246内容+7导航，不再把正式化列为待首次制作。
>
> **实际本批证据**：e358e7静态v2通过；ff1c0d全站163测试和生产build成功（build约248秒，保留大chunk警告）。10下载字节经浏览器SHA核对，六交互/搜索正文锚点/收藏与重开书签/前后章/实验目录/移动菜单/设置/公式和命令键盘滚动均通过。390px六组件无横溢；320px暗色对比9以上；最终两轮控制台0错误0警告。15截图实看，其中一张取图异常不作视觉通过，后续直接打开、主题窗口往返与自然动画结束三图正常。详见assistant-formal-audit-v1和evidence-assistant-formal-acceptance-v1.json。
>
> **下载与设计**：docs/public/labs/114-evidence映射原四A图、两B图、安装ZIP/文本、新版本练习ZIP与D修订2。练习ZIP保留已验证脚本与两原图布局；无TTS/字体/引擎/权重。原设计v1不改，v2校正原图未给单位及已完成ASR/素材/应用状态。首次静态顺序假设、下载引用计数、顶部无进度按钮等待和异常截图均保留，不把重验覆盖旧结果。
>
> **直接继续总方案**：从第16编整体收束审查与第17编已批准范围进入后续主线；对照全书方案安排家族、原文与Datawhale阅读缺口，不重复1618旧模型/安装矩阵。B音频原异步听核问题仍pending，不重复问；公开前TTS再分发审计待。完整模型运行非默认任务，继续保留CPU至多GPU完整设计，不产生云GPU费用。整书与公开验收范围不缩。
>
> **运行与同步**：两个预览35696/68992均Ctrl+C结束、浏览器82a18b关闭、4189端口已关；无待poll/新代理/权重推理/公开部署。上轮本轮progress，持续私有commit/push。HANDOFF历史后缀12558B固定、课程仅加前缀、日志追加；旧1607不带assistant文件保持。
>

'''
marker='下方保留历史迁移记录。'.encode('utf-8')
h=read('HANDOFF.md');tail=h.split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
for p in ['HANDOFF.md','research/curriculum-multimodal.md']:
    original=read(p);nl=b'\r\n' if b'\r\n' in original else b'\n';first,rest=original.split(nl,1)
    (ROOT/p).write_bytes(first+nl+nl+intro.replace('\n',nl.decode()).encode()+rest)
assert read('HANDOFF.md').split(marker,1)[1]==tail
new('research/reading/multimodal-evidence-assistant-intake-v10.md','''# 1618接续：正式接入已核，回到全书后续范围

2026-10-19，父9541d056，Goal active。本批完整逐段审校1618、正式课程/Lab114、资源下载与站点验收已完成，证据见assistant-formal-audit-v1及research/evidence-assistant-formal-acceptance-v1.json。不要重复列成待首次制作。

正式课程8节94小节102公式（36显示）、11来源、6机制；实验七节，catalog246+7。全站163测试通过、生产构建通过，浏览器验证正文/标题搜索、六机制、书签/收藏/设置、前后章、目录、触屏布局/键盘滚动与10件下载SHA。旧失败保留：静态顺序、引用数量及顶部控件前提属于检查器假设；最后瞬态异常截图不作通过证据，复开和自然稳定画面已实际查看。没有改主题或Lab114运行程序。

接下来先对照已批准总方案梳理第16编收束与第17编工作，随后推进家族专题、论文/博客带读和Datawhale逐篇阅读缺口及全书验收。不要把已经下载或索引的资料升级为通读；本轮无新论文/Datawhale信用。已有CPU至多GPU完整设计不默认执行大权重、GPU或云服务。

B原听核问题仍pending，已有两段WAV身份不改，不重复提问；获得真实答复后才记录范围。公开前TTS产物再分发审计仍待。本批网站下载不包含这些语音。第17编、家族、原文、Datawhale、整书审校及完整首版公开全部仍在Goal内。

预览与浏览器均关闭、4189无监听，无待poll句柄。持续私有提交并push原仓库；未公开Pages。HANDOFF marker后12558B固定，curriculum只加前缀，implementation-log只追加，旧1607不带assistant文件不改。
''')
log='''
## 2026-10-19 — 1618全章审校、正式课程/Lab114与生产站验收

父9541d056，上轮本轮progress。十段完整读回审前89962B候选，前后快照和10处修改在research/evidence-formal-audit-v1。核packet_v4/workspace_asr_v1和固定Whisper指定源码段，不新增整库/论文/Datawhale通读。两A原图实看，A01无单位修正入D设计v2；v1和旧1607保持。新正式1618/Lab114/前后链/目录/公共资源映射，catalog246+7。e358e7严格102公式36显示/11来源/六组件通过；163全站测试与约248秒生产build成功ff1c0d，大chunk提示保留。

53a30f生产SSR六ID/四图/公式，15975f六机制实操；0567b8下载10件SHA一致，阅读字体/20000位置重开和收藏通过，顶部后找进度按钮导致旧脚本超时，2bd3c2补查列表/进度/前后章通过。358933正文唯一搜索锚点与目录，1b8f70实验/手机菜单/长命令键盘滚动，3e1466六组件390px与暗色320px/公式滚动通过。首次下载检查预期10可见引用但实际9个、10文件均有效，v2仅修检查器。所有原输出保留。

710c96末态数据通过但截图大片空白错位，视觉明确不接受。重新启动68992与浏览器，5c38f5新打开及主题/窗口/锚点往返几何正常；1689ab自然结束动画后截图正常。15图均看，其中异常图不作通过；没有改网站源代码或归因某个未证实的渲染原因。82a18b关浏览器，ee82c0 Ctrl+C停第二预览；第一预览493c56已停，端口4189关闭。最终浏览器无错误/警告。

本批A/C旧矩阵、安装与完整模型不重跑；完整VLM/ASR权重推理、GPU、云费用、新代理均无。B原听核问题仍pending、不重复问，TTS公开再分发审计待。下一步第16编收束/第17编与全书家族/原文/Datawhale缺口，Goal active。e043ff确认PRIVATE，继续私有同步，整书完成前不公开站。历史12558B后缀核一致，课程前缀、日志追加。
'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
append='''
## 本批收尾结果

ff1c0d全站163测试通过、生产build成功；大于500kB的chunk提示保留，不把构建说成零警告。浏览器报告覆盖六机制、10件下载SHA、标题/正文搜索与实际锚点、收藏/20000位置重开书签、阅读列表/设置、前后章/实验目录、手机菜单、长命令/公式键盘滚动，390px六组件无横溢，320px暗色格子9.18/按钮9.59对比度。

首次downloads脚本误把10个可下载文件当成10个主文直接引用，实际9引用、10文件均通过；v2只修数量预期。reading首次已通过字号/收藏/重开书签，后来点顶部收藏按钮使页面滚至顶部，进度按钮不显示而等待超时；reading-followup显式向下滚动后核回顶及列表往返。源代码未因这两项改变。

末态final-state.json的几何与HTTP检查通过，但lab-desktop-settled.png视觉出现大块空白错位，不能按JSON将这张图算作通过。随后重新打开服务/浏览器，直接加载和主题/窗口/路由往返另取两图；再等自然动画结束、不使用截图动画快进，第三图正常。15张截图均实际查看，14张可用于相应画面、1张异常保留。此有限复查未重现持续缺陷，不把原因断言为某个未经证明的浏览器或站点问题。最终两轮控制台0错误0警告，服务及浏览器关闭，4189端口关闭。
'''
with (ROOT/'research/reading/multimodal-evidence-assistant-formal-audit-v1.md').open('ab') as f:f.write(append.encode('utf-8'))
changed=subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).decode('utf-8').split('\0')
untracked=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).decode('utf-8').split('\0')
paths=sorted(set(p for p in changed+untracked if p))
assert all(not p.startswith(('.references/','node_modules/','.venv','labs/114-multimodal-evidence/local-data/')) for p in paths)
receipt={'accepted_scope':'1618 author full chapter audit, formal course/Lab114 integration and local production-site checks; not whole-book acceptance','goal_status':'active','parent':parent,'site_content':246,'site_navigation':7,'node_tests':163,'strict_math':102,'display_math':36,'sources':11,'ssr_ids':ssr_ids,'browser_passed_phases':accepted,'reading_partial_passed_checks':reading['checks'],'screenshots_viewed':15,'excluded_visual_evidence':['lab-desktop-settled.png'],'preserved_failures':['static-first-failure.json','downloads.json','reading.json','lab-desktop-settled.png'],'full_model_inference':False,'new_independent_review':False,'pending':['B audio original user listening reply','TTS redistribution audit','approved later book scope and final public acceptance'],'history_tail_bytes':12558,'history_tail_sha256':sha(tail),'preview_port_closed':4189,'files':[record(p) for p in paths]}
new('research/evidence-assistant-formal-acceptance-v1.json',json.dumps(receipt,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'files':len(paths),'scope':receipt['accepted_scope'],'port_closed':4189,'goal':'active'},ensure_ascii=False))
