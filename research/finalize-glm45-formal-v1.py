"""Save bounded formal-page acceptance while preserving all remaining first-edition work."""
from pathlib import Path
import hashlib,json,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glm45-formal-v1'
read=lambda p:json.loads(p.read_bytes());sha=lambda b:hashlib.sha256(b).hexdigest()
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip();assert parent=='fa3effd3093eff092eb8a672fd48ec12ff0ae04c'
checks={k:read(O/p) for k,p in [('static','static-v1.json'),('package','package-check-v1/report.json'),('browser','browser-summary.json')]}
assert all(v['passed'] for v in checks.values())
build=read(O/'build-v1-result.json');assert build['exit_code']==0
tests=(O/'tests-v2.log').read_text(encoding='utf-8');assert '# tests 262' in tests and '# pass 262' in tests and '# fail 0' in tests
assert read(O/'tests-v2-result.json')['exit_code']==0
visual=read(O/'visual-review.json');assert len(visual)==34
for row in visual+read(O/'final-ui-source-lock.json'):
 b=(R/row['path']).read_bytes();assert sha(b)==row['sha256'] and len(b)==row['bytes']
for row in checks['static']['pages']:assert sha((R/row['path']).read_bytes())==row['sha256']
cleanup=read(O/'cleanup.json');assert cleanup['browser_closed'] and not cleanup['port_listening'] and cleanup['pending_build_or_cpu_sessions']==0
package=read(O/'package-v1.json');assert package['members']==25 and package['bytes']==164881
assert sha((R/package['archive']).read_bytes())==package['sha256']==checks['browser']['archive_sha256']
old={n:(O/'before'/n).read_bytes() for n in ['HANDOFF.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md']}
for n,b in old.items():assert (R/n).read_bytes()==b,n
tail=old['HANDOFF.md'][-12558:];assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
acceptance=R/'research/glm45-formal-acceptance-v1.json';assert not acceptance.exists()
inbox=read(R/'research/model-source-inbox.json')
def find(obj):
 if isinstance(obj,dict):
  if obj.get('family')=='GLM':return obj
  for v in obj.values():
   found=find(v)
   if found is not None:return found
 elif isinstance(obj,list):
  for v in obj:
   found=find(v)
   if found is not None:return found
