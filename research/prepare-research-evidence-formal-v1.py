from pathlib import Path
import hashlib
import json
import re
import zipfile

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/research-evidence-formal-v1'
OUT.mkdir(exist_ok=False)
def sha(b): return hashlib.sha256(b).hexdigest()
def new(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open('xb') as f: f.write(data.encode('utf-8') if isinstance(data, str) else data)
def once(text, old, new):
    assert text.count(old) == 1, old
    return text.replace(old, new)
candidate = ROOT / 'research/reading/research-evidence-course-candidate.md'
before = candidate.read_bytes()
assert sha(before) == '70ca9723c082bae358daa8c6c2a6bb8b495bc1faebaf0b846730bf40d370c7fc'
new(OUT / 'candidate-before.md', before)
text = before.decode('utf-8')
text = once(text, 'related:\n', 'related:\n  - lab-evidence-reading\n')
text = once(text, '### 4.3 同预算比较，也可能同时改变rank', '<ResearchEvidenceLab mode="rates" />\n\n### 4.3 同预算比较，也可能同时改变rank')
text = once(text, '### 6.3 一个反例能否证明作者的图也错了', '<ResearchEvidenceLab mode="formula" />\n\n### 6.3 一个反例能否证明作者的图也错了')
text = re.sub(r'^> 制作状态：[^\r\n]*', '> 制作状态：1702已完成作者复读、采用来源与Lab116有限检查；两项互动、正式课程和实验下载在本批接入，生产站检查另存，不代表模型实验或整书验收。', text, flags=re.M)
candidate.write_bytes(text.encode('utf-8'))
new(ROOT / 'docs/zh-cn/course/17-independent-research/reading-research-evidence.md', re.sub(r'^> 制作状态：[^\r\n]*\n\n', '', text, flags=re.M))
theme = ROOT / 'docs/.vitepress/theme/index.js'
text = theme.read_bytes().decode('utf-8')
match = re.search(r"import ResearchQuestionLab from './components/ResearchQuestionLab.vue'(\r?\n)", text)
assert match
text = text[:match.end()] + "import ResearchEvidenceLab from './components/ResearchEvidenceLab.vue'" + match.group(1) + text[match.end():]
match = re.search(r"    app.component\('ResearchQuestionLab', ResearchQuestionLab\)(\r?\n)", text)
assert match
text = text[:match.end()] + "    app.component('ResearchEvidenceLab', ResearchEvidenceLab)" + match.group(1) + text[match.end():]
theme.write_bytes(text.encode('utf-8'))
for rel in ['docs/zh-cn/course/17-independent-research/formulating-research-questions.md', 'docs/zh-cn/course/10-finetuning/lora-low-rank-updates.md']:
    path = ROOT / rel
    text = path.read_bytes().decode('utf-8')
    assert '  - course-reading-research-evidence' not in text
    match = re.search(r'^related:(\r?\n)', text, re.M)
    assert match
    text = text[:match.end()] + '  - course-reading-research-evidence' + match.group(1) + text[match.end():]
    path.write_bytes(text.encode('utf-8'))
for rel, snippet in [
    ('docs/zh-cn/course/index.md', '接着沿[一条文献结论追查原件、脚注与实现](./17-independent-research/reading-research-evidence)，分清原文观察、自己的计算和还不知道的部分。'),
    ('docs/zh-cn/labs/index.md', '用[七条待核句与算术练习](./evidence-reading)完成一份可回查的原文阅读记录。'),
]:
    path = ROOT / rel
    text = path.read_bytes().decode('utf-8')
    target = '<ContentDirectory kind="course" />' if '/course/' in rel else '<ContentDirectory kind="lab" />'
    path.write_bytes(once(text, target, snippet + '\n\n' + target).encode('utf-8'))
path = ROOT / 'README.md'
path.write_bytes(once(path.read_bytes().decode('utf-8'), '248 篇内容页', '250 篇内容页').encode('utf-8'))
public = ROOT / 'docs/public/labs/116-evidence-reading'
public.mkdir(exist_ok=False)
members = ['LICENSE.md', 'THIRD_PARTY_NOTICES.md'] + ['labs/116-evidence-reading/' + name for name in [
    'README.md', 'reading-task-v1.json', 'my-reading-template.md', 'reference-judgments-v1.json', 'numeric-inputs-v1.json',
    'check_arithmetic_v1.py', 'test_arithmetic_v1.py', 'results/reference-v1/arithmetic/report.json']]
archive = public / 'evidence-reading-v1.zip'
with zipfile.ZipFile(archive, 'x', compression=zipfile.ZIP_DEFLATED) as z:
    for name in members: z.writestr(name, (ROOT / name).read_bytes())
    z.writestr('START.txt', '原创人工阅读与有限算术练习。先复制未填阅读模板、沿官方入口阅读，再运行实验页给出的命令；从解压根目录运行，保留labs目录结构。包内参考报告不是模型成绩；原论文和上游代码未打包。保留许可与第三方说明。\n')
assets = [{'site': '/labs/116-evidence-reading/evidence-reading-v1.zip', 'bytes': archive.stat().st_size, 'sha256': sha(archive.read_bytes()), 'members': members}]
for name in ['reading-task-v1.json', 'my-reading-template.md']:
    source = 'labs/116-evidence-reading/' + name
    data = (ROOT / source).read_bytes()
    new(public / name, data)
    assets.append({'site': '/labs/116-evidence-reading/' + name, 'source': source, 'bytes': len(data), 'sha256': sha(data)})
new(public / 'SHA256SUMS.txt', ''.join(a['sha256'] + '  ' + a['site'].split('/')[-1] + '\n' for a in assets))
new(OUT / 'downloads.json', json.dumps(assets, ensure_ascii=False, indent=2) + '\n')
print(json.dumps({'zip_members': len(members) + 1, 'download_files': len(assets), 'formal_content': 250, 'upstream_snapshots_included': False}))
