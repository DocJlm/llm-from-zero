"""Persist bounded final-site evidence and advance the intact family/edition queue."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glm130b-formal-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'));sha=lambda b:hashlib.sha256(b).hexdigest()
write=lambda p,v:p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R).decode().strip();assert parent=='b4b43fe737b354ddcc914032cbe0632ce88859ea'
build=read(O/'build-v2-result.json');static=read(O/'static-v3.json');package=read(O/'package-check-v3/report.json');browser=read(O/'browser-summary.json');cleanup=read(O/'cleanup.json');ui=read(O/'ui-cpu-reference-v1.json')
assert build['exit_code']==0 and static['passed'] and package['passed'] and browser['passed']
assert cleanup['browser_closed'] and cleanup['preview_stopped'] and not cleanup['port_4198_listening']
tests=(O/'tests-v1.log').read_text(encoding='utf-8-sig');assert '# tests 250' in tests and '# pass 250' in tests and '# fail 0' in tests
for x in read(O/'final-ui-source-lock.json'):assert sha((R/x['path']).read_bytes())==x['sha256']
for x in read(O/'visual-review.json')['images']:assert x['actually_viewed'] and sha((R/x['path']).read_bytes())==x['sha256']
originals={n:(O/'before'/n).read_bytes() for n in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']}
for n,b in originals.items():assert (R/n).read_bytes()==b,n
tail=originals['HANDOFF.md'][-12558:];assert sha(tail)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
assert not (R/'research/glm130b-formal-acceptance-v1.json').exists()
inbox=read(R/'research/model-source-inbox.json')
def find(obj):
    if isinstance(obj,dict):
        if obj.get('family')=='GLM':return obj
        for v in obj.values():
            x=find(v)
            if x is not None:return x
    elif isinstance(obj,list):
        for v in obj:
            x=find(v)
            if x is not None:return x
family=find(inbox);assert family is not None
entry=next(x for x in family['entries'] if x['name']=='GLM-130B')
entry['state']='primary_full_paper_read_formal_paper_lab127_two_interactions_and_portable_v3_bounded_acceptance_done'
entry['formal_pages']=['docs/zh-cn/papers/glm130b.md','docs/zh-cn/labs/glm130b-gradient-shrink.md'];entry['formal_acceptance']='glm130b-formal-acceptance-v1.json'
family['state']='original_glm_and_glm130b_formal_bounded_acceptance_done_chatglm_glm4_glm5_family_extension_pending'
family['next']='原GLM与GLM-130B带读/Lab126、127及配套互动和包已完成各批有界验收。直接接官方ChatGLM、GLM-4与现代GLM-5原报告/发布物和模型家族专题，先核旧阅读不重复计全文。Lab127主9+可选9模型训练仅设计；本批只有CPU标量机制及网页验证。'
family['reading_records'].append('reading/glm130b-formal-v1.md');family['last_checked']='2026-10-21'
b=(json.dumps(inbox,ensure_ascii=False,indent=2)+'\n').encode('utf-8');prior=originals['research/model-source-inbox.json']
if prior.count(b'\r\n')==prior.count(b'\n'):b=b.replace(b'\n',b'\r\n')
(R/'research/model-source-inbox.json').write_bytes(b)

n='research/first-edition-remaining-20261021.md';s=originals[n].decode('utf-8')
s=re.sub(r'^> 本表2026-10-21续更：[^\r\n]*','> 本表2026-10-21续更：GLM-130B带读/Lab127两页、两处梯度/更新交互和v3读者包完成本批有界验收，当前273内容+7导航。直接继续官方ChatGLM、GLM-4/现代GLM-5原报告与家族专题；下列历史台账/十包盘点计数保持原版本范围。',s,count=1,flags=re.M)
s=s.replace('32原文带读、37实验页','33原文带读、38实验页').replace('合271内容+7导航','合273内容+7导航').replace('| 32个paper入口','| 33个paper入口')
start=s.index('下一项将GLM-130B八节');end=s.index('原始GLM两正式页',start)
s=s[:start]+'下一项继续官方ChatGLM、GLM-4和现代GLM-5原报告/发布物与家族演进专题，先核既有阅读。GLM-130B两正式页、梯度/更新互动与v3包已经完成本批有界验收（reading/glm130b-formal-v1.md），不重复计原论文全文；Lab127主9与可选9模型训练仍仅设计。'+s[end:]
(R/n).write_bytes(s.encode('utf-8'))

insert='''

> **最新续作定位（GLM-130B两页与Lab127正式接站）**：2026-10-21，Goal active，父b4b43fe7。带读8节6题/4公式、Lab127六节、梯度路径与实际更新两处交互及v3包完成本批有界验收。当前180课程/21模型/33带读/38实验/1资源=273内容+7导航。见research/reading/glm130b-formal-v1.md与glm130b-formal-acceptance-v1.json。
>
> **实际检查**：新增6 Node合全站250通过；独立CPU交互参考24梯度行/72更新行，120反向96标量更新。v3仓库外2成功2拒绝另48反向26标量更新，九科学原件未改；主9FP32+可选9FP16仍仅设计，0模型训练/GPU。最终build-v2成功259.25秒（命令262.206秒），大chunk提示保留。当前23成员95063B包SHA 5143e8b46504fcacdfabc443c04f69a260f6b638d87ca1d2cf76d474eeedbacf。
>
> **网页与包边界**：8梯度/24优化器配置、384显示单元、六答案、四公式、22px字号、5000px书签恢复、收藏阅读库、回车回顶、搜索第4节与手机横向表格通过。8HTTP下载与实际v3下载SHA一致。25图实看，23最终代表视口/2初检；114响应仅200/304、无页面/控制台错误警告，但有一次ZIP导航ERR_ABORTED，对应实际下载成功，不能写零失败请求。原严格收尾false留存、汇总按完整下载证据分类。
>
> **失败保留**：v1包缺两篇伴随课程，v2已有文件但课程间另有无.md路由；v3补全包内相对链接，前两包/失败检查均保留，失败发生在CPU前。重建期间旧预览一次404与初检会话不计最终；最终新会话另验。未关闭死链，未改科学程序或旧结果；来源阅读范围沿上批，不新增原文全文信用。
>
> **直接下一步**：官方ChatGLM→GLM-4/现代GLM-5原报告、发布物与模型家族专题，先核已有Datawhale及官方阅读范围，不重做GLM原始/130B已记全文。当前GLM家族尚未完整；其余家族、多模态、Datawhale真实通读/Notebook/视觉、全书文案许可资源性能与最终公开目标不缩减。
>
> **收尾**：glm130bformal浏览器已关；预览41540按创建时间核对后停止，4198无监听；构建/CPU无待poll。无权重/分词/模型/语言模型训练/GPU/依赖安装/收费/新代理。B听核沿用，Inter/大chunk/TTS词窗再分发等整书余项继续。首LF/12558B历史/日志追加保持，持续私有commit/push，Goal不可complete。
>
'''.encode('utf-8')
before=originals['HANDOFF.md'];i=before.index(b'\n')+1;(R/'HANDOFF.md').write_bytes(before[:i]+insert+before[i:]);assert (R/'HANDOFF.md').read_bytes().endswith(tail)
append='''

## 2026-10-21：GLM-130B与Lab127正式页面、梯度/更新互动与v3包

父b4b43fe737b354ddcc914032cbe0632ce88859ea，上一轮progress、本轮progress。带读8节6完整答案/4公式、六节Lab127正式接站；两处GradientShrinkLab区分独立/共享路径、前向缩放/EGS、SGD/Adam历史与全局裁剪。四入口related及目录互链，当前180课程21模型33带读38实验1资源+7导航，273+7。

独立PyTorch CPU参考24梯度行/24配置72更新行，实际120反向96标量更新，新增六Node检查；全站250通过。原有Lab127九科学文件原字节不变，README只补正式入口。23成员v3包95063B/SHA5143e8b46504fcacdfabc443c04f69a260f6b638d87ca1d2cf76d474eeedbacf；仓库外2成功2拒绝、48反向26标量更新通过，临时目录清理。v1缺两基础课程、v2另有课程间无扩展名链接，两次失败在CPU前，全部原包/日志保留；v3修包内链接并存修改说明。

两次构建均成功，最终VitePress259.25秒/命令262.206秒；死链校验开启，大chunk提示保留。最终浏览器8梯度/24优化器状态、384单元、6答案/4公式、22px字号、5000书签、收藏库/键盘回顶/搜索锚点及320/390横向与深浅视图通过。25PNG实看，其中23最终代表视口，不是全站逐像素审。8资源HTTP/实际ZIP下载SHA核回。114响应200/304，无页面及控制台错误警告；一条ZIP导航ERR_ABORTED对应实际完成的下载，原严格零失败门false保留、汇总分类，不宣称零失败请求。构建期间初检旧会话404不计最终。

来源reading/glm130b-formal-v1.md与glm130b-formal-acceptance-v1.json。0新论文/Datawhale全文信用/模型/分词/语言模型训练/GPU/权重/安装/费用/新代理；主9FP32+可选9FP16仍仅完整设计。专用浏览器已关，41540预览创建时间核对后停，4198无监听，无待poll。直接官方ChatGLM、GLM-4/现代GLM-5一手报告/发布物与家族专题，其他完整范围不缩减。B听核沿用；首LF/12558B/日志前缀保持，Goal active，持续私有同步。
'''.encode('utf-8')
(R/'research/implementation-log.md').write_bytes(originals['research/implementation-log.md']+append)
acceptance={'passed':True,'date':'2026-10-21','parent_commit':parent,'scope':'GLM-130B paper/Lab127 formal integration and bounded interaction/package/browser acceptance, not entire family or edition',
 'previous_turn_classification':'progress','current_turn_classification':'progress','tests_passed':250,'new_tests':6,'build':build,'static':static,'package':package,'browser':browser,'cleanup':cleanup,
 'ui_CPU_operations':ui['operations'],'new_scalar_backward_calls':168,'new_scalar_optimizer_steps':122,'new_full_paper_reading_credit':0,'new_Datawhale_full_reading_credit':0,
 'counts':{'course':180,'model':21,'paper':33,'lab':38,'resource':1,'navigation':7,'content':273},
 'planned_primary_model_runs':9,'planned_optional_fp16_runs':9,'actual_model_training_updates':0,'GPU_runs':0,'weights_downloaded':0,'new_agents':0,
 'retained_failures':['package-check-v1.log','package-check-v2.log','browser-lab-open-v1.log','browser-finish-v1.log'],
 'source_and_scientific_records_preserved':True,'historical_tail_bytes':12558,'historical_tail_sha256':sha(tail),'implementation_log_original_prefix':True,
 'next':'Read the official ChatGLM, GLM-4 and modern GLM-5 primary reports/releases after reconciling prior reading; build the full family topic and preserve the entire first-edition scope.',
 'goal_status':'active','required_visibility':'PRIVATE'}
write(R/'research/glm130b-formal-acceptance-v1.json',acceptance)
print(json.dumps({'passed':True,'formal_content':273,'navigation':7,'goal_status':'active','history_and_log_preserved':True}))
