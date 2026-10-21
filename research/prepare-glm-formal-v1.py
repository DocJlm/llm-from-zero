"""Integrate the original GLM paper and lab while preserving existing file terminators."""
from pathlib import Path
import hashlib,json
R=Path(__file__).resolve().parents[1];O=R/'research/glm-formal-v1';O.mkdir(exist_ok=False)
names=['HANDOFF.md','README.md','research/model-source-inbox.json','research/implementation-log.md','research/first-edition-remaining-20261021.md',
 'docs/.vitepress/theme/index.js','docs/zh-cn/papers/index.md','docs/zh-cn/labs/index.md','docs/zh-cn/papers/tinystories.md',
 'docs/zh-cn/course/06-transformer/causal-attention.md','docs/zh-cn/course/14-evaluation-reliability/interpreting-perplexity.md','labs/126-glm-blank-infilling/README.md']
for name in names:
    p=O/'before'/name;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes((R/name).read_bytes())
lab=R/'labs/126-glm-blank-infilling'
before=[{'path':p.relative_to(R).as_posix(),'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()} for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts and p.suffix!='.pyc']
(O/'lab-before.json').write_bytes((json.dumps(before,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
def edit(name,old,new):
    p=R/name;raw=p.read_bytes();text=raw.decode('utf-8');assert text.count(old)==1,(name,old)
    eol='\r\n' if raw.count(b'\r\n')>raw.count(b'\n')/2 else '\n'
    p.write_bytes(text.replace(old,new.replace('\n',eol),1).encode('utf-8'))
paper=(R/'research/glm-primary-intake-v1/paper-candidate.md').read_text(encoding='utf-8')
paper=paper.replace('related:\n','related:\n  - lab-glm-blank-infilling\n',1)
marker='## 4 可见关系与损失必须一起检查'
assert paper.count(marker)==1;paper=paper.replace(marker,'<GlmInfillingLab mode="layout" />\n\n'+marker)
marker='损失也有自己的mask。';assert paper.count(marker)==1;paper=paper.replace(marker,'<GlmInfillingLab mode="flow" />\n\n'+marker)
paper=paper.replace('本书Lab126已运行','本书[Lab126](/zh-cn/labs/glm-blank-infilling)已运行',1)
p=R/'docs/zh-cn/papers/glm.md';assert not p.exists();p.write_bytes(paper.encode('utf-8'))
for name,ids in [('docs/zh-cn/papers/tinystories.md',['paper-glm']),('docs/zh-cn/course/06-transformer/causal-attention.md',['paper-glm','lab-glm-blank-infilling']),
                 ('docs/zh-cn/course/14-evaluation-reliability/interpreting-perplexity.md',['paper-glm'])]:
    edit(name,'related:','related:\n'+''.join('  - '+x+'\n' for x in ids).rstrip('\n'))
edit('docs/zh-cn/papers/index.md','<ContentDirectory kind="paper" />','从[原始GLM](./glm)把缺词句子变成输入、标签与位置编号，再检查多层信息路径和论文比较条件。\n\n<ContentDirectory kind="paper" />')
edit('docs/zh-cn/labs/index.md','<ContentDirectory kind="lab" />','用[Lab126](./glm-blank-infilling)检查填空布局、未来信息的间接路径和困惑度公式，按完整协议设计后续训练。\n\n<ContentDirectory kind="lab" />')
edit('README.md','269 篇内容页','271 篇内容页')
edit('docs/.vitepress/theme/index.js',"    app.component('MermaidDiagram', MermaidDiagram)","    app.component('GlmInfillingLab', defineAsyncComponent(() => import('./components/GlmInfillingLab.vue')))\n    app.component('MermaidDiagram', MermaidDiagram)")
edit('labs/126-glm-blank-infilling/README.md','训练执行器、模型结果和正式网页仍待后续制作。','训练执行器和模型结果仍待后续制作。配套[原文带读](../../docs/zh-cn/papers/glm.md)与[实验页](../../docs/zh-cn/labs/glm-blank-infilling.md)已接入；网页可切换片段顺序、查看位置与两层信息路径。')
p=R/'docs/.vitepress/theme/data/glm-blank-case.json';assert not p.exists();p.write_bytes((lab/'case-v1.json').read_bytes())
print(json.dumps({'paper_created':True,'lab_page_next':True,'planned_formal_content':271,'original_lab_files':len(before)}))
