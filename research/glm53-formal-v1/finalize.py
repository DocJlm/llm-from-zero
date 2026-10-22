from pathlib import Path
from collections import Counter
import hashlib,json,subprocess,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def pack(obj):return (json.dumps(obj,ensure_ascii=False,indent=2)+'\n').encode()
def result(name):
 s=(D/name).read_text(encoding='utf-8')
 return json.JSONDecoder().raw_decode(s.split('### Result\n',1)[1].lstrip())[0]
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()
assert parent=='955e3567ea1852577f60bdb5862dd483672d32c3'
v2=read(D/'browser-full-v2.json');v4=result('finish-v4-final.log')
assert v2['passed'] and v4['passed']
assert all(not a[k] for a in [v2,v4] for k in ['errors','console','unexpectedFailedRequests'])
assert sum(x['states'] for x in v2['interactions'])==30
assert sum(x['numeric_values_checked'] for x in v2['interactions'])==220
assert len(v2['articles'])==6 and sum(len(x['answers']) for x in v2['articles'])==24
assert sum(x['formulas'] for x in v2['articles'])==11
assert len(v4['search']['queries'])==7 and all(x['rank']==1 for x in v4['search']['queries'])
assert len(v4['corrections']['routes'])==6 and v4['headingRecapture']['scrollY']==0
static=read(D/'static-final.json')
for p in static['pages']:assert sha(R/p['path'])==p['sha256']
assert static['passed'] and static['local_file_links']==39 and static['strict_katex_formulas']==11
original=read(D/'original-labs-lock.json')
assert len(original)==37
for row in original:assert sha(R/row['path'])==row['sha256'],row['path']
catalog=Counter(x['kind'] for x in read(R/'docs/.vitepress/theme/data/catalog.json'))
assert catalog=={'course':180,'model':27,'paper':40,'lab':46,'resource':1,'navigation':7}
for n in [1,2,4]:assert read(D/f'build-v{n}-result.json')['exit_code']==0
assert read(D/'build-v3-result.json')['exit_code']!=0
assert read(D/'tests-v1-result.json')['exit_code']==0
assert '# pass 293' in (D/'tests-v1.log').read_text(encoding='utf-8')
assets=read(D/'public-assets.json')
checked=[a for d in v2['downloads'] if d['lab'] in ['133','135'] for a in d['assets']]
checked+=v4['downloads'][0]['assets']
assert len(checked)==len(assets)==26
for a in assets:
 assert sha(R/a['path'])==a['sha256'] and (R/a['path']).stat().st_size==a['bytes']
 got=next(x for x in checked if x['url']==a['url'])
 assert got['sha256']==a['sha256'] and got['bytes']==a['bytes'] and got['status']==200
packages=[]
for lab,suffix in [('133','index-pool'),('134','sao-credit'),('135','mhc-mixing')]:
 a=next(x for x in assets if f'/labs/{lab}-' in x['url'] and x['url'].endswith('.zip'))
 saved=R/f'output/playwright/glm53-formal/{"final-v4" if lab=="134" else "final-v2"}/download-{lab}.zip'
 assert sha(saved)==a['sha256']
 with zipfile.ZipFile(R/a['path']) as z:
  manifest=json.loads(z.read(f'lab{lab}/MANIFEST.json'))
  for row in manifest['files']:
   source=row.get('source',row.get('source_path'))
   assert sha(R/source)==row['source_sha256']
   assert hashlib.sha256(z.read(row['member'])).hexdigest()==row['member_sha256']
  packages.append({'lab':lab,'path':a['path'],'bytes':a['bytes'],'sha256':a['sha256'],'members':len(z.namelist()),'saved_download_sha_identical':True})
