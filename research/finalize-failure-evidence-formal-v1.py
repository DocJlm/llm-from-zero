from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/failure-evidence-formal-acceptance-v1.json'
NOTE=ROOT/'research/reading/failure-evidence-formal-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='fa48ad90c87d98a9c5f1427f522c88dafd95ba2c'
static=obj('research/failure-evidence-formal-static-v1.json')
assert static['passed'] and static['site_content']==256
for item in static['checked']+[static['candidate']]:assert sha(raw(item['path']))==item['sha256']
assert b'# pass 202' in raw('research/failure-evidence-build-v1/tests.stdout')
build=obj('research/failure-evidence-build-v1/report.json')
assert len(build)==2 and all(x['exit_code']==0 for x in build)
for item in obj('research/failure-evidence-build-v1/inputs.json'):assert sha(raw(item['path']))==item['sha256']
reports=['init','widgets','reading','search','navigation','downloads','surface','finish']
for name in reports:assert obj(f'output/playwright/failure1705-formal/{name}.json')['passed']
finish=obj('output/playwright/failure1705-formal/finish.json');diagnostics=finish['diagnostics']
assert all(not diagnostics[k] for k in ['errors','failedRequests','badResponses'])
expected=obj('output/playwright/failure1705-formal/diagnostic-policy.json')['exact_warning']
assert all(m['type']=='warning' and m['text']==expected for m in diagnostics['console'])
warning_count=len(diagnostics['console'])
assert finish['fonts']['status']=='loaded' and finish['fonts']['latinReady']
package=obj('research/failure-evidence-package-v1/validation.json')
assert package['passed'] and package['members']==11 and package['old_result_unchanged']
downloads=obj('research/failure-evidence-formal-v1/downloads.json')
for item in downloads:assert sha(raw('docs/public'+item['site']))==item['sha256']
runtime=obj('research/failure-evidence-formal-v1/runtime-closed.json')
assert runtime['browser_closed'] and runtime['preview_4194_closed'] and not runtime['pending_handles']
visual=obj('research/failure-evidence-formal-v1/visual-review.json')
shots=sorted((ROOT/'output/playwright/failure1705-formal').glob('*.png'))
assert set(x['path'] for x in visual['images'])==set(p.relative_to(ROOT).as_posix() for p in shots)
assert visual['all_images_actually_viewed'] and all(sha(raw(x['path']))==x['sha256'] for x in visual['images'])
review=obj('labs/114-multimodal-evidence/material-b-v1/material-review-v2.json')
assert review['user_reply_verbatim']=='已完整试听，与脚本一致且清楚' and review['assistant_listened'] is False
for p in ['docs/.vitepress/theme/components/FailureEvidenceLab.vue','docs/.vitepress/theme/utils/failure-evidence.mjs','docs/.vitepress/theme/data/failure-evidence-examples.json','tests/failure-evidence.test.mjs']:
    out=ROOT/'research/failure-evidence-formal-v1/final-source'/Path(p).name
    out.parent.mkdir(exist_ok=True)
    with out.open('xb') as f:f.write(raw(p))
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
course,lab=static['checked']
note=f'''# 1705与Lab119：正式接入和失败证据互动

2026-10-20，父{parent}，Goal active。上一轮和本轮都是progress；这里是本章和指定站点功能的有限验收，不是全书验收。

## 内容与身份

正式课程`{course['path']}`：{course['bytes']}B，SHA `{course['sha256']}`，八节34正文小节、27公式（4显示）、六题完整答案、四来源、两互动。浏览器另外生成两组件h3，共36个。严格静态检查核正文除组件标签、实验related和制作状态外，与上一轮完整作者复读稿一致；原候选保存在formal-v1/candidate-before.md。本轮不新增原文全文阅读信用。

正式Lab页`{lab['path']}`：{lab['bytes']}B，SHA `{lab['sha256']}`，七节、一条完整执行命令、三来源。f323ea完整读回实验页和原笔记模板：材料身份、历史观察、手算区间、运行与原件、五情形、分支检查、有限结论均有实际解释，未填假结果。1704和1405各增一条related，课程与实验目录更新，正式256内容+7导航。

8f3562从原Lab119索引、作者输入、执行器和原报告复制UI数据并核六历史原件身份，没有重跑旧PPO/DPO/LoRA。历史模式依次显示观察、作者解释、辨别路径、未支持结论；三种案例可展开路径、字节与SHA。LoRA表显示四条旧记录及完整误差。区间模式读取五作者情形：统一横轴、零线、预定边界、95%和90%区间、估计点、两种判断与方向解释。四位小数只供阅读；完整记录保留原浮点数、单侧p值和临界保护标记。没有浏览器推断或模型调用。

五项Node数据/显示逻辑检查覆盖原件字节、三存档及六身份、五情形两种判断及正负方向、独立副本、固定图域不静默裁切、临界null与非法选择。202项全站检查通过；这些不构成真实研究的科学有效性判定。e95eb3读回组件逻辑与模板，采用值和解释对应。

## 包与构建

ZIP {downloads[0]['bytes']}B、SHA `{downloads[0]['sha256']}`，11成员：许可/来源说明、Lab README、历史索引、假设输入、笔记模板、执行器/检查、原参考报告。上游快照、依赖、旧checkpoint和权重未打包；完整研究日志及历史原件仍在仓库。单独另供三输入/模板文件与校验文本，模板以.txt供下载避免Markdown路由误解。

b0ec4d完成静态检查、11成员包字节核对、仓库外全新目录一次-I隔离标准库CLI；b5a58c读回包验收及空stderr。五情形与原数值/来源一致，原结果未改；临时验证目录保留于validation.json。不重跑旧Lab合同矩阵，不把算术命令时间称模型性能。

完整202测试与生产构建成功，构建{build[-1]['seconds']:.2f}秒。输入摘要核对一致，构建stdout/stderr保留，未跳过死链检查；已有大chunk提示保留。

## 生产浏览器验收

专用Playwright CLI会话failure1705formal，本地生产预览4194。output/playwright/failure1705-formal保留脚本、原始stdout/stderr、结构化报告和{len(shots)}张截图；实际逐图查看记录在formal-v1/visual-review.json。

| 报告 | 实际覆盖 |
| --- | --- |
| init | 八节/36h3/27公式、六答案、无KaTeX错误、两组件唯一标题ID、导航 |
| widgets | 三历史案例、六身份、四LoRA旧行、五情形完整端点与SVG固定刻度/估计点、两判断、来源边界、独立复位与键盘 |
| reading | 六答案开合、手机22px字号、收藏重开、6000位置书签恢复、阅读库、键盘回顶、1704前后/相关往返 |
| search | 标题搜索、正文“磁盘文件没变”定位2.3锚点、课程目录筛选 |
| navigation | Lab七节/一命令、手机目录自动关闭、命令键盘横滚、Lab目录筛选和课程回链 |
| downloads | 五项真实HTTP下载，正确base、200状态、字节及SHA |
| surface | 390px两组件、320px暗色下所有选择内部边界、来源摘要换行、图/表/JSON/公式键盘局部滚动、末列误差与结果对比度 |
| finish | 最终字体与浏览器诊断快照 |

本批JS错误、失败请求、坏响应均0。诊断策略事先继承1704的确切Inter预加载提示，仍逐条保留消息并要求字体已loaded；只允许相同资源/措辞，不屏蔽日志或放过其他错误。本批累计{warning_count}条该提示，不能写成字体根因已修复。document.fonts已loaded且Latin检查true；全站发布前性能审校仍需复查预加载使用时机。1704原false报告和分类证据保持原样。

本地视口与操作通过不等于所有设备、公网性能或整书审校。浏览器及4194预览已关，所有命令终止，无本批待poll，凭据runtime-closed.json。原Lab119完整证据、上游阅读范围与旧1607未改。

## 直接继续1706

按curriculum-independent-research.md进入“让结果、运行和成本能重新对应”：结果/材料/环境/完整配置/检查点/恢复/总搜索成本与资源分档，组织可审查研究记录。先选要核的证据与原创有限检查，不重跑本批或把它扩成新任务平台。

1706—1710、三综合项目、模型家族、论文/博客正式带读、Datawhale逐篇、全书最终验收及完整公开范围保持。两段B完整音频已用户听核不重复问；短窗/词时间与TTS再分发仍分别核。本轮无新全文阅读、依赖安装、新代理、模型训练/权重/GPU/云费/公开部署，持续私有commit/push，Goal active。
'''
NOTE.write_bytes(note.encode('utf-8'))
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1705与Lab119正式接入）**：2026-10-20，Goal active，父fa48ad90。1705八节34正文小节/27公式4显示/六题四来源及两项保存记录互动；Lab119七节一命令与11成员原创包接入，正式256内容+7导航。课程{course['bytes']}B/SHA {course['sha256']}，b0ec4d核正文仅组件/related/状态变化。详见reading/failure-evidence-formal-v1.md和formal-acceptance-v1.json。
>
> **实际验证**：三历史案例/六原件身份与五作者假设保留，两种区间统一刻度并保留方向，不自动诊断。五Node检查、全站202测试、生产build {build[-1]['seconds']:.2f}秒通过；仓库外一次隔离包CLI与11成员字节通过，原结果不变。八交互选择、六答案、阅读/6000书签/22px字号/搜索锚点/导航/五下载、390与320暗色内部边界及键盘局部滚动通过；{len(shots)}截图实际查看。真实模型研究仍未执行。
>
> **诊断与下一步**：本批无JS错误/失败请求/坏响应；Inter预加载同类提示{warning_count}条保留、字体loaded，不称根因已修，全站性能审校再核。直接1706结果身份/运行/总搜索成本/恢复与资源分档，不重做1705或旧Lab矩阵。1706—1710/三项目/家族/原文/Datawhale/全书验收与完整公开范围保持。
>
> **边界与运行**：无新全文阅读、依赖安装、新代理、模型训练/权重/GPU/费用/公开站。B两段完整听核已确认不重复问；短窗/词时间/TTS再分发另核。专用浏览器和4194预览均关闭，所有命令终止无待poll。上一轮本轮progress，持续私有同步；首LF前缀/历史12558B、课程前缀和日志追加保持，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md',f'''> **1705正式接入进展**：2026-10-20，父fa48ad90。八节六题两互动与Lab119七节/11成员包完成本批检查；202测试、生产构建、仓库外独立包CLI、浏览器/下载/手机通过，{len(shots)}图实看，正式256+7。见reading/failure-evidence-formal-v1.md，直接1706结果/运行/成本身份；其余整书范围保持。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write(f'''\n## 2026-10-20 — 1705/Lab119正式接入与失败证据互动

父fa48ad90，上一轮progress、本轮progress。b138d1核干净树/HEAD/断点，8f3562核六历史原件身份、复制三案例与五条件报告、五Node检查；b0ec4d严格静态公式/正文一致性、11成员包字节与仓库外一次-I标准库CLI通过，原结果未改。f323ea完整读回实验七节与笔记模板，e95eb3读组件逻辑模板。全站202测试与生产构建{build[-1]['seconds']:.2f}秒通过，正式256+7，原候选冻结，未增加全文阅读信用。

专用浏览器各报告核三存档/六身份/四旧LoRA行、五情形端点与固定SVG刻度、两判断与方向、独立复位/键盘；六答案、22px设置、6000书签/收藏/阅读库/1704往返；正文2.3锚点与目录、Lab七节/一命令/手机菜单、五下载HTTP字节SHA、390/320暗色内部边界/来源换行/图表与JSON和公式键盘滚动。{len(shots)}图实际逐张看，视觉证据另记。最终0JS错误/失败请求/坏响应；Inter预加载同类提示{warning_count}条保留，字体loaded，只按事先确切消息分类，未修根因，发布前性能审校再核。浏览器与4194预览已关，无本批待poll。

直接1706结果/运行/总搜索成本/恢复/资源分档，不重跑旧模型或当前矩阵。无新依赖/新代理/权重/训练/GPU/云费/公开站；B完整两段用户听核已确认不重复问，短窗/词时间/TTS另核。全书其余和最终公开范围不缩，Goal active、持续私有commit/push。HANDOFF历史12558B、课程前缀、日志追加，旧1607不改。\n'''.encode('utf-8'))
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT);assert raw(p).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={'parent':parent,'scope':'formal1705/Lab119 and bounded site acceptance; not whole-book acceptance','previous_turn':'progress','current_turn':'progress','goal_status':'active',
    'formal':static['checked'],'candidate':static['candidate'],'formal_content':256,'navigation':7,'tests':202,
    'build':'research/failure-evidence-build-v1/report.json','browser_reports':[f'output/playwright/failure1705-formal/{n}.json' for n in reports],
    'screenshots_viewed':visual['images'],'package_validation':'research/failure-evidence-package-v1/validation.json',
    'font_preload_observation':{'count':warning_count,'exact_warning':expected,'font_loaded':True,'followup':'whole-site prepublication performance audit'},
    'model_execution':False,'new_primary_reading':False,'runtime':runtime,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'pending':['1706 and remaining approved book scope','font preload timing at whole-site audit','B short-window/word alignment if adopted','TTS redistribution audit'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'content':256,'tests':202,'screenshots_viewed':len(shots),'goal':'active'}))