family=find(inbox);assert family is not None
entry=next(x for x in family['entries'] if x['name']=='GLM-4.5 and Air')
entry['state']='primary_reading_preserved_formal_model_paper_lab129_two_interactions_and_portable_v1_bounded_acceptance_done'
entry['formal_pages']=['docs/zh-cn/models/glm45.md','docs/zh-cn/papers/glm45.md','docs/zh-cn/labs/glm45-reward-gradients.md']
entry['formal_acceptance']='glm45-formal-acceptance-v1.json'
entry['correction']='The authored theta0 example has sequence objective 0 and token objective log(2)/4; original CPU values were correct. Draft and formal explanation clarified, old versions retained.'
family['state']='original_glm_glm130b_chatglm_and_glm45_formal_done_visual_and_other_modern_glm_pending'
family['next']='GLM-4.5三正式页/两交互/Lab129包完成本批有界验收，继续GLM-V2507.01006v6原文及4.1V/4.5V/后续视觉版本。先核既有Datawhale和官方范围，不能把七旧记录或只核摘要算新全文。之后其他现代GLM与所有剩余家族/多模态/通读/整书总验收；Lab129真实模型训练仍仅设计。'
family['reading_records'].append('reading/glm45-formal-v1.md');family['last_checked']='2026-10-22'
b=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8');prior=old['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):b=b.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(b)
n='research/first-edition-remaining-20261021.md';s=old[n].decode('utf-8')
a='> 本表2026-10-22续更：GLM-4.5报告26页/13图12表、固定发布物范围、两篇制作稿与Lab129 CPU/单至四GPU训练设计完成本批检查，尚未接站，仍276内容+7导航。下一三正式页/奖励归约互动/读者包，再GLM-V最新v6等现代分支；下列历史台账/十包盘点计数保持原版本范围。'
b='> 本表2026-10-22续更：GLM-4.5模型/带读/Lab129三页、两处奖励归约交互和v1包完成本批有界验收；讲解中两种目标值混淆已更正，科学程序原件无改。当前279内容+7导航，下一GLM-V最新v6原文及视觉分支；下列历史台账/十包盘点计数保持原版本范围。'
assert s.count(a)==1;s=s.replace(a,b,1)
s=s.replace('180课程、22模型专题、34原文带读、39实验页、1资源页、7导航页，合276内容+7导航','180课程、23模型专题、35原文带读、40实验页、1资源页、7导航页，合279内容+7导航',1)
s=s.replace('当前22个model入口','当前23个model入口',1).replace('34个paper入口','35个paper入口',1)
a='下一项将GLM-4.5论文/模型制作稿和Lab129接成三正式页、奖励均值/两种归约/环境mask互动和可迁移包，再做网页验收（reading/glm45-primary-v1.md）。本批原报告26页13图12表实际读完；19文件=13全文1区段5重复，7旧Datawhale条目仅对账；CPU每次14目标反向/标量更新，合三成功运行42次，0语言模型/GPU。未来3SFT/6RL及49152四类采样均为设计。之后继续GLM-V v6、0414、现代GLM-5和视觉等分支，不用博客JS壳或README代替原报告。'
b='下一项GLM-V2507.01006v6原报告与4.1V/4.5V/后续视觉分支，先核旧阅读，然后其他现代GLM/GLM-5及全部家族。GLM-4.5三正式页/两交互/25成员v1包完成本批有界验收（reading/glm45-formal-v1.md）；原26页13图12表与19文件范围沿用，7旧Datawhale仅对账，不新增全文信用。纠正两种目标值混淆，科学程序原件无改；新增84标量反向/更新非语言模型训练。3SFT/6RL和49152四类主采样仍仅设计，博客JS壳/README不代替报告。'
assert s.count(a)==1;s=s.replace(a,b,1);(R/n).write_bytes(s.encode('utf-8'))
insert='''

> **最新续作定位（GLM-4.5三正式页与Lab129）**：2026-10-22，Goal active，父fa3effd3。模型/带读各8节6答案，带读4公式，Lab129六节；两处奖励归约/环境mask交互和25成员v1包完成本批有界验收。当前180课程/23模型/35带读/40实验/1资源=279内容+7导航。见research/reading/glm45-formal-v1.md和glm45-formal-acceptance-v1.json。
>
> **实际检查**：新增6测试合全站262通过；28状态×两归约CPU参考56反向/更新，包仓库外2成功2拒绝另28，共本批84标量反向/更新，5科学原件无改。两交互各28状态，896数值/56条件；12答案4公式、22px/5000px书签/收藏库/回车回顶、三查询及第5节top123.975通过。build-v1成功413.04秒（命令423.463），大chunk提示保留。
>
> **更正与证据**：主例sequence目标为0，token为log(2)/4约.173287，不是都为0；梯度仍+.125/−.0625。原CPU已正确，只改稿件与README解释，旧稿/初测留存。一次浮点严格相等差2.8e−17改明确1e−15容限，机制CPU核对保持1e−12。一次旧e10引用失效刷新成功，产品无改。34PNG全部实看；155响应200/304，0页面/控制台错误警告，1ZIP导航ERR_ABORTED对应下载同SHA，原严格门false保留。
>
> **包与边界**：25成员164881B，SHA 098bfdaf40fcbb6be33fc68a634dce63f5b2f99a42e6ae67fa6658eb3a53498a，6HTTP资产一致。新全文阅读信用0，原26页13图12表/19文件和7旧条目范围沿用。3SFT/6RL/240RL更新/49152四类主采样均仅设计，另有SFT验证/固定批次/OOD成本；0模型前向/训练/分词/采样/GPU/权重/依赖安装/收费/新代理。
>
> **直接下一步**：GLM-V2507.01006v6原文与4.1V/4.5V/后续视觉分支，先核既有Datawhale/官方范围；目前仅元数据摘要。博客仍JS壳未通读。继续其他现代GLM与所有剩余家族、多模态、Datawhale正文/Notebook/练习/媒体和整书总验收，范围不缩减。
>
> **收尾**：glm45formal已关；监管PTY86721 Ctrl-C退出1，4198无监听，build/CPU/脚本无待poll。B完整听核沿用；首LF/历史12558B/实施日志原前缀保留，上游ignored。Inter/大chunk/其他异步锚点/TTS词窗再分发等全书余项保留，私有持续commit/push，Goal不可complete。
>
'''.encode('utf-8')
b=old['HANDOFF.md'];i=b.index(b'\n')+1;(R/'HANDOFF.md').write_bytes(b[:i]+insert+b[i:]);assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-22：GLM-4.5三正式页、奖励归约交互与Lab129读者包

