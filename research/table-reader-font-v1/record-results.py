from pathlib import Path
import datetime,hashlib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
def read(p):return json.loads(p.read_bytes())
def write(p,x):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(x,f,ensure_ascii=False,indent=2);f.write('\n')
def row(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
viewed={
'custom-block-390-light.png':'说明块表格随正文放大，窄屏文字换行，未覆盖。',
'attention-390-light-16px.png':'16px下密集三列表，数值和表注可辨。',
'wide-retrieval-390-dark.png':'宽索引表保留局部横滚，未撑宽文章。',
'resolution-1365-light.png':'桌面长位置表使用局部横滚，表头及公式边界可辨。',
'alignment-390-dark.png':'矩阵按钮和选中边框可辨，表内数字放大。',
'speech-small-1365-light.png':'两侧码本表的数字与small坐标说明可辨。',
'chatglm-390-light-16px.png':'16px预算表保持密集布局，标题、数值及结果无覆盖。',
'image-mask-390-light-16px.png':'已展开27位置矩阵，窄屏可见列不拥叠，余列横滚。',
'reference-prefix-390-light-16px.png':'16px前缀矩阵行列标签和读/点符号可辨。',
'proof-390-light-16px.png':'16px阶段/根账四列紧凑，无表头重叠。',
'advantage-390-dark.png':'22px两奖励列及表注放大，首列自然换行。',
'video-1365-dark.png':'事件时间与声音角色五列可辨，未通过状态仍醒目。',
'new-speech-390-dark.png':'22px候选表局部横滚，与下方解释保持边界。',
'wide-lab-1365-light.png':'量化码表横向容器保持，公式与正文可辨。',
'attention-390-dark.png':'22px数值较16px样本变大，表注换行不覆盖。',
'chatglm-390-light.png':'22px预算表数值放大，四列仍完整容纳。',
'image-mask-1365-dark.png':'桌面22px矩阵显示更多列，后续列保留横滚。',
'resources-390-light.png':'22px资源表长数字折行，未丢字或覆盖；记录当前换行表现，不声称完美版面。',
'replication-390-dark.png':'六坐标宽表在窄屏局部横滚，数值与行标签可辨。',
'reference-prefix-390-dark.png':'22px前缀矩阵比16px样本放大，行选中标记可辨。',
'proof-1365-light.png':'22px阶段账表头和九行数值清楚，后续提示未覆盖。'}
assert len(viewed)==21
visual={'passed_for_inspected_samples':True,'generated_screenshots':69,'actually_viewed':21,'method':'Actual tool image views, not inferred from file generation.','observations':[dict(row(R/'output/playwright/table-reader-font-v1/matrix'/f),observation=n) for f,n in viewed.items()]}
write(D/'visual-review.json',visual)
routes=read(D/'route-coverage.json');matrix=read(D/'matrix-final-summary.json');pres=read(D/'preservation-check.json');static=read(D/'static-check-v1.json')
assert routes['passed'] and matrix['passed'] and pres['passed'] and static['passed']
for x in static['rows']:
    r=row(R/x['file']);assert r['bytes']==x['bytes'] and r['sha256']==x['sha256']
assert not any(read(D/'browser-final-v1.json')['audit'].values())
for n in ['build-v1','tests-v1','static-v1','preservation-v1']:assert read(D/(n+'.status.json'))['exit_code']==0
assert '# pass 475' in (D/'tests-v1.log').read_text('utf8')
for n in ['dev-closure.json','preview-closure.json']:assert read(D/n)['port_closed'] and read(D/n)['process_exited']
assert "Browser 'tablefont' closed" in (D/'browser-production-close-v1.log').read_text('utf8')
font=read(D/'font-edits-v2.json');assert len(font['edits'])==70 and len(font['changed_files'])==39
result={'local_functional_acceptance':True,'date':'2026-10-27','baseline':read(D/'start.json')['parent_commit'],'changed_style_files':39,'converted_existing_font_declarations':70,'additional_rules':['global th/td inherit','reader-scaled custom-block body/code variables','table form controls inherit font','speech table small scales'],
'script_and_template_bytes_unchanged':True,'non_font_CSS_semantics_unchanged':True,'formal_content':405,'navigation':7,'production_routes':412,'full_route_font_states':2472,'rendered_table_routes':329,'default_table_instances':1637,'default_cells':29300,'default_text_elements':33340,'representative_cases':16,'representative_states':384,'native_mouse_and_keyboard_scroll_cases':7,'screenshots_generated':69,'screenshots_viewed':21,'tests_passed':475,'build_passed':True,'browser_error_warning_failed_request_counts':{k:len(v) for k,v in read(D/'browser-final-v1.json')['audit'].items()},
'protected_markdown_index_records':412,'protected_lab_index_records':67138,'previous_audio_formal_files_exact':40,'before_files':223,'new_reading_credit':0,'new_model_training_GPU_runs':0,'new_agents':0,'new_audio_listening_credit':0,'dependencies_changed':False,'public_downloads_changed':False,'preview_and_browser_closed':True,
'current_DOM_table_font_gate_passed':True,'all_conditional_widget_states_audited':False,'whole_book_visual_audit_complete':False,'prior_whole_book_hydration_warning_open':True,'large_chunk_performance_gate_open':True,'public_release':False,'whole_goal_complete':False,'goal_status':'active','next':'Seed3D/DepthAnything3 required primary sources and existing Lab154/155 reconciliation, then remaining approved scope.'}
write(D/'final-evidence.json',result)
write(R/'research/table-reader-font-acceptance-v1.json',dict(result,reading_record='research/reading/table-reader-font-v1.md',evidence_directory='research/table-reader-font-v1'))
checkpoint=[
'**最新续作定位（全站表格字号）**：2026-10-27，Goal active，父49ffe5cd。39个字体样式文件、70条既有固定字号改为随正文缩放；共享单元格、说明块、表内控件和small继承补齐。模板/脚本及非字号CSS语义不变，405正文+7导航保持。详reading/table-reader-font-v1.md与table-reader-font-acceptance-v1.json。',
'**实际检查与保全**：412生产路由×两屏宽×三字号共2472档，当前DOM的1637表/29300格缩放与边界通过；16代表页384组合，7横滚容器鼠标/键盘通过。69PNG实际看21；475测试与构建通过，控制台无错误/告警，专属预览均关闭。412MD/67138Lab索引及40旧声音正式文件保持；新增阅读/模型/GPU/试听/代理0。失败脚本、误定位及修正均保留。',
'**直接下一步**：按table-reader-font-v1/adoption-next.md接Seed3D/DepthAnything3必要原文和Lab154/155既有工作，再续其余家族/17方向/Datawhale与整书终验。本批只关闭当前DOM表格字号门；未穷尽交互分支，旧hydration原因及大chunk性能门仍开放，私有push不是完整首版验收。']
maintenance=['HANDOFF.md','research/first-edition-remaining-20261021.md','research/implementation-log.md','research/model-source-inbox.json']
for path in maintenance:assert (R/path).read_bytes()==(D/'before'/path).read_bytes(),path
insertion=('\r\n'+'\r\n\r\n'.join('> '+t for t in checkpoint)+'\r\n\r\n').encode('utf8')
for path in maintenance[:2]:
    old=(R/path).read_bytes();i=old.index(b'\n')+1;(R/path).write_bytes(old[:i]+insertion+old[i:])
path=maintenance[2];old=(R/path).read_bytes();(R/path).write_bytes(old+('\r\n\r\n## 2026-10-27：全站表格随阅读字号缩放\r\n\r\n'+'\r\n'.join('- '+t for t in checkpoint)+'\r\n').encode('utf8'))
# Locate exactly one family object in the byte-preserved JSON, leaving all other bytes untouched.
p=R/maintenance[3];raw=p.read_bytes();text=raw.decode('utf8');start=text.index('    {\n      "family": "Seed",') if '    {\n      "family": "Seed",' in text else text.index('    {\r\n      "family": "Seed",')
obj_start=start+4;old_seed,end=json.JSONDecoder().raw_decode(text[obj_start:]);seed=json.loads(json.dumps(old_seed,ensure_ascii=False));seed['next']='按table-reader-font-v1/adoption-next.md接Seed3D/DepthAnything3必要原文和Lab154/155既有工作；继续其余家族/17方向/Datawhale与整书终验。';seed['last_checked']='2026-10-27'
seed['table_reader_font_checkpoint']={'acceptance':'table-reader-font-acceptance-v1.json','evidence':'table-reader-font-v1/final-evidence.json','reading':'reading/table-reader-font-v1.md','production_routes':412,'font_states':2472,'representative_states':384,'current_DOM_table_font_gate_passed':True,'new_reading_credit':0,'family_complete':False,'public_release':False}
replacement=json.dumps(seed,ensure_ascii=False,indent=2);replacement=replacement.replace('\n','\n    ')
updated=text[:obj_start]+replacement+text[obj_start+end:];p.write_bytes(updated.encode('utf8'))
a=json.loads(text);b=json.loads(updated);assert len(a['families'])==len(b['families'])
for aa,bb in zip(a['families'],b['families']):
    if aa['family']!='Seed':assert aa==bb
for key in a:
    if key!='families':assert a[key]==b[key]
assert updated[:obj_start]==text[:obj_start] and updated[obj_start+len(replacement):]==text[obj_start+end:]
write(D/'maintenance-check.json',{'passed':True,'handoff_and_remaining_old_bytes_preserved_with_insertion':True,'implementation_log_only_appended':True,'inbox_only_seed_object_changed':True,'all_other_inbox_bytes_preserved':True,'historical_checkpoints_preserved':True,'files':[row(R/p) for p in maintenance]})
print(json.dumps(result,ensure_ascii=False))
