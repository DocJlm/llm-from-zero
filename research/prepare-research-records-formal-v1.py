from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/research-records-formal-v1';OUT.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
def once(s,a,b):
    assert s.count(a)==1,a
    return s.replace(a,b)
p=ROOT/'research/reading/research-records-course-candidate.md';before=p.read_bytes()
assert sha(before)=='870298529bacddb02fae50130425662494a742c7f947412206af563ad142d813'
new(OUT/'candidate-before.md',before);text=before.decode('utf-8')
text=once(text,'related:\n','related:\n  - lab-research-records\n')
text=once(text,'## 7 交出一份可以核对的包','<ResearchRecordsLab mode="resources" />\n\n## 7 交出一份可以核对的包')
text=once(text,'### 7.3 新目录验证，先读回，再决定是否执行','<ResearchRecordsLab mode="integrity" />\n\n### 7.3 新目录验证，先读回，再决定是否执行')
text=re.sub(r'^制作状态：[^\r\n]*','制作状态：1706作者复读与Lab120有限执行已完成；两项保存记录互动、正式页及下载在本批接入，生产站验收另存，不代表真实模型研究或整书验收。',text,flags=re.M)
p.write_bytes(text.encode('utf-8'))
new(ROOT/'docs/zh-cn/course/17-independent-research/linking-results-runs-and-resources.md',re.sub(r'^制作状态：[^\r\n]*\n\n','',text,flags=re.M))
p=ROOT/'docs/.vitepress/theme/index.js';text=p.read_bytes().decode('utf-8')
for pattern,addition in [
    (r"import FailureEvidenceLab from './components/FailureEvidenceLab.vue'(\r?\n)","import ResearchRecordsLab from './components/ResearchRecordsLab.vue'"),
    (r"    app.component\('FailureEvidenceLab', FailureEvidenceLab\)(\r?\n)","    app.component('ResearchRecordsLab', ResearchRecordsLab)")
]:
    m=re.search(pattern,text);assert m;text=text[:m.end()]+addition+m.group(1)+text[m.end():]
p.write_bytes(text.encode('utf-8'))
for rel in ['docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md','docs/zh-cn/course/12-training-systems/training-plan-and-recovery.md','docs/zh-cn/course/13-inference-deployment/benchmark.md']:
    p=ROOT/rel;text=p.read_bytes().decode('utf-8');assert '  - course-linking-results-runs-and-resources' not in text
    m=re.search(r'^related:(\r?\n)',text,re.M);assert m
    p.write_bytes((text[:m.end()]+'  - course-linking-results-runs-and-resources'+m.group(1)+text[m.end():]).encode('utf-8'))
for rel,snippet,kind in [
    ('docs/zh-cn/course/index.md','再把[结果、运行和资源重新对应](./17-independent-research/linking-results-runs-and-resources)，让每条结论都能追到采用的条件与原件。','course'),
    ('docs/zh-cn/labs/index.md','用[研究记录包练习](./research-records)，核对来源身份，并分开计算已观察占用与未知部分。','lab')]:
    p=ROOT/rel;p.write_bytes(once(p.read_bytes().decode('utf-8'),f'<ContentDirectory kind="{kind}" />',snippet+f'\n\n<ContentDirectory kind="{kind}" />').encode('utf-8'))
p=ROOT/'README.md';p.write_bytes(once(p.read_bytes().decode('utf-8'),'256 篇内容页','258 篇内容页').encode('utf-8'))
public=ROOT/'docs/public/labs/120-research-records';public.mkdir(exist_ok=False)
lab=ROOT/'labs/120-research-records'
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']+['labs/120-research-records/'+name for name in [
    'README.md','record-spec-v1.json','author-resources-v1.json','research-record-template.md','record_packet_v1.py','test_record_packet_v1.py',
    'archived-evidence/normal-scenarios-v1.json','archived-evidence/interpret_v1.py','archived-evidence/report.json',
    'results/reference-v2/report.json','results/explanatory-variants-v1/report.json',
    'results/explanatory-variants-v1/confirmed-end-input.json','results/explanatory-variants-v1/confirmed-end-summary.json']]
members += [p.relative_to(ROOT).as_posix() for p in sorted((lab/'results/reference-v2/packet').rglob('*')) if p.is_file()]
extra={
    'START.txt':'先读labs/120-research-records/README.md，从解压根目录执行，保留目录结构。只用Python标准库。旧原件只读；作者资源表不是旧执行的测量。完整制作日志、reference-v1与故意损坏副本在项目仓库，本ZIP不全量复制。\n',
    'SOURCES.txt':'采用来源与范围（2026-10-20）：\nhttps://neurips.cc/public/guides/PaperChecklist 第4—6/8项。\nhttps://www.w3.org/TR/2013/NOTE-prov-overview-20130430/ 摘要与Introduction文字；非PROV标准实现。\nLab119旧原件按record-spec定位，原创文件沿用仓库许可；无上游快照、权重、依赖或凭据。完整读取记录见research/reading/research-records-primary-v1.md。\n'
}
archive=public/'research-records-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    for name,value in extra.items():z.writestr(name,value)
assets=[{'site':'/labs/120-research-records/research-records-v1.zip','bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'members':members+list(extra)}]
for name,destination in [('record-spec-v1.json','record-spec-v1.json'),('author-resources-v1.json','author-resources-v1.json'),('research-record-template.md','research-record-template.txt')]:
    source='labs/120-research-records/'+name;b=(ROOT/source).read_bytes();new(public/destination,b)
    assets.append({'site':'/labs/120-research-records/'+destination,'source':source,'bytes':len(b),'sha256':sha(b)})
new(public/'SHA256SUMS.txt',''.join(x['sha256']+'  '+x['site'].split('/')[-1]+'\n' for x in assets))
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'zip_members':len(members)+len(extra),'formal_content':258,'upstream_included':False}))
