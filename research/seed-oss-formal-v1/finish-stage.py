from pathlib import Path
import json,hashlib,datetime,socket,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent
def read(p):return json.loads(p.read_bytes())
def info(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def write(p,obj):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==read(D/'start.json')['parent_commit']
for label in ['browser-interactions-v2','browser-layout-v1','browser-search-v1','browser-reader-v1','browser-final-v1','browser-formulas-v1','browser-widget-crops-v1','browser-runtime-final-v1']:
 assert read(D/(label+'.json'))['passed'],label
for label in ['build-v2','tests-v1']:assert read(D/(label+'.status.json'))['exit_code']==0,label
assert '# pass 417' in (D/'tests-v1.log').read_text(encoding='utf8')
for file in ['content-check','package-check','preservation-check','served-check','download-check']:assert read(D/(file+'.json'))['passed'],file
visual=read(D/'visual-review.json');assert visual['actually_viewed']>=12
closure=read(D/'closure.json');assert closure['browser_closed'] and closure['preview_port_closed']
with socket.socket() as s:s.settimeout(1);assert s.connect_ex(('127.0.0.1',4218))!=0
content=read(D/'content-check.json');assert content['content']==372
assets=read(D/'evidence-build.json')['assets']
for name,row in assets.items():assert info(R/'docs/public/labs/158-two-counter'/name)['sha256']==row['sha256']
for row in visual['screenshots']:assert info(R/row['path'])['sha256']==row['sha256']
write(R/'research/manifests/seed-oss-formal-v1.json',{'date':'2026-10-26','reused_manifests':['seed-oss-primary-v1.json','two-counter-data-v1.json','two-counter-core-v1.json','two-counter-run-v1.json'],
 'new_upstream_snapshot_files':0,'sources':[],'new_full_paper_credit':0,'new_Datawhale_credit':0,'formal_pages':[info(R/r['file']) for r in content['pages']],
 'assets':[info(R/'docs/public/labs/158-two-counter'/name) for name in assets],'new_original_components':[info(p) for p in sorted((R/'docs/.vitepress/theme/components').glob('SeedOss*'))],
 'scripted_budget_cases':48,'new_neural_forward_calls':0,'new_backwards':0,'new_optimizer_updates':0})
with (R/'research/reading/seed-oss-formal-v1.jsonl').open('x',encoding='utf8',newline='\n') as f:
 for source,observation in [('research/seed-oss-primary-v1/candidates','两篇旧候选按配置/模板/索引/小机制证据层次整合，原件保持；不把原始资料带读计成技术论文'),('labs/158-two-counter','数据/神经/运行层证据复用；保留13条件0/16、未提交计算、干预语义null、完整三seed未跑'),('docs/.vitepress/theme/components/SeedOssBudgetLab.vue','48脚本条件与真实13条件分区显示；每前缀计数由已有Python独立审计器产生，新增3/7只是教学档位')]:
  f.write(json.dumps({'date':'2026-10-26','source':source,'status':'existing_evidence_formally_adopted','observation':observation,'new_full_paper_credit':0,'new_Datawhale_credit':0},ensure_ascii=False)+'\n')
paragraphs=[
 '**最新续作定位（Seed-OSS三正式页）**：2026-10-26，Goal active，父07cc8210。models/seed-oss、papers/seed-oss、labs/two-counter及三交互/8下载资源完成本地核验；正式372正文+7导航（180课程/51模型/71原文带读/69实验/1资源）。第二篇是原始资料带读，不新增论文信用。详reading/seed-oss-formal-v1.md与seed-oss-formal-acceptance-v1.json。',
 f'**实际检查**：417测试、19严格公式/20本地链接、24种明暗22px布局、18答案、6搜索、3收藏/进度/互链、1复制/4下载；{visual["captured"]}截图实际看{visual["actually_viewed"]}。74成员源码包项目外73摘要、24数据重建、41计划锁/解析8/8通过，三个专用包字节同。首构建因JSONL链接被当页面而失败，改为源码包内路径后build-v2通过，保留失败日志。',
 '**直接下一与边界**：按seed-oss-formal-v1/adoption-next.md接Seed1.6/1.8/2.0/2.1现代卡与其余分支，再全书完整范围。1.8/2.0/2.1仍只是缓存，需实际正文/图表阅读。Lab158全部287文件、Lab157全部228文件、125源记录与候选/设计/依赖保持；五旧页仅加7related。真实模型13条件仍0/16，三seed/GPU仍设计；本轮0新神经/训练/全文论文/Datawhale/上游权重/安装/API/GPU/代理/听核/云费。大chunk留整书性能门；浏览器seedossformal与4218预览已关。仅私有备份，未公开/complete。']
changes=[]
for rel in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']:
 p=R/rel;before=(D/'before'/rel).read_bytes();assert p.read_bytes()==before,rel;s=before.decode('utf8');nl='\r\n' if '\r\n' in s else '\n'
 if rel.endswith('model-source-inbox.json'):
  replacements={
   'early_Thinking_formal_Seed_OSS_Lab158_run_layer_ready_three_formal_pages_pending':'early_Thinking_and_Seed_OSS_formal_local_checks_done_modern_and_other_branches_pending',
   '早期Thinking三正式页已核；Seed-OSS两候选/Lab158数据、神经、计划/报告/真实可恢复队列和包外已核，直接接三正式页，再其余分支和全书。':'早期Thinking和Seed-OSS/Lab158三正式页及交互/源码包/本地站点已核；接现代卡/其余分支和全书，完整训练仍仅设计。',
   'Seed_OSS_Lab158_plan_reports_queue_recovery_complete_for_formal_adoption_other_branches_pending':'Seed_OSS_Lab158_three_formal_pages_local_acceptance_complete_modern_other_branches_pending',
   '按two-counter-run-v1/adoption-next.md直接整合Seed-OSS模型/原始资料带读/Lab158正式页、交互与下载和本地站点验收；随后现代卡/其余family-queue与整书完整范围。':'按seed-oss-formal-v1/adoption-next.md接现代Seed1.6/1.8/2.0/2.1卡片正文与图表、其余family-queue及整书完整范围；已缓存不算通读。'}
  for a,b in replacements.items():assert s.count(a)==1,a;s=s.replace(a,b)
  token='"reading/two-counter-run-v1.jsonl"';tail=s[s.index(token)+len(token):];ln='\r\n' if tail.startswith('\r\n') else '\n'
  a='        '+token+ln+'      ]';b='        '+token+','+ln+'        "reading/seed-oss-formal-v1.md",'+ln+'        "reading/seed-oss-formal-v1.jsonl"'+ln+'      ]';assert s.count(a)==1;s=s.replace(a,b)
  key='      "family_queue": "seed-intake-v1/family-queue.json",';record={'reading':'reading/seed-oss-formal-v1.md','manifest':'manifests/seed-oss-formal-v1.json','acceptance':'seed-oss-formal-acceptance-v1.json','pages':['models/seed-oss','papers/seed-oss','labs/two-counter'],'content_total':372,'navigation':7,'node_tests':417,'new_components':3,'assets':8,'source_members':74,'local_site_checked':True,'new_paper_credit':0,'new_Datawhale_credit':0,'new_neural_calls':0,'full_seeds_completed':[],'public_release':False,'family_complete':False}
  block=json.dumps(record,ensure_ascii=False,indent=2).replace('\n','\n      ').replace('\n',ln);assert s.count(key)==1;s=s.replace(key,key+ln+'      "seed_oss_formal": '+block+',');json.loads(s)
 elif rel.endswith('implementation-log.md'):s+=nl+nl+'## 2026-10-26：Seed-OSS原始资料与双计数器三正式页'+nl+nl+nl.join('- '+x for x in paragraphs)+nl
 else:
  first=s.index('\n')+1;s=s[:first]+nl+nl.join('> '+x+nl for x in paragraphs)+nl+s[first:]
 p.write_bytes(s.encode());changes.append({'path':rel,'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':info(p)['sha256']})
write(D/'maintenance-update.json',{'files':changes,'formal_content':372,'navigation':7})
evidence=[R/'research/reading/seed-oss-formal-v1.md',R/'research/reading/seed-oss-formal-v1.jsonl',R/'research/manifests/seed-oss-formal-v1.json']
evidence += [p for p in sorted(D.rglob('*')) if p.is_file() and 'before' not in p.relative_to(D).parts]
write(R/'research/seed-oss-formal-acceptance-v1.json',{'date':'2026-10-26','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':read(D/'start.json')['parent_commit'],'goal':'active','three_pages_local_acceptance_passed':True,'formal_content':372,'navigation':7,'counts':content['counts'],
 'node_tests':417,'strict_formulas':19,'local_links':20,'new_components':3,'assets':8,'scripted_budget_records':48,'browser_distinct_scripted_effects':38,'actual_conditions_checked':13,'recovery_records_checked':3,
 'layout_combinations':24,'answers':18,'search_checks':6,'favorites_and_progress':3,'copies':1,'downloads':4,'screenshots':visual['captured'],'actually_viewed':visual['actually_viewed'],
 'source_members':74,'source_bytes':assets['two-counter-source-v1.zip']['bytes'],'full_training_completed_seeds':[],'new_forward_calls':0,'new_backward_calls':0,'new_updates':0,'new_full_paper_credit':0,'new_Datawhale_credit':0,
 'preservation':read(D/'preservation-check.json'),'first_build_failure_preserved':True,'large_chunk_warning_remains':True,'public_release':False,'whole_book_complete':False,'next':'research/seed-oss-formal-v1/adoption-next.md','evidence':[info(p) for p in evidence]})
print(json.dumps({'passed':True,'content':372,'navigation':7,'goal':'active','public_release':False}))
