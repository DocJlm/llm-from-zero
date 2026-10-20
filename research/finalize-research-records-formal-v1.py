from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/research-records-formal-acceptance-v1.json'
NOTE=ROOT/'research/reading/research-records-formal-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='3e02aa3f2bd0c7094730d83d75956bef846106ef'
static=obj('research/research-records-formal-static-v1.json')
assert static['passed'] and static['site_content']==258
for item in static['checked']+[static['candidate']]:assert sha(raw(item['path']))==item['sha256']
assert b'# pass 208' in raw('research/research-records-build-v2/tests.stdout')
first_build=obj('research/research-records-build-v1/report.json')
build=obj('research/research-records-build-v2/report.json')
assert len(first_build)==len(build)==2 and all(x['exit_code']==0 for x in first_build+build)
for item in obj('research/research-records-build-v2/inputs.json'):assert sha(raw(item['path']))==item['sha256']
repair=obj('research/research-records-formal-v1/aria-repair.json')
before=raw('research/research-records-formal-v1/component-before-aria-fix.vue')
after=raw('docs/.vitepress/theme/components/ResearchRecordsLab.vue')
assert sha(before)==repair['before_sha256'] and sha(after)==repair['after_sha256']
assert before.decode().replace(repair['only_changed_string']['before'],repair['only_changed_string']['after']).encode()==after
old_inputs={x['path']:x['sha256'] for x in obj('research/research-records-build-v1/inputs.json')}
new_inputs={x['path']:x['sha256'] for x in obj('research/research-records-build-v2/inputs.json')}
assert [p for p in old_inputs if old_inputs[p]!=new_inputs[p]]==['docs/.vitepress/theme/components/ResearchRecordsLab.vue']
assert old_inputs['docs/.vitepress/theme/components/ResearchRecordsLab.vue']==repair['before_sha256']
assert new_inputs['docs/.vitepress/theme/components/ResearchRecordsLab.vue']==repair['after_sha256']
reports=['init','widgets','reading','search','navigation','downloads','surface','finish','init-v2','aria-v2','finish-v2']
for name in reports:assert obj(f'output/playwright/records1706-formal/{name}.json')['passed']
finish=obj('output/playwright/records1706-formal/finish-v2.json');d=finish['diagnostics']
first_d=obj('output/playwright/records1706-formal/finish.json')['diagnostics']
assert all(not current[k] for current in [first_d,d] for k in ['errors','failedRequests','badResponses'])
expected=obj('output/playwright/records1706-formal/diagnostic-policy.json')['exact_warning']
assert all(m['type']=='warning' and m['text']==expected for m in first_d['console']+d['console'])
warning_count=len(first_d['console'])+len(d['console'])
assert finish['fonts']['status']=='loaded' and finish['fonts']['latinReady']
package=obj('research/research-records-package-v1/validation.json')
assert package['passed'] and package['members']==26 and package['old_result_unchanged'] and package['packet_bytes_match_reference']
assert len(package['commands'])==2 and all(c['exit_code']==0 for c in package['commands'])
downloads=obj('research/research-records-formal-v1/downloads.json')
for item in downloads:assert sha(raw('docs/public'+item['site']))==item['sha256']
runtime=obj('research/research-records-formal-v1/runtime-closed.json')
assert runtime['browser_closed'] and runtime['preview_4195_closed'] and not runtime['pending_handles']
visual=obj('research/research-records-formal-v1/visual-review.json')
shots=sorted((ROOT/'output/playwright/records1706-formal').glob('*.png'))
assert set(x['path'] for x in visual['images'])==set(p.relative_to(ROOT).as_posix() for p in shots)
assert visual['all_images_actually_viewed'] and all(sha(raw(x['path']))==x['sha256'] for x in visual['images'])
review=obj('labs/114-multimodal-evidence/material-b-v1/material-review-v2.json')
assert review['user_reply_verbatim']=='已完整试听，与脚本一致且清楚' and review['assistant_listened'] is False
for p in ['docs/.vitepress/theme/components/ResearchRecordsLab.vue','docs/.vitepress/theme/utils/research-records.mjs','docs/.vitepress/theme/data/research-records-examples.json','tests/research-records.test.mjs']:
    target=ROOT/'research/research-records-formal-v1/final-source'/Path(p).name;target.parent.mkdir(exist_ok=True)
    with target.open('xb') as f:f.write(raw(p))
