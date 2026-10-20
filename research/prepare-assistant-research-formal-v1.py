"""Connect the complete draft and build an original-evidence reader package."""
from pathlib import Path
import json,re,sys,zipfile
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'labs/123-assistant-research'))
from common_v1 import LAB,identity,read,require,sha,write
OUT=ROOT/'research/assistant-research-formal-v1'
PUBLIC=ROOT/'docs/public/labs/123-assistant-research'
PUBLIC.mkdir(parents=True,exist_ok=False)
def new(path,raw):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(raw.encode() if isinstance(raw,str) else raw)
def once(text,old,value):
    require(text.count(old)==1,'edit target '+old);return text.replace(old,value)
def edit(path,transform):
    p=ROOT/path;raw=p.read_bytes();new(OUT/'before'/path,raw);p.write_bytes(transform(raw.decode()).encode())

candidate=ROOT/'research/assistant-research-resource-intake-v1/candidate-first-draft.md'
raw=candidate.read_bytes();require(sha(raw)=='a8cecd32e271a97cacebd4e87a28cfc3b7acf33b70d075676538f7d6ba569c23','draft changed')
new(OUT/'candidate-before.md',raw)
text=raw.decode()
text=once(text,'<!-- 制作稿：尚未移入docs/zh-cn、未接交互/读者包/正式导航；不算正式内容页。 -->\n\n','')
text=once(text,'related:\n','related:\n  - lab-assistant-research\n  - course-multimodal-evidence-assistant\n')
text=once(text,'### 3.4 同一个结果，换分母就换了问题','<AssistantResearchLab mode="selection" />\n\n### 3.4 同一个结果，换分母就换了问题')
text=once(text,'## 7 增加硬件之前，先算它解决的是哪一个约束','<AssistantResearchLab mode="states" />\n\n## 7 增加硬件之前，先算它解决的是哪一个约束')
text=once(text,'### 8.2 练习一和二：材料与预算','在[Lab123实验页](/zh-cn/labs/assistant-research)下载完整读者包，按需要在新目录完成有限复查。先读综合报告与资源指南，再决定是否取得实际模型结果；包不自动下载模型或运行收费任务。\n\n### 8.2 练习一和二：材料与预算')
new(ROOT/'docs/zh-cn/course/17-independent-research/assistant-research-project.md',text)
def register(text):
    pattern=r"    app.component\('CapabilityProjectLab', defineAsyncComponent\(\(\) => import\('./components/CapabilityProjectLab.vue'\)\)\)(\r?\n)"
    m=re.search(pattern,text);require(m,'component registration anchor')
    return text[:m.end()]+"    app.component('AssistantResearchLab', defineAsyncComponent(() => import('./components/AssistantResearchLab.vue')))"+m.group(1)+text[m.end():]
edit('docs/.vitepress/theme/index.js',register)
backlinks=['docs/zh-cn/course/17-independent-research/capability-improvement-project.md',
           'docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md',
           'docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md',
           'docs/zh-cn/course/16-multimodal/multimodal-evidence-assistant.md',
           'docs/zh-cn/course/16-multimodal/image-resolution-and-documents.md']
for path in backlinks:
    def backlink(text):
        require('  - course-assistant-research-project' not in text,'backlink exists')
        return re.sub(r'^related:(\r?\n)',r'related:\1  - course-assistant-research-project\1',text,count=1,flags=re.M)
    edit(path,backlink)
for path,kind,line in [
    ('docs/zh-cn/course/index.md','course','继续完成[新材料学习助手研究](./17-independent-research/assistant-research-project)，把材料可用性、回答支持和保存回执分别核清。'),
    ('docs/zh-cn/labs/index.md','lab','用[Lab123新材料助手实验](./assistant-research)回看实际选择记录，在新目录完成有限保存重开，并设计CPU至多GPU研究。')]:
    edit(path,lambda text,kind=kind,line=line:once(text,f'<ContentDirectory kind="{kind}" />',line+f'\n\n<ContentDirectory kind="{kind}" />'))
edit('README.md',lambda text:once(text,'262 篇内容页','264 篇内容页'))
edit('labs/123-assistant-research/README.md',lambda text:once(text,
    '[1709八节六答案制作稿](../../research/assistant-research-resource-intake-v1/candidate-first-draft.md)已通过Markdown/KaTeX与链接/前置静态检查，等待正式课程/实验页、互动和读者包接入。',
    '[1709完整课程](../../docs/zh-cn/course/17-independent-research/assistant-research-project.md)、[实验页](../../docs/zh-cn/labs/assistant-research.md)和两个保存证据互动已接入；读者包提供固定依赖、真实资料与有限保存重开入口，实际站点验收范围另见research记录。').replace('正式网站尚未新增本章，当前执行仍research-plan-v4','当前执行仍research-plan-v4'))
readme=LAB/'README.md'
readme.write_bytes(readme.read_bytes()+('\n## 解压后的有限连接检查\n\n保留根目录labs/research结构与固定Lab96/114源码，先读START.txt和SOURCES.txt。已有Python、Pillow与jsonschema环境后运行 `python -B -X utf8 labs/123-assistant-research/reader_check_v1.py --output labs/runs/my-reader-check`。5个实际进程分别初始化、写入两种P01比较题作者候选并重开；2条未审note，0模型/分词/ASR。原资料/结果只读。参考包不含依赖、上游元数据/tokenizer/权重/字体或B音频；旧日志与batch绑定保留原身份，新研究使用新root。\n').encode())

