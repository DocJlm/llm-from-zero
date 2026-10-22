from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];D=R/'research/glm5-formal-v1'
def read(p):return json.loads(p.read_bytes())
def save(p,j):p.write_bytes((json.dumps(j,ensure_ascii=False,indent=2)+'\n').encode())
def sha(b):return hashlib.sha256(b).hexdigest()
browser=read(D/'browser-summary.json');assert browser['passed'] and browser['interaction_states']==56
visual=read(D/'visual-review.json');assert set(visual['actually_viewed_final_images'])==set(browser['screenshots'])
for p in browser['screenshots']:assert (R/p).is_file()
assert len(browser['screenshots'])==30
cleanup=read(D/'cleanup.json');assert cleanup['browser_closed'] and cleanup['port_4198_not_listening']
for p in read(D/'lab-before.json'):assert sha((R/p['path']).read_bytes())==p['sha256']
for p in read(D/'final-ui-source-lock.json'):assert sha((R/p['path']).read_bytes())==p['sha256']
tests=read(D/'tests-v1-result.json');assert tests['exit_code']==0
assert '# pass 277' in (D/'tests-v1.log').read_text(encoding='utf-8')
builds=[read(D/f'build-v{i}-result.json') for i in [1,2]];assert all(x['exit_code']==0 for x in builds)
package=read(D/'package-v1.json');pkgcheck=read(D/'package-check-v1.json');static=read(D/'static-v1.json')
assert pkgcheck['result_byte_identical'] and pkgcheck['all_original_members_unchanged']
assert static['content']==285 and len(read(R/'docs/.vitepress/theme/data/catalog.json'))==292
acceptance={'scope':'GLM5 three formal pages, two interactions and Lab131 portable package bounded acceptance',
 'parent_commit':'1b5f114b5d12ae20aed34464ff9cd535632ee545','static':static,'tests':{'passed':277,'new_tests':6,'command':tests},
 'builds':builds,'browser_summary':'glm5-formal-v1/browser-summary.json','visual_review':'glm5-formal-v1/visual-review.json',
 'final_screenshots_actually_viewed':30,'interaction_states':56,'numeric_checks':browser['numeric_checks'],'condition_checks':browser['condition_checks'],
 'package':package,'package_check':pkgcheck,'scientific_originals_unchanged':7,'new_primary_full_read_credit':0,
 'new_scalar_backwards':160,'new_scalar_updates':160,'new_finite_differences':120,
 'model_forward':0,'model_training':0,'tokenizer_calls':0,'random_rollouts':0,'GPU_calls':0,'fees':0,'new_dependencies':0,'new_agents':0,
 'original_full_GPU_design_status':'design only; data and model executor not implemented',
 'public_release':False,'full_edition_acceptance':False,'goal_status':'active','cleanup':cleanup}