marker='下方保留历史迁移记录。'.encode();tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
course,lab=static['checked']
note=f'''# 1706与Lab120：正式接入和研究记录互动

2026-10-20，父{parent}，Goal active；上一轮与本轮均progress。本记录只证明本章与所列功能的有限验收，不是全书验收。

## 内容、来源与交互

正式课程`{course['path']}`：{course['bytes']}B，SHA `{course['sha256']}`。八节34正文小节、35公式（7显示）、六题完整答案、三来源、两互动；组件另有两个h3，浏览器共36。严格静态核正文除两组件、Lab related与制作状态外，和已完整作者复读的候选一致，原候选冻结在formal-v1/candidate-before.md。

Lab页`{lab['path']}`：{lab['bytes']}B，SHA `{lab['sha256']}`，七节、两段命令、两来源。46a06c完整读回，解释依赖、独立清单身份、三种改动、原资源表和新作者假设、交付范围；未填真实研究模板或制造测量。1705/1215/1311各加一条related，课程/Lab目录更新，正式258内容+7导航。本轮没有新增原文全文阅读或Datawhale信用。

c39534从三包六条校验记录、两资源情形、两个输入和原规格复制UI数据，核实际manifest/inspection身份以及三个归档原件。没有浏览器调用校验器、执行旧Lab119或模型。六项针对性Node检查核源字节、六结果、实际/清单区别、独立选择副本、未知/已知结束与类别累计、固定时间轴不静默裁切、错误选择与边界。

资源互动先显示两作者情形：未知C到150、作者另设C在170释放。固定时间轴只画六条已确认区间，未知末端为空心，不画臆测尾部；计划单列。GPU-A至少480或520，GPU-B60、CPU-slot80分别保留；并集240/250、包络260、历时和350/370、未覆盖20/10。条长不是数量或利用率，补结束不是新硬件测量。

完整性互动是三包状态×内部/独立预期值的六种组合。分别显示当前清单、先前保留身份、本次是否采用、inspection实际字节与清单条目、原拒绝文字与中文解释。结果[[真,真],[假,假],[真,假]]不推广为作者认证或科学结论判定。e3b688读回组件逻辑、模板与样式，来源边界对应。

## 读者包与构建

ZIP {downloads[0]['bytes']}B，SHA `{downloads[0]['sha256']}`，26成员，包括许可/来源、Lab文档与输入、当前执行器/检查、三个归档原件、reference-v2原参考包和演示摘要。未附全部制作日志/故意损坏副本，正文明确这些仍在完整仓库。无上游快照、依赖、权重或凭据；单独下载为规格、资源表、模板txt和SHA文本。

298d6e确认仓库外全新目录26成员逐字节核对及两次-I标准库CLI：build与verify都成功，生成九文件包与原参考包完全相同，原件不变。e3b688读回验收和两个空stderr。这证明本环境的有限包可独立构建和校验，不证明模型研究可重现，也没有重跑旧十项Lab矩阵。

208项全站测试在两版均通过，生产构建分别成功{first_build[-1]['seconds']:.2f}秒与{build[-1]['seconds']:.2f}秒。最终构建采用源文件摘要一致，未跳过死链检查，stdout/stderr与已有大chunk提示保留；耗时不称模型性能。

首轮widgets数值与操作断言通过，但读其无障碍快照发现已知结束情形仍使用未知结束的SVG desc。ad8d92保留原组件与finding，只将desc改成随选择变化：未知时确认到150后仍未知；已知情形说明作者设定170释放且非新测量。两次构建输入唯一差异为该组件，逐字节替换核除这一字符串外无变化；样式、数值、交互逻辑、课程、Lab与下载均未改。最终生产版用init-v2/aria-v2/finish-v2定点核两种可访问描述、末端标记、原数值、320px边界及新截图；没有把首轮通过误称为当时已无描述缺陷。

## 浏览器验收

专用Playwright CLI会话records1706formal，首轮关闭后在最终构建重开，本地生产预览4195。首轮八报告及最终三报告、原始stdout/stderr、脚本、{len(shots)}张截图在output/playwright/records1706-formal；逐图实际查看观察在formal-v1/visual-review.json。

| 报告 | 实际范围 |
| --- | --- |
| init | 八节/36h3/35公式、六答案、唯一组件标题、无KaTeX错误、导航 |
| widgets | 六校验组合与完整SHA/inspection对照/原拒绝；两资源情形类别/四时间口径/六行/未知末端/统一SVG坐标；独立复位、键盘选择和焦点 |
| reading | 六答案、390px22px字号、收藏重开、6000位置书签、阅读库、键盘回顶、1705前后与related往返 |
| search | 标题、正文“独立保存的值本身”定位7.2锚点、课程目录筛选 |
| navigation | Lab七节/两命令、手机目录自动关闭、命令局部键盘滚动、Lab筛选和课程回链 |
| downloads | 五项实际HTTP200、正确base、字节与SHA |
| surface | 390px与320px暗色，全部选择的组件内部边界、完整摘要换行、文件对照、图/表/JSON/公式键盘横滚、末列结束依据、数值与拒绝文字对比度 |
| finish | 字体状态与最终诊断 |
| init-v2 / aria-v2 / finish-v2 | 最终生产版结构、两情形动态可访问描述、标记/数值、320px边界与诊断；其余首轮功能的实现字节未变 |

JS错误、失败请求、坏响应均0。本批事先继承1705确切Inter预加载提示分类，未屏蔽日志；累计{warning_count}条同类消息，字体loaded且Latin检查true。其他消息仍拒绝，不能写零警告或根因已修复。完整首版前全站性能审校再核预加载时机与大chunk；1704原false报告及所有历史证据不覆盖。

验收只覆盖这些本地视口与动作，不代表所有设备或公网性能。浏览器和4195预览已关，所有命令终止，无待poll，实际退出证据在runtime-closed.json。

## 直接继续1707

进入小语言模型完整综合项目：从原始语料、去重/划分和tokenizer，到模型/训练/保存恢复/评测/消融/报告；完整CPU机制、单卡训练与多卡扩展设计。先按研究问题选材料和证据，不用重跑全部旧Lab替代项目组织。

1707—1710、三个综合项目、模型家族、论文/博客带读、Datawhale逐篇、全书最终验收与完整公开范围保持。两段B完整音频用户已听核不重复问；短窗/词时间与TTS再分发另核。本轮无新代理、依赖安装、模型训练/真实恢复、权重/GPU/费用或公开部署，持续私有commit/push，Goal active。
'''
NOTE.write_bytes(note.encode('utf-8'))
def prepend(path,s):
    b=raw(path);i=b.index(b'\n')+1;(ROOT/path).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1706与Lab120正式接入）**：2026-10-20，Goal active，父3e02aa3f。1706八节34正文小节/35公式7显示/六题三来源与两保存记录互动；Lab120七节两命令及26成员原创包已接入，正式258内容+7导航。课程{course['bytes']}B/SHA {course['sha256']}，严格静态核正文只增组件/related/状态。详见reading/research-records-formal-v1.md及formal-acceptance-v1.json。
