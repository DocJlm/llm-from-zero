from pathlib import Path
import json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m1-primary-v1'
s=(R/'research/minimax01-primary-v1/extract-render.py').read_text(encoding='utf8').replace('minimax01-primary-v1','minimax-m1-primary-v1')
s=s.replace("bin_dir=Path(shutil.which('pdftoppm')).parent;extract=Path(shutil.which('pdftotext'))","bin_dir=Path((__import__('os').environ.get('LLM_BOOK_POPPLER_BIN') or __import__('os').path.expanduser('~').replace('\\\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin'));extract=Path(r'C:/Program Files/Git/mingw64/bin/pdftotext.exe')")
assert not (D/'extract-render.py').exists();(D/'extract-render.py').write_text(s,encoding='utf8')
revs={name:json.loads((C/name).read_bytes())['sha'] for name in ['github-head.json','hf-40k-meta.json','hf-80k-meta.json']}
mf=R/'research/manifests/minimax-m1-primary-v1.json';m=json.loads(mf.read_bytes());m['fixed_revisions']={'github':revs['github-head.json'],'hf_40k':revs['hf-40k-meta.json'],'hf_80k':revs['hf-80k-meta.json']};mf.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(revs))
