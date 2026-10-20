from pathlib import Path
import hashlib,json,re,zipfile
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/failure-evidence-formal-v1';OUT.mkdir(exist_ok=False)
def sha(b):return hashlib.sha256(b).hexdigest()
def new(path,data):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:f.write(data.encode('utf-8') if isinstance(data,str) else data)
def once(text,old,replacement):
    assert text.count(old)==1,old
    return text.replace(old,replacement)
p=ROOT/'research/reading/failure-evidence-course-candidate.md';before=p.read_bytes()
assert sha(before)=='099ddfe5c9fa0ab447a69151c4b943aaf5661769550bbc7415e0b5e9b5d483e3'
new(OUT/'candidate-before.md',before);text=before.decode('utf-8')
text=once(text,'related:\n','related:\n  - lab-failure-evidence\n')
text=once(text,'## 4 分数没明显提高，可能是“不清楚”，也可能是“足够小”','<FailureEvidenceLab mode="archive" />\n\n## 4 分数没明显提高，可能是“不清楚”，也可能是“足够小”')
text=once(text,'## 6 下一项检查，要能区分当前仍成立的解释','<FailureEvidenceLab mode="intervals" />\n\n## 6 下一项检查，要能区分当前仍成立的解释')
text=re.sub(r'^制作状态：[^\r\n]*','制作状态：1705作者复读与Lab119有限条件算术已完成；两项保存记录互动、正式页与下载在本批接入，生产站验收另存，不代表真实模型研究或整书验收。',text,flags=re.M)
p.write_bytes(text.encode('utf-8'))
new(ROOT/'docs/zh-cn/course/17-independent-research/learning-from-failed-experiments.md',re.sub(r'^制作状态：[^\r\n]*\n\n','',text,flags=re.M))
p=ROOT/'docs/.vitepress/theme/index.js';text=p.read_bytes().decode('utf-8')
for pattern,addition in [
    (r"import ControlledComparisonLab from './components/ControlledComparisonLab.vue'(\r?\n)","import FailureEvidenceLab from './components/FailureEvidenceLab.vue'"),
    (r"    app.component\('ControlledComparisonLab', ControlledComparisonLab\)(\r?\n)","    app.component('FailureEvidenceLab', FailureEvidenceLab)")
]:
    match=re.search(pattern,text);assert match
    text=text[:match.end()]+addition+match.group(1)+text[match.end():]
p.write_bytes(text.encode('utf-8'))
for rel in ['docs/zh-cn/course/17-independent-research/designing-controlled-comparisons.md','docs/zh-cn/course/14-evaluation-reliability/comparing-uncertain-scores.md']:
    p=ROOT/rel;text=p.read_bytes().decode('utf-8')
    assert '  - course-learning-from-failed-experiments' not in text
    match=re.search(r'^related:(\r?\n)',text,re.M);assert match
    p.write_bytes((text[:match.end()]+'  - course-learning-from-failed-experiments'+match.group(1)+text[match.end():]).encode('utf-8'))
for rel,snippet,kind in [
    ('docs/zh-cn/course/index.md','遇到没有达到预期的结果时，接着[定位证据停在哪一步](./17-independent-research/learning-from-failed-experiments)，区分执行问题、测量不足和结论精度。','course'),
    ('docs/zh-cn/labs/index.md','用[失败证据笔记练习](./failure-evidence)，分开保存观察、解释与下一项检查的结果分支。','lab')
]:
    p=ROOT/rel;p.write_bytes(once(p.read_bytes().decode('utf-8'),f'<ContentDirectory kind="{kind}" />',snippet+f'\n\n<ContentDirectory kind="{kind}" />').encode('utf-8'))
p=ROOT/'README.md';p.write_bytes(once(p.read_bytes().decode('utf-8'),'254 篇内容页','256 篇内容页').encode('utf-8'))
public=ROOT/'docs/public/labs/119-failure-evidence';public.mkdir(exist_ok=False)
members=['LICENSE.md','THIRD_PARTY_NOTICES.md']+['labs/119-failure-evidence/'+name for name in [
    'README.md','normal-scenarios-v1.json','archived-cases-v1.json','failure-notebook-template.md',
    'interpret_v1.py','test_interpret_v1.py','results/reference-v1/execution/report.json']]
extra={
    'START.txt':'先读labs/119-failure-evidence/README.md，保留labs结构并从解压根目录运行。Python标准库即可。历史案例索引指向完整仓库原件；本包不包含旧checkpoint或上游快照。五组正态情形是作者假设，不是模型测量，程序不自动诊断真实研究。来源见SOURCES.txt。\n',
    'SOURCES.txt':'采用来源（2026-10-20；情形、代码和笔记模板为本书原创）：\nhttps://pure.tue.nl/ws/portalfiles/portal/80918653/lakeequi2017.pdf\nhttps://jmlr.org/papers/v22/20-303.html\nhttps://docs.python.org/3.13/library/statistics.html#statistics.NormalDist\n历史原件定位见archived-cases-v1.json与完整仓库，未打包上游快照、权重或依赖。采用范围与限制见1705及research/reading/failure-evidence-primary-v1.md。\n'
}
archive=public/'failure-evidence-v1.zip'
with zipfile.ZipFile(archive,'x',compression=zipfile.ZIP_DEFLATED) as z:
    for name in members:z.writestr(name,(ROOT/name).read_bytes())
    for name,text in extra.items():z.writestr(name,text)
assets=[{'site':'/labs/119-failure-evidence/failure-evidence-v1.zip','bytes':archive.stat().st_size,'sha256':sha(archive.read_bytes()),'members':members+list(extra)}]
for name,destination in [('normal-scenarios-v1.json','normal-scenarios-v1.json'),('archived-cases-v1.json','archived-cases-v1.json'),('failure-notebook-template.md','failure-notebook-template.txt')]:
    source='labs/119-failure-evidence/'+name;b=(ROOT/source).read_bytes();new(public/destination,b)
    assets.append({'site':'/labs/119-failure-evidence/'+destination,'source':source,'bytes':len(b),'sha256':sha(b)})
new(public/'SHA256SUMS.txt',''.join(x['sha256']+'  '+x['site'].split('/')[-1]+'\n' for x in assets))
new(OUT/'downloads.json',json.dumps(assets,ensure_ascii=False,indent=2)+'\n')
print(json.dumps({'zip_members':len(members)+len(extra),'download_files':len(assets),'formal_content':256,'upstream_included':False}))
