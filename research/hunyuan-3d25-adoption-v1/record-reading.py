from pathlib import Path
import datetime,hashlib,json
D=Path(__file__).resolve().parent;R=D.parents[1]
def read(p):return json.loads(p.read_text('utf8'))
def lock(p):return {'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
def save(p,obj):
    with p.open('x',encoding='utf8') as f:json.dump(obj,f,ensure_ascii=False,indent=2);f.write('\n')
notes=read(D/'source-notes.json');acq=read(D/'acquisition.json');ext=read(D/'paper-extraction.json')
renders=sum([read(D/f'{x}.json') for x in ['render-v1','render-extra-v1','render-tables-v1']],[])
render_map={(x['paper'],x['page']):x for x in renders};pages=[]
for paper in notes['papers']:
    extracted=next(x for x in ext['papers'] if x['paper']==paper['name'])
    assert extracted['pages']==paper['total_pages']
    for n in paper['text_pages']:
        text=next(x for x in extracted['page_texts'] if x['page']==n)
        row={'paper':paper['name'],'version':paper['version'],'page':n,'text_read':True,'full_paper_read':False,
             'text':text,'note':paper['notes'][str(n)],'original_visual_viewed':n in paper['visual_pages']}
        if row['original_visual_viewed']:row['image']=render_map[(paper['name'],n)]
        pages.append(row)
assert len(pages)==23 and sum(x['original_visual_viewed'] for x in pages)==19
for row in acq:
    assert lock(R/row['path'])['sha256']==row['sha256']
    name=Path(row['path']).stem;paper=next(x for x in notes['papers'] if x['name']==name)
    row['reading']='partial_selected_pages' if row['path'].endswith('.pdf') else 'metadata_identity_history_only'
    row['text_pages_read']=paper['text_pages'] if row['path'].endswith('.pdf') else []
    row['original_visual_pages_viewed']=paper['visual_pages'] if row['path'].endswith('.pdf') else []
revisions=[]
for p in sorted((D/'candidates').glob('*.md')):
    prev=R/'research/hunyuan-3d-pbr-v1/candidates'/p.name
    revisions.append({'current':lock(p),'previous':lock(prev) if prev.exists() else None,
                      'byte_identical_to_previous':p.read_bytes()==prev.read_bytes() if prev.exists() else False})
save(D/'candidate-revisions.json',revisions)
manifest={'batch':'hunyuan-3d25-adoption-v1','date':datetime.datetime.now(datetime.timezone.utc).isoformat(),
 'files':acq,'reading_counts':{'new_PDF_partial':3,'new_PDF_full':0,'new_text_pages':23,'new_original_visual_pages':19,
 'arxiv_metadata_only':3,'reused_standard_new_selected_sections':2,'rendered_only_pages':2},
 'source_notes':lock(D/'source-notes.json'),'candidate_files':[lock(p) for p in sorted((D/'candidates').glob('*.md'))],
 'experiment_design':lock(D/'experiment-design.md'),
 'reused_standard':lock(R/notes['standard_reading']['path']),
 'standard_selected_extraction':lock(R/'.references/hunyuan-3d25-adoption-v1/gltf-brdf-selected.txt'),
 'previous_2_5_reading':lock(R/'research/hunyuan-3d-primary-v1/notes-3d25.json'),
 'paper_extraction':lock(D/'paper-extraction.json'),'model_execution':0,'Datawhale_new_credit':0}
save(R/'research/manifests/hunyuan-3d25-adoption-v1.json',manifest)
with (R/'research/reading/hunyuan-3d25-adoption-v1.jsonl').open('x',encoding='utf8') as f:
    for row in pages:f.write(json.dumps(row,ensure_ascii=False)+'\n')
lines=['# 混元2.5依赖采用范围阅读与原创实验协议v1','',
 '本批三篇均为部分阅读。2.5旧全文记录沿用，0重复全文信用；无新Datawhale信用。下载、提取、渲染均不自动计已读。',
 '', '| 来源 | 文本实际阅读页 | 原页图像实际看过 | 未读范围 |','|---|---|---|---|']
for p in notes['papers']:
    unread=sorted(set(range(1,p['total_pages']+1))-set(p['text_pages']))
    lines.append(f"| {p['name']} / {p['version']} | {p['text_pages']} | {p['visual_pages']} | {unread} |")
lines+=['','23文本页、19图页。FlashVDM7/9页已渲染但未看图；摘录中提及的后续图18–26也没有阅读信用。',
 'glTF复用前批固定HTML，新读3.4坐标/单位段及B.3示例/限制；不计标准全文。MaterialMVP v2晚于2.5，v1未读；不倒填版本细节。',
 '', '## 逐页观察','']
for p in notes['papers']:
    lines+=['### '+p['name'],'']
    lines += [f"- 第{n}页：{p['notes'][str(n)]}" for n in p['text_pages']]
    lines.append('')
lines+=['## 采用与保留问题','',
 '2.5独立带读见../hunyuan-3d25-adoption-v1/candidates/paper-hunyuan3d25.md；原创实验协议见../hunyuan-3d25-adoption-v1/experiment-design.md。',
 'RomanTex公式/表格疑点不改写成作者已经验证的结论；MaterialMVP候选参考计数312与已读枚举240不强行补齐；FlashVDM“少于1%”不覆盖1024行。',
 '15项原创新算术/反例检查为NumPy FP64，0神经前向/梯度/优化更新。BRDF有限点检查不证明普遍能量守恒或已完成渲染器。',
 '实验协议v1已具体定义，但没有实验代码/数据/训练结果或新Lab编号。正式页数349+7不变；后续按adoption-next.md实现、验证、集成。','']
(R/'research/reading/hunyuan-3d25-adoption-v1.md').write_text('\n'.join(lines),'utf8',newline='\n')
save(D/'reading-check.json',{'passed':True,'page_rows':23,'original_visual_pages':19,'rendered_pages':21,'full_paper_credit':0,
 'new_PDF_files':3,'metadata_files':3,'standard_new_scopes':2,'new_neural_execution':0})
print(json.dumps({'passed':True,'pages':23,'visual':19,'full':0}))
