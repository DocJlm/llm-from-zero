from pathlib import Path
import datetime, hashlib, json, re

R=Path(__file__).resolve().parents[2]; D=Path(__file__).parent; C=R/'.references/seed-modern-primary-v1'


def read(p): return json.loads(p.read_text(encoding='utf8'))
def sha(p): return hashlib.sha256(p.read_bytes()).hexdigest()
def info(p): return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':sha(p)}
def write(p, obj):
    p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('x',encoding='utf8',newline='\n') as f:
        f.write(obj if isinstance(obj,str) else json.dumps(obj,ensure_ascii=False,indent=2)+'\n')

acq=read(D/'acquisition.json'); extra=read(D/'extra-acquisition.json'); start=read(D/'start.json')
visual=read(D/'visual-progress.json')
journal=[json.loads(x) for x in (D/'reading-progress.jsonl').read_text(encoding='utf8').splitlines()]
text_statuses={'text_read','text_and_original_page_read','text_read_visual_table_pending',
               'text_read_visual_figures_pending','bibliography_page_read'}
text_pages={x['page'] for x in journal if x['source']=='seed1.8-card' and x['status'] in text_statuses}
image_pages={x['page'] for x in journal if x['source']=='seed1.8-card' and 'original_page' in x['status']}
assert text_pages==set(range(1,49))
assert image_pages==set(visual['seed1.8_pdf_pages_actually_viewed']) and len(image_pages)==23
files=acq['files']+extra['files']; assert len(files)==42
assert len({x['path'] for x in files})==42
sources=[]; duplicate_images=[]
page_notes={
 'seed1.6-tech-en':('article_body_and_all_eight_images_read','1.6技术介绍英文版本；230B/23B、三个预训练阶段、RFT/RL及三模式已读。奖励公式/并行选择器未公开。图6标签与中文对应图不一致。'),
 'seed1.6-blog-zh':('article_body_and_all_distinct_images_read','同一1.6技术介绍中文版本；正文及五张不同图片已读，三张字节相同图片复用阅读。图6五模型理/文总分可核，近30对28的表述合理。'),
 'seed1.6-tech-zh':('navigation_shell_only','/zh/seed1_6只给38行导航/页脚；搜索摘要及标题不补正文阅读。'),
 'seed1.6-landing-en':('navigation_shell_only','/en/seed1_6/仍只给导航/页脚；另读官方博客，不把落地页算全文。'),
 'seed1.8-launch-en':('article_body_read_embedded_images_not_credited','发布说明正文完整读；三模式概括与模型卡四档未给映射，WorldTravel明确best-of-5。嵌入图片未单独阅读。'),
 'seed1.8-landing-zh':('no_article_body_returned','提取正文为空；仅获取状态，不补造已读。'),
 'livecodebench-pro-v1':('selected_sections_read','仅元信息/摘要/引言Table1标签与7.2节提取文本879–926行；Pass@1与Elo Rating分开。不是全文论文已读，曲率式未采用。'),
}
image_notes={
 1:'Base表并非所有行优于上一代；GPQA43.43对45.25，不能照搬全面提升。',
 2:'Thinking语言评测表：Seed1.6的AIME24/25、BeyondAIME、GPQA、LCB为90/86/56.3/81.5/64；星号为Seed团队测试，其他模型列须保留版本。',
 3:'VLM表非全面胜前代：MathVision70.3对68.7、ChartQA均89.1，其他项有降低；不能用概括句覆盖逐行条件。',
 4:'并行K1/8/16/32/64，BeyondAIME56.3到64差7.7pp；没有完整候选选择算法，横轴不是墙钟。',
 5:'Ada/Full/No在MMLU为91.0/92.2/90.1，触发率37/100/0；CoT均值417/719/0，分母不明。外部CoT斜线表示未披露，不当0。',
 6:'高考中英文相同位置的科目标签不同；中文物理/化学/生物/地理90/69/76/94能核理648、文683。五模型名字以原图为准；不复现逐题成绩。',
 7:'化学图文输入展示，不是本项目实际模型输出或考试复测。',
 8:'JEE每题采样五次，Seed分科120/104.4/105.2总329.6；Gemini336.2，不能直接转换为同条件真人单次名次。',
}
for f in files:
    p=R/f['path']; assert sha(p)==f['sha256'],p
    row={k:v for k,v in f.items() if k!='reading_status_at_acquisition'}
    row.update(new_full_model_card_credit=0,new_full_technical_article_work_credit=0,
               new_launch_article_body_credit=0,new_full_research_paper_credit=0,new_Datawhale_credit=0)
    if '/images/' in f['path']:
        number=int(re.search(r'-(\d+)\.',p.name).group(1)); zh='-zh-' in p.name
        row.update(status='image_actually_viewed',observation=image_notes[number])
        if zh and str(number) in visual['seed1.6_zh_images_reused_by_identical_sha']:
            original=next(x for x in files if '/images/seed1.6-'+str(number).zfill(2)+'.' in x['path'])
            assert row['sha256']==original['sha256']
            row.update(status='byte_identical_duplicate_of_viewed_image',duplicate_of=original['path'])
            duplicate_images.append({'duplicate':row['path'],'canonical':original['path'],'sha256':row['sha256']})
    else:
        name=p.name
        key=next(k for k in sorted(page_notes,key=len,reverse=True) if name.startswith(k+'.') or name.startswith(k+'-'))
        status,note=page_notes[key]
        if name.endswith(('-links.json','-images.json')):
            row.update(status='inventory_fields_used_for_acquisition_not_body_reading',observation='链接/图片清单仅用于定位固定正文与八张技术图；所列其他页面和媒体没有因此获得已读信用。',article_scope=status)
        else:
            row.update(status=status,observation=note)
            if key=='seed1.6-blog-zh' and name.endswith('.html'):row['new_full_technical_article_work_credit']=1
            if key=='seed1.8-launch-en' and name.endswith('.html'):row['new_launch_article_body_credit']=1
            if key=='seed1.6-tech-en':row['same_work_as']='seed1.6-blog-zh'
            if name.endswith('.txt'):row['credit_note']='派生文字与HTML属于同一获取版本，不重复增加信用。'
    sources.append(row)