assert [x['members'] for x in packages]==[28,7,7]
reader=read(D/'reader-command-final.json')
assert reader['exit_code']==0 and reader['original_result_bytes_identical']
assert reader['sha256']==packages[1]['sha256']
assert reader['published_command']==v4['corrections']['command']
cleanup=read(D/'cleanup.json')
assert cleanup['preview_remaining']==cleanup['port_listeners']==cleanup['prior_browser_remaining']==0
v2_viewed=[
 'index-390-top.png','article-glm53-heading.png','figure-zoom-desktop.png',
 'article-index-pool-heading.png','article-sao-credit-heading.png','article-mhc-mixing-heading.png',
 'article-sao-heading.png','article-mhc-heading.png','article-sao-formula.png',
 'index-desktop-0.png','index-320-dark.png','credit-desktop-0.png',
 'credit-truncation-preset.png','credit-320-dark.png','mixing-desktop-4.png',
 'mixing-390-results.png','mixing-320-dark.png','article-mhc-formula.png',
 'article-index-pool-formula.png','article-sao-answers.png','article-mhc-answers.png',
 'article-index-pool-answers.png','article-sao-320-dark.png','article-mhc-320-dark.png',
 'article-glm53-320-dark.png','article-index-pool-320-dark.png','article-mhc-mixing-320-dark.png',
 'download-133-390.png','download-135-390.png','article-sao-credit-320-dark.png',
 'sao-font22-390.png','reading-library.png']
v4_viewed=['model-question-desktop.png','model-question-390.png','model-question-320-dark.png',
 'credit-heading-desktop.png','credit-command-390.png','credit-command-320-dark.png',
 'download-134-390.png','search-glm53.png','search-section-landing.png','crosslink-streams.png',
 'credit-heading-desktop-final.png']
rejections={'final-v2/article-sao-credit-heading.png':'Old repository-root command was inconsistent with entering extracted lab134 directory; superseded by v4.',
 'final-v4/credit-heading-desktop.png':'Viewport capture has a blank upper region and missed the heading during navigation/restore; superseded by current-page Control+Home capture.'}
visual=[]
for version,names in [('final-v2',v2_viewed),('final-v4',v4_viewed)]:
 for name in names:
  key=version+'/'+name;p=R/'output/playwright/glm53-formal'/key
  visual.append({'path':p.relative_to(R).as_posix(),'sha256':sha(p),'actually_viewed':True,
   'accepted':key not in rejections,'note':rejections.get(key,'Text/controls or formula/table readable in the shown viewport; long tables/code retain local horizontal scrolling.')})
assert len(visual)==43 and sum(x['accepted'] for x in visual)==41
visual_report={'reviewed':43,'accepted':41,'rejected_after_visual_review':2,'items':visual,
 'additional_rejected_capture_not_visually_read':{'path':'output/playwright/glm53-formal/final-v4/credit-heading-desktop-stable.png','reason':'DOM after capture showed scrollY692.8/headingTop-474.8 despite earlier transient condition; not counted as accepted or viewed.'},
 'earlier_v1_actual_review_count':9,'earlier_v1_excluded_from_final_acceptance':True,
 'not_every_generated_screenshot_claimed_viewed':True,
 'v2_scope':'Unchanged UI and page passages retained; corrected model question and Lab134 command use v4 only.'}
locked=['docs/.vitepress/theme/branch-labs.css','docs/.vitepress/theme/index.js','docs/.vitepress/theme/data/catalog.json',
 'tests/glm53-branch-interactions.test.mjs','tests/fixtures/glm53-branch-ui.json']
