"""Finalize a bounded formal batch only after build, browser, font and cleanup evidence."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glmv-formal-v1'
read=lambda p:json.loads(p.read_bytes())
sha=lambda b:hashlib.sha256(b).hexdigest()
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode())
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip()
assert parent=='25b2bfe3f7050fe1ee5af87e533c8f71375cf4a0'
static=read(O/'static-v1.json');browser=read(O/'browser-summary.json');font=read(O/'font-build-check-v2.json')
package=read(O/'package-v1.json');package_check=read(O/'package-check-v1.json');cleanup=read(O/'cleanup.json')
assert static['passed'] and browser['passed'] and font['passed'] and package_check['result_byte_identical']
assert cleanup['browser_closed'] and not cleanup['port_listening'] and cleanup['pending_command_sessions']==0
builds=[read(O/f'build-v{i}-result.json') for i in [1,2,3]];assert all(b['exit_code']==0 for b in builds)
assert read(O/'tests-v2-result.json')['exit_code']==0
tests=(O/'tests-v2.log').read_text(encoding='utf-8');assert '# tests 271' in tests and '# pass 271' in tests and '# fail 0' in tests
for row in static['pages']+read(O/'final-ui-source-lock.json'):
 assert sha((R/row['path']).read_bytes())==row['sha256'],row['path']
for row in read(O/'lab-before.json'):assert sha((R/row['path']).read_bytes())==row['sha256']
assert package['members']==17 and package['bytes']==67863
assert sha((R/package['archive']).read_bytes())==package['sha256']==browser['archive_sha256']
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
old={n:(O/'before'/n).read_bytes() for n in names}
for n,b in old.items():assert (R/n).read_bytes()==b,n
assert sha(old['HANDOFF.md'][-12558:])=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'

notes=f'''# GLM-V三正式页、课程采样交互与Lab130

2026-10-22，父提交`{parent}`。本批完成模型/带读各8节6答案、论文4公式、实验6节；两处同步Vue交互、四处主线/旧专题回链、目录与17成员实验包。现180课程/24模型/36带读/41实验/1资源=282内容+7导航。此为有界验收，整书Goal仍active、仓库仍私有。

## 实际来源与实验范围

沿[primary记录](glmv-primary-v1.md)的42页/20图3表、47文件读态（28全文/3锚点全diff/8字节重复/8元数据），3旧Datawhale仅对账；本批模型资料新增全文信用0。框架字体问题另读已安装VitePress2.0.0-alpha.16的选定入口/字体声明/渲染hook，不声称全包通读，见font-investigation.json。

五个Lab130原件（程序、输入、参考结果、README、设计）字节全保留。网页80预算状态由原q及新的Fraction二项尾部求和核对，24课程状态核领域分母与6轮EMA；均非模型运行。读者ZIP在新中文空格临时目录真实执行一次，1390个二元结果与原CPU参考逐字节相同；源成员未覆盖，临时目录已清理。此批新增完整CLI1次，不把前批两次重复计入；0模型前向/反向/分词/rollout/GPU/新依赖/收费/新代理。

包为17成员67863B，SHA `{package['sha256']}`。只改包内README指向已含正式说明/来源页，科学代码/输入/结果/设计原字节；不含上游快照或权重，许可与逐页/文件台账保留。九个HTTP资产两阶段均校SHA，浏览器真正下载的ZIP也相同。512拟制图/9训练run/119808主输出与61341696新token仍仅设计，10条加载探测等另列成本。

## 网页检查与修复

- 104交互状态、648显示数值、128条件核对；12答案4公式，M非法输入/复位/11组按钮有效。22px字号、5000px书签恢复、收藏库及回车回顶通过。三种具体查询有效，第5节搜索落点top={browser['reports']['search']['landed']['top']}；两处组件同步注册。
- 首版390px直方图标签换行导致柱底错位，统一标签高度与bin最小宽；窄屏指标改一列，直方图加可聚焦横滚。修复后9柱底全等，键盘右移80px，320px大数/无定义均完整可读。原组件和失败外观图保留。
- 已实看{browser['viewed_pngs']}张PNG。第一张model-320-table-right捕获过渡期侧栏残影，v3稳定图替代；侧栏/表格本身未因这次重拍修改。横滚右侧时左列离开视口是预期，保留左右图。只证明已截图视口和记录的交互，不泛称所有设备都验完。
- 初次预览与build-v2重建重叠，记录1次404及服务端ENOENT dist/404.html；停止预览后等构建完成再启，最终版本无此错误。旧ZIP导航ERR_ABORTED已用实际下载同SHA解释，原日志保留。
- search.log前两个查询的等待条件可能接受旧结果；search-v2.log要求当前输入与首结果对应，替代那两项证据。两次视觉脚本超时来自无限progress-arrow悬浮动画及未等前条CLI结束就导航；v3只等有限过渡并串行等待终态。没有把脚本超时写成页面故障或删除旧日志。

## 字体交付修复

build-v2最终审计仍有5条Inter预加载未及时使用警告。核实当前字体栈与实际加载均包含Inter，因此没有移除字体或改版式；仅通过VitePress公开transformHtml钩子取消head中带hash的Inter roman Latin font preload。CSS按需请求、字体文件、其他字体、modulepreload与样式链接均保留。3个针对性测试覆盖这些边界。

全站共271测试通过（新6个概率交互、3个字体交付）。三次构建均成功，实际命令耗时依次{', '.join(str(round(x['elapsed_seconds'],3)) for x in builds)}秒；大chunk提示保留。最后一次构建对全部{font['html_files']}份HTML检查无目标字体强制预加载，样式资产名称与修改前一致，CSS及font payload仍存在。六页浏览器各等待6500ms，字体栈与Inter加载保留，最终{browser['final_response_count']}响应均200/304、0页面错误、0控制台错误警告、0请求失败。前一阶段5条警告及原raw_gate=false不篡改，不把移除预加载等同已测首屏性能收益。初次静态计数器只匹配rel=stylesheet，漏计preload stylesheet组合；保留旧0计数报告，按rel词项重核为584条样式链接，HTML未因计数修复改变。

## 收尾与余项

浏览器glmvformal关闭，预览停止且4198无监听；所有build/CPU/CLI会话终态已核。HANDOFF只在首LF后插入，末12558B和实施日志旧前缀保留；`.references`未入提交。B音频完整听核沿用户确认。

继续GLM-5报告2602.15763及后续现代演进，先核原资料队列/已有范围；4.6博客、完整processor/视觉模型代码、其余媒体与其他家族、多模态、Datawhale正文Notebook练习和整书总验收仍待续。大chunk/搜索体积与初始化、其他异步锚点、字体许可总审、音频再分发等全书余项保持；本批消除的是已复现的Inter强制预加载警告，不代表全部性能/许可验收。完整首版验收后才公开和部署，Goal不可complete。
'''
(R/'research/reading/glmv-formal-v1.md').write_bytes(notes.encode())

# Replace only the GLM object, preserving every byte around it.
n='research/model-source-inbox.json';s=old[n].decode();nl='\r\n' if '\r\n' in s else '\n'
idx=s.index('"family": "GLM"');start=s.rfind('{',0,idx);family,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(e for e in family['entries'] if e['name']=='GLM-V 4.1V / 4.5V / 4.6V and Flash')
entry['state']='primary_reading_preserved_formal_three_pages_two_interactions_and_lab130_package_bounded_acceptance_done'
entry['formal_pages']=['docs/zh-cn/models/glmv.md','docs/zh-cn/papers/glmv.md','docs/zh-cn/labs/glmv-curriculum-sampling.md']
entry['formal_acceptance']='glmv-formal-acceptance-v1.json'
entry['next']='GLM-5 report2602.15763 and subsequent modern sources;unread visual companion scope remains explicit'
family['state']='original_glm_glm130b_chatglm_glm45_and_glmv_formal_done_other_modern_pending'
family['next']='GLM-V三正式页/两互动/Lab130包完成本批有界验收；继续GLM-5报告2602.15763及现代演进，先对既有范围。4.6博客/完整视觉processor代码/媒体和所有剩余家族、多模态、Datawhale/Notebook/练习/整书总验收不缩减，GPU仅设计。'
family['reading_records'].append('reading/glmv-formal-v1.md');family['last_checked']='2026-10-22'
lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();fragment=nl.join([lines[0]]+['    '+v for v in lines[1:]])
(R/n).write_bytes((s[:start]+fragment+s[end:]).encode())

n='research/first-edition-remaining-20261021.md';s=old[n].decode();first=s.splitlines()[2]
s=s.replace(first,'> 本表2026-10-22续更：GLM-V三正式页、两处课程采样交互与Lab130包完成有界验收；现282内容+7导航。271测试通过，取消无条件Inter Latin字体预加载并核六页字体/控制台，CSS与字体保留；大chunk及整书其余性能/许可门槛仍待。下一GLM-5原报告与其他现代分支。',1)
s=s.replace('180课程、23模型专题、35原文带读、40实验页、1资源页、7导航页，合279内容+7导航','180课程、24模型专题、36原文带读、41实验页、1资源页、7导航页，合282内容+7导航',1)
s=s.replace('当前23个model入口','当前24个model入口',1).replace('35个paper入口','36个paper入口',1)
s=s.replace('已有GLM历史入口，现代演进待续','已有GLM历史、4.5与GLM-V入口，其他现代演进待续',1)
s=s.replace('本批目录关系及静态渲染有效。','本批目录关系及静态渲染有效，Inter强制预加载已移除且字体/样式保留。',1)
s=s.replace('Inter预加载、大chunk及搜索体积/初始化性能','大chunk及搜索体积/初始化性能',1)
a='下一项GLM-V三正式页、交互与Lab130包的有界验收；v6 42页/20图3表、47文件读态和3旧Datawhale对账见reading/glmv-primary-v1.md。两候选稿与20组合/1390结果的CPU程序已做两次一致复算，视觉模型训练仍仅设计；之后其他现代GLM/GLM-5及全部家族。'
b='下一项GLM-5报告2602.15763与后续现代来源；GLM-V三正式页/两互动/17成员Lab130包有界验收见reading/glmv-formal-v1.md。原42页/20图3表/47文件与3旧Datawhale对账范围沿用，不重复计全文；本批包仓库外CLI增加1390二元穷举，0模型运行。104UI状态/648数值、阅读/搜索/下载和字体按需加载已核，视觉训练仍仅设计；之后全部家族/多模态/通读与整书总验收。'
assert a in s;s=s.replace(a,b,1);(R/n).write_bytes(s.encode())

insert=f'''

> **最新续作定位（GLM-V三正式页与Lab130）**：2026-10-22，Goal active，父25b2bfe3。模型/带读各8节6答案、带读4公式、实验6节；两同步交互、四处回链与17成员67863B包完成本批有界验收。现180课程/24模型/36带读/41实验/1资源=282内容+7导航。见research/reading/glmv-formal-v1.md和glmv-formal-acceptance-v1.json。
>
> **实际证据**：271测试通过；104UI状态648数值128条件、12答案4公式、22px/5000px书签/收藏库/回车回顶与三具体搜索核，第5节top124.25。包仓库外CLI一次1390二元结果同原SHA，五科学文件未改；九HTTP资产同SHA。ZIP SHA {package['sha256']}，无模型前向/反向/分词/随机rollout/GPU/费用/依赖/新代理。
>
> **修复与保留**：移动直方图标签固定高度/柱底对齐，窄屏指标单列，键盘横滚。搜索旧结果竞态、悬浮箭头无限动画等待/重叠导航超时、过渡截图和重建窗口一次404均留原日志并重核。Inter五旧警告促成只移除head强制Latin字体预加载，字体/CSS保留；最终全部{font['html_files']}HTML和六页6500ms字体检查通过，{browser['final_response_count']}响应200/304、0页面/控制台错误警告/失败请求。{browser['viewed_pngs']}PNG全部实看，大chunk仍待。
>
> **直接下一步**：GLM-5报告2602.15763原文与后续现代演进，先核既有范围；4.6博客/完整视觉processor源码/外链媒体以及全部剩余家族、多模态、Datawhale正文Notebook练习媒体和整书总验收仍在。原42页20图3表/47文件读态与3旧条目对账沿用，不重复全文信用；512图/9训练run/119808输出均设计。
>
> **收尾**：glmvformal关闭，三次build均终态0，预览已停4198无监听，CPU/CLI无待poll；B完整听核沿确认。HANDOFF首LF插入/尾12558B和实施日志旧前缀保留，上游不提交。私有持续commit/push，完整首版前不公开，Goal不可complete。
>
'''
n='HANDOFF.md';b=old[n];nl='\r\n' if b'\r\n' in b else '\n';i=b.index(b'\n')+1;(R/n).write_bytes(b[:i]+insert.replace('\n',nl).encode()+b[i:]);assert (R/n).read_bytes()[-12558:]==b[-12558:]
n='research/implementation-log.md';nl='\r\n' if b'\r\n' in old[n] else '\n'
append=f'''

## 2026-10-22 GLM-V三正式页、课程采样交互、Lab130与字体交付修复

父25b2bfe3。三页/两互动/17成员67863B包，现282内容+7导航；范围见reading/glmv-formal-v1.md。原42页20图3表与47文件读态沿用，新模型全文信用0；只读已安装VitePress选定字体/渲染代码排查问题。五Lab原件未改，包仓库外一次1390二元穷举同SHA；0模型/GPU/分词/费用/新依赖/新代理，完整视觉训练设计仍未执行。

271测试通过，104交互状态648数值128条件、12答案4公式及字号/书签/收藏/键盘/搜索top124.25/九下载资产核。修移动柱底错位和窄屏指标；旧过渡图/搜索竞态/动画等待及重叠导航超时/重建404均保留并重核。Inter五旧警告通过只取消Latin子集强制预加载处理，字体CSS/payload保留；全部{font['html_files']}HTML与六页6500ms检查通过，最终{browser['final_response_count']}响应200/304、零页面/控制台错误警告/失败请求。共{browser['viewed_pngs']}PNG实看；三构建成功（耗时见原日志），大chunk仍待。

原目标不缩减，下一GLM-5报告2602.15763及现代来源/余家族/多模态/Datawhale/整书验收。浏览器/预览关闭无待poll，HANDOFF首LF/尾12558B与旧日志前缀保护，持续私有提交，不公开、不complete。
'''
(R/n).write_bytes(old[n]+append.replace('\n',nl).encode());assert (R/n).read_bytes().startswith(old[n])
acceptance={'parent':parent,'passed':True,'scope':'bounded formal pages and font delivery;whole first edition remains incomplete',
 'catalogue':static['types'],'content':282,'navigation':7,'new_model_full_reading_credit':0,
 'tests':271,'builds':builds,'static':static,'package':package,'package_check':package_check,
 'browser_summary':'research/glmv-formal-v1/browser-summary.json','font_build':font,'viewed_pngs':browser['viewed_pngs'],
 'ui_states':104,'ui_numeric_checks':648,'ui_condition_checks':128,'original_scientific_files_unchanged':5,
 'new_cpu_full_cli_runs':1,'new_enumerated_outcomes':1390,'model_forwards':0,'model_backwards':0,'gpu':0,
 'cleanup':cleanup,'handoff_tail_sha256':sha((R/'HANDOFF.md').read_bytes()[-12558:]),'old_log_prefix_preserved':True,
 'remaining':'all other approved families, modern GLM, multimodal, actual reading and complete book/site/release acceptance;GPU work only designed'}
write(R/'research/glmv-formal-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'content':282,'tests':271,'viewed_pngs':browser['viewed_pngs'],'next':'GLM-5 primary report'},ensure_ascii=False))