save(R/'research/glm5-formal-acceptance-v1.json',acceptance)
note=f'''# GLM-5三正式页、目标梯度交互与Lab131

2026-10-22，父1b5f114b。模型/带读各8节6个展开答案，带读4公式，实验6节；两处同步交互和四个来源回链。当前180课程/25模型/37带读/42实验/1资源=285内容，加7导航共292。本批是局部验收，完整首版与公开站点仍未完成。

## 沿用研究，核对读者表达

原报告40页印刷文字、26PNG/13图13表和24文件采用范围沿[primary记录](glm5-primary-v1.md)，三篇旧Datawhale只对账。新全文阅读信用0，不因转正式重复计读。正式页去掉制作状态，保留版本范围、公式/配置分歧和未公开设置；GPU设计不写成运行结果。

五种目标以同一伯努利动作比较前向、logit梯度与一次上升后的概率。网页全部160行与原CPU结果核对；两种硬mask同值异梯度、严格边界、正负PPO方向、CISPO截断后仍有梯度均有独立测试。轨迹例子把同文异编号、最旧版本、补组行数与独立数分开。同步注册防止交互晚撑高而使跨页搜索锚点漂移。

## 实际检查

- 277 Node测试通过，其中新增6项；三页静态结构、先修与回链、30本地及外部正文链接、8个下载资产身份通过。七个科学原件SHA未变。
- 最终浏览器56个唯一状态，632显示数值、368条件，4非法概率输入/预设/复位、键盘横滚；桌面表格适配以真实容器宽度检查。12答案、4公式，字号22px、5000px书签恢复、收藏库与回车回顶、三项搜索及交互后的第6节定位完成。
- 两次构建均退出0，用时{builds[0]['elapsed_seconds']:.3f}/{builds[1]['elapsed_seconds']:.3f}秒。保留既有大chunk提示，未关闭死链检查。
- 最终30PNG全部实看：桌面1365px、手机390px浅色/320px深色、表内左右滚动、轨迹失配/丢组、正文答案公式、下载、阅读设置、搜索和阅读库。最终截图在output/playwright/glm5-formal/final；初轮图片与问题按[过程记录](../glm5-formal-v1/verification-history.md)分别保留。
- 最终页面/控制台无错误警告，响应均200/304；若ZIP导航出现ERR_ABORTED，只在实际下载文件SHA相符后按下载交接分类，原始事件保留于browser-summary。

## 便携包与运行边界

包20成员，{package['bytes']}字节，SHA `{package['sha256']}`。只在包内README调整链接称呼，计算、设计、参考结果保留；含首版脚本与来源/许可、成员manifest。真实浏览器下载同SHA，八HTTP资产核一致。网站链接/交互需完整站点，不宣称本包是离线网站。

解压到仓库外含中文和空格路径，1成功2预期拒绝，共新增160标量反向/更新、120有限差分，结果与原参考同SHA，全部原成员不变。这里不把Node解析核对或重复网页状态算成新模型实验。模型前向/训练/分词/随机采样/GPU/费用/依赖安装/新代理均0。

后续2048任务键、3SFT/9RL、41952主采样/10739712新token上限仍为设计；数据和执行器尚未实现。原音频B完整听核沿用户确认，不重新询问。

## 收尾与下一步

浏览器关闭、预览停止，4198无监听，构建/CLI无待poll。HANDOFF首LF插入、尾12558B原历史与实施日志前缀保护；逐批私有commit/push，不公开半成品、不启Pages、不标Goal complete。

接续GLM-5后续5.1/5.2/5.3等现代资料，先核既有Datawhale与官方阅读范围，再补原报告/博客与独立教学贡献。GLM-V完整processor/媒体、其余家族、多模态、Datawhale正文Notebook练习媒体及整书覆盖/性能/许可/上线验收继续；不以现有285篇入口缩小目标。
'''
(R/'research/reading/glm5-formal-v1.md').write_bytes(note.encode())

for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
 assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