locked += [f'docs/.vitepress/theme/components/{n}.vue' for n in ['IndexPoolLab','ActionCreditLab','MhcMixingLab']]
locked += [f'docs/.vitepress/theme/utils/{n}.mjs' for n in ['index-pool','action-credit','mhc-mixing']]
locked += [x['path'] for x in static['pages']]
freeze=[{'path':p,'bytes':(R/p).stat().st_size,'sha256':sha(R/p)} for p in locked]
accept={'date':'2026-10-23','parent_commit':parent,'goal_status':'active',
 'scope':'Six formal GLM53/SAO/mHC/model/lab pages, three local Vue interactions, 26 downloadable assets; bounded acceptance, not full-edition completion.',
 'formal_content':294,'navigation':7,'catalog':dict(catalog),'static':static,
 'unit_tests_passed':293,'new_test_cases':6,'independent_reference_states':460,
 'reference_breakdown':{'index_pool':64,'action_credit_exact_fraction':324,'ideal_mixing_fraction':48,'saved_finite_normalization':20,'dynamic_jacobian':4},
 'browser_states':30,'browser_numeric_checks':220,'browser_details_opened':24,'browser_display_formulas':11,
 'browser_full_v2':'glm53-formal-v1/browser-full-v2.json','browser_targeted_final_v4':'glm53-formal-v1/browser-final-v4.json',
 'browser_coverage':'v2 full flows; v4 all six route loads, two corrected page passages at 1365/390/320, seven search queries/section and cross link, final Lab134 asset hashes/download; unchanged interactions, reading controls, figure viewer and 19 assets inherit v2 evidence.',
 'successful_builds':[1,2,4],'intentionally_interrupted_build':3,
 'runtime_errors':0,'runtime_console_warnings':0,'unexpected_failed_requests':0,
 'accepted_download_handoff_abort_requests':{'v2':len(v2['downloadHandoffs']),'v4':len(v4['downloadHandoffs'])},
 'final_asset_hash_checks':26,'portable_packages':packages,'final_reader_command':reader,
 'original_lab_files_unchanged':37,'new_standard_library_full_runs':3,'new_lab134_runs':2,'new_lab135_runs':1,
 'new_training_or_backward_calls':0,'new_upstream_model_calls':0,'new_GPU_calls':0,'new_fees':0,'new_agents':0,
 'new_paper_full_read_credit':0,'new_Datawhale_full_read_credit':0,
 'actual_screenshots_viewed':43,'accepted_screenshots':41,
 'scientific_limits':['Lab133 three-seed gate training did not consistently improve over uniform pooling; no selective reruns.',
 'Fixed Transformers video multi-beam failure remains visible; no production weights, video file decode or GPU acceptance.',
 'Lab134/135 neural, single/multi-GPU extensions remain designs; no new training in this formal integration batch.'],
 'cleanup':cleanup,'public_release':False,'full_edition_acceptance':False,
 'next':'MiniMax required family: reconcile existing readings before primary historical/current source intake; keep GLM remaining media, all other families, multimodal, Datawhale and whole-book acceptance scope.'}
