from pathlib import Path
import difflib,hashlib,json,re
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references'/D.name
def norm(t):
    t=re.sub(r'arXiv:\S+\s+\[[^\]]+\]\s+\d+\s+\w+\s+\d{4}','',t)
    return re.sub(r'\s+','',t)
rows=[]
for name,official in [('seed3d1-v1','seed3d1-official'),('seed3d2-v1','seed3d2-official'),('depth-anything3-v1','da3-official-2025')]:
    a=C/'papers'/(name+'.pdf');b=C/'official-copies'/(official+'.pdf');ta=(C/'text'/name/'all.txt').read_bytes().decode('utf8','replace');tb=(C/'official-copies'/(official+'.txt')).read_bytes().decode('utf8','replace')
    aa=norm(ta);bb=norm(tb);r={'arxiv':name,'official':official,'PDF_bytes_equal':a.read_bytes()==b.read_bytes(),'arxiv_sha256':hashlib.sha256(a.read_bytes()).hexdigest(),'official_sha256':hashlib.sha256(b.read_bytes()).hexdigest(),'normalized_text_equal':aa==bb,'normalization':'Remove arXiv identifier/date sidebar, then whitespace. No numbers, wording or formulas intentionally removed.','additional_reading_credit':0}
    if aa!=bb:
        sm=difflib.SequenceMatcher(None,aa,bb,autojunk=False);r['differences']=[{'op':op,'arxiv':aa[max(0,i-60):j+60],'official':bb[max(0,k-60):l+60]} for op,i,j,k,l in sm.get_opcodes() if op!='equal']
    rows.append(r)
with (D/'copy-comparison.json').open('x',encoding='utf8') as f:json.dump({'rows':rows,'scope':'Text identity check only; not claiming PDF visual or embedded-media byte identity.'},f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps(rows,ensure_ascii=False))
