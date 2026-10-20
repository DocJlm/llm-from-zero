from pathlib import Path
import hashlib,json,subprocess
ROOT=Path(__file__).resolve().parents[1]
DEST=ROOT/'research/replication-target-formal-acceptance-v1.json'
NOTE=ROOT/'research/reading/replication-target-formal-v1.md'
assert not DEST.exists() and not NOTE.exists()
def raw(p):return (ROOT/p).read_bytes()
def sha(b):return hashlib.sha256(b).hexdigest()
def obj(p):return json.loads(raw(p))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()
assert parent=='af38b35f375b766f3a47f4b846ca606639d9ee31'
static=obj('research/replication-target-formal-static-v1.json')
assert static['passed'] and static['site_content']==252 and static['navigation']==7
for item in static['checked']+[static['candidate']]:assert sha(raw(item['path']))==item['sha256']
assert b'# pass 190' in raw('research/replication-target-build-v1/tests.stdout')
assert all(x['exit_code']==0 for x in obj('research/replication-target-build-v1/report.json'))
build=obj('research/replication-target-build-v2/report.json');assert build['exit_code']==0
for item in obj('research/replication-target-build-v2/inputs.json'):assert sha(raw(item['path']))==item['sha256']
reports=['init','widgets','reading','search','navigation','downloads','surface','matrix-after']
for name in reports:assert obj(f'output/playwright/replication1703-formal/{name}.json')['passed']
assert obj('output/playwright/replication1703-formal/matrix-before.json')['passed'] is False
matrix=obj('output/playwright/replication1703-formal/matrix-after.json')
assert len([x for x in matrix['checks'] if 'dtype' in x])==40
assert all(not v for v in matrix['diagnostics'].values())
package=obj('research/replication-target-package-v1/validation.json')
assert package['passed'] and package['members']==12 and package['upstream_cases']==9 and package['states']==45
for item in obj('research/replication-target-formal-v1/downloads.json'):assert sha(raw('docs/public'+item['site']))==item['sha256']
runtime=obj('research/replication-target-formal-v1/runtime-closed.json')
assert runtime['browser_closed'] and runtime['preview_4192_closed'] and not runtime['pending_handles']
review=obj('labs/114-multimodal-evidence/material-b-v1/material-review-v2.json')
assert review['user_reply_verbatim']=='已完整试听，与脚本一致且清楚' and review['assistant_listened'] is False
shots=sorted((ROOT/'output/playwright/replication1703-formal').glob('*.png'));assert len(shots)==20
for p in ['docs/.vitepress/theme/components/ReplicationTargetLab.vue','docs/.vitepress/theme/utils/replication-target.mjs','docs/.vitepress/theme/data/replication-target-examples.json','tests/replication-target.test.mjs']:
    out=ROOT/'research/replication-target-formal-v1/final-source'/Path(p).name
    out.parent.mkdir(exist_ok=True)
    with out.open('xb') as f:f.write(raw(p))