writes={D/'browser-final-v4.json':pack(v4),D/'visual-review.json':pack(visual_report),D/'final-source-lock.json':pack(freeze),R/'research/glm53-formal-acceptance-v1.json':pack(accept)}
for p in writes:assert not p.exists(),p
names=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for name in names:assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
text='''

> **最新续作定位（GLM53六页正式集成）**：2026-10-23，Goal active，父955e3567。GLM5.3/Flash、SAO/mHC带读及Lab133/134/135共六正式页，三Vue交互和26下载资产完成本批有界验收；正式294内容+7导航（180课程/27模型/40带读/46实验/1资源）。详research/reading/glm53-formal-v1.md及glm53-formal-acceptance-v1.json。
>
> **验证**：293测试含460独立参考状态；浏览器30状态/220数值、24展开答案/11公式、7搜索首位、节内落点、互链、字号/收藏/书签恢复/键盘/图放大，1365/390/320与暗色核。43PNG实际查看，41接受；旧命令页和过渡截图不作最终证据。v2全流及v4两处修正/新包/搜索复核范围分开。3成功构建，v3因修命令主动中断，保留记录。
>
> **包与实证边界**：26资产HTTP/SHA、三个真实下载通过；133包沿既有9MB/28成员，134最终39702B/7成员SHA7b781717，135为20002B/7成员SHA58c8bf03。新增标准库运行3次（134两次/135一次），含按公开原命令在中文空格外部路径解包运行。原始37实验文件未变，0新训练/反向/上游模型/GPU/费用/代理/通读信用。池化门负结果及固定视频多束失败均保留。
>
> **直接下一步**：接续批准的MiniMax家族：先核既有阅读，再读历史至当前官方原文、代码采用范围和原创实验需求。GLM剩余媒体、其他全家族/多模态、Datawhale正文Notebook练习媒体与整书验收继续；B音频听核沿用户确认，不重问。目录存在不等于全书或家族已完成。
>
> **收尾**：全部构建/CPU/浏览器命令终态，命名浏览器关闭、4198预览已停/端口清空，无待poll。首LF/历史12558B尾/实施日志前缀/非GLM对象保护；持续私有commit/push，完整首版前不公开、不启Pages、不标complete。
>
'''
p=R/'HANDOFF.md';old=p.read_bytes();n=old.index(b'\n')+1;add=text.replace('\n','\r\n').encode()
new=old[:n]+add+old[n:];assert new[n+len(add):]==old[n:]
assert hashlib.sha256(new[-12558:]).hexdigest()=='1ff59698110228b1b0f72ca88fd2d9c7684dffa0d4b29a37145c2e2e1f9b96c2'
writes[p]=new
p=R/'research/implementation-log.md';old=p.read_bytes()
text='''

## 2026-10-23 GLM53、SAO/mHC与Lab133—135正式集成

父955e3567。六正式页、三个Vue互动与26下载资产；目录294内容+7导航，180课程/27模型/40原文带读/46实验/1资源。采用前五研究批的固定来源和原实验，不新增论文/Datawhale通读信用；旧GLM51/52页接入后续专题。三题两次尝试的自测题补全题设，Lab134网页/ZIP README同步改成解包后可直接执行的命令。

293测试通过，其中6项新测试采用460独立参考状态。39本地文件链接/11严格KaTeX/26资产静态通过；浏览器v2检查30操作状态/220数值、六页/24答案/11显示公式、三真实下载、七组搜索、锚点、阅读/收藏/书签、键盘、图查看器和手机暗色。v4复核六路由、两处文字修正、最终Lab134七资产及真实下载、七搜索/互链，其他未变范围沿v2；运行错误/警告/异常失败0。43PNG实际查看/41接受，两拒绝截图与一个仅几何判定失败的截图如实保留。最终页首重拍后scrollY0/标题top218。完整范围见visual-review.json。

v1/v2/v4三次构建终态0，v3因修正读者命令主动中断，终态4294967295。大chunk构建提示仍是整书待收口项。早期探针的文字长度假设、精确label选择器、下载ERR_ABORTED误分类、答案关键词假设及页首恢复时序问题均保留，不修改实验科学结果来通过测试。

新标准库CLI三次：134两次/135一次；最终134从README解析实际命令并在中文空格外部目录运行。0新训练/反向/模型/GPU/费用/代理。37原实验文件SHA不变，Lab133三种子未稳定优于均匀池化、Flash视频多束失败和GPU设计边界继续明确。133/134/135最终ZIP分别28/7/7成员，三个真实浏览器下载SHA一致；上游快照/依赖不提交。

命名浏览器与预览已关闭，端口空，无待poll。维护历史保护；持续私有备份，不公开/部署，不将goal标complete。下一MiniMax既有研究对账及官方原文接读；GLM媒体、其他家族、多模态、Datawhale与整书验收范围不缩，B音频确认沿用。详reading/glm53-formal-v1.md和glm53-formal-acceptance-v1.json。
'''
writes[p]=old+text.replace('\n','\r\n').encode()
p=R/'research/first-edition-remaining-20261021.md';old=p.read_bytes();n=old.index(b'\n')+1
add='\r\n> 2026-10-23续更：GLM53模型、SAO/mHC带读、Lab133/134/135六正式页/三交互/26下载完成本批有界验收，现294内容+7导航；293测试、30浏览器状态/220数值、41接受截图，v4读者命令与自测前提修正核实。下一MiniMax既有阅读对账与官方历史至现代来源；GLM媒体/其他家族/多模态/Datawhale/整书与最终公开范围继续。详reading/glm53-formal-v1.md，以下旧计数和下一步属历史。\r\n'.encode()
writes[p]=old[:n]+add+old[n:]
p=R/'research/model-source-inbox.json';s=p.read_bytes().decode();nl='\r\n' if '\r\n' in s else '\n'
start=s.rfind('{',0,s.index('"family": "GLM"'));obj,length=json.JSONDecoder().raw_decode(s[start:]);end=start+length
for entry in obj['entries']:
 name=entry['name']
 if name=='GLM-5.3 and GLM-5.3-Flash selected primary research':
  entry['state']='primary_scopes_preserved_six_formal_pages_three_interactions_Lab133_134_135_bounded_acceptance_done'
  entry['formal_pages']=[x['path'] for x in static['pages']]
  entry['pending']='unread linked media/full family scope;fixed backend video multi-beam limitation retained;full-edition acceptance'
 elif name=='SAO original v1 and Lab134':
  entry['state']='full_reading_preserved_formal_paper_lab134_interaction_and_portable_package_bounded_acceptance_done'
  entry['formal_pages']=['docs/zh-cn/papers/sao.md','docs/zh-cn/labs/sao-credit.md']
  entry['pending']='full neural and distributed training remain documented designs;original two science runs plus two package verification runs counted separately'
 elif name=='mHC original v2 and Lab135':
  entry['state']='full_reading_preserved_formal_paper_lab135_interaction_and_portable_package_bounded_acceptance_done'
  entry['formal_pages']=['docs/zh-cn/papers/mhc.md','docs/zh-cn/labs/mhc-mixing.md']
  entry['pending']='network/distributed training remain documented designs;original science/upstream class checks and extra package matrix run counted separately'
 elif name=='Flash fixed configuration cache vision pipeline':
  entry['pending']='specific video multi-beam failure retained in formal GLM53;no production weight/GPU/file-video-decode claims'
 elif name=='Original IndexPool Lab133':
  entry['state']='selection_and_three_seed_CPU_gate_training_preserved_formal_page_interaction_download_bounded_acceptance_done_no_consistent_uniform_gain'
  entry['formal_pages']=['docs/zh-cn/labs/index-pool.md']
  entry['pending']='GPU variants remain designs;no consistent learned-over-uniform gain;no rerun training in formal integration'
 else:continue
 entry['formal_acceptance']='glm53-formal-acceptance-v1.json'
