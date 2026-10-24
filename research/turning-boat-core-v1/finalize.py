from pathlib import Path
import copy,hashlib,json,subprocess,datetime
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;L=R/'labs/152-turning-boat'
def read(p):return json.loads(p.read_bytes())
def rec(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def put(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
parent=subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip();assert parent==read(D/'start.json')['parent_commit']
labels=['data-build','data-check','model','protocol','score','plan','estimate','portable-data-build','rebuilt-compare','portable-model','package','portable-protocol','portable-score','portable-plan','portable-compare','preservation']
for label in labels:assert read(D/(label+'-v1.status.json'))['exit_code']==0,label
pres=read(D/'preservation-check.json');assert pres['passed'] and pres['old_cache_files']==3124 and len(pres['thirty_candidate_locks'])==30
reports={n:read(L/'results'/f'{n}-v1/report.json') for n in ['model','protocol','score','plan','data-check']}
assert all(x['passed'] for x in reports.values());assert sum(reports[k]['checks'] for k in ['model','protocol','score','plan'])==133
package=read(D/'package-v1.json');portable=read(D/'portable-comparison.json');assert package['passed'] and portable['passed'] and portable['regenerated_files_identical']==16394
assert reports['model']['calls']=={'autograd_calls':7,'completed':22,'default_completed':1,'entries':27,'optimizer_updates':0}
assert read(D/'portable-model-v1.json')['neural_entries']==1
assert rec(D/'candidates/lab-turning-boat.md')['sha256']==read(D/'candidate-static-check-v2.json')['sha256']
for name in ['model','plan']:
    for row in reports[name]['source_files']:assert rec(L/row['path'])['sha256']==row['sha256'],row['path']
maintenance=['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']
for n in maintenance:assert (R/n).read_bytes()==(D/'before'/n).read_bytes(),n
note=f'''
> **最新续作定位（Lab152完整设计与核心完成）**：2026-10-25，Goal active，父{parent[:8]}。原创“让纸船按序转弯”：256世界/2048任务、26624帧引用独立像素审计、74256参数，39模型/23协议/46评分/25设计检查通过；详reading/turning-boat-core-v1.md与turning-boat-core-acceptance-v1.json。
>
> **实际范围与直接下一**：0优化器更新、0神经视频评分。本地27模型入口/22完成/5拒绝/7autograd，包外另1默认形状前向；{package['members']}成员核心包已解压核验，16394数据文件包外重建同字节。按turning-boat-core-v1/adoption-next.md接真实6与2+4训练恢复、48请求生成恢复/文件评分/实际读取审计，再混元视频三正文和Lab正式页交互。完整2000步三种子/GPU仍设计，正式341+7不变。
>
> **保持与边界**：3124旧缓存/65历史/30候选锁/旧Lab与5223当前Lab151/324正式源/303张量保持。0新权重/依赖/API/GPU/代理/费用/Datawhale信用，无新browser/preview，旧Chrome空白页关闭未知。8规则GIF仅解码104帧、1展开图目视，不称播放或模型生成。旧试听审阅不扩；全部家族/17方向/阅读/公开验收继续，私有备份，未complete。
>

'''
changes={}
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md']:
    p=R/name;before=p.read_bytes();nl='\r\n' if b'\r\n'in before else '\n'
    addition=('\n\n## 2026-10-25 Lab152原创视频完整设计与核心\n'+note) if name.endswith('implementation-log.md') else note
    if name.endswith('implementation-log.md'):addition=addition.rstrip('\n')+'\n'
    data=addition.replace('\n',nl).encode();pos=len(before) if name.endswith('implementation-log.md') else before.index(b'\n')+1
    p.write_bytes(before[:pos]+data+before[pos:]);assert p.read_bytes()[:pos]+p.read_bytes()[pos+len(data):]==before
    changes[name]={'before_sha256':hashlib.sha256(before).hexdigest(),'after_sha256':rec(p)['sha256'],'insertion_offset':pos,'insertion_bytes':len(data),'original_bytes_unchanged':True}
p=R/'research/model-source-inbox.json';raw=p.read_bytes().decode();before_all=json.loads(raw);expected=copy.deepcopy(before_all)
family=next(f for f in expected['families'] if f['family']=='混元 Hunyuan');old=copy.deepcopy(family);entry=next(e for e in family['entries'] if e['name']=='视频与声音')
# Keep prior paper/source fields as historical evidence, add a separately scoped experiment record.
entry.update(state='video_sources_and_Lab152_design_core_done_runtime_and_formal_pending_audio_unread',next='按turning-boat-core-v1/adoption-next.md接训练生成恢复与文件评分，再正式页交互；声音与所有既定范围继续。',experiment_full_design_complete=True,experiment_implemented=False,experiment_core_implemented=True)
entry['experiment_core']={'lab':'labs/152-turning-boat','reading':'reading/turning-boat-core-v1.md','manifest':'manifests/turning-boat-core-v1.json','acceptance':'turning-boat-core-acceptance-v1.json','data_worlds':256,'data_tasks':2048,'pixel_checked_frame_references':26624,'parameters':74256,'named_checks':133,'local_model_entries':27,'local_model_completed':22,'local_model_rejected':5,'portable_model_entries':1,'autograd_calls':7,'optimizer_updates':0,'neural_videos_scored':0,'package_members':package['members'],'rebuilt_data_files_identical':16394,'full_training_generation_runtime':False,'full_learning_and_GPU':'design_only'}
family['state']='language_OCR_image_formal_done_video_original_design_core_done_runtime_pending'
family['next']='按turning-boat-core-v1/adoption-next.md接Lab152完整CPU流程和视频正式集成，再声音/其他多模态/专用、所有家族、Datawhale、17方向与公开验收。'
family['reading_records'].append('reading/turning-boat-core-v1.md')
decoder=json.JSONDecoder();nl='\r\n' if '\r\n'in raw else '\n';marker=raw.index('"name": "视频与声音"');start=raw.rfind('{',0,marker)
prior,n=decoder.raw_decode(raw[start:]);assert prior==next(e for e in old['entries'] if e['name']=='视频与声音')
indent=' '*max(0,len(raw[raw.rfind('\n',0,marker)+1:marker])-2);replacement=json.dumps(entry,ensure_ascii=False,indent=2).replace('\n',nl+indent)
raw=raw[:start]+replacement+raw[start+n:]
for key in ['state','next']:
    a=json.dumps(old[key],ensure_ascii=False);b=json.dumps(family[key],ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b,1)
fm=raw.index('"family": "混元 Hunyuan"');kp=raw.index('"reading_records":',fm);pos=raw.index('[',kp);prior,n=decoder.raw_decode(raw[pos:]);assert prior==old['reading_records']
indent=' '*len(raw[raw.rfind('\n',0,kp)+1:kp]);replacement=json.dumps(family['reading_records'],ensure_ascii=False,indent=2).replace('\n',nl+indent)
raw=raw[:pos]+replacement+raw[pos+n:];assert json.loads(raw)==expected;p.write_bytes(raw.encode())
changes['research/model-source-inbox.json']={'before_sha256':rec(D/'before/research/model-source-inbox.json')['sha256'],'after_sha256':rec(p)['sha256'],'only_entry':'视频与声音','other_family_fields_changed':['state','next','reading_records'],'outside_target_ranges_bytes_unchanged':True,'deep_equality_verified':True}
put(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
sources=sorted(D.glob('*.py'))+sorted((D/'candidates').glob('*.md'))+[D/'adoption-next.md',R/'research/reading/turning-boat-core-v1.md']+sorted(p for p in L.iterdir() if p.is_file())
put(D/'final-draft-source-lock.json',[rec(p) for p in sources])
manifest={'date':'2026-10-25','parent_commit':parent,'stage':'original_design_and_data_model_scorer_core','prior_adoption':'research/hunyuan-video-code-v1/adoption-contract.md','lab_index':rec(D/'lab-file-index.json'),'source_lock':rec(D/'final-draft-source-lock.json'),'data_manifest':rec(L/'data-v1/manifest.json'),'package':rec(D/'package-v1.json'),'portable':rec(D/'portable-comparison.json'),'new_upstream_reading_credit':0,'new_Datawhale_credit':0,'new_upstream_cache_files':0,'raw_upstream_committed':False,'original_rule_media':True,'model_training_or_generated_media':False,'new_tensor_files':0,'scope':'Original pixels, tasks, tiny dense flow network and scorer; not upstream model reproduction'}
put(R/'research/manifests/turning-boat-core-v1.json',manifest)
evidence={n:rec(D/n) for n in ['package-v1.json','portable-model-v1.json','rebuilt-comparison.json','portable-comparison.json','source-static-check.json','authored-and-visual-check.json','candidate-static-check-v2.json','final-draft-source-lock.json','lab-file-index.json']}
for n in ['model','protocol','score','plan','estimate','data-check']:evidence[n]=rec(L/'results'/f'{n}-v1/report.json')
accept={'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':parent,'goal':'active','passed_design_core_stage':True,'formal_content':341,'navigation':7,'new_formal_pages':0,'full_experiment_design_complete':True,'runtime_training_generation_recovery_complete':False,'full_learning_complete':False,'upstream_full_model_run':False,'named_checks':133,'data':reports['data-check'],'parameters':74256,'new_neural_accounting':{'local_entries':27,'local_completed':22,'local_rejected':5,'local_default_completed':1,'portable_entries':1,'portable_completed':1,'total_entries':28,'total_completed':23,'autograd_calls':7,'optimizer_updates':0,'neural_generated_videos':0},'package_members':package['members'],'package_payload_bytes':package['payload_bytes'],'portable_regenerated_files_identical':16394,'source_files_locked':len(sources),'new_upstream_cache':0,'new_tensor_files':0,'GPU':0,'inference_APIs':0,'downloaded_weights':0,'dependencies_installed':0,'new_agents':0,'fees':0,'Datawhale_credit':0,'new_upstream_reading_credit':0,'media_full_playback_observed':False,'rule_GIF_frames_decoded':104,'contact_sheets_visually_viewed':1,'new_browser_preview':False,'old_Chrome_blank_page_closure':'unknown; no new claim','public_release':False,'whole_book_complete':False,'family_complete':False,'preservation':rec(D/'preservation-check.json'),'maintenance':rec(D/'maintenance-preservation.json'),'evidence':evidence,'next':'adoption-next.md: real short training and full-state resume, generation resume, file scoring, role read audit, portable runtime, then four formal pages and widgets; preserve all approved scope'}
accept.update(candidate_pages=1,candidate_sections=8,candidate_answers=6,candidate_formal=False)
put(R/'research/turning-boat-core-acceptance-v1.json',accept);print({k:accept[k] for k in ['passed_design_core_stage','named_checks','package_members','package_payload_bytes','source_files_locked','goal']})