marker='下方保留历史迁移记录。'.encode()
tail=raw('HANDOFF.md').split(marker,1)[1]
assert len(tail)==12558 and sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
note=f'''# 1703与Lab117：正式接入、读者包和矩阵窄屏修复

2026-10-20，父{parent}，Goal active。上一轮与本轮均为progress；本记录是该课程及实验入口的有限验收，不是整书验收。

## 课程、实验与交互

正式课程`docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md`为27363B，SHA `5e0795e4fd1e84ea7cf4cefeebd46dec44bbfc9d1d94e31d0b000f2fb7deac4c`。八节34个正文小节、32公式（6显示）、六题完整答案、五来源和两个互动。浏览器36个h3包含两个互动标题。正式Lab117读者页`docs/zh-cn/labs/replication-target.md`为9469B，SHA `56e6e5b30aa9e982afa97de45c47b5171a0890438ac10810006eb8a31a1d8fc7`，七节、四段PowerShell命令和三来源；df45bd完整读回。

上一轮候选冻结在`research/replication-target-formal-v1/candidate-before.md`。243336严格静态检查确认：除两个互动标签、实验related和制作状态外，课程正文与已审读候选一致；公式、先修/相关链接和下载身份通过。1702/1004各加一个相关入口，课程与实验目录及README同步。正式目录252篇内容、7个导航页。

`ReplicationTargetLab.vue`有两个模式：零B/非零B与三种参考比较，及两种精度/两种存储方向/合并开关下五步状态。UI复制既有真实记录；不会在浏览器执行上游或训练。零B下故意错误的参考仍通过，非零B下错误参考仅2/6坐标满足规则；这体现输入的辨别力，不能推成方法质量结论。float32/64的非零小差值保留，未四舍五入为0。两个实例可独立复位，原值/条件/来源可展开。

## 验证与读者包

4e093b九项针对性Node检查通过：逐字节源身份、9条件/45状态、参考选择、存储/合并状态、独立副本和非法选择、微小差值显示。完整套件190项通过，原输出在`research/replication-target-build-v1/`。第一次生产build成功374.2898秒，已有大chunk提示保留。没有新增正文通读或Datawhale阅读信用。

原创ZIP为23463B，SHA `b722c3185d63b0d7e99f018bd5f44b3eefe20993e42db8bf793b6e81e92bceaf`，12成员，含原创协议、输入、独立有理数参考、执行与取源脚本、测试、原始参考报告、模板、许可和START说明；不含上游源码/依赖/虚拟环境/模型权重。三个独立资产加校验文本均有实际HTTP200/字节/SHA检查。

e4ea2c将包解压到仓库外新目录，放入此前实际取得并验证的固定上游源与MIT许可，使用既有Python/CPU torch环境执行一次读者CLI，9条件45状态通过。包内文件与仓库原件字节一致；新执行保留自己的路径/时间，按预声明容差比较数值与状态，没有把新报告伪装成旧报告。此轮确实执行了上游小层一次，没有下载新源码、安装依赖、做语言模型训练或使用GPU。旧参考结果不改，临时验证目录保留在validation.json记录的位置。

## 浏览器、截图和实际发现的修复

专用CLI会话`replication1703formal`，本地生产预览4192。初始八节/36h3/32公式/六答案与唯一组件ID通过。

| 报告 | 检查范围 |
| --- | --- |
| widgets | 六种参考选择、允许/禁止合并的五步标志、float32转置形状及非零差值、独立复位、键盘激活与焦点 |
| reading | 六答案开合、22px手机字号、收藏重开、6000位置书签恢复、阅读库往返、键盘回顶和1702往返 |
| search | 标题检索、正文“同一个有问题的函数”定位2.2锚点、课程目录筛选 |
| navigation | Lab七节/四命令、手机菜单关闭、命令键盘横滚、实验目录与课程回链 |
| downloads | 四个base正确的下载链接、实际HTTP200、字节与SHA逐项一致 |
| surface | 390px两互动、比较表与JSON/公式键盘滚动；320暗色文字对比度约9.80/10.26 |
| matrix-before | 视觉检查后补做320px内部诊断，明确失败：矩阵301px宽，所在网格227px，最右单元超出视口；旧页面宽度检查未覆盖此问题 |
| matrix-after | 修复后40个已保存状态在320px下均包含于局部滚动区；权重矩阵用键盘滚到最右端，输出矩阵无需横滚即可完整显示，两区域末格可见且焦点清楚；390与桌面双列回查、非零差值和页面结构通过 |

最初16张截图逐张查看时，`mobile320-dark-trace.png`暴露了裁切。8f7953保留诊断失败，原组件与修复身份存于`formal-v1/matrix-before/`。c627e6只给两张矩阵增加具名、可聚焦的局部横滚容器，并限制网格列最小宽；没有改正文、公式、数值和记录。不能把早先surface的passed理解为这一缺陷当时已通过。

生产build-v2成功{build['seconds']:.2f}秒，大chunk提示仍保留。最终输入SHA与源文件一致；数值逻辑未动，190项原检查仍适用，没有无意义重跑旧实验矩阵。新四张修复截图与旧16张均实际查看，共20张；旧缺陷截图保留。最终四类浏览器诊断为空。检查只涵盖本地所列尺寸与操作，不代表所有设备或公网性能。

## 交接和未完成项

专用浏览器已关闭，预览终止确认完成，4192无监听，无本批待poll句柄。具体退出凭据见`research/replication-target-formal-v1/runtime-closed.json`。HANDOFF在首个LF后加前缀，历史后缀12558B保持；课程记录只加前缀，制作日志只追加，旧1607文件不改。

用户对两段B音频“已完整试听，与脚本一致且清楚”的反馈已在此前v2记录中绑定原件，本轮保持；完整两段不再pending，不重复问。首秒短窗/词时间和TTS公开再分发审计仍分别待核，助手未冒称听过。

直接继续1704：对照、消融、组合效应、负对照、配对/父材料分组及不同随机来源进入同一研究设计；统计计算回链1405、干预解释回链1411。1704—1710、三个综合项目、模型家族、论文/博客正式带读、Datawhale逐篇、全书最终审校和完整公开发布范围保持。无新代理、模型权重、云GPU费用或公开部署。持续私有commit/push，Goal active。
'''
NOTE.write_bytes(note.encode('utf-8'))
def prepend(p,s):
    b=raw(p);i=b.index(b'\n')+1;(ROOT/p).write_bytes(b[:i]+b'\n'+s.encode('utf-8')+b[i:])
