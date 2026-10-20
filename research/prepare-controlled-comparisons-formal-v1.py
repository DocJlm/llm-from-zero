from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/controlled-comparisons-formal-v1';OUT.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
def once(text,old,replacement):
    assert text.count(old)==1,old
    return text.replace(old,replacement)
p=ROOT/'research/reading/controlled-comparisons-course-candidate.md';before=p.read_bytes()
assert sha(before)=='55261a9f00fc4e124aca906ce180d14aceb15add51c12af2d2125c448ddbf487'
new(OUT/'candidate-before.md',before);text=before.decode('utf-8')
text=once(text,'related:\n','related:\n  - lab-controlled-comparisons\n')
text=once(text,'### 4.4 执行顺序可以随机，条件身份不能随机丢失','<ControlledComparisonLab mode="factorial" />\n\n### 4.4 执行顺序可以随机，条件身份不能随机丢失')
text=once(text,'### 5.4 可重复的实现，与对波动可靠的结论要分别检查','<ControlledComparisonLab mode="rng" />\n\n### 5.4 可重复的实现，与对波动可靠的结论要分别检查')
text=re.sub(r'^制作状态：[^\r\n]*','制作状态：1704作者复读与Lab118有限执行已完成；两项保存记录互动、正式页与下载在本批接入，生产站验收另存，不代表真实模型研究或整书验收。',text,flags=re.M)
p.write_bytes(text.encode('utf-8'))
new(ROOT/'docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md',re.sub(r'^制作状态：[^\r\n]*\n\n','',text,flags=re.M))
p=ROOT/'docs/.vitepress/theme/index.js';text=p.read_bytes().decode('utf-8')
for pattern,addition in [
    (r"import ReplicationTargetLab from './components/ReplicationTargetLab.vue'(\r?\n)","import ControlledComparisonLab from './components/ControlledComparisonLab.vue'"),
    (r"    app.component\('ReplicationTargetLab', ReplicationTargetLab\)(\r?\n)","    app.component('ControlledComparisonLab', ControlledComparisonLab)")
]:
    match=re.search(pattern,text);assert match
    text=text[:match.end()]+addition+match.group(1)+text[match.end():]
p.write_bytes(text.encode('utf-8'))
for rel in ['docs/zh-cn/course/17-independent-research/reproducing-a-specific-claim.md','docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md','docs/zh-cn/course/14-evaluation-reliability/observing-and-intervening.md']:
    p=ROOT/rel;text=p.read_bytes().decode('utf-8')
    assert '  - course-designing-controlled-comparisons' not in text
    match=re.search(r'^related:(\r?\n)',text,re.M);assert match
    p.write_bytes((text[:match.end()]+'  - course-designing-controlled-comparisons'+match.group(1)+text[match.end():]).encode('utf-8'))
for rel,snippet,kind in [
    ('docs/zh-cn/course/index.md','再把[对照、消融和随机性放进同一设计](./17-independent-research/designing-controlled-comparisons)，让每个差值都有明确的比较条件。','course'),
    ('docs/zh-cn/labs/index.md','用[四种条件与随机状态练习](./controlled-comparisons)，核对权重、组合差异和实际取数记录。','lab')
]:
    p=ROOT/rel;p.write_bytes(once(p.read_bytes().decode('utf-8'),f'<ContentDirectory kind="{kind}" />',snippet+f'\n\n<ContentDirectory kind="{kind}" />').encode('utf-8'))
p=ROOT/'README.md';p.write_bytes(once(p.read_bytes().decode('utf-8'),'252 篇内容页','254 篇内容页').encode('utf-8'))
public=ROOT/'docs/public/labs/118-controlled-comparisons';public.mkdir(exist_ok=False)
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']+['labs/118-controlled-comparisons/'+name for name in [
    'README.md','author-table-v1.json','study-design-v1.json','compare_v1.py','test_compare_v1.py','results/reference-v1/execution/report.json']]
extra={
    'START.txt':'先读labs/118-controlled-comparisons/README.md，保留labs结构并从解压根目录运行。Python标准库即可。作者表不是模型结果；研究设计仍待填写和执行。原始制作/阅读记录在完整项目仓库，方法来源见SOURCES.txt。\n',
    'SOURCES.txt':'方法采用来源（2026-10-20核对；题表与代码为本书原创）：\nhttps://www.itl.nist.gov/div898/handbook/pri/section3/pri3331.htm\nhttps://www.itl.nist.gov/div898/handbook/pri/section3/pri332.htm\nhttps://docs.python.org/3.13/library/random.html\nhttps://proceedings.mlsys.org/paper_files/paper/2021/file/0184b0cd3cfb185989f858a1d9f5c1eb-Paper.pdf\nhttps://github.com/pytorch/pytorch/blob/v2.9.1/docs/source/notes/randomness.rst\n未打包上游快照或依赖；使用范围与限制见本书1704及完整仓库研究记录。\n'
}
archive=public/'controlled-comparisons-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    for name,text in extra.items():z.writestr(name,text)
assets=[{'site':'/labs/118-controlled-comparisons/controlled-comparisons-v1.zip','bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'members':members+list(extra)}]
for name in ['author-table-v1.json','study-design-v1.json']:
    source='labs/118-controlled-comparisons/'+name;b=(ROOT/source).read_bytes();new(public/name,b)
    assets.append({'site':'/labs/118-controlled-comparisons/'+name,'source':source,'bytes':len(b),'sha256':sha(b)})
new(public/'SHA256SUMS.txt',''.join(x['sha256']+'  '+x['site'].split('/')[-1]+'\n' for x in assets))
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'zip_members':len(members)+len(extra),'download_files':len(assets),'formal_content':254,'upstream_included':False}))
