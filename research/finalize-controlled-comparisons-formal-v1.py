from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/controlled-comparisons-formal-acceptance-v1.json'
NOTE=ROOT/'research/reading/controlled-comparisons-formal-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='dde036061ef3f85afefe57f913e65608d9653556'
static=obj('research/controlled-comparisons-formal-static-v1.json')
assert static['passed'] and static['site_content']==254
for item in static['checked']+[static['candidate']]:assert sha(raw(item['path']))==item['sha256']
assert b'# pass 197' in raw('research/controlled-comparisons-build-v1/tests.stdout')
build=obj('research/controlled-comparisons-build-v1/report.json')
assert len(build)==2 and all(x['exit_code']==0 for x in build)
for item in obj('research/controlled-comparisons-build-v1/inputs.json'):assert sha(raw(item['path']))==item['sha256']
reports=['init','widgets-accepted','reading','search','navigation','downloads','surface','finish']
for name in reports:assert obj(f'output/playwright/comparisons1704-formal/{name}.json')['passed']
surface=obj('output/playwright/comparisons1704-formal/surface.json')
accepted=obj('output/playwright/comparisons1704-formal/widgets-accepted.json')
assert obj(accepted['original_report']['path'])['passed'] is False
for evidence in [accepted['original_report'],accepted['font_evidence']]:assert sha(raw(evidence['path']))==evidence['sha256']
finish=obj('output/playwright/comparisons1704-formal/finish.json')
diagnostics=finish['diagnostics']
assert all(not diagnostics[k] for k in ['errors','failedRequests','badResponses'])
assert all(m==accepted['retained_warning'] for m in diagnostics['console'])
warning_count=len(diagnostics['console'])
assert finish['fonts']['status']=='loaded' and finish['fonts']['latinReady']
package=obj('research/controlled-comparisons-package-v1/validation.json')
assert package['passed'] and package['members']==10 and package['old_result_unchanged']
for item in obj('research/controlled-comparisons-formal-v1/downloads.json'):assert sha(raw('docs/public'+item['site']))==item['sha256']
runtime=obj('research/controlled-comparisons-formal-v1/runtime-closed.json')
assert runtime['browser_closed'] and runtime['preview_4193_closed'] and not runtime['pending_handles']
review=obj('labs/114-multimodal-evidence/material-b-v1/material-review-v2.json')
assert review['user_reply_verbatim']=='已完整试听，与脚本一致且清楚' and review['assistant_listened'] is False
shots=sorted((ROOT/'output/playwright/comparisons1704-formal').glob('*.png'));assert len(shots)==17
for p in ['docs/.vitepress/theme/components/ControlledComparisonLab.vue','docs/.vitepress/theme/utils/controlled-comparisons.mjs','docs/.vitepress/theme/data/controlled-comparisons-examples.json','tests/controlled-comparisons.test.mjs']:
    out=ROOT/'research/controlled-comparisons-formal-v1/final-source'/Path(p).name
    out.parent.mkdir(exist_ok=True)
    with out.open('xb') as f:f.write(raw(p))
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note=f'''# 1704与Lab118：正式接入和保存记录交互

2026-10-20，父{parent}，Goal active。上一轮和本轮均为progress；本记录只确认本章正式接入及指定检查，不是全书验收。

## 正文、实验与保存记录

正式课程`docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md`为36216B，SHA `261b1ec65e55c084f1d7670d4c8926d30ae7b28fcb889c7afd311c248ba81434`。八节33个正文小节、30公式（7显示）、六题完整答案、五来源及两互动。组件另外生成两个h3，浏览器合计35个h3。

正式实验页`docs/zh-cn/labs/controlled-comparisons.md`为8884B，SHA `c8f9de58771aa59d1db606b037b70beae73d217ba9149670a3c8e5467a1eb808`，七节、一段完整运行命令、三来源。8dcc2d完整读回，从输入身份、手算、运行与结果、状态取数、错误副本、真实设计到交付。未把学习模板中的null与未执行对照补成假结果。

dfea25接入正式页、主题与目录。076eed严格静态核正文：除两组件标签、实验related和制作状态外，与上一轮作者复读稿一致；初始候选冻结在formal-v1/candidate-before.md。1703、1405、1411各加一条相关入口，正式目录现254内容+7导航。来源全文范围没有因此增加。

bb7543复制原报告的两种权重与四条RNG路径，保留fixture、执行脚本、研究设计、原报告的身份。四格模式可切换题/父材料权重与A/B方向，显示四均值、条件差、平均作用、I、整体增益和两次删除下降之和；逐题表保留Q6与权重。随机模式可切换共享/分开状态及前段2/3次，完整显示先取和后段值、参考路径与作用边界。没有浏览器随机数生成，也没有模型执行。

七项针对性Node检查通过：保存数值与原件SHA、两种权重下A/B取值、两种状态组织各两路径、独立副本和非法选择。完整套件197项通过；这些是UI数据/逻辑检查，不替真实研究做科学有效性判定。

## 下载包与生产构建

ZIP14731B，SHA `c12277fdb4dcbb9554a55393654521c3045bbbeb3fcc4ed77cb8b469541319c9`，十成员：两许可文件、Lab README/作者表/设计/执行器/检查/参考报告及START/SOURCES。上游、依赖、虚拟环境和权重未打包，完整研究日志仍在仓库。独立下载另提供作者表、设计JSON和SHA256SUMS文本。

062eea在仓库外新目录按ZIP实际字节解压，核全部成员并用现有Python的-I隔离模式运行一次CLI。两种权重、四取数路径与来源身份匹配原报告，新的环境记录保留；原参考文件未改，验证目录保留在validation.json所记位置。本次新增证据是读者包的标准库执行，不是重跑模型或旧Lab合同矩阵。

生产构建成功{build[-1]['seconds']:.2f}秒；已有大chunk提示如实保留。源文件与build/inputs.json一致，未跳过死链检查。完整测试输出、构建stdout/stderr与耗时均保留，耗时不称模型性能指标。

## 浏览器与截图

专用Playwright CLI会话comparisons1704formal，本地生产预览4193。各报告在output/playwright/comparisons1704-formal：

| 报告 | 覆盖 |
| --- | --- |
| init | 八节/35h3/30公式、无KaTeX错误、六答案、唯一组件标题ID和导航 |
| widgets / widgets-accepted | 四种权重×观察因素组合、四格精确值与Q6、四RNG状态及完整小数、参考路径、独立复位、键盘激活与焦点；原结果因字体预加载提示判false，数值与操作断言均已完成，接受范围另记 |
| reading | 六答案开合、手机22px字号、收藏重开、6000位置书签恢复、阅读库往返、键盘回顶、1703前后/相关往返 |
| search | 标题检索、正文“事后打乱CSV行”定位4.4锚点、课程目录筛选 |
| navigation | Lab七节/一命令、手机目录自动关闭、命令键盘横滚、实验目录筛选及课程回链 |
| downloads | 四个带正确base的链接，实际HTTP200、字节和SHA逐项一致 |
| surface | 390px两组件及结果，320px暗色下全部四格/RNG选择的内部边界、完整小数、表格键盘末列、JSON/公式局部滚动和结果对比度 |

17张截图逐张实际查看：桌面课程、父材料比较、随机共享/分开/完整值、手机阅读设置、搜索、桌面/手机Lab与命令、390px两组件与随机值、320暗色两组件/表格末列/公式。没有JS错误、失败请求或坏响应；内部scrollWidth也纳入检查，不能只凭整页没横溢就声称组件内容可读。本批没有发现上一章那种矩阵被裁切问题。

原widgets报告18801a在八种选择与键盘复位断言均完成后，因为一条Inter字体预加载时机提示返回passed=false，原报告没有覆盖。bbd6a1记录Inter对应字体已loaded、页面family正确、preload的as/crossorigin正确、请求无失败；截图文字完整。814263将这个具体消息单独分类，保留未改判的原结果及证据SHA；后续只允许完全相同的warning，其他警告/错误继续失败，未修改产品或屏蔽浏览器日志。18e585最终快照中此提示累计{warning_count}条，document.fonts已loaded且Latin检查为true，不能写成零警告。全站发布前性能审校继续复查预加载使用时机，本批不推断已找到其全部触发原因。

检查范围限于本地所列视口与操作，不代表所有设备、公网性能或整书审校。浏览器和4193预览均已结束，所有命令终止，无本批待poll，退出凭据见runtime-closed.json。

## 直接继续1705

按curriculum-independent-research.md进入“实验没成功时，怎样知道学到了什么”：区分执行失败、方法无收益、测量无辨别力与条件不适用，保留失败和计划偏离，再决定下一次投入。1704正式接入不再列为待首次做，旧Lab118矩阵不重复充数。

1705—1710、三个综合项目、家族专题、论文/博客正式带读、Datawhale逐篇、全书最终验收及完整公开范围保持。两段B完整音频已获用户听核，不重复问；短窗/词时间与TTS公开再分发仍分别核。本轮无新上游全文信用、依赖安装、新代理、模型/训练/权重/GPU/云费用或公开部署。持续私有commit/push，Goal active。
'''
NOTE.write_bytes(note.encode('utf-8'))
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1704与Lab118正式接入）**：2026-10-20，Goal active，父dde03606。1704八节33正文小节/30公式7显示/六题五来源与两项保存记录互动；Lab118七节一命令及10成员原创包已接入，正式254内容+7导航。课程36216B/SHA 261b1ec65e55c084f1d7670d4c8926d30ae7b28fcb889c7afd311c248ba81434，076eed核正文除互动/related/状态与旧审读稿一致。详见reading/controlled-comparisons-formal-v1.md及formal-acceptance-v1.json。
>
> **实际验证**：bb7543七Node检查，完整197测试通过；生产build成功{build[-1]['seconds']:.2f}秒、已有大chunk提示保留。062eea仓库外新目录一次隔离标准库CLI与十成员字节通过，原报告未改。四格权重/A-B、四取数路径、完整小数与参考、独立复位、六答案/阅读设置/书签/搜索锚点/导航/手机/键盘/四下载均过；17截图实际查看，无JS错误/失败请求/坏响应。真实模型研究仍未执行。
>
> **字体提示保留**：18801a原widgets因Inter预加载提示返回false，八选择与操作断言本身均过。bbd6a1确认字体loaded和正确资源属性，814263仅单独接受该确切提示，原报告/未改脚本保留，未改产品。18e585最终累计{warning_count}条同类warning、字体检查true；不能写零警告，全站发布前性能审校再核预加载时机。
>
> **直接下一步1705**：失败不只一种，按curriculum-independent-research.md设计执行失败/无收益/测量无辨别力/条件不适用的判断与保留证据。不要重做1704或旧Lab118矩阵。1705—1710/三项目/家族/原文/Datawhale/全书最终验收及完整公开保持。
>
> **边界与运行**：本轮无新全文阅读信用、依赖安装、新代理、模型训练/权重/GPU/性能费用/公开站。B两段完整音频用户听核已确认不重复问，短窗/词时间与TTS再分发另核。专用浏览器与预览4193已关，所有命令终止，无待poll。上一轮本轮progress，持续私有同步；首LF前缀/历史12558B保持，课程前缀与日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md','''> **1704正式接入进展**：2026-10-20，父dde03606。1704八节/六题/两互动与Lab118七节及10成员原创包完成本批检查；197测试、生产构建、仓库外独立包CLI及浏览器/手机/下载通过，17图实看，正式254+7。见reading/controlled-comparisons-formal-v1.md，直接1705失败解释与下一步投入；其余整书范围不缩。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
log=f'''\n## 2026-10-20 — 1704/Lab118正式化与保存记录交互\n\n父dde03606，上一轮progress、本轮progress。4aa2f9核干净树/HEAD/断点，bb7543复制已有结果并通过七Node检查；四格切换题/父材料与A/B、RNG切换共享/分开及2/3次，独立实例、原分数与完整小数身份保持。dfea25接正式课程/实验、十成员ZIP与主题、1703/1405/1411related、目录/计数；076eed严格静态核正文仅互动/related/状态变化，正式254+7。8dcc2d完整读实验七节，无新原文通读信用。\n\n062eea核十包成员字节并在仓库外新目录-I模式一次CLI，精确值、四真实标准库路径与身份匹配旧报告，旧报告不变。197全站测试通过，生产构建成功{build[-1]['seconds']:.2f}秒，大chunk提示保留。浏览器init/widgets/reading/search/navigation/downloads/surface核公式/六答案/八交互选择、收藏与6000书签/22px设置/1703往返、正文4.4锚点、目录/命令、390与320暗色内部边界/完整小数/表格末列/JSON和公式键盘滚动，四下载HTTP字节SHA一致。17图逐张实际看，无JS错误/失败请求/坏响应。18801a原widgets只因字体preload提示判false；bbd6a1确认字体loaded/资源属性，814263单独分类确切提示并保留原结果和脚本，未改产品；18e585最终累计{warning_count}条同类warning而非零，全站性能审校再核时机。浏览器820884关闭，预览24afaf Ctrl+C后y于2d8f79退出，4193已关，无本批待poll，凭据runtime-closed.json。\n\n直接1705失败类型与下一次投入，不重做本批正式化或旧Lab合同矩阵。真实研究模板及科学对照仍未执行，不把作者表或RNG演示称模型成绩。无依赖/新代理/权重/训练/GPU/云费/公开站；B完整两段已用户听核不重复问，短窗/词时间/TTS再分发另核。其余整书与最终公开范围不缩，Goal active、持续私有commit/push。HANDOFF历史12558B、课程前缀、日志追加，旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT);assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'scope':'formal1704/Lab118 and bounded site acceptance; not whole-book acceptance',
    'previous_turn':'progress','current_turn':'progress','goal_status':'active','formal':static['checked'],'candidate':static['candidate'],
    'formal_content':254,'navigation':7,'tests':197,'build':'research/controlled-comparisons-build-v1/report.json',
    'browser_reports':[f'output/playwright/comparisons1704-formal/{n}.json' for n in reports],
    'screenshots_viewed':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())} for p in shots],
    'package_validation':'research/controlled-comparisons-package-v1/validation.json',
    'retained_failure':'output/playwright/comparisons1704-formal/widgets.json',
    'font_preload_observation':{'count':warning_count,'exact_warning':accepted['retained_warning'],'font_loaded':True,'followup':'whole-site prepublication performance audit'},
    'model_execution':False,'new_primary_reading':False,'runtime':runtime,
    'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'pending':['1705 and all remaining approved book scope','font preload timing at whole-site performance audit','B short-window/word alignment if adopted','TTS redistribution final audit'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'content':254,'tests':197,'screenshots_viewed':len(shots),'goal':'active'}))