父fa3effd3093eff092eb8a672fd48ec12ff0ae04c。模型/带读各8节6答案，带读4公式、实验6节，两同步交互、目录/课程/历史模型正反链接完成；正式180课程/23模型/35带读/40实验/1资源=279内容+7导航。原26页13图12表与19文件范围继承，七Datawhale旧条目仅对账，新全文信用0。

纠正原制作稿主例目标值混淆：sequence0，token=log(2)/4约.173287，梯度+.125/−.0625不变。CPU原程序/报告正确，改正式稿/原稿/LabREADME解释并保留before-correction，primary历史验收不篡改、阅读记录前附更正。初测浮点严格相等有2.8e−17差，留旧测试和失败日志、改1e−15容限；56CPU比对维持1e−12。全站262测试（新6）通过。

原CPU实现生成28UI状态两归约参考，真实56反向/标量更新；网页两实例各28状态896显示数值/56条件，空白/越界/键盘/错误环境mask/复位通过。25成员164881B v1包SHA 098bfdaf40fcbb6be33fc68a634dce63f5b2f99a42e6ae67fa6658eb3a53498a，完整相对依赖与8扩展名规范；仓库外2成功2拒绝另28反向/标量更新，5科学原件无改、设计原件不变。本批84标量更新，语言模型前向/训练/分词/生成/GPU为0。3SFT/6RL/240RL更新/49152四类采样和额外SFT验证/固定批次/OOD全是设计。

build-v1成功413.04秒（全命令423.463），大chunk提示保留，未关闭死链。34原PNG逐张看，1365桌面/390浅/320深、表内横滚、12答案4公式、22px/5000px恢复、收藏阅读库/键盘回顶/三搜索通过；第5节跨页锚点top123.975。155响应140次200/15次304，页面/控制台错误警告0；一ZIP导航ERR_ABORTED对应完整下载同SHA，原严格门false按证据分类。旧e10一次无效，刷新快照用f4e10成功，无产品改动。

glm45formal关闭，预览PTY86721 Ctrl-C终态退出1，4198无监听，无待poll；无新代理/依赖/费用，B听核沿用。下一GLM-V v6原文/视觉分支及其他现代GLM、全部其他家族/Datawhale/整书要求；博客只JS壳、视觉只摘要，不冒充全文。首LF/末12558B历史/日志原前缀保留，持续私有同步，Goal active。详reading/glm45-formal-v1.md和glm45-formal-acceptance-v1.json。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(old['research/implementation-log.md']+append)
write(acceptance,{'passed':True,'date':'2026-10-22','parent_commit':parent,
 'scope':'same-author bounded GLM-4.5 three-page, two-interaction, portable package acceptance; not full family or first edition',
 'formal_content':279,'navigation':7,'new_formal_pages':3,'new_full_reading_credit':0,'node_tests_passed':262,'new_node_tests':6,
 'checks':checks,'build':build,'build_reported_seconds':413.04,'viewed_screenshots':34,'visual_review':visual,'package':package,
 'ui_reference_CPU_backward_calls':56,'package_CPU_backward_calls':28,'total_new_scalar_updates':84,'scientific_originals_unchanged':5,
 'package_successes':2,'package_expected_refusals':2,'model_forwards':0,'language_model_updates':0,'tokenizer_runs':0,'sampled_responses':0,'gpu_runs':0,
 'new_agents':0,'weights_downloaded':0,'planned_SFT_runs':3,'planned_RL_runs':6,'planned_RL_updates':240,'planned_four_sampling_parts_total':49152,
 'cleanup':cleanup,'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_prefix_preserved':True,
 'retained_failures':['research/glm45-formal-v1/test-v1-float-equality-failed.log','research/glm45-formal-v1/browser-search-open.log'],
 'next':'Read GLM-V v6 primary report and visual branches after prior-reading reconciliation; continue all modern families, Datawhale and full-edition acceptance.',
 'goal_status':'active','required_visibility':'PRIVATE'})
print(json.dumps({'passed':True,'formal_content':279,'navigation':7,'goal_status':'active','historical_tail_preserved':True,'log_prefix_preserved':True}))