prepend('HANDOFF.md',f'''> **最新续作定位（1703与Lab117已正式接入）**：2026-10-20，Goal active，父af38b35f。1703八节34正文小节/32公式6显示/六题五来源、两项真实记录互动；Lab117七节四命令与12成员原创下载包已接入，正式252内容+7导航。课程27363B/SHA 5e0795e4fd1e84ea7cf4cefeebd46dec44bbfc9d1d94e31d0b000f2fb7deac4c，除互动/related/状态保持上一轮已审正文。详见reading/replication-target-formal-v1.md与formal-acceptance-v1.json。
>
> **实际验证**：190测试通过，build-v1成功374.29秒。仓库外一次读者CLI真实执行固定上游小层9条件45状态，复用既有源/环境，原报告未改；12成员字节、四下载HTTP/字节/SHA一致。六比较/五步合并、非零差值、答案/阅读状态/搜索锚点/导航/手机及键盘检查通过；UI只回看保存结果。
>
> **截图修复闭环**：最初16图发现320px矩阵最右列裁切，8f7953诊断明确失败，原组件/截图保留。新增两个具名可键盘横滚容器，数值不动；build-v2成功{build['seconds']:.2f}秒、大chunk提示保留。修后40状态窄屏内部几何、两矩阵末列/焦点、390/桌面均过；20图实际查看，最终0错误/警告/失败请求/坏响应。不要把旧surface的passed当成当时矩阵已过。
>
> **直接下一步1704**：按curriculum-independent-research.md制作对照、消融与随机性的完整研究设计，回链1405统计和1411干预，不重做1703或旧模型矩阵。1704—1710/三项目/家族/原文/Datawhale/全书审校与完整公开范围保持；本批不是整书完成。
>
> **边界与运行**：两段B完整音频已获用户听核，不重复问；首秒/词时间与TTS再分发仍分别核。本轮无新上游全文信用、依赖安装、新代理、语言模型训练/权重/GPU/云费用/公开站。专用浏览器与预览4192已关、全部命令终止，无待poll。上一轮本轮progress，持续私有同步。HANDOFF首LF前缀/历史12558B保持、课程前缀、日志追加，旧1607不改。
>

''')
prepend('research/curriculum-independent-research.md','''> **1703正式接入进展**：2026-10-20，父af38b35f。1703八节/六题/两互动及Lab117七节与12成员原创包完成本批检查；190测试、两次成功生产构建、仓库外一次9条件45状态与浏览器下载通过。视觉发现320px矩阵裁切后保留失败并修复，40状态与末列键盘可达通过；正式252+7。见reading/replication-target-formal-v1.md，直接1704对照/消融/随机性。其余课程、家族/原文/Datawhale及全书最终验收公开保持。

''')
assert raw('HANDOFF.md').split(marker,1)[1]==tail
log=f'''\n## 2026-10-20 — 1703/Lab117正式接入与窄屏矩阵修复\n\n父af38b35f，上一轮progress、本轮progress，Goal active。abe948复制既有真实9条件45状态供UI查看，4e093b九项Node通过；全站190测试通过。732853正式1703/Lab117与12成员ZIP，243336严格静态和候选正文一致性通过，正式252内容+7导航。正文27363B/5e0795e4、Lab9469B/56e6e5b3，df45bd完整读回Lab；无新增论文全文或Datawhale通读信用。\n\ne4ea2c核包12成员并在仓库外新目录执行一次读者CLI，真实固定上游小层9条件45状态通过，复用旧源与CPU环境，无新安装/下载/模型训练。原参考不改，新路径/时间保留。53f524首次build成功374.29秒，保留大chunk提示。02f68a/7cd5b4与reading报告核页面/两互动/六答案/阅读状态；2b58bf搜索锚点，477f6f实验导航和命令滚动，f0ef4d四下载SHA，9f522c初始surface检查。\n\n逐张看16截图发现320px float32矩阵裁切；8f7953补内部几何诊断失败（矩阵301px、网格227px，右侧339.6px）。c627e6冻原组件后只加具名局部横滚区域及网格minmax，不改数值。build-v2成功{build['seconds']:.2f}秒；matrix-after检查40状态内部范围、两末格键盘可达和焦点、390/桌面、非零误差，新增四图实际查看，最终0/0/0/0。原失败、旧图和报告均保留，旧surface检查范围不足如实记录。详见reading/replication-target-formal-v1.md。\n\n专用浏览器和预览4192已退出，无待poll，凭据runtime-closed.json。1704继续对照/消融/随机性；其余整书范围不缩。B原两完整音频听核已确认不重复问，短窗/词时间及TTS公开再分发仍分别核。无新代理/权重/GPU/云费/公开站，持续私有commit/push。HANDOFF历史12558B保持、课程前缀、日志追加，旧1607不改。\n'''
with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(log.encode('utf-8'))
for p in ['HANDOFF.md','research/curriculum-independent-research.md']:
    old=subprocess.check_output(['git','show',parent+':'+p],cwd=ROOT)
    assert raw(p).endswith(old[old.index(b'\n')+1:])
