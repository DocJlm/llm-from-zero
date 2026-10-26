"""Extract fixed report tables with Xpdf table mode; keep original layout evidence."""
from pathlib import Path
import hashlib,json,re,subprocess
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
pdf=C/'papers/seedance2-v1.pdf';out=C/'text/seedance2-v1/all-table-mode.txt'
assert not out.exists()
subprocess.run(['C:/Program Files/Git/mingw64/bin/pdftotext.exe','-table','-enc','UTF-8',str(pdf),str(out)],check=True)
text=out.read_text('utf8');tables={};current=None
cell=r'(?:\d+\.\d+%?|–|−|-|✓|✗)'
pattern=re.compile(r'^(.+?)\s{2,}('+cell+r'(?:\s+'+cell+r')*)$')
for page,part in enumerate(text.split('\f'),1):
    for line in part.splitlines():
        caption=re.match(r'^\s*Table (\d+)\s+(.*)',line)
        if caption and caption[1] not in tables:
            current=caption[1];tables[current]={'page':page,'caption_first_line':caption[2],'rows':[]}
        m=pattern.fullmatch(line.strip())
        if current and m:
            values=m[2].split()
            if len(values)>=4:tables[current]['rows'].append({'label':m[1].strip(),'values':values})
result={'source':'https://arxiv.org/pdf/2604.14148v1','source_sha256':hashlib.sha256(pdf.read_bytes()).hexdigest(),
 'method':'Xpdf 4.00 -table; rows parsed from whole numeric or support-token suffixes; original pages manually inspected separately',
 'table_mode_text_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),'tables':tables}
with (D/'tables-extracted-v1.json').open('x',encoding='utf8',newline='\n') as f:json.dump(result,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({n:{'page':t['page'],'rows':len(t['rows']),'widths':sorted({len(r['values']) for r in t['rows']})} for n,t in tables.items()}))
