from pathlib import Path
import hashlib,json,re,shutil
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;OLD=R/'research/seed-code-companion-v1';L=R/'labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2'
read=lambda p:json.loads(p.read_bytes())
details=[json.loads(x) for x in (L/'details.jsonl').read_text('utf8').splitlines()];groups=read(L/'groups.json');group_index={x['group']:i for i,x in enumerate(groups)};ranks={}
for split in ['train','validation','test']:
    chosen=sorted([x for x in details if x['split']==split],key=lambda r:hashlib.sha256(('seed-code-random-v1:'+r['id']).encode()).hexdigest())
    ranks.update({x['id']:i for i,x in enumerate(chosen)})
rows=[[group_index[x['group']],['train','validation','test'].index(x['split']),['compact','documented','renamed','parenthesized'].index(x['style']),x['style_score'],x['score']['all_points'],ranks[x['id']]] for x in details]
obj={'schema':'seed-code-ui-v1','columns':['group_index','split_index','style_index','authored_score','correct','hash_rank_within_split'],'rows':rows,'provenance':{'source':'labs/34-data-pipeline/seed-code-companion-v1/results/reference-v2/details.jsonl','sha256':hashlib.sha256((L/'details.jsonl').read_bytes()).hexdigest(),'rule':'human authored style heuristic; hash rank uses fixed salt from companion; no model results'}}
p=R/'docs/.vitepress/theme/data/seed-code-lab.json';assert not p.exists();p.write_text(json.dumps(obj,ensure_ascii=False,separators=(',',':'))+'\n',encoding='utf8',newline='\n')
P=R/'docs/public/labs/seed-code';P.mkdir(parents=True,exist_ok=True);archive=P/'seed-code-companion-v1.zip';assert not archive.exists();shutil.copyfile(OLD/'seed-code-companion-v1.zip',archive)
(D/'package.json').write_text(json.dumps({'path':archive.relative_to(R).as_posix(),'bytes':archive.stat().st_size,'sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'members':13,'copied_without_repacking':True},indent=2)+'\n',encoding='utf8',newline='\n')
download='''
下载[原创代码伴随包](/labs/seed-code/seed-code-companion-v1.zip)，解压后用Python3.10+运行。只用标准库，不需要下载模型或购买GPU：

```sh
python -B -X utf8 run.py --out results/my-run
python -B -X utf8 verify_saved.py results/my-run
```

包内含704份程序的生成与独立评分、固定条件、完整资源设计和来源。已有输出目录会拒绝覆盖；得到的模型调用次数应为0。筛选、补空与编辑小例子是解析机制实验，未运行的小模型与多GPU条件在设计文档中单列。
'''
for name,route,widget,marker in [('model-seed-code','models/seed-code','SeedCodeFilterLab','\n训练消耗量也要单独记。'),('paper-seed-coder','papers/seed-coder','SeedCodeFillingLab','\n## 6. 后训练的正确答案'),('paper-seed-diffusion','papers/seed-diffusion','SeedCodeDiffusionLab','\n## 7. 2146token/s')]:
    s=(OLD/'candidates'/(name+'.md')).read_text('utf8');assert s.count(marker)==1;s=s.replace(marker,'\n<'+widget+' />\n'+marker)
    if name=='model-seed-code':s=s.replace('\n## 8. 阅读检查',download+'\n## 8. 阅读检查')
    else:s=s.replace('\n## 8. 阅读检查','\n可从[Seed代码模型专题](/zh-cn/models/seed-code)下载同一份标准库伴随包，运行原始记录并独立复算。\n\n## 8. 阅读检查')
    p=R/'docs/zh-cn'/(route+'.md');assert not p.exists();p.write_text(s,encoding='utf8',newline='\n')
for rel,added in [('docs/zh-cn/models/seed-2x-agents.md',['model-seed-code']),('docs/zh-cn/course/08-data-pretraining/data-mixtures.md',['model-seed-code','paper-seed-coder']),('docs/zh-cn/course/09-modern-architectures/diffusion-language-models.md',['paper-seed-diffusion'])]:
    p=R/rel;raw=(D/'before'/rel).read_bytes();assert p.read_bytes()==raw;s=raw.decode('utf8');m=re.search(r'"related": \[(.*?)\]',s,re.S)
    if m:
        prior=m.group(1);nl='\r\n' if '\r\n' in prior else '\n';indent=re.search(r'\n( +)"',prior).group(1)
        s=s[:m.start(1)]+prior.rstrip()+','+nl+(','+nl).join(indent+json.dumps(v) for v in added)+nl+'  '+s[m.end(1):]
    else:
        m=re.search(r'^related:\r?\n(?:  - [^\n]*\n)+',s,re.M);assert m;nl='\r\n' if '\r\n' in m.group() else '\n';s=s[:m.end()]+''.join('  - '+v+nl for v in added)+s[m.end():]
    p.write_bytes(s.encode('utf8'))
p=R/'docs/.vitepress/theme/index.js';raw=(D/'before/docs/.vitepress/theme/index.js').read_bytes();assert p.read_bytes()==raw;s=raw.decode('utf8');marker="    app.component('OneParameterLab', OneParameterLab)";assert s.count(marker)==1;nl='\r\n' if '\r\n' in s else '\n'
s=s.replace(marker,nl.join("    app.component('"+x+"', defineAsyncComponent(() => import('./components/"+x+".vue')))" for x in ['SeedCodeFilterLab','SeedCodeFillingLab','SeedCodeDiffusionLab'])+nl+marker);p.write_bytes(s.encode('utf8'))
print('3 formal pages, 3 async widgets, 4 related links, 704 derived rows, 1 unchanged 13-member ZIP')
