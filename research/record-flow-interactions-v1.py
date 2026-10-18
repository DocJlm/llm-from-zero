"""Freeze six worked answers, bounded Vue interactions and real local browser evidence."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess

ROOT=Path(__file__).resolve().parents[1]
OUT='output/playwright/flow1615/'


def ident(path):
    b=(ROOT/path).read_bytes()
    return {'path':path,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}


def read(path):return json.loads((ROOT/path).read_text('utf8'))


def new_json(path,value):
    with (ROOT/path).open('x',encoding='utf8',newline='\n') as f:f.write(json.dumps(value,ensure_ascii=False,indent=2,allow_nan=False)+'\n')


def prepend(path,text):
    p=ROOT/path;b=p.read_bytes();cut=b.index(b'\n')+1
    p.write_bytes(b[:cut]+('\n'+text+'\n').encode()+b[cut:])


def main():
    parent='4aa677cb99a2319af4f329b249ced0cb3b99a0c9'
    assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=ROOT).decode().strip()==parent
    receipt='research/flow-interactions-acceptance-v1.json';assert not (ROOT/receipt).exists()
    prior_path='research/flow-section8-acceptance-v1.json';prior=read(prior_path)
    candidate='research/reading/multimodal-flow-course-candidate.md'
    component='docs/.vitepress/theme/components/FlowMatchingLab.vue'
    static=read('research/flow-interactions-static-v2.json')
    assert static['passed'] and static['candidate']==ident(candidate) and static['component']==ident(component)
    assert static['math']==781 and static['display_math']==99 and static['worked_exercises']==6
    numeric=read('research/flow-interactions-numeric-v1.json')
    assert numeric['exit_code']==0 and '# pass 10' in numeric['stdout'] and '# fail 0' in numeric['stdout']
    controls=read(OUT+'controls-v1.json');assert not controls['passed'] and len(controls['checks'])==24 and controls['error']=='Error: clipboard matches path'
    diagnosis=read(OUT+'clipboard-diagnosis.json');assert diagnosis['normalizedEqual'] and diagnosis['parsedEqual'] and diagnosis['parseError'] is None
    records=read(OUT+'records-v1.json');assert records['passed'] and len(records['checks'])==6
    visual=read(OUT+'visual-v1.json');mobile=read(OUT+'mobile-labels-v2.json')
    assert visual['passed'] and mobile['passed'] and len(visual['screenshots'])==17 and len(mobile['screenshots'])==5
    build=read(OUT+'build-v2.json');assert build['exit_code']==0 and build['source_identities_unchanged']
    for r in build['sources']:assert ident(r['path'])==r
    assert read(OUT+'build-v1.json')['exit_code']==0
    mutable={'HANDOFF.md','research/curriculum-multimodal.md','research/implementation-log.md','research/reading/multimodal-flow-intake-v1.md',
             'labs/111-flow-matching/README.md',candidate,'docs/.vitepress/theme/index.js'}
    preserved={r['path']:r for r in prior['prior_bound_files_preserved']+prior['files']+[ident(prior_path)] if r['path'] not in mutable}
    for name,row in preserved.items():assert ident(name)==row,name
    original_log=subprocess.check_output(['git','show',parent+':research/implementation-log.md'],cwd=ROOT)
    assert (ROOT/'research/implementation-log.md').read_bytes()==original_log
    marker='下方保留历史迁移记录。'.encode();history=(ROOT/'HANDOFF.md').read_bytes().split(marker,1)[1]
    assert {'bytes':len(history),'sha256':hashlib.sha256(history).hexdigest()}==prior['handoff_history']
    assert len(history)==12558
    initial=ROOT/'.playwright-cli/console-2026-10-18T08-33-59-956Z.log'
    assert initial.exists()
    with (ROOT/(OUT+'setup-failure-console.txt')).open('xb') as f:f.write(initial.read_bytes())
    replaced={'mobile-viewport-v1.png','v1-mobile-path.png','v1-mobile-coupling.png','v1-mobile-solver.png','v1-dark-390-solver.png'}
    selected=[n for n in visual['screenshots'] if n not in replaced]+mobile['screenshots']
    assert len(selected)==17
    images=visual['screenshots']+mobile['screenshots'];assert len(set(images))==22
    new_json(OUT+'screenshot-review-v1.json',{'scope':'all22 saved screenshots actually viewed;17 final selected after mobile SVG font correction',
        'all_images_viewed':[ident(OUT+n) for n in images],'selected':[ident(OUT+n) for n in selected],
        'superseded_mobile_labels':sorted(replaced),'review_observations':[
            'desktop six modes show labelled controls, equations and full-value records without clipping',
            'mobile table overflow is local and keyboard scrollable; root and component widths remain bounded',
            'initial mobile coordinate labels were small;24 SVG units render at14.87px on390px viewport',
            'new mobile point labels and axis labels stay inside viewBox and avoid point markers',
            'zero-return rate explicitly undefined, success input disabled; singular conversion visibly null',
            'dark plots and same-field versus numerical traces remain legible'],
        'full_component_capture':'same width, taller viewport; fixture nav hidden only during component captures',
        'real_viewport':'390x844 captures keep fixture navigation; full component images do not claim single-screen fit',
        'component_final':ident(component),'visual_correction':ident('research/flow-interactions-visual-correction-v1.json'),
        'scope_limit':'isolated six-widget fixture; formal chapter rendering, search and reading state not yet verified'})
    note='research/reading/multimodal-flow-interactions-v1.md'
    note_text='''# 1615六份解答、六类交互与作者全章复读

父4aa677cb99a2319af4f329b249ced0cb3b99a0c9，cb2455核洁净；上一轮与本轮均progress。采用frontend-design、Playwright、verification技能，保持VitePress/Vue与既有阅读主题。机制链是“控件→原创有限计算→数值/图→完整记录复制”，无后端API、模型服务或凭据需求；本轮不创建正式1615页面或公开站点。

## 题目与实现

候选追加六份完整题目/解答：二次与反向时钟的链式法则及Euler误差；条件平均与非零损失下界；噪声/数据/score的含义、权重与端点；准确高斯的一步Euler和一次中点偶合及加偏反例；有限配对下界、教师偏差与RF表格审计；W/B归约、失败分母、FP16成功时钟和内存载荷。题目数值明确给定，不冒充模型运行。

新增FlowMatchingLab.vue、utils/flow.mjs、data/flow-examples.json与主题import/注册。六模式分别插在1.14、2.3、3.10、4.17、5.10、8.14末尾。path采用四坐标端点/二维投影，时钟t=s、1−s、s²；average在同一个输入条件下改变标签概率；convert按真实系数导数转换，奇异端点保持null；coupling枚举四点24排列，直线和有偏教师均有明确范围；solver用原创建立的高斯解析场与3/8 RK4；denominator用给定标量梯度模拟rank归约及32计划槽计数，不运行DDP。

5d9a1e只读导出五份已存证据身份。Context7查询Vue官方useId、无障碍标签与computed采用片段，确认setup顶层ID、跨实例/SSR稳定性；来源为vuejs.org/api/composition-api-helpers、guide/best-practices/accessibility.html与guide/extras/reactivity-in-depth.html，不称整站阅读。所有模型作业、权重与GPU状态保持。

02b733新Node测试10/10通过，覆盖平方时钟有理数、有限差分链式导数、条件方差、全101时间点转换及端点拒绝、36/68/49配对成本、冻结Python输出对照、一次中点的特殊准确与bias反例、全可选NFE、空rank/有限差分梯度、投影边界及坏输入。没有重跑旧生产脚本。437adc初次静态781公式/99显示/8表/15来源与SFC编译通过；最后83312a补验最终字体、维护头和一处语义修正，数目保持。候选最终140343B，主线8节131小节＋6答案。

## 浏览器实际边界与失败保留

9459f3首次内联Python命令被PowerShell引号解析拒绝，尚未创建fixture。2fdba2已启动独立5186服务，20654会话经041ae1确认结束，初次浏览器看到404与模块错误。6dc01c用保存的Python脚本建立fixture，b72d3f确认VitePress因新增配置自动重载；没有因等待超时重启。源文件与身份在flow-local-preview-v1.json，最初console保留到setup-failure-console.txt。

905430/b544b8取得完整真实控件快照后才操作。cf1759实际控件24项通过，随后“复制文本逐字符一致”失败。cb251a显示Windows剪贴板把LF转成CRLF（path6976→7449字符），完整换行归一化文本与完整JSON相同。未改产品代码或删除字段；e8d82c只接续剩余六模式的键盘展开/实际剪贴板检查，6/6通过。原失败报告和脚本保留；此前24项不重跑，合计30项控件/记录通过。最终pageerror、console warning/error、requestfailed均空。

104622布局11项通过，实际1440×1000及390×844根/组件不横溢，路径与求解表键盘滚动187/217px；range键盘及焦点可见。指定文字的浅/深对比为5.3007/9.1345，不扩大为全站无障碍认证。先保存17PNG并全部查看，发现手机SVG刻度太小；c54c4c仅把移动端16改为24 SVG单位，计算、控件不变。aeda7b四项字体补验通过，实际14.87px、标签在图框内；新增5PNG也全看。最终采用17张（原12＋新5），总22张查看，精确清单在screenshot-review-v1.json。

58fcbc确认构建v1 exit0、194.37秒，fedd25确认最终v2 exit0、170.48秒；两次均源身份稳定，旧大chunk提示保留。它们是239内容＋7导航的兼容构建，不是未接入的1615整页验收。975665关闭本次flow1615浏览器；7481b1核PID9636命令包含tmp/flow-preview和5186后停止，仅本服务。388dd4的session3249 exit1来自主动停止；80008静态会话已83312a exit0，两个构建会话亦终结。没有活会话待poll。

## 作者完整复读

7a552d全文读六题前3份，4b208a全文读后三份；不是只检查标题或公式数量。44b666/30a34b全文读第1—2节，d4adfe第3节，1a3c55第4节，a64b6c/6bf097第5—6节，96caa6/78568c第7—8节；f3c750读前置信息、维护状态与修订句。范围合计八节131主小节和六份答案，属于作者审校，不称独立代理。

第4.16原句“教师一致性与数据正确性不能共用一个分母”不准确：两种比较可以使用同一批样本数。4322b7将其改成“必须分别选择比较对象”，前后身份和原句保存于editorial-correction-v1.json。其他旧正文只插入六组件，静态检查逆向还原该已记录修正后与父正文119641字节一致。移动字体修订和制作注记分别有独立修订清单，不改旧证据。

下一步直接正式1615接入、课程/相关导航与目录刷新、构建和全章浏览器验收（全部正文/六答案/六交互、搜索、书签、阅读恢复、桌面/手机/深色）。不要把本轮独立fixture验收冒充正式全页验收；本轮全章作者阅读已完成，不需无理由再做同样通读。B/C/D全模型/设备作业继续not_started/null/runtimefalse；Guide剩余60页、Multisample正文和Datawhale/家族/后续17方向范围不缩减。f3c750核仓库PRIVATE，持续私有commit/push；完整首版通过后才公开。
'''
    with (ROOT/note).open('x',encoding='utf8',newline='\n') as f:f.write(note_text)
    author='research/reading/multimodal-flow-author-review-full-v1.json'
    new_json(author,{'type':'author full chapter read, not independent review','candidate':ident(candidate),
        'readback_tools':{'sections1':'44b666','sections2':'30a34b','sections3':'d4adfe','sections4':'1a3c55','sections5':'a64b6c',
                         'sections6':'6bf097','sections7':'96caa6','sections8':'78568c','exercises1_3':'7a552d','exercises4_6':'4b208a','frontmatter_and_correction':'f3c750'},
        'sections':8,'main_subsections':131,'worked_exercises':6,
        'adopted_correction':ident('research/flow-interactions-editorial-correction-v1.json'),
        'findings':['clock chain rule aligns with path widget','conditional and marginal labels kept separate','endpoints retain singularity',
                    'straight conditional paths do not prove globally optimal or accurate learned flow','midpoint exact endpoint is a special symmetry case',
                    'numerical accuracy and model quality use separate references','weighted loss normalizes by valid count','memory payload is not measured peak'],
        'independent_agent':False,'new_paper_or_Datawhale_credit':False,'pending':['formal page integration','full-page build/browser/search/bookmarks/reading state']})
    p=ROOT/'labs/111-flow-matching/README.md';b=p.read_bytes()
    pairs={
        '目前八节候选正文、A读者入口与B/C/D完整设计已完成本轮制作，六题解答、交互和正式网页验收尚待。':'目前八节候选正文、六份完整解答、六类交互及作者全章复读已完成；A读者入口和B/C/D完整设计保持，正式网页接入与整页验收尚待。',
        'A操作指南与1615第7—8节已经补齐读者路线；下一步完成六题解答、交互、全章复读与正式网页验收。':'A操作指南、1615八节、六份解答和六类交互已完成作者复读与局部交互验证；下一步正式1615接入与全页验收。'}
    for old,new in pairs.items():assert b.count(old.encode())==1; b=b.replace(old.encode(),new.encode(),1)
    anchor='## 从这里开始：四个数、一个准确场、一份原报告'.encode()
    addition='网页交互新增10项数值检查与30项实际控件/记录检查，手机与深色图已查看；旧实验报告不重跑。具体范围、保留的剪贴板换行比对失败与修订链见[交互及作者审校记录](../../research/reading/multimodal-flow-interactions-v1.md)。正式课程页尚未接入，局部组件验证不等于全页验收。\n\n'.encode()
    assert b.count(anchor)==1;p.write_bytes(b.replace(anchor,addition+anchor,1))
    progress='> 2026-10-18 1615六答案/六交互与全章作者复读：候选140343B/SHAf2780dbcc4de8f192980d137c2946cb3ab24b64ac4c492ec3d9a541e070818b1，八节131小节＋六完整答案；781公式/99显示/8表/15来源严格通过。原创Vue六模式10数值、30控件/复制检查完成，22PNG全看，最后17采用；手机SVG文字放大，原CRLF比对失败保持。八节与六题全文作者复读，修4.16比较对象表述。两次兼容构建通过，239+7保持；接收flow-interactions-acceptance-v1.json。下一步正式1615接入及整页搜索/书签/阅读状态验收。Goal active，私有push，未公开。\n>\n'
    for name in ('research/curriculum-multimodal.md','research/reading/multimodal-flow-intake-v1.md'):prepend(name,progress)
    handoff=f'''> **最新续作定位（2026-10-18，1615六解答/六交互/全章复读）**：Goal active。父{parent}，cb2455核开始洁净；上一轮与本轮均progress。接收research/flow-interactions-acceptance-v1.json；f3c750核PRIVATE。完整首版未完成，继续私有备份。
>
> **下一步直接正式1615接入与整页验收**：候选research/reading/multimodal-flow-course-candidate.md已完成八节131主小节、六完整答案与六FlowMatchingLab插入。先读multimodal-flow-interactions-v1.md和flow-author-review-full-v1.json；正式docs/zh-cn/course/16-multimodal/flow-matching.md仍不存在。接入去除制作注记，补相关导航/课程索引、刷新catalog、构建并对整页正文/答案/交互、搜索、书签、阅读恢复、手机/深色实际验收。已有独立组件/数值和全章作者阅读不要无理由重跑；没有16xx新代理授权。
>
> **最终候选**140343B/SHAf2780dbcc4de8f192980d137c2946cb3ab24b64ac4c492ec3d9a541e070818b1；83312a严格781公式/99显示/8表/15来源，SFC无错。前八节除六组件插入和4.16一处“分母→比较对象”修正外原119641bytes可逆恢复。三个correction/status JSON保留首版静态身份链。FlowMatchingLab.vue28369B/SHAda37eb5d0d669ad5a3d11980f5e851d3c3e6f5b6d5ac6f64174d7cd1314ba860，utils10706B/SHA5d2a25573d2db5988908b602072d5864cd28948e5dc55d68a775441910aeba81；data五份旧证据身份只读。
>
> **实际检查**02b733新Node10/10；cf1759真实控件24过后CRLF逐字符断言失败，cb251a诊断LF→Windows CRLF且完整JSON同，e8d82c只补六复制/键盘记录项通过。无产品计算修正，旧24不重跑。104622布局11项通过；17PNG全看后移动SVG字16→24，aeda7b补4项实际14.87px/包含边界，5新PNG全看。总22查看、最终17选用清单output/playwright/flow1615/screenshot-review-v1.json。指定浅/深对比5.30/9.13，非全站认证。错误/警告/请求失败在有效fixture测试内全空。
>
> **作者全文审阅完成**1—2节44b666/30a34b，3—4节d4adfe/1a3c55，5—6节a64b6c/6bf097，7—8节96caa6/78568c；六题7a552d/4b208a，前言及修正f3c750。不是独立代理。4.16旧句不能共用分母不准确，两指标可共用样本数；4322b7改为必须分别选择比较对象。其余旧正文保持。
>
> **构建/进程**58fcbc v1 exit0/194.37秒，fedd25最终v2 exit0/170.48秒，源身份各稳定，大chunk原提示保留；均是现有239+7兼容，不是正式1615全页。9459f3初次PS引号失败与浏览器404/重载错误保持；6dc01c保存脚本建fixture后正常。975665关本次browser flow1615；7481b1核PID9636是5186/本fixture后停止，388dd4 session3249 exit1为主动终止。20654、46832、18274、80008均已终结，无待poll会话。
>
> B/C/D模型、GPU、生成、质量仍not_started/null/runtimefalse，旧110报告未重跑，A13入口检查保留。无新增论文/源码整读或Datawhale信用；Guide仍23/83页、余60页，Multisample摘要边界不变。HANDOFF历史12558B固定、implementation-log仅追加。全17方向/家族/原文/Datawhale与最终首版公开范围不缩减。
>
'''
    prepend('HANDOFF.md',handoff)
    p=ROOT/'HANDOFF.md';before,hist=p.read_bytes().split(marker,1)
    before=before.replace('最新续作定位（2026-10-18，1615八节与A读者入口）'.encode(),'此前续作定位（2026-10-18，1615八节与A读者入口）'.encode(),1)
    p.write_bytes(before+marker+hist);assert hist==history
    entry=f'''

## 2026-10-18：1615六份解答、六类交互与作者全章复读

父{parent}，cb2455核洁净；上一轮与本轮均progress。新增六完整题/答和FlowMatchingLab六模式、utils/data及主题注册，数据五份证据只读，Context7仅Vue useId/标签/computed采用片段。02b733新Node10/10通过，无旧生产程序重跑或模型运行。候选140343B、8节131主小节＋6答案；83312a最终781公式/99显示/8表/15来源与SFC通过。

9459f3内联PS引号失败后首次fixture404及重载console保留，6dc01c保存脚本修建fixture，现有server自动重载。905430/b544b8先取真实快照。cf1759控件24项通过，复制逐字符断言因Windows CRLF失败；cb251a完整文本归一化与JSON相同，e8d82c只续六复制项通过。原失败不覆盖。104622布局11项，17PNG全看后c54c4c只放大手机SVG字，aeda7b四项补验、5新PNG全看；22总看、17最终采用，清单绑定源与SHA。数值/控件不因CSS修订重跑。

全章作者逐段复读：44b666/30a34b/d4adfe/1a3c55/a64b6c/6bf097/96caa6/78568c，六题7a552d/4b208a，f3c750前言与修订。4.16将不能共用分母改为分别选择比较对象，保留可逆修订记录；其余旧正文仅六组件插入。不是独立审阅，无新Datawhale/论文阅读信用。

58fcbc构建v1 exit0/194.37秒，fedd25最终v2 exit0/170.48秒，两次源身份稳定、旧大chunk提示保留。仍239内容+7导航，正式1615不存在，局部fixture不替代全页。975665关浏览器，7481b1核本预览PID9636后停止，388dd4 session3249 exit1为主动终止；其余句柄全已完成。

接收flow-interactions-acceptance-v1.json。下一步正式1615接入、导航目录与全页正文/答案/交互/搜索/书签/阅读恢复/手机深色验收。f3c750核PRIVATE，持续commit/push；Goal active，完整17方向/家族/原文/Datawhale与首版公开目标不缩减。B/C/D全模型/资源runtimefalse，A及旧报告失败保持，历史后缀12558B不动。
'''
    with (ROOT/'research/implementation-log.md').open('ab') as f:f.write(entry.encode())
    assert (ROOT/'research/implementation-log.md').read_bytes().startswith(original_log)
    changed=subprocess.check_output(['git','diff','--name-only','-z'],cwd=ROOT).split(b'\0')
    new=subprocess.check_output(['git','ls-files','--others','--exclude-standard','-z'],cwd=ROOT).split(b'\0')
    files=sorted({b.decode('utf8') for b in changed+new if b})
    allowed=('docs/.vitepress/theme/components/FlowMatchingLab.vue','docs/.vitepress/theme/utils/flow.mjs','docs/.vitepress/theme/data/flow-examples.json',
             'tests/flow-interactions.test.mjs','output/playwright/flow1615/','research/flow-interactions-','research/flow-local-preview-',
             'research/reading/multimodal-flow-interactions-','research/reading/multimodal-flow-author-review-full-',
             'research/check-flow-interactions-','research/create-flow-preview-','research/run-flow-','research/record-flow-interactions-')
    assert all(p in mutable or p.startswith(allowed) for p in files),files
    new_json(receipt,{'created_at':datetime.now(timezone.utc).isoformat(),'parent':parent,'goal_status':'active',
        'previous_goal_turn_classification':'progress','current_goal_turn_classification':'progress',
        'scope':'six full answers, six bounded Vue interactions, local browser verification and full author chapter review',
        'candidate':ident(candidate),'component':ident(component),'static':ident('research/flow-interactions-static-v2.json'),
        'numeric_checks':10,'browser_control_and_record_checks':30,'layout_checks':11,'mobile_label_followup_checks':4,
        'initial_clipboard_assertion_failure_retained':True,'all_screenshots_viewed':22,'selected_screenshots':17,
        'author_review':ident(author),'research_note':ident(note),'screenshot_review':ident(OUT+'screenshot-review-v1.json'),
        'final_compatibility_build':ident(OUT+'build-v2.json'),'formal1615':False,'site_content_pages':239,'site_navigation_pages':7,
        'model_weight_downloads':0,'learned_model_runs':0,'optimizer_updates':0,'GPU_used':False,'DDP_executed':False,
        'old_completed_checks_rerun':False,'new_independent_review':False,'new_paper_pages':0,'new_Datawhale_credit':False,
        'private_repo_check_tool':'f3c750','public_release':False,
        'pending':['formal1615 integration/navigation/catalog','full-page build/browser/search/bookmarks/reading-state validation','remaining full-book goal'],
        'handoff_history':prior['handoff_history'],'prior_bound_files_preserved':list(preserved.values()),'files':[ident(p) for p in files],
        'staged_validation':{'expected_files_with_receipt':len(files)+1,'require_index_exact_bytes':True}})
    print(json.dumps({'receipt':receipt,'files_with_receipt':len(files)+1,'preserved':len(preserved),'candidate':ident(candidate),'model_runs':0},ensure_ascii=False))


if __name__=='__main__':main()
