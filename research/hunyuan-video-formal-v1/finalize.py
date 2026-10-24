from pathlib import Path
import ast,copy,datetime,hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes().decode('utf-8-sig'))
def rec(p):
    raw=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def put(p,obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
for name in ['tests-v1','build-v1','build-v3','content-v2','reference-v2','integrate-v1','preservation-v1','download-v1']:
    assert read(D/(name+'.status.json'))['exit_code']==0,name
for name in ['browser-states-v2','browser-layout-v2','browser-search-v1','browser-reader-v1']:
    assert read(D/(name+'.json'))['passed'] is True,name
assert read(D/'preview-stop-v2.json')['process_missing'] and read(D/'preview-stop-v2.json')['listening_count']==0
assert (D/'preview-status-v2.json').exists()
assert "closed" in (D/'browser-close-v2.log').read_text(encoding='utf8')
visual=read(D/'visual-review.json');assert visual['passed']
assert read(D/'download-check.json')['members_read_and_hashed']==19382
assert read(D/'browser-states-v2.json')['condition_states']==162
assert read(D/'browser-states-v2.json')['sparse_states']==30
assert read(D/'browser-layout-v2.json')['layout_combinations']==32
assert read(D/'content-check-v2.json')['strict_formulas']==46
assert subprocess.check_output(['git','rev-parse','HEAD'],cwd=R,text=True).strip()==read(D/'start.json')['parent_commit']
for name in ['browser-states-v2','browser-layout-v2']:
    errors=read(D/(name+'.json'))['errors'];assert not errors['errors'] and not errors['console'] and not errors['failed']
errors=read(D/'browser-reader-v1.json')['errors'];assert not errors['errors'] and not errors['console']
assert all(x['url'].endswith('/turning-boat-complete-cpu-v1.zip') and x['failure']['errorText']=='net::ERR_ABORTED' for x in errors['failed'])
reading=R/'research/reading/hunyuan-video-formal-v1.md';s=reading.read_text(encoding='utf8')
s=s.replace('43个公式','46个公式')
s=s.replace('构建与实际浏览器验证仍以本批最终acceptance、各status和浏览器JSON为准；尚未得到终态的检查不能凭本段文字当作完成。','第一与第三次构建成功；第二次为补明规则参照的左移4步/上移8步说明而主动停止，取消记录保留。首轮窄屏发现原版论文四系数行内公式溢出，已保留失败日志并拆成四个带名称的短公式；第三次构建后重新验证192交互状态、32种22px明暗/宽度布局、24答案、9设计节、五条搜索、四篇收藏/阅读进度、两段复制、四处互链与移动导航。实际浏览器下载的19382成员和64个HTTP资源逐项校验通过。下载触发的net::ERR_ABORTED只针对下载URL，文件实际完成且摘要一致。最终截图目视范围见visual-review.json；自有浏览器和预览均已关闭且确认终态。')
reading.write_text(s,encoding='utf8',newline='\n')
note='\n> **最新续作定位（混元视频/Lab152四正式页完成）**：2026-10-25，Goal active，父5af88202。models/hunyuan-video、papers/hunyuan-video/video15、labs/turning-boat，两交互与64资源完成本地验收；正式345内容+7导航（180课程/45模型/56带读/63实验/1资源）。见reading/hunyuan-video-formal-v1.md与hunyuan-video-formal-acceptance-v1.json。\n>\n> **验证与边界**：379测试/两构建，192交互状态，32种22px明暗/宽度布局，24答案/9设计节/46公式，搜索/收藏/阅读进度/复制/互链/导航及实际19382成员下载通过。首轮长行内公式在320px溢出已修复复验；首次STA装饰器适配失败也保留。Lab代码与48条质量全0不变；完整2000步/三种子/GPU仍设计。本批3次真实STA函数调用/27行，不是GPU核或神经运行。\n>\n> **直接下一与保持**：按hunyuan-video-formal-v1/adoption-next.md进入Foley/AuK声音关键一手资料，再混元其余多模态/专用、全部家族/17方向/Datawhale/整书公开验收。65旧源锁、8可逆互链、所有Lab Git内容保持；本批仅重哈希采用STA源，不新增全文/媒体信用或宣称重读全部缓存。自有Playwright与4212预览已关闭且终态，旧Chrome空白页关闭状态仍未知。旧试听/审阅授权不扩，0新权重/依赖/API/GPU/代理/费用；私有备份，未公开/complete。\n>\n'
changes={}
for name in ['HANDOFF.md','research/implementation-log.md','research/first-edition-remaining-20261021.md']:
    p=R/name;old=(D/'before'/name).read_bytes();assert p.read_bytes()==old
    nl='\r\n' if b'\r\n' in old else '\n'
    addition=('\n\n## 2026-10-25 混元视频与Lab152正式集成\n'+note) if name.endswith('implementation-log.md') else note
    addition=addition.replace('\n',nl).encode();pos=len(old) if name.endswith('implementation-log.md') else old.index(b'\n')+1
    p.write_bytes(old[:pos]+addition+old[pos:]);assert p.read_bytes()[:pos]+p.read_bytes()[pos+len(addition):]==old
    changes[name]={'before_sha256':hashlib.sha256(old).hexdigest(),'after_sha256':rec(p)['sha256'],'insertion_offset':pos,'insertion_bytes':len(addition),'other_bytes_unchanged':True}
p=R/'research/model-source-inbox.json';raw=p.read_bytes().decode('utf8');assert p.read_bytes()==(D/'before/research/model-source-inbox.json').read_bytes()
expected=copy.deepcopy(json.loads(raw));family=next(f for f in expected['families'] if f['family']=='混元 Hunyuan');old=copy.deepcopy(family)
entry=next(e for e in family['entries'] if e['name']=='视频与声音')
entry.update(state='video_and_Lab152_formal_local_acceptance_done_audio_still_unread',formal_integration=True,next='按hunyuan-video-formal-v1/adoption-next.md先读Foley/AuK关键原文，再继续其余既定全书范围。')
entry['experiment_recovery']['formal_integration']=True
entry['formal_acceptance']={'reading':'reading/hunyuan-video-formal-v1.md','manifest':'manifests/hunyuan-video-formal-v1.json','acceptance':'hunyuan-video-formal-acceptance-v1.json','pages':['docs/zh-cn/'+p for p in read(D/'integration.json')['pages']],'widgets':2,'static_assets':64,'actual_download_members':19382,'local_browser_verified':True,'new_neural_calls':0,'full_learning_GPU':'design_only','public_release':False}
family['state']='language_OCR_image_video_formal_done_audio_and_remaining_scope_pending'
family['next']='Foley/AuK声音关键原文，继而其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收。'
family['reading_records'].append('reading/hunyuan-video-formal-v1.md')
decoder=json.JSONDecoder();nl='\r\n' if '\r\n' in raw else '\n';marker=raw.index('"name": "视频与声音"');start=raw.rfind('{',0,marker);prior,n=decoder.raw_decode(raw[start:]);assert prior==next(e for e in old['entries'] if e['name']=='视频与声音')
indent=' '*max(0,len(raw[raw.rfind('\n',0,marker)+1:marker])-2)
raw=raw[:start]+json.dumps(entry,ensure_ascii=False,indent=2).replace('\n',nl+indent)+raw[start+n:]
for key in ['state','next']:
    a,b=json.dumps(old[key],ensure_ascii=False),json.dumps(family[key],ensure_ascii=False);assert raw.count(a)==1;raw=raw.replace(a,b,1)
fm=raw.index('"family": "混元 Hunyuan"');kp=raw.index('"reading_records":',fm);pos=raw.index('[',kp);prior,n=decoder.raw_decode(raw[pos:]);assert prior==old['reading_records'];indent=' '*len(raw[raw.rfind('\n',0,kp)+1:kp])
raw=raw[:pos]+json.dumps(family['reading_records'],ensure_ascii=False,indent=2).replace('\n',nl+indent)+raw[pos+n:];assert json.loads(raw)==expected;p.write_bytes(raw.encode())
changes['research/model-source-inbox.json']={'before_sha256':rec(D/'before/research/model-source-inbox.json')['sha256'],'after_sha256':rec(p)['sha256'],'only_entry':'视频与声音','other_family_fields':['state','next','reading_records'],'other_ranges_bytes_unchanged':True}
put(D/'maintenance-preservation.json',{'passed':True,'changes':changes})
sources=sorted(p for p in D.iterdir() if p.suffix in ['.py','.mjs','.js','.md'])+[reading]
sources += [R/'docs/zh-cn'/p for p in read(D/'integration.json')['pages']]
sources += [R/'docs/zh-cn'/p for p in read(D/'start.json')['backlink_files']]
sources += [R/p for p in ['docs/.vitepress/theme/index.js','docs/.vitepress/theme/utils/video-conditions.mjs','docs/.vitepress/theme/components/VideoConditionLab.vue','docs/.vitepress/theme/components/VideoSparseBlocksLab.vue','tests/video-conditions.test.mjs']]
for p in D.glob('*.py'):ast.parse(p.read_text(encoding='utf8'))
put(D/'final-source-lock.json',[rec(p) for p in sorted(set(sources))])
evidence={name:rec(D/name) for name in ['content-check-v2.json','interactive-reference.json','assets.json','integration.json','layout-fix.json','browser-states-v2.json','browser-layout-v2.json','browser-search-v1.json','browser-reader-v1.json','browser-visual-v1.json','visual-screenshots-v2.json','download-check.json','visual-review.json','preservation-check.json','maintenance-preservation.json','preview-stop-v2.json','final-source-lock.json']}
accept={'date':'2026-10-25','verified_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'parent_commit':read(D/'start.json')['parent_commit'],'goal':'active','passed_formal_local_acceptance':True,'formal_content':345,'navigation':7,'new_pages':4,'widgets':2,'unit_tests':379,'builds':2,'successful_build_labels':['build-v1','build-v3'],'cancelled_build_labels':['build-v2'],'condition_states':162,'sparse_states':30,'layout_combinations':32,'large_font_px':22,'answers':24,'design_sections':9,'strict_formula_checks':46,'search_queries':5,'favorites_progress_pages':4,'code_copies':2,'crosslinks':4,'static_assets':64,'actual_download_members':19382,'unique_rule_frames_decoded':13,'Lab_source_results_changed':False,'existing_primary_quality_clips':48,'existing_strict_success':0,'new_neural_calls':0,'new_optimizer_updates':0,'actual_STA_function_calls':3,'STA_window_rows':27,'new_full_reading_or_Datawhale_credit':0,'new_media_playback_or_listening':False,'new_GPU_API_weights_dependencies_agents_fees':0,'full_learning_GPU':'design_only','browser_closed':True,'preview_stopped':True,'old_Chrome_blank_page_closure':'unknown; no new claim','public_release':False,'whole_book_complete':False,'family_complete':False,'evidence':evidence,'next':'hunyuan-video-formal-v1/adoption-next.md'}
put(R/'research/hunyuan-video-formal-acceptance-v1.json',accept)
put(R/'research/manifests/hunyuan-video-formal-v1.json',{'date':'2026-10-25','parent_commit':accept['parent_commit'],'adopted_primary':'manifests/hunyuan-video-primary-v1.json','adopted_code':'manifests/hunyuan-video-code-v1.json','adopted_runtime':'manifests/turning-boat-recovery-v1.json','new_full_read_credit':0,'source_lock':rec(D/'final-source-lock.json'),'assets':rec(D/'assets.json'),'acceptance':rec(R/'research/hunyuan-video-formal-acceptance-v1.json')})
print({k:accept[k] for k in ['passed_formal_local_acceptance','formal_content','unit_tests','builds','static_assets','actual_download_members','goal']})
