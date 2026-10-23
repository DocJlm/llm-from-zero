from pathlib import Path
import json,hashlib,subprocess,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_text(encoding='utf-8-sig'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def pack(x):return (json.dumps(x,ensure_ascii=False,indent=2)+'\n').encode()
def write(p,x):assert not p.exists();p.write_bytes(pack(x))
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']=='0a1d95091c59b1c09ee783c5e5a33aea8e279b10'
for label in ['arithmetic-v1','backlinks-v1','catalog-v1','content-v1','tests-v1','build-v1','assets-v1','http-v1','archive-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert read(D/'integrate-v1.status.json')['exit_code']==1
checks={name:read(D/(name+'.json')) for name in ['asset-check','content-check-v1','http-check-v1','visual-review','download-check','pw-controls-v3','pw-model-visual-v1','pw-paper-visual-v1','pw-lab-visual-v1','pw-copy-v1','pw-search-v1','pw-links-v1','pw-reading-v1','pw-boundaries-v1','pw-final-v1','browser-harness-notes','preview-shutdown']}
assert all(x['passed'] for x in checks.values())
assert read(D/'preview-status.json')['exit_code']==4294967295 and 'closed' in (D/'pw-close.log').read_text()
assert '# tests 337' in (D/'tests-v1.log').read_text() and '# fail 0' in (D/'tests-v1.log').read_text()
assert checks['content-check-v1']['content']==319 and checks['asset-check']['assets']==69
assert checks['pw-controls-v3']['routing_states']==192 and checks['pw-controls-v3']['kv_states']==384
assert [r['rank'] for r in checks['pw-search-v1']['queries']]==[1,3,1,1]
assert len(checks['pw-copy-v1']['copies'])==5 and len(checks['pw-links-v1']['results'])==9
for r in checks['pw-reading-v1']['rows']:assert r['before']['scrollY']==r['restored']==4000 and r['maximum']=='22'
layouts=sum(len(checks[n]['layouts']) for n in ['pw-model-visual-v1','pw-paper-visual-v1','pw-lab-visual-v1']);assert layouts==24
assert sum(len(r['layouts']) for r in checks['pw-reading-v1']['rows'])==6
for row in read(D/'published-assets.json'):assert sha(R/row['path'])==row['sha256']
for row in checks['content-check-v1']['new_pages']:assert sha(R/row['path'])==row['sha256']
for row in checks['visual-review']['files']:assert sha(R/row['path'])==row['sha256']
for row in read(D/'source-recheck.json')['pages']:assert sha(R/row['path'])==row['sha256']
labrows=read(R/'research/expert-cache-lab-v1/lab-file-index.json')
for row in labrows:assert sha(R/row['path'])==row['sha256']
body_files=[R/r['path'] for r in checks['content-check-v1']['new_pages']]+[R/r['path'] for r in read(D/'backlink-insertions.json')]+[R/p for p in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json','docs/.vitepress/theme/components/ExpertCapacityLab.vue','docs/.vitepress/theme/components/KVStorageLab.vue','docs/.vitepress/theme/utils/expert-cache.mjs','tests/expert-cache.test.mjs']]+[R/r['path'] for r in read(D/'published-assets.json')]
assert len(body_files)==84 and len(set(body_files))==84
write(D/'final-source-lock.json',[rec(p) for p in body_files])
write(D/'cache-file-index.json',[])
write(R/'research/manifests/hunyuan-large-formal-v1.json',{'date':'2026-10-23','parent_commit':parent,'fixed_primary_manifests':[rec(R/'research/manifests/hunyuan-intake-v1.json'),rec(R/'research/manifests/hunyuan-code-v1.json')],'lab_manifest':rec(R/'research/manifests/expert-cache-lab-v1.json'),'new_upstream_sources':[],'formal_files':[rec(p) for p in body_files],'source_recheck':read(D/'source-recheck.json'),'license':'Original teaching components andLab145 unchanged; no upstream code,weights,figures redistributed'})
reading=f'''# Hunyuan-Large三正式页与Lab145站点集成

2026-10-23，父{parent}，Goal active，上一轮为progress。本批把Large模型/带读/Lab145三页、两个原创交互和69资源接入本地VitePress站点；正式319内容+7导航（180课程/36模型/46带读/56实验/1资源）。不是整书完成或公开发布。

## 内容与证据范围

三页各8节6答案，9展示公式严格KaTeX通过；Lab145完整CPU至8GPU设计保留8子节。模型讲参数/数据/容量/KV/学习率/规模外推/评测；带读沿原始投影→逐层变换→缓存存储、路由与损失调用链追踪。实验页连接数据、训练/生成恢复、冻结评分与资源，明确单CPU/CUDA入口、DDP与专家并行扩展设计、完整训练未执行。

固定源码诊断的Cache API失败与仅绑定4.41.2 Cache类的兼容范围显式说明，其余4.57.3工具仍在，非原依赖全量复现。三页保留0.31方向疑点、预训练/指令词表槽/上下文差别、辅助量未接loss、原代码容量N及实际专家padding工作量。旧Lab1456题0正确/0解析保留，不借本次页面验收抬高模型成绩。

只重看已读报告第5、6页原图：BF16 KV基线/两个平方根与容量图/0.31方向。原18文本/10原页总阅读范围不增加，没有新论文全文或Datawhale通读信用。1420上游缓存与三个历史候选/来源锁通过本批SHA核对；Lab14572文件全部保持。

## 两个交互的合同

ExpertCapacityLab对8个词元、4专家比较逐个到达与整批偏好预留。回收用按空槽编号、偏移与位置取余的确定教学轮选；明确不同于Lab145固定种子随机空槽抽取。改变后四偏好，逐个合同前四不变，整批设置存在2处改变的见证。共享分支始终8行；接收/丢弃/重派分开。Python独立占槽枚举192状态与JS及真实DOM一致。

KVStorageLab将来源组、键归一化、逐组/逐层存储拆开。三层向上取整、不同Q/KV头、tokens/batch/字节可调；逐层norm且跨层直接合并时明确不能保证等价，不给伪造实测数。400/40/20GiB条件可一键恢复。Python逐组求和384状态与JS和DOM一致，长度外推不宣称小模型可运行262144位置。共有576完整最终DOM状态，两个额外边界截图核2处前缀变化及禁止直接合并。

## 实际网站验收

337项测试通过，一次构建成功（511秒）；保留既有chunk大于500kB提示，没有因此修改构建阈值。三页24明暗/320、390、768、1365布局、6大字号视口均无页面横向溢出；18折叠答案、9公式正常。四搜索查询命中，实际名次为1/3/1/1，带读短语为第3位，另实际进入0.31指定章节；9互链实际点击，5代码块实际复制核剪贴板。三篇收藏/阅读库及4000→4000刷新恢复通过，键盘选择、重置与回顶通过。首次汇总误要求全部首位，断言揭示了这个统计错误；原搜索输出未改，也未改查询或排名来制造首位结果。

69资源/68SHA逐一经HTTP对原字节；991页面链接/395唯一路径与锚点通过。真实下载272337B、62成员ZIP，与原实验包及发布资产同字节。31张页面PNG保留，17张实际查看，其余不计人工视觉信用；另2张原文PNG复看独立记录。浏览器无页面错误/console警告错误；唯一net::ERR_ABORTED对应成功转为下载的导航，下载failure为空且完整SHA一致，未删掉该事件。

## 失败与修正

最初集成在给课程插入互链时失败：课程使用未编号的“练习”标题，而脚本寻找第8节。三页/资产和三导航插入已完成，恢复脚本只补剩余三主线入口，移除新增段即可还原6旧页全部原字节。原失败脚本/日志保留。

两次CLI多行代码参数解析SyntaxError，改用CLI已提供的--filename读取同一源后执行成功。之后576状态循环完成但包装标签的getByLabel exact未找到容量控件；改用快照可见的combobox名称，完整重跑并通过键盘控制。三次失败都属验收脚本/调用路径，未据此改产品代码。一次图片查看路径次序写错未取到图，纠正后才计实际查看。

浏览器已关闭，预览核PID/命令行后停止，端口4206不再监听、等待句柄已终态；Windows子进程原始停止码4294967295、外层命令退出1分别保留，首次收尾脚本误将两码混同的断言已修正。没有碰旧受阻目录；截图按SHA归档，下载保留在本批临时目录。0新模型前向/训练/GPU/API/权重/依赖/代理/上游下载/费用，本轮是站点集成与确定算术。旧B试听确认不转移到新材料。

## 接续

Large三正式页完成本批局部验收；混元整体家族仍未完成。下一核早期7B、A13B等既定语言路线及后续多模态分支，按原批准范围继续其他家族、Datawhale实际阅读和整书验收。持续私有commit/push；公开仓库及Pages仍等完整首版验收，Goal不得标complete。
'''
p=R/'research/reading/hunyuan-large-formal-v1.md';assert not p.exists();p.write_text(reading,encoding='utf8',newline='\n')
accept={'date':'2026-10-23','parent_commit':parent,'goal':'active','scope':'Hunyuan-Large model,paper,Lab145 formal pages and local acceptance','passed_bounded_acceptance':True,'formal_content':319,'navigation':7,'counts':checks['content-check-v1']['counts'],'new_pages':checks['content-check-v1']['new_pages'],'new_widgets':2,'math_formulas':9,'full_design_sections':8,'tests':337,'builds':1,'DOM_route_states':192,'DOM_KV_states':384,'viewport_layouts':24,'large_font_layouts':6,'answers_toggled':18,'search_queries_first_match':3,'search_ranks':[1,3,1,1],'clicked_links':9,'copied_blocks':5,'reading_restorations':[{'id':r['id'],'before':r['before']['scrollY'],'after':r['restored']} for r in checks['pw-reading-v1']['rows']],'assets':69,'checksums':68,'HTTP_links':991,'HTTP_paths':395,'package_members':62,'package_bytes':272337,'PNG_retained':31,'PNG_actually_viewed':17,'fixed_original_pages_rechecked':[5,6],'new_reading_credit':0,'Lab145_files_unchanged':72,'old_cache_files_unchanged':1420,'new_neural_forward_training_GPU_calls':0,'new_dependencies':0,'new_agents':0,'new_upstream_downloads':0,'fees':0,'browser_closed':True,'preview_stopped_and_terminal':True,'app_errors':0,'console_errors_warnings':0,'download_navigation_abort_classified':True,'family_complete':False,'whole_book_complete':False,'public_release':False,'next':'Remaining approvedHunyuan language/multimodal branches,otherfamilies,Datawhale actualreading andwholeedition acceptance','evidence':{name:rec(D/(name+'.json')) for name in checks}}
write(R/'research/hunyuan-large-formal-acceptance-v1.json',accept)
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in maintenance:assert (R/name).read_bytes()==(D/'before'/name).read_bytes()
note='''

> **最新续作定位（Large/Lab145正式三页完成本批）**：2026-10-23，Goal active，父0a1d9509。models/hunyuan-large、papers/hunyuan-large、labs/expert-cache及两个原创交互/69资源本地验收；正式319内容+7导航（180课程/36模型/46带读/56实验/1资源）。详reading/hunyuan-large-formal-v1.md与hunyuan-large-formal-acceptance-v1.json。
>
> **验收证据**：337测试/一构建、192路由+384缓存DOM状态、24明暗布局+6大字号、18答案/9公式、4搜索命中（1/3/1/1）/9互链/5复制、三篇4000→4000阅读恢复与收藏；991链接/395路径，62成员272337B真实ZIP同字节。31PNG实看17，另复看原文5/6页。保留未编号练习插入、多行CLI/getByLabel、停止码及排名汇总断言失败；原结果未改，修正对应检查/统计，产品未因脚本错误改写。
>
> **下一与边界**：继续早期7B/A13B及既定混元语言/多模态分支，再其他家族/Datawhale/整书验收公开；Large局部完成不等于全家族。Lab14572/1420旧缓存和三批候选源锁保持；0新模型/训练/GPU/API/依赖/费用/代理/新增通读。旧B不转移、受阻目录不碰。浏览器关闭，预览核PID停止且等待终态；持续私有备份，未公开/Pages/complete。
>
'''
writes={};p=R/'HANDOFF.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;writes[p]=raw[:pos]+note.replace('\n','\r\n').encode()+raw[pos:]
p=R/'research/implementation-log.md';writes[p]=p.read_bytes()+('\r\n\r\n## 2026-10-23 Hunyuan-Large正式集成\r\n'+note.replace('\n','\r\n')).encode()
p=R/'research/first-edition-remaining-20261021.md';raw=p.read_bytes();pos=raw.index(b'\n')+1;add='\r\n> 2026-10-23续更：Large模型/带读/Lab145三正式页、两交互与69资源本地验收完成；正式319+7，337测试/一构建、576交互状态与搜索/书签/下载通过。下一继续早期7B/A13B及既定混元语言/多模态分支、其余家族/Datawhale和整书公开。详reading/hunyuan-large-formal-v1.md；完整训练/GPU仍按批准设计，不新增云费。\r\n'.encode();writes[p]=raw[:pos]+add+raw[pos:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n';start=s.rfind('{',0,s.index('"family": "混元 Hunyuan"'));obj,n=json.JSONDecoder().raw_decode(s[start:]);end=start+n;entry=next(x for x in obj['entries'] if x['name']=='Hunyuan-Large');entry.update({'state':'Large_three_formal_pages_Lab145_local_acceptance_done_family_incomplete','reading':'reading/hunyuan-large-formal-v1.md','acceptance':'hunyuan-large-formal-acceptance-v1.json','formal_integration':True,'formal_pages':['../docs/zh-cn/models/hunyuan-large.md','../docs/zh-cn/papers/hunyuan-large.md','../docs/zh-cn/labs/expert-cache.md'],'Lab145_implemented':True,'full_training_GPU_executed':False});obj['state']='Large_historical_formal_topics_accepted_remaining_family_language_multimodal';obj['next']='继续早期7B、A13B等既定混元语言路线与后续多模态分支；其余家族、Datawhale和整书验收公开范围保留。';obj['last_checked']='2026-10-23';obj['reading_records'].append('reading/hunyuan-large-formal-v1.md');lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+''.join(nl+'    '+x for x in lines[1:]);new=s[:start]+replacement+s[end:];assert new[:start]==s[:start] and new[start+len(replacement):]==s[end:];json.loads(new);writes[p]=new.encode()
for p,data in writes.items():p.write_bytes(data)
write(D/'maintenance-preservation.json',{'passed':True,'HANDOFF_first_LF_insertion_only':True,'implementation_log_prefix_unchanged':True,'remaining_first_LF_insertion_only':True,'non_Hunyuan_inbox_bytes_unchanged':True,'six_existing_document_bytes_recoverable_by_removing_insertions':True})
print({'passed':True,'formal_content':319,'navigation':7,'source_locks':84,'tests':337,'goal':'active'})
