from pathlib import Path
import copy,datetime,hashlib,json,subprocess
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_bytes())
def save(p,o):
 with p.open('x',encoding='utf8',newline='\n') as f:json.dump(o,f,ensure_ascii=False,indent=2);f.write('\n')
def rec(p):
 b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def git(*a):return subprocess.check_output(['git','-c','gc.auto=0','-c','maintenance.auto=false',*a],cwd=R)
assert git('rev-parse','HEAD').decode().strip()=='eef1faca59b15d78efc76ae99c2e76a5acd0b4dd'
for label in ['build-v2','content-v3','tests-v3']:assert read(D/(label+'.status.json'))['exit_code']==0
assert '# tests 499' in (D/'tests-v3.log').read_text('utf8') and '# fail 0' in (D/'tests-v3.log').read_text('utf8')
assert read(D/'preview-closure-v2.json')['port_closed'] and read(D/'dev-closure-v1.json')['port_closed']
dev=read(D/'dev-control-regression-v1.json');assert dev['passed'] and len(dev['range_states'])==10 and len(dev['atomic_output_cells'])==4
assert all(x['value']==x['label'].split('：')[1].split(' / ')[0] for x in dev['range_states'])
assert read(D/'dev-controls-visual-v1.json')['passed']
visual=read(D/'browser-visual-final-v2.json');assert visual['passed'] and visual['contrast_cases']==96
prior={x['path']:x for x in read(D/'build-v2-source-snapshot.json')['files']};current=read(D/'build-v3-source-snapshot.json')['files']
changed=[]
for x in current:
 assert rec(R/x['path'])==x
 if x!=prior[x['path']]:changed.append(x['path'])