obj['reading_records'].append('reading/glm53-formal-v1.md')
obj['state']='selected_GLM_history_through_53_formal_scopes_done_remaining_media_and_full_family_edition_incomplete'
obj['next']='GLM既有台账中的未读媒体/未采用源码与全家族范围仍分项保留；固定视频多束失败明确记录。全书接续其他必需家族（下一MiniMax先核既有阅读），多模态/Datawhale及最终验收继续。'
obj['last_checked']='2026-10-23'
lines=json.dumps(obj,ensure_ascii=False,indent=2).splitlines();rep=nl.join([lines[0]]+['    '+x for x in lines[1:]])
writes[p]=(s[:start]+rep+s[end:]).encode()
assert writes[p].startswith(s[:start].encode()) and writes[p].endswith(s[end:].encode())
pres={'handoff_historical_tail_sha256':hashlib.sha256(writes[R/'HANDOFF.md'][-12558:]).hexdigest(),
 'handoff_first_LF_only_insertion':True,'implementation_old_prefix_preserved':True,'inbox_outside_GLM_bytes_preserved':True,
 'remaining_first_LF_only_insertion':True,'original_lab_files_sha256_unchanged':37}
writes[D/'maintenance-preservation.json']=pack(pres)
for p,b in writes.items():p.write_bytes(b)
print(json.dumps({'accepted_formal_pages':6,'formal_content':294,'navigation':7,'tests':293,'browser_states':30,'numeric_checks':220,'screenshots_viewed':43,'screenshots_accepted':41,'goal':'active'},ensure_ascii=False))
