"""Finalize only after saved build, package, browser and cleanup evidence passes."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[1];O=R/'research/glm-formal-v1'
read=lambda p:json.loads(p.read_text(encoding='utf-8-sig'))
def write(p,v):p.write_bytes((json.dumps(v,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
sha=lambda b:hashlib.sha256(b).hexdigest()
def browser(name):return json.loads((O/name).read_text(encoding='utf-8').split('### Result',1)[1].split('### Ran',1)[0].strip())
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='049596853052486e8ef41811168abd6d3acc6145'
paper=browser('browser-paper-v2.log');reader=browser('browser-reading-v1.log');lab=browser('browser-lab-v1.log');finish=browser('browser-finish-v1.log')
assert all(x['passed'] for x in [paper,reader,lab,finish])
assert paper['layout_checks']==20 and paper['flow_checks']==8 and paper['answers']==6 and paper['math_nodes']==3
assert reader['restored_scroll_y']==reader['bookmark_before']['scrollY']==5000
assets={Path(x['site']).name:x for x in read(O/'downloads-v2.json')}
for row in lab['assets']:
    a=assets[Path(row['url']).name];assert row['status']==200 and row['sha256']==a['sha256'] and row['bytes']==a['bytes']
assert len(lab['assets'])==6 and sha((R/lab['downloaded']).read_bytes())==assets['glm-blank-infilling-v2.zip']['sha256']
search=browser('search-results.log');assert all(any(route in x for x in search) for route in ['/papers/glm','/labs/glm-blank-infilling'])
build=(O/'build-v3.log').read_text(encoding='utf-8');match=re.search(r'build complete in ([\d.]+)s\.',build);assert match
assert 'chunks are larger than 500 kB' in build
assert 'Found dead link /labs/126-glm-blank-infilling/inspect_layout.py' in (O/'build-v1.log').read_text(encoding='utf-8')
tests=(O/'tests-v1.log').read_text(encoding='utf-8');assert '# pass 244' in tests and '# fail 0' in tests
network=(O/'browser-requests-all.log').read_text(encoding='utf-8');codes=re.findall(r'=> \[(\d{3})\]',network);assert codes and set(codes)<={'200','304'}
console=(O/'browser-console.log').read_text(encoding='utf-8');assert 'Errors: 0, Warnings: 0' in console
cleanup=read(O/'cleanup.json');assert cleanup['stopped'] and cleanup['browserClosed'] and not cleanup['port4198Listening']
screens=read(O/'visual-review.json');assert screens and all(x['actually_viewed'] for x in screens)
for x in screens:assert sha((R/x['path']).read_bytes())==x['sha256']
accepted_screens=sum(x['accepted_viewport'] for x in screens);rejected_screens=len(screens)-accepted_screens
assert rejected_screens==10 and accepted_screens>0
build_seconds=float(match.group(1));package=read(O/'package-v2.json');package_check=read(O/'package-check-v2/report.json')
write(O/'browser-summary.json',{'passed':True,'paper':paper,'reader':reader,'lab':lab,'finish':finish,'search_results':search,
 'requests':len(codes),'status_counts':{x:codes.count(x) for x in sorted(set(codes))},'console_errors':0,'console_warnings':0,'screenshots':screens,
 'scope':'same-author bounded checks of two new pages and relevant reader flows, not whole-site acceptance'})
note=f'''# 原始GLM正式带读、交互与Lab126读者包

2026-10-21，父提交`{parent}`。本批将上一批已读原论文与制作稿接入正式网站，不新增原论文或Datawhale全文阅读信用。

## 完成范围

带读`docs/zh-cn/papers/glm.md`八节六题，保留原文比较边界、两维位置、可见关系与损失、式4缺log和生成内部矛盾。实验`docs/zh-cn/labs/glm-blank-infilling.md`六节，给出下载、根目录命令、反向/正向片段顺序、两层泄漏反例与完整训练设计入口。与因果Attention、困惑度、TinyStories及目录互链。正式180课程/21模型/32带读/37实验/1资源=271内容+7导航。尚无GLM专门model页，不把两页接站算整个家族完成。

新增GlmInfillingLab两面板：输入/标签/P1/P2/loss与10个位置可见列表；正确/错误A读取条件、一/两层、10×10矩阵与实际方向的信号路径。输入JSON与Lab原件相同，计算使用整数分数，默认错误两层为1/12、正确为0。均值是本书反例，不是模型权重或性能实测。

## 实际验证

新增6数值测试含保存的Python数组/有理数核对、120单空、同A异隐长、不可变输入及非法合同；全站244通过。静态两页3公式6答案、278目录身份/先修图、8当前和历史下载资产通过。

首次build-v1因VitePress把单独.py链接当页面而报死链；保留失败。单独附件改.py.txt并说明保存名，包内.py不变，没有关闭死链检查。build-v2先成功256.83秒；截图发现继承的100px最小列宽使桌面矩阵需无谓横滚，局部设min-width:0后build-v3成功{build_seconds}秒，大于500kB块警告继续保留。v1包保留，v2仅改变伴随实验页和Manifest，21成员{package['bytes']}B，SHA `{package['sha256']}`。另明确case副本放解压根目录。两版包各在仓库外中文目录执行默认/正向2次成功和1次预期拒绝覆盖，清理后临时目录不存在；Lab126九份科学原件字节不变，只改README正式入口。

实际浏览器逐核两顺序×10输入位置和两顺序×两mask×两层共8种传播状态；每一状态检查100矩阵格与6个直接可见位置。6题开合、3公式、1365桌面/390浅色/320深色、表格内部横向滚动且无页面横溢、22px正文、收藏库、5000px书签恢复与键盘回顶通过。搜索返回两页并落到实验小节，六链接fetch及真实ZIP下载核SHA。{len(codes)}条采集网络记录仅200/304，控制台0错误警告，范围限本次会话。{len(screens)}张原图均实看，其中{rejected_screens}张初版列宽图保留为拒用，{accepted_screens}张最终代表视口通过，详见visual-review.json，不代表逐像素全页或所有设备检查。

一次内联CLI样式探针因参数传递只输出帮助，未计作样式测量；100px来源据theme/style.css核定，最终桌面两表的clientWidth/scrollWidth均为545/545。早期截图中的lab-320-dark-code.png实际是§2布局段落，另补lab-320-dark-command.png检查真实命令区，原图保留。

## 收尾与后续

专用浏览器glmformal关闭；预览PID/UTC启动时间核回后停止，4198无监听。无模型构造、分词器、权重下载、前向、训练、GPU、依赖安装、收费或新代理。六训练/3072生成仍是完整设计，尚无执行器结果。B听核沿用；本次同作者核验不是独立审阅。

下一项继续GLM-130B→官方ChatGLM/GLM-4→GLM-5原报告与发布物的关键演进，形成模型专题及需要的带读/实验。现代README/API只按已读范围记；其原报告/性能图未读部分继续保留。其余家族、逐篇教程、全书覆盖/文案/许可/资源/性能和公开验收仍未完成。旧Inter/大chunk/TTS再分发等总审项不由本批消除。Goal active，私有持续备份。
'''
(R/'research/reading/glm-formal-v1.md').write_bytes(note.encode('utf-8'))
def replace(name,old,new):
    p=R/name;raw=p.read_bytes();s=raw.decode('utf-8');assert s.count(old)==1,(name,old)
    eol='\r\n' if raw.count(b'\r\n')>raw.count(b'\n')/2 else '\n';p.write_bytes(s.replace(old,new.replace('\n',eol),1).encode('utf-8'))
name='research/model-source-inbox.json';assert (R/name).read_bytes()==(O/'before'/name).read_bytes()
replace(name,'original_glm_paper_read_selected_source_and_lab126_cpu_design_drafted_pending_formal_and_family_extension','original_glm_paper_and_lab126_formal_interactions_portable_package_bounded_acceptance_done_family_extension_pending')
replace(name,'原始GLM八节六题带读稿、Lab126 CPU机制与完整单多卡设计已落盘；先接正式带读/实验页、可见关系/两层路径互动与包并验收，再继续GLM-130B、官方ChatGLM、GLM-4及现代GLM-5原报告/发布物和家族演进。现代README/API不等于技术报告通读，权重0下载。','原始GLM八节六题带读、Lab126六节实验、两处交互和v2读者包已完成本批有界验收。继续GLM-130B、官方ChatGLM、GLM-4及现代GLM-5原报告/发布物和模型家族专题。现代README/API不等于技术报告通读，权重0下载；六训练3072生成仍为设计。')
replace(name,'"reading/glm-primary-files-v1.jsonl"','"reading/glm-primary-files-v1.jsonl",\n        "reading/glm-formal-v1.md"')
remaining='research/first-edition-remaining-20261021.md';assert (R/remaining).read_bytes()==(O/'before'/remaining).read_bytes()
replace(remaining,'TinyStories三页、数值互动与Lab125 v2包本批验收通过，当前269内容+7导航。下一项GLM一手接读','原始GLM带读/实验两页、两处交互与Lab126 v2包本批验收通过，当前271内容+7导航。下一项GLM后续演进与模型专题')
replace(remaining,'180课程、21模型专题、31原文带读、36实验页、1资源页、7导航页，合269内容+7导航','180课程、21模型专题、32原文带读、37实验页、1资源页、7导航页，合271内容+7导航')
replace(remaining,'31个paper入口','32个paper入口')
replace(remaining,'下一项主制作从GLM接起：先核已有课程与实际阅读，再调查官方一手来源、关键演进、模型/原文带读和实验设计。','下一项继续GLM-130B、官方ChatGLM/GLM-4和现代GLM-5原报告/发布物，形成家族演进专题。原始GLM两正式页与Lab126已完成本批有界验收（reading/glm-formal-v1.md），不重复将旧全文记录计为新阅读。')
before=(O/'before/HANDOFF.md').read_bytes();handoff=R/'HANDOFF.md';assert handoff.read_bytes()==before
history=before[-12558:];assert sha(history)=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
insert=f'''

> **最新续作定位（原始GLM两页正式接站）**：2026-10-21，Goal active，父04959685。带读8节6题、Lab126实验6节、输入位置/两层路径两处交互与v2包完成本批有界验收。当前180课程/21模型/32带读/37实验/1资源=271内容+7导航。见research/reading/glm-formal-v1.md、research/glm-formal-acceptance-v1.json。
>
> **实际检查**：新增6测试合全站244通过；两页3公式/6答案/278目录图/8下载资产静态通过。首build因.py下载被当页面而失败，改独立文本附件后v2先成功256.83秒；局部修100px继承列宽后v3成功{build_seconds}秒；未关闭死链，大chunk警告保留。v2包21成员{package['bytes']}B，SHA {package['sha256']}，v1原样保留；每版仓库外2成功CPU/1拒绝，9科学原件未改。
>
> **网页证据**：20位置选择、8传播状态×100矩阵格、6答案；1365/390浅/320深、表内横滚无页面溢出、22px、收藏/5000px书签恢复/键盘回顶/搜索两页与小节/6下载SHA及真实ZIP。{len(screens)}原图实看（{rejected_screens}初版列宽图拒用，{accepted_screens}最终视口），{len(codes)}网络仅200/304，采集console0错误警告，非全站所有设备验收。
>
> **直接下一步**：GLM-130B→官方ChatGLM/GLM-4→现代GLM-5技术报告与发布物的关键演进和家族专题；目前GLM无model页，现代仅README文字/API，未读报告/图继续未知。原始GLM全文/两页/Lab126不重复制作或计阅读。其六训练3072生成仍为设计，无模型执行器结果，不默认权重或云GPU。
>
> **收尾与边界**：glmformal浏览器关，预览创建时间核后停，4198无监听，无待poll。0新原文全文信用/模型/分词/前向/训练/GPU/权重/依赖安装/收费/代理；B听核沿用，旧Inter/大chunk/TTS许可词窗等总审保留。首LF/12558B历史/日志前缀保持，私有持续同步，完整Goal与公开验收未完成，不可complete。
>
'''.encode('utf-8')
at=before.index(b'\n')+1;handoff.write_bytes(before[:at]+insert+before[at:]);assert handoff.read_bytes().endswith(history)
log=R/'research/implementation-log.md';old=(O/'before/research/implementation-log.md').read_bytes();assert log.read_bytes()==old
log.write_bytes(old+f'''

## 2026-10-21：原始GLM带读、Lab126正式接站与两层路径交互

父{parent}。带读8节6题/实验6节，输入标签两维位置与正确/错误mask两处交互；目录与课程/TinyStories互链，正式271+7。原Lab九科学文件不变，只改README入口。新增6数值测试合244通过；120单空、Python已存数组/精确分数、同A异隐长与非法输入。两页3公式/6答案/278目录/8资产静态通过。

首build-v1因.py被当页面路径失败，保存原日志；独立附件改.py.txt说明保存名，包内.py不改，死链检查保留。build-v2先成功256.83秒；截图发现继承的100px最小列宽使桌面矩阵需无谓横滚，局部设min-width:0后build-v3成功{build_seconds}秒，大chunk提示仍在。v2包21成员{package['bytes']}B，SHA {package['sha256']}；只改伴随实验页/Manifest，v1保留。两版本各仓库外中文目录2成功CPU+1预期拒绝，清理验证。来源与许可保留，无上游缓存入包。

真实浏览器20位置与8传播状态/100矩阵格、6答案、1365/390浅/320深、表内横滚、22px字号、收藏库/5000px书签恢复/键盘回顶、搜索两页小节、6下载SHA/实际ZIP通过。{len(screens)}图实看（{rejected_screens}初版拒用，{accepted_screens}最终），{len(codes)}网络200/304，采集console0错误警告；同作者有限验收不等于整站或独立审阅。浏览器关闭，预览PID/UTC启动核后停止，4198无监听，无待poll。

接受记录glm-formal-acceptance-v1.json，阅读/制作范围reading/glm-formal-v1.md。无新原文全文信用、模型/权重/分词/前向/训练/GPU/收费/依赖/代理；六训练3072生成仍设计，B完整听核沿用。继续GLM-130B/ChatGLM/GLM-4/GLM-5及模型专题、全部家族/教程/整书终审和公开门槛。Goal active，私有逐批备份，首LF/历史12558B/日志前缀不变。
'''.encode('utf-8'))
write(R/'research/glm-formal-acceptance-v1.json',{'passed':True,'date':'2026-10-21','parent_commit':parent,'scope':'original GLM two-page integration and bounded preview checks, not full first edition or family acceptance',
 'formal_counts':{'course':180,'model':21,'paper':32,'lab':37,'resource':1,'navigation':7},'node_tests':244,'new_numeric_tests':6,'build_seconds':build_seconds,
 'failed_build_retained':'research/glm-formal-v1/build-v1.log','build_warning':'chunks larger than 500kB unresolved','package':package,'package_check':package_check,
 'static':read(O/'static-v2.json'),'browser_summary':'research/glm-formal-v1/browser-summary.json','initial_table_width_issue_fixed':True,'accepted_viewports':accepted_screens,'rejected_initial_viewports':rejected_screens,'cleanup':cleanup,'new_full_reading_credit':0,'model_forwards':0,'training_updates':0,'gpu_runs':0,'new_subagents':0,
 'historical_tail_bytes':12558,'historical_tail_sha256':sha(history),'log_original_prefix_preserved':log.read_bytes().startswith(old),'goal_status':'active','visibility_required':'private'})
print(json.dumps({'finalized':True,'build_seconds':build_seconds,'screens':len(screens),'network':len(codes)},ensure_ascii=False))