assert set(changed)=={'docs/.vitepress/theme/components/RevisionLedgerLab.vue','docs/.vitepress/theme/components/mistral-general-lab.css'}
assert git('ls-files','-s','-z','--','labs')==(D/'labs-index.bin').read_bytes()
next_step='启动并等待build-v3（若已存在活句柄则续等），用production-v3脚本补最终生产范围、10原生滑块状态、四宽度答案不拆词、96对比度与下载/阅读检查；实际看图、关闭预览后再封存三页。并行Magistral文字已读23页，原图只看2/3/4页，继续其余图文及整书。'
summary={'date':'2026-10-29','recorded_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),'goal_status':'active','parent_commit':'eef1faca59b15d78efc76ae99c2e76a5acd0b4dd','status':'native_range_and_atomic_output_fixed_dev_verified_production_v3_pending','pages':3,'sections':37,'answers':18,'formulas':7,'tests':499,'build_v2_passed':True,'build_v2_seconds':read(D/'build-v2.status.json')['seconds'],'production_v2_contrast_cases':96,'production_v2_min_contrast':min(c['ratio'] for r in visual['rows'] for c in r['colors']),'range_states_development_verified':10,'atomic_output_widths_development_verified':4,'source_files_changed_since_v2':changed,'actual_production_v2_images_viewed':3,'actual_dev_images_viewed':1,'current_production_acceptance':False,'build_v3_not_started_at_checkpoint':True,'all_dedicated_previews_closed':True,'Lab_index_unchanged':67218,'new_formal_pages_accepted':0,'new_reading_credit_this_formal_batch':0,'model_forwards':0,'training_steps':0,'GPU_calls':0,'new_agents':0,'public_release':False,'whole_goal_complete':False,'next':next_step}
save(D/'controls-checkpoint.json',summary)
text='''\n\n## 第二次生产与控件修正\n\nbuild-v2成功，包装耗时1162.1305194秒。第二轮通过32页面布局、16交互布局、96对比度（最低5.20817）及24数值表布局；修正后的已读标签两主题对比度为6.9027/9.14069。实际看了三张新图：ledger390浅色、resource1365浅色、ledger错误390暗色。没有把本轮直接封为最终通过。\n\n实际看图发现UNKNOWN被拆行，并发现增加事件后range文字6/6但原生value5/max6。browser-range-diagnosis-v2实测从4增5时value4/max5，从5增6时value5/max6；按End后才一致。现按事件总数作为range key，在max改变时重建原生控件；答案值/引用单元格加nowrap。两份原源码保存在before-controls，数学、数据和规则逻辑不变。\n\n开发预览PID20292首次观察窗口后仍在启动，首次goto连接拒绝；继续核同一PID，随后监听4235，未重复启动。dev-control-regression-v1验证10状态及4宽度，dev-controls-visual-v1在最大22px字号下核值6/max6、UNKNOWN完整一行、390px页面不溢出，并实际查看截图。累积dev audit保留启动前失败，成功页面的console CLI为0错误，静态请求清单未见HTTP404；不声称初次连接从未失败。尝试CLI network只返回帮助，改用实际requests --static，原日志保留。\n\n内容v3和499测试通过；原第二轮预览与开发预览都已关闭。最终必须转到build-v3及production-v3，不把开发结果代替最终生产结果。Magistral原文研究在独立目录并行推进，其状态不并入本批正式验收。\n'''
p=D/'amendments.md';old=p.read_bytes();(D/'before-controls-amendments.md').write_bytes(old);p.write_bytes(old+text.encode())
paragraphs=[
 '**最新续作定位（通用三页控件修正）**：2026-10-29，Goal active，父eef1faca。build-v2成功，32页面/16交互/96对比度/24数值表布局通过；实看三图后仍发现UNKNOWN拆行和原生range值落后文字，未标正式验收。',
 '**修正与实测**：只改RevisionLedgerLab.vue及局部CSS，按事件数重建range并保持输出单元格整行。开发预览10状态/4宽度及22px实际截图通过，499测试和内容v3通过；原预览4234与开发4235均关闭。前三页合计37节18答案7公式，目录419正文+7导航，旧632来源/67218Lab索引范围保全。',
 '**直接下一步**：'+next_step+' 最新本批证据为mistral-general-formal-v1/controls-checkpoint.json；旧hydration/大chunk性能门继续，私有备份不等于首版验收。',
]
maintenance=[]
start=read(D/'start.json')
for rel in start['maintenance']:
 old=(R/rel).read_bytes();p=D/'before-controls-maintenance'/rel;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(old)
 if rel.endswith('.md'):
  if rel.endswith('implementation-log.md'):new=old+('\n\n## 2026-10-29：修订单原生控件同步与完整输出\n\n'+'\n'.join('- '+x for x in paragraphs)+'\n').encode();assert new.startswith(old)
  else:
   at=old.index(b'\n')+1;addition=('\n'+'\n\n'.join('> '+x for x in paragraphs)+'\n\n').encode();new=old[:at]+addition+old[at:];assert new[:at]+new[at+len(addition):]==old
 else:
  text=old.decode();obj=json.loads(text);family=next(x for x in obj['families'] if x['family']=='Mistral/Ministral');before=copy.deepcopy(family)
  family['state']='general_pages_range_and_contrast_fixed_final_production_v3_pending';family['next']=next_step
  entry=next(x for x in family['entries'] if x['name']=='Small、Medium、Large通用与混合推理路线');entry['state']='native_controls_dev_verified_final_production_pending';entry['next']=next_step
  key='general_formal_controls_checkpoint';assert key not in family;family[key]={'checkpoint':'mistral-general-formal-v1/controls-checkpoint.json','tests':499,'dev_range_states':10,'dev_atomic_output_widths':4,'final_formal_acceptance':False,'family_complete':False}
  pos=text.index('"family": "Mistral/Ministral"');a=text.rfind('{',0,pos);decoded,length=json.JSONDecoder().raw_decode(text[a:]);assert decoded==before
  block=text[a:a+length];nl='\r\n' if '\r\n' in block else '\n';prefix=text[text.rfind('\n',0,a)+1:a];lines=json.dumps(family,ensure_ascii=False,indent=2).splitlines();replacement=lines[0]+nl+nl.join(prefix+x for x in lines[1:]);out=text[:a]+replacement+text[a+length:];assert json.loads(out)==obj
  restore=copy.deepcopy(family)
  for k in ['state','next']:restore[k]=before[k]
  del restore[key]
  for e in restore['entries']:
   if e['name']==entry['name']:
    prev=next(x for x in before['entries'] if x['name']==e['name'])
    for k in ['state','next']:e[k]=prev[k]
  assert restore==before and out[:a]==text[:a] and out[a+len(replacement):]==text[a+length:];new=out.encode()
 (R/rel).write_bytes(new);maintenance.append(rec(R/rel))
save(D/'maintenance-controls-check.json',{'passed':True,'files':maintenance,'earlier_content_or_other_families_preserved':True})
print(json.dumps({'passed':True,'tests':499,'dev_range_states':10,'production_acceptance':False,'goal_status':'active'}))
