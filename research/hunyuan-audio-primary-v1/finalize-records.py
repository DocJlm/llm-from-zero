from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/hunyuan-audio-primary-v1'
def read(p):return json.loads(p.read_text(encoding='utf8'))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,j):
    with p.open('x',encoding='utf8',newline='\n') as f:json.dump(j,f,ensure_ascii=False,indent=2);f.write('\n')
known={}
for name in ['acquisition-v1.json','acquisition-v2.json','prior-cache-mapping.json']:
    for row in read(D/name):known[row['path']]=row
scope={}
for row in read(D/'support-reading.json'):scope[row['path']]=row['status']
for row in read(D/'visual-reading.json'):scope[row['path']]=row['scope']
for name in ['hunyuan-foley-v1-pages.jsonl','hunyuan-auk-v1-pages.jsonl']:
    for line in (R/'research/reading'/name).read_text(encoding='utf8').splitlines():
        row=json.loads(line);scope[row['path']]='page_text_read'
for key in ['foley','auk']:
    scope[(C/f'papers/{key}-v1.pdf').relative_to(R).as_posix()]='all_page_text_read; selected_page_visual_scope_in_visual_reading'
    for name in ['tree.json','branch-live.json']:scope[(C/key/name).relative_to(R).as_posix()]='identity_and_selected_path_fields_only'
for p in (C/'hf').glob('*api.json'):scope[p.relative_to(R).as_posix()]='identity_revision_siblings_license_fields_only'
for p in (C/'foley/assets').glob('*'):scope[p.relative_to(R).as_posix()]='git_lfs_pointer_inspected; actual_object_separately_viewed'
files=[]
for p in sorted(C.rglob('*')):
    if not p.is_file():continue
    path=p.relative_to(R).as_posix();acq=known.get(path,{})
    row={'path':path,'bytes':p.stat().st_size,'sha256':sha(p),'reading':scope.get(path,'derived_or_downloaded_not_directly_read')}
    for key in ['url','final_url','redirect_query_omitted','source']:
        if key in acq:row[key]=acq[key]
    files.append(row)
save(R/'research/manifests/hunyuan-audio-primary-v1.json',{'parent_commit':read(D/'start.json')['parent_commit'],'cache_root':C.relative_to(R).as_posix(),'cache_not_committed':True,'files':files,'files_count':len(files),'bytes':sum(x['bytes'] for x in files),'reading_evidence':['research/reading/hunyuan-foley-v1-pages.jsonl','research/reading/hunyuan-auk-v1-pages.jsonl','research/hunyuan-audio-primary-v1/support-reading.json','research/hunyuan-audio-primary-v1/visual-reading.json'],'caution':'acquisition status records are historical; current reading scope is explicit per-file; no inherited whole-repository or media credit'})
for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']:
    assert (R/name).read_bytes()==(D/'before'/name).read_bytes(),name
block='''> **最新续作定位（混元声音原文批次完成）**：2026-10-25，Goal active，父fcf60ac4。Foley v1/AuK v1共43页文字、27原页图，另7静态图/裁图；24说明配置许可（17直接/7映射）已读。三候选各8节6题，49算术通过；见reading/hunyuan-audio-primary-v1.md与hunyuan-audio-primary-acceptance-v1.json。
>
> **直接下一**：按hunyuan-audio-primary-v1/adoption-next.md核同步注入/交错RoPE/时间符号、AuK两路条件/分流/少步覆盖，再原创“敲对拍点，保留背景”完整设计与实现、正式页交互。Foley是视频配声、AuK是语音生成编辑；正式仍345+7，尚未新增Lab编号或完成实验设计。
>
> **边界**：0模型前向/反向/更新、0新权重/安装/API/GPU/代理/费用/听核/Datawhale信用。首次LFS指针图片失败及错误PNG假定保留，实际3对象OID核准，pan_chart为WEBP。未改旧正文/Lab、未重跑旧实验；只对本批源核哈希。旧试听审阅不扩；无新browser/preview，旧Chrome空白页关闭未知。所有家族/17方向/阅读/整书公开验收继续，私有备份，未complete。
>

'''
for name in ['HANDOFF.md','research/first-edition-remaining-20261021.md']:
    p=R/name;b=p.read_bytes();first=b.index(b'\n')+1
    p.write_bytes(b[:first]+b'\r\n'+block.replace('\n','\r\n').encode()+b[first:])
log=R/'research/implementation-log.md'
with log.open('ab') as f:f.write(('\n\n## 2026-10-25：混元声音原文与三候选私有备份\n\n'+block.replace('> ','').replace('>\n','\n')+'\n').encode('utf8'))
p=R/'research/model-source-inbox.json';j=read(p);family=next(x for x in j['families'] if x['family']=='混元 Hunyuan');entry=next(x for x in family['entries'] if x['name']=='视频与声音')
entry['state']='video_formal_done_audio_primary_read_candidates_present_code_lab_formal_pending'
entry['audio_reading']='reading/hunyuan-audio-primary-v1.md';entry['audio_acceptance']='hunyuan-audio-primary-acceptance-v1.json';entry['audio_adoption_next']='hunyuan-audio-primary-v1/adoption-next.md'
for s in entry['sources']:
    if s['name']=='HunyuanVideo-Foley':
        s.update({'reading':'v1_12_pages_text_8_visual_README_and_selected_guides_configs_licenses_read;code_pending;media_not_heard','report':'https://arxiv.org/abs/2508.16930v1','hf_commit':'3abd4e833b95b8db0fc9c687afc52483a48e9a97'})
    elif s['name']=='AuK':
        s.update({'reading':'v1_31_pages_text_19_visual_README_3guides_configs_licenses_read;code_pending;media_not_heard','report':'https://arxiv.org/abs/2609.08936v1','hf_base_commit':'790742b71a4430120daf2b2099192abae449eb9f','hf_flash_commit':'575b92f0895f75180bf2cbd35f2e176c5732b8ed'})
family['state']='language_OCR_image_video_formal_done_audio_primary_done_code_lab_formal_and_remaining_pending'
family['next']='Foley/AuK必要采用源码、原创音画时间与选择性修改实验完整设计实现、三正式页与实验交互，再其余多模态/专用、全部家族、Datawhale、17方向与整书公开验收。'
family['last_checked']='2026-10-25'
for name in ['reading/hunyuan-audio-primary-v1.md','reading/hunyuan-foley-v1-pages.jsonl','reading/hunyuan-auk-v1-pages.jsonl']:
    assert name not in family['reading_records'];family['reading_records'].append(name)
p.write_text(json.dumps(j,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
save(D/'maintenance-update.json',{'parent':read(D/'start.json')['parent_commit'],'changed':[{'path':name,'before_sha256':sha(D/'before'/name),'after_sha256':sha(R/name)} for name in ['HANDOFF.md','research/implementation-log.md','research/model-source-inbox.json','research/first-edition-remaining-20261021.md']],'scope':'prepend/append current state; Hunyuan audio source entry updates only','formal_content':345,'navigation':7})
print(json.dumps({'cache_files':len(files),'cache_bytes':sum(x['bytes'] for x in files),'maintenance_files':4}))
