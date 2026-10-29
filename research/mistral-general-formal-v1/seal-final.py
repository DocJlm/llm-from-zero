from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1];N=D.name
def read(p):return json.loads(p.read_bytes())
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
parent=git('rev-parse','HEAD').decode().strip();assert parent=='b705f82bcc5bacadbf195a52c8356ef2d6ac5067'
assert not git('diff','HEAD','--name-only').strip() and not git('diff','--cached','--name-only').strip()
for label in ['content-v3','tests-v3','build-v3','download-v3','adoption-v1','preservation-v1']:assert read(D/(label+'.status.json'))['exit_code']==0
assert '# tests 499' in (D/'tests-v3.log').read_text('utf8') and '# fail 0' in (D/'tests-v3.log').read_text('utf8')
content=read(D/'content-check-v3.json');assert (content['sections'],content['answers'],content['strict_formulas'])==(37,18,7)
source=read(D/'build-v3-source-snapshot.json')['files'];assert len(source)==13
for x in source:assert rec(R/x['path'])==x
adoption=read(D/'adoption-check.json');assert adoption['passed']
for x in adoption['reused_evidence']:assert rec(R/x['path'])==x
lab=read(R/'research/revision-ledger-cpu-v1/lab-lock.json')['files'];assert len(lab)==20
for x in lab:assert rec(R/x['path'])==x
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
assert not git('diff','HEAD','--name-only','--','labs').strip() and not git('ls-files','--','.references').strip()
start=read(D/'start.json')
for rel in start['append_only']:assert (R/rel).read_bytes().startswith((D/'before'/rel).read_bytes())
assert (R/'docs/.vitepress/theme/index.js').read_bytes()==(D/'before/docs/.vitepress/theme/index.js').read_bytes()
old_catalog=read(D/'before/docs/.vitepress/theme/data/catalog.json');catalog=read(R/'docs/.vitepress/theme/data/catalog.json');byid={x['id']:x for x in catalog}
assert len(old_catalog)==423 and len(catalog)==426 and all(byid[x['id']]==x for x in old_catalog)
labels=[f'browser-layout-{i}-v3' for i in range(4)]+['browser-interactions-v3','browser-control-regression-v3','browser-visual-final-v3','browser-numeric-v3','browser-reader-v3','browser-details-v3','browser-final-complete-v3','browser-atomic-scroll-v3','browser-formula-scroll-v3']
reports={label:read(D/(label+'.json')) for label in labels}
assert all(x['passed'] for x in reports.values())
assert sum(reports[f'browser-layout-{i}-v3']['layout_combinations'] for i in range(4))==32
assert all(reports[f'browser-layout-{i}-v3']['bookmarks_restored']==1 for i in range(4))
control=reports['browser-control-regression-v3'];assert len(control['range_states'])==10 and len(control['atomic_output_cells'])==4
visual=reports['browser-visual-final-v3'];assert visual['widget_layout_combinations']==16 and visual['contrast_cases']==96
minimum=min(x['ratio'] for row in visual['rows'] for x in row['colors']);assert minimum>=4.5
assert reports['browser-numeric-v3']['numeric_table_layout_combinations']==24
reader=reports['browser-reader-v3'];assert len(reader['search_queries'])==5 and len(reader['crosslinks'])==6 and len(reader['anchors'])==2
assert reader['code_copies']==1 and reader['downloads']==1 and reader['mobile_navigation'] and reader['sidebar_entry']
assert reports['browser-atomic-scroll-v3']['keyboard']>0 and reports['browser-atomic-scroll-v3']['wheel']>0
assert len(reports['browser-formula-scroll-v3']['keyboard_scrollable_formulas'])==2
for x in reports.values():
 audit=x.get('audit');assert audit is not None
 assert not audit['errors'] and not audit['consoleErrors'] and not audit['consoleWarnings']
 assert all(r['url']=='http://127.0.0.1:4234/llm-from-zero/labs/revision-ledger/revision-ledger-v1.zip' and r['reason']=='net::ERR_ABORTED' for r in audit['failedRequests'])
download=read(D/'download-check-v3.json');assert download['passed'] and len(download['copies'])==5 and download['all_members_verified_against_manifest_and_lab']
assert all(x['members']==21 and x['bytes']==2991762 and x['sha256']=='d4cf2e4c8230cc9e3700a8f151becbe96e63ea8daf31ab13592e2ebf2864ff93' for x in download['copies'])
for x in download['copies']:
 actual=rec(R/x['path']);assert all(actual[k]==x[k] for k in ['path','bytes','sha256'])