for f in start['cards']:
    p=R/f['path']; assert sha(p)==f['sha256']
    row={k:v for k,v in f.items() if k not in ['reading_status_at_acquisition','current_reading_status']}
    row.update(new_full_model_card_credit=0,new_full_technical_article_work_credit=0,new_launch_article_body_credit=0,
               new_full_research_paper_credit=0,new_Datawhale_credit=0,reused_prior_cache=True)
    if p.name=='seed1.8-card.pdf':
        row.update(status='all_48_pages_text_and_23_original_pages_read',new_full_model_card_credit=1,
                   text_pages=sorted(text_pages),original_pages=sorted(image_pages),
                   observation='正文/99条参考文献条目/附录均读，12图11表所在原页已核；不等于99篇被引文献已读或视频试听。第48页仅局部编译，不支持完整测试通过。')
    else:row.update(status='cached_unread',observation='仅文件摘要、页数与PDF元数据登记；逐页文字/图表未读，留在现代家族后续队列。')
    sources.append(row)
assert len(sources)==45
source_by_key={}
for key in page_notes:
    source_by_key[key]=next(x for x in sources if x['path'].endswith('/'+key+'.html'))
source_by_key['seed1.8-card']=next(x for x in sources if x['path'].endswith('/seed1.8-card.pdf'))
rows=[]
for index,x in enumerate(journal,1):
    src=source_by_key[x['source']]
    row={**x,'journal_sequence':index,'source_path':src['path'],'source_url':src['url'],'source_sha256':src['sha256']}
    if x['source']=='seed1.8-card':
        row['derived_text']=info(C/'extracted/seed1.8'/f"page-{x['page']:03d}.txt")
        if 'original_page' in x['status']:row['rendered_page']=info(C/'rendered/seed1.8'/f"page-{x['page']:02d}.png")
    rows.append(row)
write(R/'research/reading/seed-modern-primary-v1.jsonl',''.join(json.dumps(x,ensure_ascii=False,separators=(',',':'))+'\n' for x in rows))
derived=[]
for sub in ['extracted','rendered']:
    for p in sorted((C/sub).rglob('*')):
        if not p.is_file():continue
        row=info(p)
        if p.name=='all.txt':row['status']='raw_invalid_UTF8_preserved_not_replaced'
        elif p.suffix=='.txt':row['status']='page_text_read'
        else:
            page=int(p.stem.rsplit('-',1)[1]);row.update(page=page,status='original_page_actually_viewed' if page in image_pages else 'rendered_not_visually_read')
        derived.append(row)
assert len(derived)==97
duplicate_map={'same_technical_article_work':['seed1.6-tech-en','seed1.6-blog-zh'],
               'same_work_does_not_mean_identical_translation':True,'byte_identical_images':duplicate_images,
               'new_unique_technical_article_images_actually_viewed':13,'full_model_card_newly_read':'Seed1.8',
               'references_list_entries_are_not_full_paper_readings':99}
write(D/'duplicate-map.json',duplicate_map)
manifest={'date':'2026-10-26','checked_at':datetime.datetime.now(datetime.timezone.utc).isoformat(),
          'parent_commit':start['parent_commit'],'sources':sources,'source_file_records':45,
          'new_cache_files_including_derived_HTML_inventory_text':42,'reused_PDFs':3,
          'page_text_raw_and_renders':derived,'derived_and_render_file_records':97,
          'actual_reading_journal_records':len(rows),'new_full_model_card_credit':1,
          'new_full_technical_article_work_credit':1,'new_launch_article_body_credit':1,
          'new_full_research_paper_credit':0,'new_Datawhale_credit':0,
          'Seed1_8_text_pages':48,'Seed1_8_original_pages':23,'unique_Seed1_6_images':13,
          'LCB_Pro_full_read':False,'Seed2_0_read':False,'Seed2_1_read':False,
          'normalization':acq['normalization'],'source_snapshots_committed':False,
          'upstream_weights_downloaded':0,'dependency_installs':0,'model_API_calls':0,
          'new_audio_listening_or_video_playback':False,'new_agents':0,'public_release':False}
write(R/'research/manifests/seed-modern-primary-v1.json',manifest)
print(json.dumps({k:v for k,v in manifest.items() if k not in ['sources','page_text_raw_and_renders']},ensure_ascii=False))
