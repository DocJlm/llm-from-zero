"""Compare page text of the two cached releases; this does not certify reading."""
from pathlib import Path
import difflib,json
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent
C=R/'.references/seed-code-primary-v1/extracted'
rows=[];diffs=[]
for n in range(1,47):
    a=(C/'seed-coder-repo'/f'page-{n:03}.txt').read_text('utf8')
    b=(C/'seed-coder-v2'/f'page-{n:03}.txt').read_text('utf8')
    same=a==b
    rows.append({'page':n,'text_equal':same})
    if not same:diffs.extend(difflib.unified_diff(a.splitlines(True),b.splitlines(True),fromfile=f'repo/page{n}',tofile=f'arxiv-v2/page{n}'))
(D/'coder-version-diff.txt').write_text(''.join(diffs),encoding='utf8',newline='\n')
(D/'coder-version-comparison.json').write_text(json.dumps({'pages':rows,'equal_pages':sum(x['text_equal'] for x in rows),'additional_reading_credit':0},indent=2)+'\n',encoding='utf8',newline='\n')
print(json.dumps(rows))