assert read(D/'preview-closure-v3.json')['port_closed'] and read(D/'dev-closure-v1.json')['port_closed']
assert 'closed' in (D/'browser-close-v3.log').read_text('utf8')
reviewed={
 'visual/ledger-errors-390-dark.png':'UNKNOWN / R5保持一行；错误格式说明仍存在，表格横滚承载完整列。',
 'visual/resource-1365-dark.png':'主KV、draft KV、合计和另列权重含义清楚，宽屏数值未拆行。',
 'layout-final/labs-revision-ledger-320-dark.png':'320窄屏标签/复选框/滑块清晰，4/4滑块位于末端，已读标签对比清楚。',
 'numeric/draft-geometry-390-light.png':'精确数值表保持局部滚动与可见提示，不引起整页横溢。',
 'numeric/scaling-right-390-dark.png':'右侧采用边界列完整可读；长系数随局部表格滚动保留。',
 'numeric/rules-right-390-dark.png':'四视图分母/稳定与正确两列仍区分，数字不拆行。',
 'details/commands-390-light.png':'下载命令区域实际可见，四条命令与后续说明完整。',
 'details/cache-formula-1365-dark.png':'宽公式处于已有局部横滚容器；另做键盘核验，不能把初始可见片段误称整式。',
 'details/exercise-390-dark.png':'展开答案与问题结构清楚，分组概率题和完整答案可读。',
 'layout-final/models-mistral-general-models-320-dark.png':'四个下拉输入适应320宽度，长说明换行，控件未越界。',
 'details/ledger-output-right-390-dark.png':'键盘/滚轮滚到右侧，UNKNOWN引用搭配非法说明清晰，聚焦轮廓可见。',
 'details/cache-formula-right-1365.png':'原有tabindex0公式横滚后可见MLA完整0.75MiB表达式，页面不横溢。',
}
out=R/'output/playwright/mistral-general-formal-v1/production-v3';screens=list(out.rglob('*.png'));assert len(screens)==83
review={'passed':True,'actual_images_viewed':len(reviewed),'screenshots_produced':len(screens),'images':[{**rec(out/p),'observation':note} for p,note in reviewed.items()],'earlier_reviews_separate':{'production_v1':5,'production_v2':3,'development':1},'scope':'Representative actual pixel inspection plus recorded layout/contrast/interaction checks; not all screenshots were visually inspected.'}
save(D/'visual-review-v3.json',review)
next_step='继续Magistral：v1的23页文字、18材料原页及博客静态图已实际读看，先封存有限数值/方法检查与差异，再核1.1/1.2等版本及必要采用实现、设计原创实验和正式页；续其余家族、17方向、Datawhale与全书终验。'
summary={'date':'2026-10-29','sealed_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'production_source_commit':read(D/'build-v3-launch.json')['source_commit'],'goal_status':'active','status':'three_general_Mistral_pages_bounded_formal_acceptance','pages':3,'sections':37,'answers':18,'strict_formulas':7,'widgets':2,'tests_passed':499,'final_build':'build-v3','final_build_seconds':read(D/'build-v3.status.json')['seconds'],'page_layouts':32,'widget_layouts':16,'numeric_table_layouts':24,'contrast_samples':96,'minimum_contrast':minimum,'native_range_states':10,'atomic_output_widths':4,'formula_keyboard_widths':2,'search_queries':5,'crosslinks':6,'anchors':2,'bookmark_and_progress_pages':4,'code_copies':1,'actual_downloads':1,'download_copies_byte_equal':5,'zip_members':21,'screenshots_produced_final':83,'screenshots_actually_viewed_final':12,'all_dedicated_previews_closed':True,'formal_content':419,'navigation':7,'old_catalog_entries_preserved':423,'Lab_index_unchanged':67218,'reused_Lab162_files':20,'reused_adoption_evidence_reverified':17,'earlier_source_preservation_check_reused':632,'new_paper_or_Datawhale_credit_this_formal_batch':0,'neural_training_implemented':False,'model_forwards':0,'training_steps':0,'GPU_calls':0,'dependency_installs':0,'new_agents':0,'cloud_cost':0,'old_hydration_cause_resolved':False,'whole_book_performance_gate_complete':False,'whole_family_complete':False,'whole_goal_complete':False,'public_release':False,'parallel_Magistral_reading_not_sealed_here':True,'next':next_step}
save(D/'summary.json',summary)
manifest={'pages':[x for x in source if x['path'] in ['docs/zh-cn/'+s+'.md' for s in start['slugs']]],'production_files':source,'reused_Lab162_files':lab,'source_adoption_evidence':adoption['reused_evidence'],'preservation_record':rec(D/'preservation-check.json'),'final_download':rec(D/'download-check-v3.json'),'final_visual_review':rec(D/'visual-review-v3.json'),'new_upstream_sources_or_reading_credit':0,'formal_content':419,'navigation':7}
save(R/f'research/manifests/{N}.json',manifest)
save(R/'research/mistral-general-formal-acceptance-v1.json',{'bounded_three_page_formal_acceptance':True,'summary':summary,'manifest':f'manifests/{N}.json','source_snapshot':f'{N}/build-v3-source-snapshot.json','report':f'reading/{N}.md','full_book_acceptance':False})
report='''# Mistral通用三页正式接入\n\n2026-10-29，Goal active。家族、原文带读、修订单实验三页37节18答案7公式、两交互与Lab162网站下载通过本批局部正式验收。正文419篇加7导航；不代表Mistral全家族或整书已完成。\n\n采用已有固定来源与Lab162，新增论文/Datawhale/上游代码通读信用0。正文区分版本与API、许可与开放权重、专家库与激活参数、持久KV与临时展开、draft新增资源与实际提速。Small4跨后端系数差、Large2407受限配置及Large4未取得权重/实现保留边界。B/C/D神经训练仍为设计，入口未实现。\n\n最终499测试、content-v3、build-v3成功；构建包装耗时1276.6402813秒。32页面、16交互、24精确表布局，96对比度（最低5.20817）、10原生滑块状态、4答案不拆词宽度、两宽度公式键盘滚动、5搜索、6互链、2锚点、四页收藏/进度、复制与移动导航通过。83最终截图实际看12张，不能说83张全看。只有真实下载触发的预期ERR_ABORTED，无未解释运行错误。\n\n网站ZIP、研究包、构建产物、浏览器下载与HTTP下载五份2991762字节/SHA一致，21成员均核manifest及Lab原文件。复用原CPU隔离重跑，不新增神经训练成绩。\n\n保留全部中间失败：主题过渡中的误测与真实暗色标签低对比度、动态max导致原生range值落后、UNKNOWN拆行、预览就绪前连接失败、错误QA URL及ZIP校验器旧路径假设。修正先开发实测，再以第三次生产构建验收，未用旧构建代替最终结果。详[修正记录](../mistral-general-formal-v1/amendments.md)。\n\n13份最终源码身份、20份Lab文件、17份实际采用证据重新核对；423旧目录对象精确保留，三旧页只追加，67218 Lab索引不变。之前632份来源保全结果沿用，未把未改的全量源码/模型重新计成阅读或训练。专用浏览器、4234预览及4235开发进程均关闭。\n\n并行Magistral阅读独立记账，本报告不据此增加本批阅读信用。下一步见[接续说明](../mistral-general-formal-v1/adoption-next.md)，继续Magistral必要核查和全书范围；旧hydration原因、大chunk性能、Datawhale逐篇阅读与最终线上验收仍未关闭。私有push不是公开首版。\n'''
with (R/f'research/reading/{N}.md').open('x',encoding='utf8',newline='\n') as f:f.write(report)
with (D/'adoption-next.md').open('x',encoding='utf8',newline='\n') as f:f.write('# 下一步：Magistral与整书剩余范围\n\n'+next_step+'\n\n当前有效生产证据为build-v3与production-v3，499测试/37节18答案7公式，两个控件问题已验证修复。旧构建和开发证据只保留过程，不要据其替代最终验收。\n\nMagistral已有独立目录research/magistral-primary-v1，文本和原图实际范围以reading-progress-full-report.json及两份阅读journal为准；不重计已读。图1/表2的43.3/43.4差异、Small3/3.1称呼、基准选模、奖励定义与定性示例理由边界需带入后续采用。后续版本和采用实现尚未核读完，不从索引补写。\n\n本批新源码和Lab162锁在formal-lock.json；catalog以及三处追加主线页后续若需改变须明确例外并保留原内容。前代专题和上游快照继续保全。旧hydration/大chunk性能门及全书最终公开验证尚未完成，完整首版验收前保持私有、Pages关闭。\n')
paragraphs=[
 '**最新正式接入（Mistral通用三页）**：2026-10-29，父b705f82b，Goal active。三页37节18答案7公式、两交互与Lab162真实下载完成局部正式验收；419正文+7导航。最终版本为build-v3/production-v3，原生滑块同步与输出不拆词均已核。',
 '**实际检查**：499测试，最终构建1276.64秒；32页面/16交互/24数值表、96对比度最低5.208、10滑块状态、4答案宽度、2公式键盘宽度、5搜索6互链2锚点、四页收藏进度及复制/移动导航通过。83截图实际看12，五份ZIP与21成员一致。13源码/20Lab/17采用证据重核；423旧目录对象和67218Lab索引保全。预览4234及开发4235、专用浏览器已关闭。',
 '**直接下一步**：'+next_step+' 本正式接入批阅读信用0，并行Magistral另记。0模型/训练/GPU/安装/新代理/云费，旧hydration与大chunk性能门继续；私有备份不等于首版验收。详reading/mistral-general-formal-v1.md与mistral-general-formal-acceptance-v1.json。',
]
maintenance=[]
for rel in start['maintenance']:
 old=(R/rel).read_bytes();p=D/'before-final-v3'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(old)
 if rel.endswith('.md'):
  if rel.endswith('implementation-log.md'):new=old+('\n\n## 2026-10-29：Mistral通用三页最终生产验收\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode();assert new.startswith(old)
  else:
   at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 else:
  text=old.decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
  family['state']='modern_small_and_general_formal_accepted_other_branches_pending';family['next']=next_step
  entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线');entry['state']='bounded_family_reading_and_Lab_formal_pages_accepted';entry['next']='后续公开状态与部署变化按新来源另核，不覆盖本批固定版本；余分支继续。'
  family['reading_records']+=[f'reading/{N}.md'];key='general_formal_checkpoint';assert key not in family
  family[key]={'manifest':f'manifests/{N}.json','acceptance':'mistral-general-formal-acceptance-v1.json','pages':start['slugs'],'tests':499,'build':'build-v3','native_range_states':10,'download_verified':True,'neural_training_implemented':False,'family_complete':False}
  pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
  block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);outtext=text[:a]+replacement+text[a+length:];assert json.loads(outtext)==obj
  restore=copy.deepcopy(family)
  for k in ['state','next','reading_records']:restore[k]=before[k]
  del restore[key]
  for e in restore['entries']:
   if e['name']==entry['name']:
    prev=next(x for x in before['entries'] if x['name']==e['name'])
    for k in ['state','next']:e[k]=prev[k]
  assert restore==before and outtext[:a]==text[:a] and outtext[a+len(replacement):]==text[a+length:];new=outtext.encode()
 (R/rel).write_bytes(new);maintenance.append(rec(R/rel))
save(D/'maintenance-final-check.json',{'passed':True,'files':maintenance,'earlier_content_and_other_family_entries_preserved':True})
save(D/'formal-lock.json',{'files':source+lab,'production_screenshots':[rec(p) for p in sorted(screens)],'final_evidence':[rec(D/(label+'.json')) for label in labels]+[rec(D/'visual-review-v3.json'),rec(D/'download-check-v3.json')],'scope':'Three pages, local widgets, actual final checks and unchanged Lab162; whole family and whole book incomplete.'})
excluded={'check-lock.json','seal-final-v1.log','seal-final-v1.status.json'}
files=[p for p in sorted(D.rglob('*')) if p.is_file() and p.name not in excluded]+[R/f'research/reading/{N}.md',R/f'research/manifests/{N}.json',R/'research/mistral-general-formal-acceptance-v1.json']
save(D/'check-lock.json',{'files':[rec(p) for p in files]+maintenance,'new_source_files':source,'goal_status':'active'})
print(json.dumps({'passed':True,'formal_content':419,'pages_accepted':3,'tests':499,'final_screenshots':83,'actual_images_viewed':12,'locked_files':len(files)+len(maintenance),'goal_status':'active'}))