handoff=f'''

> **最新续作定位（GLM-5三正式页与Lab131）**：2026-10-22，Goal active，父1b5f114b。模型/带读各8节6答案，带读4公式、实验6节，两同步交互与四处回链完成本批有界验收。现180课程/25模型/37带读/42实验/1资源=285内容+7导航。见research/reading/glm5-formal-v1.md和glm5-formal-acceptance-v1.json。
>
> **实际检查**：277测试通过，最终56UI状态632数值368条件、12答案4公式、22px/5000px书签/收藏/回车回顶与三搜索第6节定位；30最终PNG全实看。桌面表格最小宽570→520，手机表内键盘横滚；早期滚动竞态/残留视口问题留日志并新会话复核。两build终态0，大chunk保留。
>
> **包与范围**：20成员{package['bytes']}B，SHA {package['sha256']}；八HTTP资产与真实下载同SHA。包仓库外1成功2拒绝增加160标量反向/更新、120有限差分，七科学原件未改。0模型/分词/随机rollout/GPU/收费/依赖/新代理。2048键/3SFT/9RL/41952主采样均设计。
>
> **直接下一步**：GLM5后续5.1/5.2/5.3等原报告/博客与现代演进，先核旧Datawhale和官方范围；其他全家族、多模态、Notebook/练习/媒体及整书总验收不缩减。40页/24文件旧读态沿primary记录，不重复授全文信用；B完整听核沿用。
>
> **收尾**：glm5formal已关、预览停止4198无监听，无构建/CPU/浏览器待poll；首LF插入/尾12558B与实施日志前缀保留。持续私有commit/push，完整首版前不公开、不启Pages，Goal不可complete。
>
'''.replace('\n','\r\n').encode()
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;p.write_bytes(old[:n]+handoff+old[n:]);assert p.read_bytes()[n+len(handoff):]==old[n:]
assert sha(p.read_bytes()[-12558:])=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
p=R/'research/implementation-log.md';old=p.read_bytes();addition=f'''

## 2026-10-22 GLM-5三正式页、目标/轨迹交互与Lab131

父1b5f114b。三页、两同步交互、四处回链和20成员{package['bytes']}B包完成有界验收，正式285内容+7导航。原40页/24文件范围沿用，Datawhale旧3篇不重复计全文。七科学原件未改；包仓库外1成功2拒绝新增160标量反向/更新、120有限差分。0模型/分词/随机rollout/GPU/费用/依赖/新代理，完整训练设计仍未实施。

277测试通过；最终56UI状态632数值368条件、12答案4公式、字号/书签/收藏/键盘/三搜索和第6节锚点、八HTTP资产及真实下载同SHA。30最终PNG全实看。首轮键盘滚动检查过早与残留320px视口，保留日志改同步等待与新会话；桌面570px表最小宽改520px，手机仍横滚。两构建成功，大chunk提示保留。详reading/glm5-formal-v1.md及glm5-formal-acceptance-v1.json。

浏览器和预览已关闭，4198无监听，无待poll，B听核沿确认。下一现代GLM5后续来源与其余全家族/多模态/通读/全书验收；首LF/历史12558B/日志前缀保护，持续私有备份，Goal active，不公开半成品。
'''.replace('\n','\r\n').encode();p.write_bytes(old+addition);assert p.read_bytes().startswith(old)
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1;addition='\r\n> 2026-10-22续更：GLM-5三正式页、两交互、Lab131包完成局部验收；现285内容+7导航，277测试与最终30图/56状态核。下一GLM5后续现代原文与全部其余范围；以下先前计数/下一步为历史，当前以本条及reading/glm5-formal-v1.md为准。\r\n'.encode();p.write_bytes(old[:n]+addition+old[n:])
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
entry=next(e for e in obj['entries'] if e['name']=='GLM-5 series primary entry')
entry.update(state='GLM5_primary_scopes_preserved_formal_three_pages_two_interactions_and_lab131_package_bounded_acceptance_done_later_series_incomplete',formal_pages=['docs/zh-cn/models/glm5.md','docs/zh-cn/papers/glm5.md','docs/zh-cn/labs/glm5-async-credit.md'],formal_acceptance='glm5-formal-acceptance-v1.json')
obj['state']='historical_through_GLM5_selected_formal_topics_done_later_modern_incomplete';obj['next']='GLM5三正式页/Lab131包有界验收后，接续5.1/5.2/5.3等现代原文/博客，先核旧Datawhale/官方范围；GLMV完整processor/媒体、其他家族、多模态、Notebook练习及全书验收继续。';obj['reading_records'].append('reading/glm5-formal-v1.md')
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=nl.join([lines[0]]+['    '+x for x in lines[1:]])
p.write_bytes((s[:start]+replacement+s[end:]).encode());assert p.read_bytes().startswith(s[:start].encode()) and p.read_bytes().endswith(s[end:].encode())
save(D/'maintenance-preservation.json',{'handoff_historical_tail_sha256':sha((R/'HANDOFF.md').read_bytes()[-12558:]),'implementation_old_prefix_preserved':True,'inbox_outside_GLM_object_preserved':True})
print(json.dumps({'accepted_bounded_scope':True,'content':285,'navigation':7,'package_sha256':package['sha256'],'goal':'active'}))