>
> **实际验证**：六Node检查、两版全站208测试与生产构建通过；最终build {build[-1]['seconds']:.2f}秒。首轮发现已知结束仍用未知SVG描述，原组件/快照保留，仅修desc后最终版定点复核两情形。仓库外两-I命令、26成员及九文件包字节通过；六校验/两资源情形、六答案/22px/6000书签/收藏/搜索/导航/五下载/390与320暗色边界和键盘通过，{len(shots)}图实看。
>
> **直接下一步1707**：从原始语料训练小语言模型的完整综合项目，组织数据/去重划分/tokenizer/模型/训练/保存恢复/评测/消融/报告与CPU至多GPU设计，不重做1706或旧矩阵。1707—1710/三项目/家族/原文/Datawhale/全书最终验收与完整公开保持。
>
> **诊断与边界**：0JS错误/失败请求/坏响应；本批Inter预加载同类提示{warning_count}条保留、字体loaded，未修根因，全站性能审校再核。无新全文信用、新代理/依赖/模型训练/真实恢复/权重/GPU/费用/公开站。B完整两段已用户听核不重复问，短窗/词时间/TTS另核。专用浏览器与4195预览已关，所有命令终止无待poll，持续私有同步；首LF前缀/历史12558B、课程前缀、日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md',f'''> **1706正式接入进展**：2026-10-20，父3e02aa3f。八节六题两互动与Lab120七节/26成员包完成本批检查；208测试、生产构建、仓库外建包/独立读回、浏览器/手机/下载通过，{len(shots)}图实看，正式258+7。见reading/research-records-formal-v1.md，直接1707从原始语料训练小语言模型的完整综合项目；其余整书范围保持。

