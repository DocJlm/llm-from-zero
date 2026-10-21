"""Close the bounded formal-page batch without claiming the first edition is complete."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/chatglm-formal-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip();assert parent=='36043c10d39b51fccab87093ac14c5738a08ffe3'
reports={name:read(O/file) for name,file in [('static','static-v1.json'),('package','package-check-v1/report.json'),('browser','browser-summary.json')]}
assert all(r['passed'] for r in reports.values())
build=read(O/'build-v2-result.json');assert build['exit_code']==0
tests=(O/'tests-v1.log').read_text(encoding='utf-8-sig');assert '# tests 256' in tests and '# pass 256' in tests and '# fail 0' in tests
visual=read(O/'visual-review.json');preflight=read(O/'visual-preflight.json');assert len(visual)==32 and len(preflight)==30
for row in visual+preflight+read(O/'final-ui-source-lock.json'):
    b=(R/row['path']).read_bytes();assert len(b)==row['bytes'] and sha(b)==row['sha256']
cleanup=read(O/'cleanup.json');assert cleanup['browser_closed'] and not cleanup['port_listening']
package=read(O/'package-v1.json');assert package['members']==28 and package['bytes']==185495
assert sha((R/package['archive']).read_bytes())==package['sha256']==reports['browser']['archive_sha256']
old={n:(O/'before'/n).read_bytes() for n in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']}
for n,b in old.items():assert (R/n).read_bytes()==b,n
tail=old['HANDOFF.md'][-12558:];assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (R/'research/chatglm-formal-acceptance-v1.json').exists()
inbox=read(R/'research/model-source-inbox.json')
def find(v):
    if isinstance(v,dict):
        if v.get('family')=='GLM':return v
        for x in v.values():
            r=find(x)
            if r is not None:return r
    elif isinstance(v,list):
        for x in v:
            r=find(x)
            if r is not None:return r
family=find(inbox);assert family is not None
entry=next(x for x in family['entries'] if x['name']=='ChatGLM to 2024 GLM-4')
entry['state']='primary_reading_preserved_formal_model_paper_lab128_two_interactions_and_portable_v1_bounded_acceptance_done'
entry['formal_pages']=['docs/zh-cn/models/chatglm-glm4.md','docs/zh-cn/papers/chatglm.md','docs/zh-cn/labs/chatglm-context-budget.md']
entry['formal_acceptance']='chatglm-formal-acceptance-v1.json'
family['state']='original_glm_glm130b_and_chatglm_2024_formal_done_modern_glm_and_visual_extension_pending'
family['next']='已完成原GLM、GLM-130B及ChatGLM→2024 GLM-4三批正式入口与对应Lab126—128。直接继续现代GLM原报告/视觉分支，先核旧阅读；0414/4.1V只读过现代README入口，GLM-5既有README/API局部记录不等于报告全文。Lab128模型测量90格/90预热/270计量仍仅设计。完整其他家族/多模态/通读/整书目标继续。'
family['reading_records'].append('reading/chatglm-formal-v1.md');family['last_checked']='2026-10-21'
b=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode();prior=old['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):b=b.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(b)
n='research/first-edition-remaining-20261021.md';s=old[n].decode('utf-8')
a='> 本表2026-10-21续更：ChatGLM报告19页/4图10表、固定发布物指定范围、两篇制作稿与Lab128 CPU/完整系统设计完成本批检查，尚未接站，仍273内容+7导航。下一项三正式页、KV组/预算交互及读者包，再继续现代GLM报告/分支；下列历史台账/十包盘点计数保持原版本范围。'
b='> 本表2026-10-21续更：ChatGLM历史模型/带读/Lab128三页、KV分组/预算两交互及v1包完成本批有界验收；跨页搜索锚点因异步布局偏移已在该组件修复，仍需全站总审。当前276内容+7导航，下一现代GLM原报告/视觉分支；下列历史台账/十包盘点计数保持原版本范围。'
assert s.count(a)==1;s=s.replace(a,b,1)
s=s.replace('180课程、21模型专题、33原文带读、38实验页、1资源页、7导航页，合273内容+7导航','180课程、22模型专题、34原文带读、39实验页、1资源页、7导航页，合276内容+7导航',1)
s=s.replace('当前21个model入口','当前22个model入口',1).replace('当前没有GLM、MiniMax','已有GLM历史入口，现代演进待续；当前没有MiniMax',1).replace('33个paper入口','34个paper入口',1)
a='下一项将ChatGLM论文制作稿、2023—2024 GLM家族制作稿与Lab128接成三正式页、KV组/预算交互和可迁移包并验收（reading/chatglm-primary-v1.md）。本批新增1论文全文，34文件记录分全文/完整差异/区段/重复；既有45条记录仅对账不重授信用。系统计划最多90格/90预热/270计量均未执行。随后继续0414/4.1V、现代GLM-5原报告和其他分支；不能用已读现代README代替报告。'
b='下一项继续0414/4.1V、现代GLM-5原报告与视觉等分支，先核旧阅读，不用已读现代README代替报告。ChatGLM/2024家族/Lab128三正式页与两互动、v1包已完成本批有界验收（reading/chatglm-formal-v1.md）；阅读范围沿primary台账，不重复计1篇全文或45旧记录。Lab128系统90格/90预热/270计量均仅设计。'
assert s.count(a)==1;s=s.replace(a,b,1)
s=s.replace('Inter预加载、大chunk及搜索体积/初始化性能总审','Inter预加载、大chunk及搜索体积/初始化性能、其他异步交互的跨页锚点总审',1)
(R/n).write_bytes(s.encode('utf-8'))
insert='''

> **最新续作定位（ChatGLM三页与Lab128正式接站）**：2026-10-21，Goal active，父36043c10。历史模型/带读各8节6答案、带读4公式、Lab128六节，KV分组/预算两交互和28成员v1包完成本批有界验收。当前180课程/22模型/34带读/39实验/1资源=276内容+7导航。见research/reading/chatglm-formal-v1.md和chatglm-formal-acceptance-v1.json。
>
> **实际检查**：新增6测试合全站256通过；独立Python42状态，最终浏览器1344映射格/294条件数值、4预算20数值、非法/零/超上限/键盘分支。包仓库外2成功2拒绝，九科学原件未改，0模型/分词/GPU；90格/90预热/270测量仍仅设计。最终build-v2成功269.28秒（命令272.384秒），大chunk提示保留。包185495B SHA 982860a512b5077ce4e0f05f7b8a1717acbeb0d9a82ea41bd4c993dc3cca4d31。
>
> **修复与网页**：初检搜索hash正确但异步交互撑高上方布局，目标top1205.71875px，改该轻量组件同步注册后最终123.71875px；初检失败/原代码/30图保留。最终新会话32图实看，12答案4公式、22px/5000px书签、收藏阅读库、回车回顶、三查询/第4节、手机表内横滚通过。133响应200/304、无页面/控制台错误警告；1ZIP导航ERR_ABORTED对应真实下载同SHA，原严格门false保留并分类。
>
> **直接下一步**：官方现代GLM原报告/视觉分支，核已读README与Datawhale范围再接原文；不重读或重授原GLM/130B/ChatGLM全文。0414/4.1V与GLM-5仍未完整，其他家族、多模态、Datawhale实际通读/Notebook/练习和全书目标不缩减。其他异步组件跨页锚点与Inter/大chunk/TTS词窗再分发仍待整书总审。
>
> **收尾**：chatglmformal已关；初预览34644核ticks停止，最终工具监管PTY75614以Ctrl-C/Y结束，4198无监听，构建/CPU无待poll。复合后台预览命令一次policy拒绝后使用监管PTY完成，无再次授权。无权重/依赖安装/收费/新代理；B听核沿用；首LF/历史12558B/日志追加保持，上游ignored，私有持续同步，Goal不可complete。
>
'''.encode('utf-8')
b=old['HANDOFF.md'];i=b.index(b'\n')+1;(R/'HANDOFF.md').write_bytes(b[:i]+insert+b[i:]);assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-21：ChatGLM三正式页、KV交互、读者包与跨页锚点修复

父36043c10d39b51fccab87093ac14c5738a08ffe3。历史模型/带读各8节6答案，带读4公式，Lab128六节，两交互、相关课与索引互链完成；正式目录180课程/22模型/34带读/39实验/1资源=276内容+7导航。上批19页/4图10表和34文件范围沿用，新增全文信用0，现代GLM与视觉分支仍未完成。

独立Python逐层逐组42状态与JS一致，新增6测试合256通过；注册修复后未改算术逻辑，未重复全套单测。最终浏览器42状态1344映射格/294数值条件字段，4预算20数值/状态，4非法、零输入、超模型和键盘增一/选择通过；两页12答案4公式。28成员185495B v1包SHA 982860a512b5077ce4e0f05f7b8a1717acbeb0d9a82ea41bd4c993dc3cca4d31，包内相对依赖/扩展名闭合、27manifest身份与许可一致，仓库外中文路径2成功2拒绝，9科学原件不变；0模型前向/分词/GPU。系统90格/90预热/270计量仍仅设计。

初build-v1成功288秒但跨页搜索发现真实偏移：hash正确、异步交互后撑高使第4节top1205.71875px。改ChatGlmContextLab同步导入/注册，不放宽断言；最终build-v2成功269.28秒（命令272.384），新会话同流程top123.71875px。原注册/失败日志/初检30PNG保留；最终32PNG逐张查看，共62。1365/390浅与320深、表内横滚无页面溢出、22px字号、5000px书签恢复、收藏库/回车回顶和三搜索通过。133响应200/304、页面及控制台错误警告0；1ZIP导航ERR_ABORTED与完整保存同SHA下载对应，原严格门false保留，不称零失败请求。六HTTP资产字节一致。

复合后台预览+goto曾仅被policy报blocked拒绝，改工具监管PTY完成。初预览34644按创建ticks停；最终PTY75614 Ctrl-C/Y终态，4198无监听；chatglmformal关闭，构建/CPU均无待poll。无权重/新依赖/收费/新代理，B听核沿用。下一现代GLM报告/视觉分支与完整其他家族、阅读和全书；其他异步交互跨页锚点、Inter、大chunk、音频许可等继续总审。首LF/历史12558B/日志原前缀保留，持续私有提交，Goal active。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(old['research/implementation-log.md']+append)
acceptance={'passed':True,'parent_commit':parent,'date':'2026-10-21','scope':'same-author bounded formal ChatGLM three-page/two-interaction/package acceptance, not complete family or first edition',
 'formal_content':276,'navigation':7,'new_formal_pages':3,'new_full_reading_credit':0,'node_tests_passed':256,'new_node_tests':6,
 'tests_repeated_after_registration_only_fix':False,'final_browser_source_locked':True,'checks':reports,'final_build':build,'final_build_reported_seconds':269.28,
 'preflight_build_reported_seconds':288,'final_viewed_screenshots':32,'preflight_viewed_screenshots':30,'visual_review':visual,'package':package,
 'scientific_originals_unchanged':9,'CPU_package_successes':2,'CPU_package_expected_refusals':2,'model_forwards':0,'GPU_runs':0,'new_agents':0,
 'planned_system_cells':90,'planned_warmups':90,'planned_measurements':270,'cleanup':cleanup,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_prefix_preserved':True,
 'next':'Modern GLM primary reports and visual branches with prior-reading reconciliation; continue all other families, Datawhale and complete first-edition requirements.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(R/'research/chatglm-formal-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'formal_content':276,'navigation':7,'goal_status':'active','historical_tail_preserved':True,'log_prefix_preserved':True}))
