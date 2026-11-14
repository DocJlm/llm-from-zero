"""Inspect all catalogued production HTML for the paired KaTeX representations."""
from hashlib import sha256
from pathlib import Path
import json
import re

HERE=Path(__file__).resolve().parent
ROOT=HERE.parents[1]
DIST=ROOT/'docs/.vitepress/dist/zh-cn'
catalog=json.loads((ROOT/'docs/.vitepress/theme/data/catalog.json').read_bytes())
report=[]
for page in catalog:
    path=DIST/(page['slug']+'.html')
    raw=path.read_bytes()
    source=raw.decode('utf8')
    parts=source.partition('<main')
    assert parts[1],path
    main=parts[2].partition('</main>')[0]
    counts = [len(re.findall(expr,main)) for expr in
              [r'<span class="katex-mathml">',r'<math\b',r'<span class="katex-html" aria-hidden="true">',
               r'<annotation encoding="application/x-tex">']]
    assert len(set(counts))==1, (page['slug'],counts)
    assert not re.search(r'<[^>]*\bclass="[^"]*\bkatex-error\b',main), page['slug']
    leaked=bool(re.search(r'<span[^>]+\bv-html=',main))
    assert not leaked, page['slug']
    display=len(re.findall(r'<span class="katex-display[^"]*"',main))
    accessible=len(re.findall(r'<span class="katex-display[^"]*"[^>]*tabindex="0"[^>]*role="group"[^>]*aria-label="公式，较宽时可左右滚动"',main))
    assert display==accessible,(page['slug'],display,accessible)
    report.append(dict(slug=page['slug'],formulas=counts[0],display=display,html_sha256=sha256(raw).hexdigest()))
result=dict(pages=len(report),pages_with_math=sum(p['formulas']>0 for p in report),formulas=sum(p['formulas'] for p in report),
            display_formulas=sum(p['display'] for p in report),files=report)
(HERE/'production-math.json').write_bytes((json.dumps(result,indent=2,ensure_ascii=False)+'\n').encode())
print({k:v for k,v in result.items() if k!='files'})