''')
with (ROOT/'research/implementation-log.md').open('ab') as f:
    f.write(f'''\n## 2026-10-20 — 1706/Lab120正式接入与记录/资源互动

父3e02aa3f，上一轮progress、本轮progress。80ed6c核干净树/HEAD/断点；c39534核五来源、三归档及三manifest/inspection身份，复制六校验结果与两作者资源情形，六Node检查通过。298d6e严格静态核正文35公式/两组件/related/状态，26成员包与仓库外两-I命令、生成九文件字节一致；46a06c完整读Lab七节，e3b688核组件与包验收。两版208全站测试及生产构建{first_build[-1]['seconds']:.2f}/{build[-1]['seconds']:.2f}秒通过，正式258+7，未增加全文阅读信用。首轮widgets可访问文字暴露已知情形仍称未知，ad8d92存原组件与finding，仅修SVG desc，最终init-v2/aria-v2/finish-v2核两动态描述/标记/数值/320px与诊断，其余实现字节不变。

专用浏览器核六包组合/完整SHA/inspection原拒绝与两资源情形的类型累计/四时间量/六行/未知空心末端/统一SVG；独立复位/键盘，六答案、22px设置、6000书签/收藏/阅读库/1705往返，7.2正文锚点/目录、Lab七节两命令/手机菜单、五下载HTTP字节SHA，390/320暗色全部选择内部边界、摘要换行、图表/JSON/公式键盘滚动与对比度。{len(shots)}图实看，记录visual-review.json。0JS错误/失败请求/坏响应；Inter同类提示{warning_count}条保留、字体loaded，只按确切消息分类，未修根因，发布前全站性能审校再核。浏览器和4195预览关闭，无待poll。

直接1707完整小语言模型综合项目，不重做本批或旧Lab矩阵。无新依赖/代理/权重/训练/恢复/GPU/云费/公开站；B两段完整听核已确认，短窗/词时间/TTS另核。全书其余与最终公开范围不缩，Goal active，持续私有commit/push。HANDOFF历史12558B、课程前缀、日志追加，旧1607不改。\n'''.encode('utf-8'))
assert raw('HANDOFF.md').split(marker,1)[1]==tail
for path in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+path],cwd=ROOT);assert raw(path).endswith(old[old.index(b'\n')+1:])
assert raw('research/implementation-log.md').startswith(subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT))
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv','labs/')) and '1607' not in p for p in files)
receipt={'parent':parent,'scope':'formal1706/Lab120 and bounded site acceptance; not whole-book acceptance','previous_turn':'progress','current_turn':'progress','goal_status':'active',
    'formal':static['checked'],'candidate':static['candidate'],'formal_content':258,'navigation':7,'tests':208,
    'build':'research/research-records-build-v2/report.json','first_build':'research/research-records-build-v1/report.json',
    'accessibility_repair':'research/research-records-formal-v1/aria-repair.json',
    'browser_reports':[f'output/playwright/records1706-formal/{n}.json' for n in reports],
    'screenshots_viewed':visual['images'],'package_validation':'research/research-records-package-v1/validation.json',
    'font_preload_observation':{'count':warning_count,'exact_warning':expected,'font_loaded':True,'followup':'whole-site prepublication performance audit'},
    'runtime':runtime,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'pending':['1707 and all remaining approved scope','font preload and bundle size whole-site audit','B short-window/word alignment if adopted','TTS redistribution audit'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'content':258,'tests':208,'screenshots_viewed':len(shots),'goal':'active'}))
