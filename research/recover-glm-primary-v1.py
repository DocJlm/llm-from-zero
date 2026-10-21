"""Recover already acquired bytes after localized pdfinfo stdout decoding failed."""
import os as _book_tool_os
from pathlib import Path
import hashlib,json,shutil,subprocess
R=Path(__file__).resolve().parents[1];C=R/'.references/glm-primary-intake-v1';O=R/'research/glm-primary-intake-v1'
(O/'acquire-glm-primary-failed-v1.py').write_bytes((R/'research/acquire-glm-primary-v1.py').read_bytes())
(O/'acquisition-failure-v1.json').write_bytes((json.dumps({'command':'.venv-resolution/Scripts/python.exe -X utf8 research/acquire-glm-primary-v1.py','exit_code':1,
 'cause':'pdfinfo text-mode stdout UTF-8 decoding failed at byte 0xd6, then info.stdout was None; downloaded files and page text already existed',
 'reading_credit_added':0,'recovery':'retain acquired bytes; store pdfinfo raw bytes; original status/redirect metadata was not persisted, so it is not invented'},indent=2)+'\n').encode('utf-8'))
tasks=[('glm2021-v2/paper.pdf','https://arxiv.org/pdf/2103.10360v2'),('glm2021-head.json','https://api.github.com/repos/THUDM/GLM/commits/HEAD'),
       ('glm5-head.json','https://api.github.com/repos/zai-org/GLM-5/commits/HEAD'),('glm5-author-models.json','https://huggingface.co/api/models?author=zai-org&search=GLM-5&limit=100')]
for repo,name,directory in [('THUDM/GLM','glm2021-head.json','glm2021'),('zai-org/GLM-5','glm5-head.json','glm5')]:
    revision=json.loads((C/name).read_bytes())['sha'];tasks.append((directory+'/README.md',f'https://raw.githubusercontent.com/{repo}/{revision}/README.md'))
def identity(p):
    b=p.read_bytes();return {'path':p.relative_to(R).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
records=[dict(identity(C/name),url=url,reading_state='acquired_not_read',http_metadata='not persisted before finalization failure; requested URL retained') for name,url in tasks]
pdf=C/'glm2021-v2/paper.pdf';info=subprocess.run([shutil.which('pdfinfo'),str(pdf)],capture_output=True)
assert info.returncode==0
pdf.with_name('pdfinfo-raw.bin').write_bytes(info.stdout)
pdf.with_name('pdfinfo.txt').write_bytes(info.stdout.decode('utf-8',errors='backslashreplace').encode('utf-8'))
pages=[dict(identity(p),page=int(p.stem[-2:]),reading_state='not_read') for p in sorted(pdf.parent.glob('page-*.txt'))]
render=subprocess.run([(_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.EXE'),'-r','120','-png',str(pdf),str(pdf.parent/'page')],capture_output=True)
(pdf.parent/'render-stderr.txt').write_bytes(render.stderr);assert render.returncode==0
for page in pages:page['image']=dict(identity(R/page['path'].replace('.txt','.png')),actually_viewed=False)
report={'date':'2026-10-21','parent_commit':'aaf7b9d74ce5ea78f0a1b088b8edf2ff8ff3afc6','sources':records,'paper_version':'2103.10360v2, 2022-03-17 revision of 2021 work',
        'pages':pages,'render_exit_code':render.returncode,'render_stderr':render.stderr.decode('utf-8',errors='backslashreplace'),
        'models_downloaded':0,'upstream_code_executed':False,'recovery_record':'research/glm-primary-intake-v1/acquisition-failure-v1.json'}
(R/'research/manifests/glm-primary-intake-v1.json').write_bytes((json.dumps(report,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
print(json.dumps({'sources':len(records),'paper_pages':len(pages),'render_exit':render.returncode,'render_stderr':report['render_stderr'],'pdf':identity(pdf)},ensure_ascii=False))