oldlog=subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT)
assert raw('research/implementation-log.md').startswith(oldlog)
files=set()
for argv in [['git','diff','--name-only','-z'],['git','ls-files','--others','--exclude-standard','-z']]:
    files.update(p for p in subprocess.check_output(argv,cwd=ROOT).decode('utf-8').split('\0') if p)
assert all(not p.startswith(('.references/','node_modules/','.venv')) for p in files)
receipt={
    'parent':parent,'scope':'formal1703/Lab117 with production and bounded browser checks; not whole-book acceptance',
    'previous_turn':'progress','current_turn':'progress','goal_status':'active',
    'formal':static['checked'],'candidate':static['candidate'],'formal_content':252,'navigation':7,
    'tests':190,'build':'research/replication-target-build-v2/report.json',
    'browser_reports':[f'output/playwright/replication1703-formal/{n}.json' for n in reports],
    'retained_failures':['output/playwright/replication1703-formal/matrix-before.json'],
    'screenshots_viewed':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p.read_bytes())} for p in shots],
    'package_validation':'research/replication-target-package-v1/validation.json',
    'actual_upstream_linear_package_run':True,'language_model_training':False,'new_primary_reading':False,
    'runtime':runtime,'history_suffix_bytes':len(tail),'history_suffix_sha256':sha(tail),
    'pending':['1704 and all remaining approved book scope','B short-window/word alignment if adopted','TTS redistribution final audit'],
    'files':[{'path':p,'bytes':len(raw(p)),'sha256':sha(raw(p))} for p in sorted(files)]
}
DEST.write_text(json.dumps(receipt,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(json.dumps({'files_before_receipt':len(files),'content':252,'tests':190,'screenshots_viewed':len(shots),'goal':'active'}))
