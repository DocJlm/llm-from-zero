"""Bind integrated1615 evidence; whole book and model runtime remain incomplete."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import re
import subprocess

ROOT=Path(__file__).resolve().parents[1]
PARENT='497e1564198260df21adeaf08d161a8ac0dfe2f1'
CAP='output/playwright/flow1615-formal/'
FORMAL='docs/zh-cn/course/16-multimodal/flow-matching.md'
CANDIDATE='research/reading/multimodal-flow-course-candidate.md'
PREVIOUS='docs/zh-cn/course/16-multimodal/diffusion-transformer.md'
RECEIPT='research/flow-formal-acceptance-v1.json'


def raw(path):return (ROOT/path).read_bytes()
def read(path):return json.loads(raw(path))
def sha(b):return hashlib.sha256(b).hexdigest()
def ident(path):
    b=raw(path);return {'path':path,'bytes':len(b),'sha256':sha(b)}
def git(*args):return subprocess.check_output(['git',*args],cwd=ROOT)
def old(path):return git('show',PARENT+':'+path)
def new_json(path,data):
    with (ROOT/path).open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n')
def prepend(path,text):
    p=ROOT/path;b=p.read_bytes();cut=b.index(b'\n')+1
    p.write_bytes(b[:cut]+('\n'+text+'\n').encode()+b[cut:])


def main():
    assert not (ROOT/RECEIPT).exists()
    assert git('rev-parse','HEAD').decode().strip()==PARENT and not git('diff','--cached','--name-only')
    prior_name='research/flow-interactions-acceptance-v1.json';prior=read(prior_name)
    mutable={'HANDOFF.md','research/implementation-log.md','research/curriculum-multimodal.md','research/reading/multimodal-flow-intake-v1.md',
             'labs/111-flow-matching/README.md',PREVIOUS,'docs/.vitepress/theme/data/catalog.json'}
    preserved={r['path']:r for r in prior['prior_bound_files_preserved']+prior['files']+[ident(prior_name)] if r['path'] not in mutable}
    for name,row in preserved.items():assert ident(name)==row,name
    assert raw(CANDIDATE)==old(CANDIDATE)
    assert re.sub('^> 制作状态：[^\r\n]*\r?\n\r?\n'.encode(),b'',raw(CANDIDATE),count=1,flags=re.M)==raw(FORMAL)
    assert raw(PREVIOUS)==old(PREVIOUS).replace(b'related:\n',b'related:\n  - course-flow-matching\n',1)
    static=read('research/flow-formal-static-v1.json');assert static['passed'] and static['formal']==ident(FORMAL)
    assert (static['math'],static['display_math'],static['worked_exercises'],static['site_content_pages'],static['site_navigation_pages'])==(781,99,6,240,7)
    assert static['catalog_new_ids']==['course-flow-matching'] and static['catalog_updated_existing']==['course-diffusion-transformer']
    build=read(CAP+'build.json');assert build['exit_code']==0 and build['source_identities_unchanged']
    for row in build['sources']:assert ident(row['path'])==row
    assert sha(raw(CAP+'build.log'))==build['log_sha256']
    assert b'Catalog: 240 articles, 7 navigation pages' in raw(CAP+'build.log') and b'build complete' in raw(CAP+'build.log')
    init=read(CAP+'init.json')
    assert init['cli_exit_code']==0 and init['url']=='http://127.0.0.1:4186/llm-from-zero/zh-cn/course/16-multimodal/flow-matching'
    assert init['title']=='从噪声走向数据，速度该怎样学习 | 零基础入门大模型'
    assert init['modes']==['path','average','convert','coupling','solver','denominator'] and all(not v for v in init['diagnostics'].values())
    phase_names=['layout','interactions','reading','search','navigation','math-edges','math-edge-verification','answer-captures','progress-settled']
    phases={name:read(CAP+name+'.json') for name in phase_names}
    for name,data in phases.items():
        assert data['passed'] and data['cli_exit_code']==0,name
        assert all(not values for values in data['diagnostics'].values()),name
    assert sum(len(data.get('checks',[])) for data in phases.values())==37
    assert len(phases['layout']['checks'][3]['mobileKeyboardHorizontal'])==47
    assert len(phases['math-edge-verification']['rows'])==99
    assert phases['math-edge-verification']['checks'][0]['wide']==34
    images=[p for data in phases.values() for p in data.get('shots',[])]
    assert len(images)==len(set(images))==36
    superseded={CAP+n for n in ['mobile-answer1.png','mobile-answer2.png','mobile-answer4.png','mobile-page-top.png']}
    selected=[p for p in images if p not in superseded];assert len(selected)==32
    new_json(CAP+'screenshot-review-v1.json',{'scope':'all36 viewport screenshots actually viewed,32 final selected; original scroll/fade captures retained',
        'viewed':[ident(p) for p in images],'selected':[ident(p) for p in selected],'superseded':sorted(superseded),
        'observations':['eight main section entrances, formulas, tables and code blocks lay out clearly in the production page',
                        'six mobile interactions retain labelled controls and bounded widths','six full answers open and show rendered equations',
                        'title/body search produce different results and body click lands at8.4','course directory filter returns the new article',
                        'mobile22px reading and desktop dark mode remain readable','sidebar closes before selected capture',
                        'wide formula positions in three early answer images were reset for selected captures; all99 formula edges are accessible',
                        'return-to-top image replaced after progress control fade/removal completed'],
        'no_product_source_changed_during_browser_validation':True,'diagnostic_math_report':ident(CAP+'math-edges.json'),
        'edge_validation':ident(CAP+'math-edge-verification.json'),'settled_progress':ident(CAP+'progress-settled.json'),
        'page':ident(FORMAL),'build':ident(CAP+'build.json')})
    note='research/reading/multimodal-flow-formal-v1.md'
    note_text='''# 1615正式页：整页接入与本地验收

父497e1564198260df21adeaf08d161a8ac0dfe2f1，677feb核开始洁净；上一轮与本轮均progress。继续已有Playwright与verification流程，实际链条是正式生产构建→文章/导航/本地搜索索引→交互/阅读存储→显示与复制；没有模型API、收费服务或公开部署。

## 正文与目录

上轮八节131主小节、六完整答案与六交互的作者全章审阅保持，见multimodal-flow-author-review-full-v1.json。本轮7f0f86复制已审校候选，仅移除一条制作注记；正文139947B，SHAaa7fce2a24d9a9d67c0622ff63121bd48670978ec3c09e2fd43a322a0d62071c。候选140343B原样保留。1614前置页只增加course-flow-matching关联；其正文和DiT交互不改。

课程目录、侧栏与pager按已有元数据生成，无另造手写目录。f22d5c刷新到240内容页＋7导航页；42ed9a严格检查781公式、99显示式、8表、15来源、6答案、6组件、依赖链接与前后顺序。目录仅新增course-flow-matching并更新1614的related，其他条目保持。Flow组件/utils/data与上轮完全相同，不重跑旧数值矩阵或生产脚本。

17313f确认正式构建exit0，墙钟182.54秒、构建器179.60秒，所绑定源码身份保持，已有大chunk提示保留。全书未完成，不由本章通过推导公开发布条件已满足。

## 正式浏览器证据

本地URL为/llm-from-zero/zh-cn/course/16-multimodal/flow-matching，服务127.0.0.1:4186，使用独立flow1615formal会话。没有隐藏真实站点导航或用局部fixture替代正式页。8f8d00先读新页实际快照，7cd0fc再建立全程诊断监听并读取header/pager。e259b6曾在准备检查脚本时发生内联Python引号SyntaxError，未写任何脚本；随后改用保存文件，没有影响产品或启动重复构建。

| 范围 | 实际检查 | 证据 |
| --- | --- | --- |
| 整页布局 | 六答案展开；1440×1000/390×844的781公式与99显示式尺寸为正、六组件有标签、全页ID唯一、根宽受限 | b14153，5组；47处超宽表/代码/公式实际ArrowRight滚动 |
| 整页交互 | 六模式各一次代表操作、六真实剪贴板与键盘记录展开，末尾复位 | 5b6769紧凑读回，12组；完整JSON和换行归一化文本均一致 |
| 阅读 | 22px手机字号、收藏与scrollY20000刷新恢复、键盘回顶部、1614往返/related、Lab111链接 | 6479ea，5组 |
| 搜索与目录 | 完整标题、正文积分因子命中不同结果，点击到8.4，目录筛选得到1篇 | a8ffbf，4组；锚点顶距133.78125px |
| 导航 | 手机同页点击/Enter关闭并还焦点、跨页往返、页内锚点、交互和收藏不受影响、两视口计数与桌面侧栏 | 16d104，9组 |

以上35组全部通过，实际页面异常、console warning/error、失败请求和HTTP错误响应均为空。它们证明本次操作范围，不概括所有浏览器和所有课程。

## 图审后补查的两个边界

初始六答案截图中有三张保留了部分横向滚动偏移，不能凭截图裁掉开头就断言公式丢失。9723bb检查第一题真实几何位置，确认零滚动时前缀仍在容器内。a0fd7b进一步逐个检查全部99个显示公式：零滚动可达左端，滚到最大值可达右端，共34条需要局部滚动。原47处键盘滚动证明保持，没有改CSS或正文。补拍第一题左右两端，93f31e只再补第二/四题的零滚动截图。

原mobile-page-top截在回顶控件淡出过程中。1f9e79从实际107390位置按Enter，等待scrollY0且控件从DOM移除后补拍；无产品修改。这两项定点补核使有效分组数共37。诊断math-edges与仅截图的answer-captures另存，不虚增行为检查。

共36PNG全部实际查看，最终32采用；四张原滚动/淡出图保留，替换与SHA见screenshot-review-v1.json。截图保持真实视口与导航；超宽公式/代码/表采用局部滚动，不把单屏裁切当成完整内容缺失，也不把截图取代交互检查。

## 实验状态和清理

本章内容/导航/正式整页验收完成。Lab111 A历史110记录中的109通过/1失败、A新入口13项、上轮UI10数值与局部30控件证据保持。B1249、C175、D1390逻辑作业及联合去重设计仍not_started/null/runtimefalse；没有新增模型训练、权重/图集下载、GPU、云费用或Datawhale通读信用。Guide仍23/83页已读、60页未读；Multisample原文仍摘要边界。

e6558c关闭本次浏览器；6349b4核唯一PID39008的命令含preview.config.mjs和4186后停止；f4a2b2确认session9459因主动停止exit1，5429b5确认PID与监听均不存在。构建38651、布局1188、导航63181均已完成，无活会话待poll。5429b5核仓库PRIVATE，持续私有提交；整书首版验收后才公开。

下一步建立1616视频生成单元的读者问题、采用来源与实验合同：把图像生成状态扩成时间轴，区分视频理解与生成、帧质量与时序一致性、视频潜表示与时空计算。按实际采用阅读全文和源码，不把新来源列表当已读。随后继续统一理解/生成多模态、收束项目、第17编、模型家族、论文博客、相关Datawhale逐篇和全书公开验收；不缩小原Goal。
'''
    with (ROOT/note).open('x',encoding='utf8',newline='\n') as f:f.write(note_text)
    old_log=old('research/implementation-log.md');assert raw('research/implementation-log.md')==old_log
    marker='下方保留历史迁移记录。'.encode();history=raw('HANDOFF.md').split(marker,1)[1]
    assert {'bytes':len(history),'sha256':sha(history)}==prior['handoff_history'] and len(history)==12558
    p=ROOT/'labs/111-flow-matching/README.md';b=p.read_bytes()
    replacements={
        '目前八节候选正文、六份完整解答、六类交互及作者全章复读已完成；A读者入口和B/C/D完整设计保持，正式网页接入与整页验收尚待。':'八节正文、六份完整解答和六类交互已完成作者全章复读与正式网页验收；A读者入口和B/C/D完整设计保持，真实模型与设备作业仍未运行。',
        '正式课程页尚未接入，局部组件验证不等于全页验收。':'[正式课程页](../../docs/zh-cn/course/16-multimodal/flow-matching.md)已接入并通过整页本地验收，见[正式验收记录](../../research/reading/multimodal-flow-formal-v1.md)。',
        'A操作指南、1615八节、六份解答和六类交互已完成作者复读与局部交互验证；下一步正式1615接入与全页验收。':'A操作指南、1615八节、六份解答和六类交互已完成作者复读、正式构建及整页本地验收；内容完成不表示全部模型实验已经执行。'}
    for a,c in replacements.items():assert b.count(a.encode())==1;b=b.replace(a.encode(),c.encode(),1)
    p.write_bytes(b)
    progress='> 2026-10-18 1615正式接入：139947B/SHAaa7fce2a24d9a9d67c0622ff63121bd48670978ec3c09e2fd43a322a0d62071c，八节131主小节/六答案/六交互，781公式99显示严格通过；候选原样、正式仅去制作注记。目录240内容+7导航，新增1615及1614关联；17313f正式构建通过，37组整页/定点检查通过，36图全看/32采用。B/C/D仍not_started/null/runtimefalse。接收flow-formal-acceptance-v1.json；下一步1616视频生成的一手阅读、原创实验与完整教学，再统一多模态/后续整书范围。Goal active，私有备份未公开。\n>\n'
    for name in ('research/curriculum-multimodal.md','research/reading/multimodal-flow-intake-v1.md'):prepend(name,progress)
    handoff=f'''> **最新续作定位（2026-10-18，1615正式页完成）**：Goal active。父{PARENT}，677feb核开始洁净；上一轮与本轮均progress。接收research/flow-formal-acceptance-v1.json。5429b5核PRIVATE，完整首版仍未完成未公开。
>
> **下一步1616视频生成单元**：先读research/curriculum-multimodal.md及reading/multimodal-flow-formal-v1.md，建立读者问题/采用一手来源/原创输入与完整CPU至多GPU实验合同，再实际阅读全文与采用源码。区分已完成1611视频理解和视频生成（以当前catalog实际标题/编号为准），从图像扩散/DiT/flow到时间轴/时空表示/一致性/计算预算，后续统一理解生成、多模态收束、第17编/家族/论文博客/Datawhale全范围不缩减。不能拿摘要/下载当通读；不得默认云GPU、权重/真实图集下载或全训练。1615已完成的数值/全章阅读/整页检查不无理由重跑。
>
> **正式1615**docs/zh-cn/course/16-multimodal/flow-matching.md139947B/SHAaa7fce2a24d9a9d67c0622ff63121bd48670978ec3c09e2fd43a322a0d62071c，候选140343B/SHAf2780dbcc4de8f192980d137c2946cb3ab24b64ac4c492ec3d9a541e070818b1原样，仅去制作注记。前置1614只增加related，130179B/SHA9b01d862f5143b36751931cf73f91036c9bf13f886be375ce700eb0980767dd6。catalog240内容+7导航，只新增本章和该related；组件/utils/data均与父相同。
>
> **验收**42ed9a严格781公式/99显示/8表/15来源、8节131小节/6答案/6交互；17313f正式build exit0、182.54秒，源身份稳定，大chunk提示保留。7cd0fc正式页初始化，b14153布局5组/47横滚、5b6769交互12组、6479ea阅读5组、a8ffbf搜索目录4组、16d104导航9组；全部诊断空。正文积分因子命中8.4，收藏scrollY20000刷新保持。9723bb图审疑点几何检查后，a0fd7b补全部99显示式两端可达/34宽式；93f31e补2截图，1f9e79回顶淡出完成补1组，共37有效组。
>
> **截图**36PNG已逐张查看，采用32：初始答案1/2/4横向偏移与回顶淡出图保留，后补3零滚动答案图、1右端图与1淡出完成图。output/playwright/flow1615-formal/screenshot-review-v1.json精确绑定。无产品CSS/正文修复、无重复旧模型检查。e259b6准备脚本的内联Python引号SyntaxError发生在写入前，改保存文件处理，不重启构建。
>
> **无活会话**：构建38651、布局1188、导航63181已终结；e6558c关browser flow1615formal，6349b4核preview.config.mjs/4186 PID39008后停止，f4a2b2 session9459 exit1为主动结束，5429b5确认PID/监听均无。不要重新poll已终结句柄。
>
> Lab111 B1249/C175/D1390及联合设计runtimefalse，实际模型/权重/GPU无新增；旧110报告109通过1失败、A13入口和UI10/30保持。Guide仍23/83已读、余60页；Multisample仍摘要，无新论文/Datawhale信用。HANDOFF历史12558B固定、implementation-log仅追加，持续私有commit/push，全首版验收后才公开仓库与Pages。
>
'''
    prepend('HANDOFF.md',handoff)
    p=ROOT/'HANDOFF.md';before,hist=p.read_bytes().split(marker,1)
    before=before.replace('最新续作定位（2026-10-18，1615六解答/六交互/全章复读）'.encode(),'此前续作定位（2026-10-18，1615六解答/六交互/全章复读）'.encode(),1)
    p.write_bytes(before+marker+hist);assert hist==history
    entry=f'''

## 2026-10-18：1615正式页接入与完整网页验收

父{PARENT}，677feb核洁净；上一轮与本轮均progress。7f0f86正式正文139947B，仅从已全章审校候选移除制作注记，候选保留；1614只加related。f22d5c目录240内容+7导航，42ed9a严格781公式/99显示/8表/15来源和依赖顺序通过。17313f全站正式build exit0/182.54秒，身份稳定，原chunk提示保留。无旧数值/模型检查重跑。

7cd0fc新正式页初始化与诊断；b14153布局5组、47处实际键盘横滚；5b6769读取整页交互12组全部通过；6479ea阅读5组确认22px、收藏/20000滚动刷新、pager往返及Lab111链接；a8ffbf搜索目录4组确认积分因子命中8.4；16d104导航9组通过。初始截图使公式边界存疑，9723bb定位后a0fd7b对全部99显示式两端检验通过，34宽式；93f31e只补截图；1f9e79回顶淡出完成补核。合计37有效分组、诊断全空，36图全看/32最终采用，原滚动/淡出图保留，无产品变更。

e259b6检查脚本生成的内联Python引号失败在任何写入前，改为保存文件；未影响正式构建。e6558c关本次浏览器，6349b4只停已核PID39008/4186，f4a2b2记录preview会话主动exit1，5429b5确认无PID/监听。构建及两个异步浏览器句柄均终结。

接收flow-formal-acceptance-v1.json，5429b5确认PRIVATE，持续commit/push。下一步1616视频生成合同/采用一手研究/原创实验，再统一理解生成、收束项目、第17编/家族/原文/相关Datawhale及最终整书公开验收。B/C/D全作业仍not_started/null/runtimefalse，未下载新权重、无GPU费用/新通读信用；Goal active，完整首版尚未完成，历史12558B保持。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(entry.encode())
    assert raw('research/implementation-log.md').startswith(old_log)
    files=sorted({p.decode('utf8') for p in git('diff','--name-only','-z').split(b'\0')+git('ls-files','--others','--exclude-standard','-z').split(b'\0') if p})
    allowed=(CAP,'research/flow-formal-','research/integrate-flow-formal-','research/check-flow-formal-','research/run-flow-formal-',
             'research/accept-flow-formal-','research/reading/multimodal-flow-formal-')
    assert all(p in mutable or p==FORMAL or p.startswith(allowed) for p in files),files
    new_json(RECEIPT,{'created_at':datetime.now(timezone.utc).isoformat(),'parent':PARENT,'goal_status':'active',
        'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
        'scope':'formal1615 integration and full local production-page verification, not whole-book completion',
        'formal':ident(FORMAL),'candidate':ident(CANDIDATE),'previous_page':ident(PREVIOUS),'static':ident('research/flow-formal-static-v1.json'),
        'full_author_review':ident('research/reading/multimodal-flow-author-review-full-v1.json'),'build':ident(CAP+'build.json'),
        'phases':{name:ident(CAP+name+'.json') for name in ['init']+phase_names},'browser_check_groups':37,'screenshots_viewed':36,'screenshots_selected':32,
        'screenshot_review':ident(CAP+'screenshot-review-v1.json'),'research_note':ident(note),
        'site_content_pages':240,'site_navigation_pages':7,'formal1615':True,'whole_book_complete':False,
        'model_weight_downloads':0,'learned_model_runs':0,'optimizer_updates':0,'GPU_used':False,'old_completed_model_or_numeric_checks_rerun':False,
        'new_independent_review':False,'new_paper_pages':0,'new_Datawhale_credit':False,'private_repo_check_tool':'5429b5','public_release':False,
        'pending':['video generation unit','unified and concluding multimodal units','direction17/model families/primary readings/Datawhale gaps','whole-book acceptance and authorized public release'],
        'handoff_history':prior['handoff_history'],'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
        'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}})
    print(json.dumps({'receipt':RECEIPT,'files_with_receipt':len(files)+1,'prior_preserved':len(preserved),'formal':ident(FORMAL),'site_content_pages':240,'model_runs':0},ensure_ascii=False))


if __name__=='__main__':main()
