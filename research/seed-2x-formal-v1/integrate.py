from pathlib import Path
import hashlib,json,re,zipfile
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
L=R/'labs/124-research-reporting/seed-2x-companion-v1'
rows=[{'path':p.name,'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in sorted(L.iterdir()) if p.is_file()]
assert len(rows)==6
(L/'SHA256SUMS.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
P=R/'docs/public/labs/seed-delivery';P.mkdir(parents=True,exist_ok=True)
zip_path=P/'seed-delivery-companion-v1.zip';assert not zip_path.exists()
with zipfile.ZipFile(zip_path,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for p in sorted(L.iterdir()):
        assert p.is_file();z.write(p,p.name)
(D/'package.json').write_text(json.dumps({'path':zip_path.relative_to(R).as_posix(),'bytes':zip_path.stat().st_size,'sha256':hashlib.sha256(zip_path.read_bytes()).hexdigest(),'members':7},indent=2)+'\n',encoding='utf8',newline='\n')
sources=[{'title':'Seed 2.0 Model Card','url':'https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2/0214/Seed2.0%20Model%20Card.pdf','version':'固定SHA2e565474开头版本；78页正文/附录、54页原图核读'},
{'title':'Seed 2.1 Model Card','url':'https://lf3-static.bytednsdoc.com/obj/eden-cn/lapzild-tss/ljhwZthlaukjlkulzlp/seed2.1/Seed2_1_Model_Card.pdf','version':'固定SHA36e99909开头版本；73页正文/附录、52页原图核读；微型附件与完整外部代码未逐项审计'}]
for kind,slug,title,desc,order in [('model','seed-2x-agents','Seed 2.0与2.1：从答对一道题到交付一件事','把模型、观察、工具、重复尝试和最终产物放在同一个可验收流程里。',157),('paper','seed-2x-evidence','Seed 2.x资料带读：把分数接回实际交付','对照固定模型卡与指标原文，核评分单位、版本差异和交付证据。',173)]:
    meta={'id':kind+'-'+slug,'title':title,'description':desc,'kind':kind,'part':'Seed与推理训练','order':order,'sourceChecked':'2026-10-26',
    'prerequisites':[{'id':'model-seed-adaptive','title':'Seed1.6与1.8专题','link':'/zh-cn/models/seed-adaptive'}],
    'related':['paper-seed-2x-evidence' if kind=='model' else 'model-seed-2x-agents','model-seed-adaptive','paper-seed-adaptive','lab-belief-query','course-writing-research-reports'],
    'sources':list(sources)}
    if kind=='model':
        meta.update(family='Seed',versions=['Seed2.0 Pro/Lite/Mini','Seed2.0 Code（发布说明）','Seed2.1 Pro/Turbo'])
        meta['sources'] += [{'title':'Seed2.0发布文章','url':'https://seed.bytedance.com/en/blog/seed-2-0-official-launch','version':'正文已读；发布日期与正文后续排名日期分开'},
         {'title':'Seed2.1发布文章','url':'https://seed.bytedance.com/en/blog/seed2-1-officially-released-advancing-ai-productivity','version':'2026-06-23发布文正文已读；未播放嵌入媒体'}]
    else:
        meta['sources'] += [{'title':name+' v1','url':'https://arxiv.org/html/'+ident+anchor,'version':scope+'；仅指标选段，不计全文阅读'} for name,ident,anchor,scope in [('Workspace-Bench','2605.03596v1','#S4.SS5','§4.4–4.5/§5.1–5.2开头/附录A.1'),('ProgramBench','2605.03546v1','#S3','§2.4/§3/表2'),('ClawEval','2604.06132v1','#S3.SS3','§3.3–4.2')]]
    out=R/'docs/zh-cn'/('models' if kind=='model' else 'papers')/(slug+'.md')
    with out.open('x',encoding='utf8',newline='\n') as f:f.write('---\n'+json.dumps(meta,ensure_ascii=False,indent=2)+'\n---\n\n'+(D/(kind+'-body.md')).read_text(encoding='utf8'))
for rel,related in [('docs/zh-cn/models/seed-adaptive.md',['model-seed-2x-agents']),('docs/zh-cn/papers/seed-adaptive.md',['paper-seed-2x-evidence']),('docs/zh-cn/course/17-independent-research/writing-research-reports.md',['paper-seed-2x-evidence'])]:
    p=R/rel;raw=(D/'before'/rel).read_bytes();assert p.read_bytes()==raw;s=raw.decode('utf8');m=re.search(r'"related": \[(.*?)\]',s,re.S)
    if m:
        prior=m.group(1);nl='\r\n' if '\r\n' in prior else '\n';indent=re.search(r'\n( +)"',prior).group(1)
        s=s[:m.start(1)]+prior.rstrip()+','+nl+(','+nl).join(indent+json.dumps(v) for v in related)+nl+'  '+s[m.end(1):]
    else:
        m=re.search(r'^related:\r?\n(?:  - [^\n]*\n)+',s,re.M);assert m;nl='\r\n' if '\r\n' in m.group() else '\n';s=s[:m.end()]+''.join('  - '+v+nl for v in related)+s[m.end():]
    p.write_bytes(s.encode('utf8'))
p=R/'docs/.vitepress/theme/index.js';raw=(D/'before/docs/.vitepress/theme/index.js').read_bytes();assert p.read_bytes()==raw;s=raw.decode('utf8');marker="    app.component('OneParameterLab', OneParameterLab)";assert s.count(marker)==1
nl='\r\n' if '\r\n' in s else '\n';s=s.replace(marker,nl.join("    app.component('"+x+"', defineAsyncComponent(() => import('./components/"+x+".vue')))" for x in ['SeedDeliveryLab','SeedMetricLedgerLab'])+nl+marker);p.write_bytes(s.encode('utf8'))
print('2 formal pages, 2 interactive components, 3 related links, 1 seven-member companion package')