members={'LICENSE.md','THIRD_PARTY_NOTICES.md'}
lock=read(LAB/'source-lock-v1.json');members.update(e['path'] for e in lock['files'])
omitted=[]
for p in sorted(LAB.rglob('*')):
    if not p.is_file() or '__pycache__' in p.parts or p.suffix in ('.pyc','.pyo'):continue
    rel=p.relative_to(LAB)
    if p.name.startswith('record_') or (len(rel.parts)>1 and rel.parts[0]=='results' and 'maintenance' in rel.parts[1]):
        omitted.append(p.relative_to(ROOT).as_posix());continue
    members.add(p.relative_to(ROOT).as_posix())
for name in ['assistant-research-design-v1.md','assistant-research-data-intake-v1.md','assistant-research-state-intake-v1.md',
             'assistant-research-processor-intake-v1.md','assistant-research-controller-intake-v1.md','assistant-research-batch-intake-v1.md',
             'assistant-research-resource-intake-v1.md']:
    members.add('research/reading/'+name)
members.update(['research/manifests/assistant-controller-win32-v1.json','research/manifests/assistant-resource-docs-v1.json'])
require(all(not n.startswith(('.references/','node_modules/','.venv')) and not n.lower().endswith(('.wav','.mp3','.ttf','.otf','.safetensors')) for n in members),'excluded assets entered package')
payload={name:(ROOT/name).read_bytes() for name in sorted(members)}
extra={
'START.txt':'从本解压根目录运行，保留labs与research结构。先读labs/123-assistant-research/README.md、RESEARCH-REPORT-V1.md、RESOURCE-GUIDE-V1.md。\n原始结果可只读，不必重跑旧矩阵。reader_check_v1.py在新目录启动5个有限作者控制进程，写两条未审笔记并用新进程重开，0模型推理。需要已有Python、Pillow、jsonschema；不自动安装或下载。\n旧工作库/日志/计划中的制作端路径、主机和解释器保持原身份，不直接在历史batch上运行run-rank；新研究使用新root。元数据、tokenizer与模型需自行显式取得固定版本，CPU至GPU指南明确剩余测量缺口。\nMANIFEST.json验证成员字节，ZIP外部SHA256SUMS核下载；均非数字签名。\n',
'SOURCES.txt':'原创资料与PNG、段落/问题/参考、检索编排、原始控制结果和实现来自本项目。Lab96与Lab114固定原创源码依赖按source-lock逐个原样包含；不是第三方模型实现。\nQwen固定来源：https://huggingface.co/Qwen/Qwen2-VL-2B-Instruct/tree/895c3a49bc3fa70a340399125c650a463535e71c\nTransformers v4.57.3、PyTorch2.9.1及四官方文档只保留身份和采用记录，上游源码/HTML/依赖/模型资产不再分发。\n不包含B音频WAV或系统字体。material-review-v2.json和speech-scripts.json只是既有整片听核的回执/脚本，不能替代原音频；音频再分发许可另核。字体只记录来源身份。\n根LICENSE.md与THIRD_PARTY_NOTICES.md原样保留，打包不改变各自许可；完整首版验收前本项目仍私有备份。\n',
'PACKAGE-SCOPE.txt':'包含当前Lab123研究代码/文档/准备资料/实际结果/失败源快照、来源锁中的80个原创依赖和指定reading/manifest。排除制作维护record脚本及results/*maintenance*交接备份，避免把整书交接和制作端维护任务当读者运行入口。上游资产与依赖不包含。\n'}
payload.update({n:s.encode() for n,s in extra.items()})
manifest=dict(schema='lab123-reader-package-v1',scope='original study and fixed original dependency sources; no upstream model/assets/dependencies',
              excluded_maintenance_paths=omitted,files=[dict(path=n,bytes=len(b),sha256=sha(b),source=n if n in members else None) for n,b in sorted(payload.items())])
payload['MANIFEST.json']=(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n').encode()
archive=PUBLIC/'assistant-research-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
    for name,body in sorted(payload.items()):z.writestr(name,body)
assets=[dict(site='/labs/123-assistant-research/'+archive.name,bytes=archive.stat().st_size,sha256=sha(archive.read_bytes()))]
for source,name in [('study-v1.json','study-v1.json'),('research-plan-v4/plan.json','research-plan-v4.json'),
                    ('RESEARCH-REPORT-V1.md','research-report-v1.txt'),('RESOURCE-GUIDE-V1.md','resource-guide-v1.txt')]:
    body=(LAB/source).read_bytes();new(PUBLIC/name,body)
    assets.append(dict(site='/labs/123-assistant-research/'+name,source='labs/123-assistant-research/'+source,bytes=len(body),sha256=sha(body)))
checksums=''.join(a['sha256']+'  '+a['site'].split('/')[-1]+'\n' for a in assets)
new(PUBLIC/'SHA256SUMS.txt',checksums)
assets.append(dict(site='/labs/123-assistant-research/SHA256SUMS.txt',bytes=len(checksums.encode()),sha256=sha(checksums.encode())))
write(OUT/'downloads.json',assets);write(OUT/'package-manifest.json',manifest)
write(OUT/'formal-edits.json',dict(candidate_sha256=sha(raw),candidate_unchanged=candidate.read_bytes()==raw,backlinks=backlinks,
                                content_pages=264,navigation_pages=7,reader_members=len(payload),zip_bytes=archive.stat().st_size,lazy_component=True))
print(json.dumps(dict(reader_members=len(payload),zip_bytes=archive.stat().st_size,downloads=len(assets),formal_content=264)))
