"""Extract fixed report tables with Xpdf table mode; keep original layout evidence."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
pdf=C/'papers/seedance2-v1.pdf';out=C/'text/seedance2-v1/all-table-mode.txt'
assert out.exists(), 'Reuse the preserved table-mode extraction from v1.'
text=out.read_text('utf8');tables={};current=None
cell=r'(?:\d+\.\d+%?|–|−|-|✓|✗)'
pattern=re.compile(r'^(.+?)\s{2,}('+cell+r'(?:\s+'+cell+r')*)$')
for page,part in enumerate(text.split('\f'),1):
    for line in part.splitlines():
        caption=re.match(r'^\s*Table\s+(\d+)\s+((?:T2V|I2V|Fine-grained|Reference-to-video|R2V)\b.*)',line)
        if caption and caption[1] not in tables:
            current=caption[1];tables[current]={'page':page,'caption_first_line':caption[2],'rows':[]}
        m=pattern.fullmatch(line.strip())
        if current and m:
            values=m[2].split()
            if len(values)>=4:tables[current]['rows'].append({'label':m[1].strip(),'values':values})
result={'source':'https://arxiv.org/pdf/2604.14148v1','source_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
 'method':'Xpdf 4.00 -table; rows parsed from whole numeric or support-token suffixes; original pages manually inspected separately',
 'table_mode_text_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'tables':tables}
assert set(tables)=={str(i) for i in range(1,29)}
counts=[6,18,30,30,30,17,17,17,6,12,6,6,6,6,6,6,6,6,6,6,6,6,6,4,20,7,7,7]
widths=[6,6,6,6,6,6,6,6,6,6,6,9,9,12,9,12,9,6,12,18,12,15,9,5,4,8,5,7]
pages=[7,7,9,10,11,11,12,13,13,14,14,15,15,16,16,16,17,17,18,18,18,19,19,19,20,21,21,22]
for i,(count,width,page) in enumerate(zip(counts,widths,pages),1):
    t=tables[str(i)];assert t['page']==page and len(t['rows'])==count and all(len(r['values'])==width for r in t['rows']),i
with (D/'tables-extracted-v3.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({n:{'page':t['page'],'rows':len(t['rows']),'widths':sorted({len(r['values']) for r in t['rows']})} for n,t in tables.items()}))
