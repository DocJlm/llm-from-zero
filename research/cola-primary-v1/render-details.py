"""Render factual PDF detail regions; no automatic reading credit."""
import os as _book_tool_os
from pathlib import Path
import hashlib
import json
import subprocess

R = Path(__file__).resolve().parents[2]
D = Path(__file__).resolve().parent
C = R / '.references/cola-primary-v1/details'
C.mkdir(exist_ok=False)
exe = (_book_tool_os.environ.get('LLM_BOOK_PDFTOPPM') or _book_tool_os.path.expanduser('~').replace('\\', '/') + '/.cache/codex-runtimes/codex-primary-runtime/dependencies/native/poppler/Library/bin/pdftoppm.exe')
regions = [
    ('fig1-vae', 6, 470, 510, 720, 1250),
    ('fig1-joint', 6, 1190, 510, 1880, 1250),
    ('fig1-inference', 6, 3070, 510, 630, 1250),
    ('fig4-scratch16', 13, 470, 500, 1040, 1030),
    ('fig4-scratch128', 13, 1530, 500, 1040, 1030),
    ('fig4-joint16', 13, 2590, 500, 1110, 1030),
]
rows = []
for name, page, x, y, w, h in regions:
    args = [exe, '-f', str(page), '-l', str(page), '-singlefile', '-scale-to', '5400',
            '-x', str(x), '-y', str(y), '-W', str(w), '-H', str(h), '-png',
            str(R / '.references/stable-diffcoder-primary-v1/papers/cola-v1.pdf'), str(C / name)]
    result = subprocess.run(args, capture_output=True)
    (D / f'{name}-render.log').write_bytes(result.stdout + result.stderr)
    assert result.returncode == 0
    path = C / f'{name}.png'
    b = path.read_bytes()
    rows.append({'path': path.relative_to(R).as_posix(), 'bytes': len(b),
                 'sha256': hashlib.sha256(b).hexdigest(), 'page': page,
                 'scale_to': 5400, 'crop_xywh': [x,y,w,h], 'read_at_creation': False})
(D / 'detail-preparation.json').write_text(json.dumps({'files': rows}, indent=2) + '\n', encoding='utf-8', newline='\n')
print('Rendered six PDF regions; no automatic reading credit.')
