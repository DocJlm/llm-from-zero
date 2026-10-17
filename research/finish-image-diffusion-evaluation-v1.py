"""Finish cached evaluation PDFs, preserving the CESU-8-like Poppler failure and raw extraction."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-image-diffusion/evaluation-v1'
MANIFEST=ROOT/'research/manifests/multimodal-image-diffusion-evaluation-v1.json'
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def main():
    m=json.loads(MANIFEST.read_text(encoding='utf-8'));assert not m['completed'] and m['failure']['type']=='UnicodeDecodeError'
    failed=ROOT/'research/image-diffusion-evaluation-acquisition-failure-v1.json';assert not failed.exists()
    failed.write_text(json.dumps({'tool_start':'4f6df4','completion_tool':'4484fd','exit_code':1,'failure':m['failure'],'script':ident(ROOT/'research/acquire-image-diffusion-evaluation-v1.py'),'raw_extraction':ident(OUT/'clean/paper/all.txt'),'diagnosis_tool':'2b471a','diagnosis':'20 UTF-16 surrogate code points in10 valid pairs encoded separately in nominal UTF-8 output; pages3 and5. Preserve raw bytes, combine paired Unicode scalars in a separate reading copy.','downloads_completed':22,'already_rendered':'ttur12pages'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for r in m['files']+m['derived']:
        p=ROOT/r['path'];v=ident(p);assert v['bytes']==r['bytes'] and v['sha256']==r['sha256']
    for name in ['clean','bias']:
        folder=OUT/name/'paper';folder.mkdir(parents=True,exist_ok=True)
        raw=folder/'all.txt'
        if name=='bias':
            assert not raw.exists()
            subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(OUT/(name+'.pdf')),str(raw)],check=True)
        data=raw.read_bytes();decoded=data.decode('utf-8',errors='surrogatepass')
        surrogate_count=sum(0xd800<=ord(c)<=0xdfff for c in decoded)
        if surrogate_count:
            # Strict UTF-16 decoding rejects unpaired surrogates; no character is discarded/replaced.
            scalar_text=decoded.encode('utf-16-le',errors='surrogatepass').decode('utf-16-le',errors='strict')
            assert not any(0xd800<=ord(c)<=0xdfff for c in scalar_text)
            assert len(decoded)-len(scalar_text)==surrogate_count//2
            fixed=folder/'all-unicode-scalars.txt';assert not fixed.exists();fixed.write_bytes(scalar_text.encode('utf-8'))
            m.setdefault('unicode_reading_aids',[]).append({'raw':ident(raw),'reading_copy':ident(fixed),'surrogate_codepoints':surrogate_count,'paired_scalars':surrogate_count//2,'lossy_replacement':False})
        else:scalar_text=decoded
        doc=fitz.open(OUT/(name+'.pdf'));texts=scalar_text.split('\f');assert len(texts)==len(doc)+1 and not texts[-1].strip()
        for i,page in enumerate(doc,1):
            p=folder/f'page-{i:02}.txt';assert not p.exists();p.write_bytes(texts[i-1].encode('utf-8'))
            p=folder/f'page-{i:02}.png';assert not p.exists();page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(p)
        m['derived'] += [ident(p) for p in sorted(folder.iterdir())]
        m['paper_pages'][name]=len(doc)
    code_blobs=0
    for label in ['ttur','clean']:
        tree=json.loads((OUT/label/'tree.json').read_text(encoding='utf-8'));by={x['path']:x for x in tree['tree'] if x['type']=='blob'}
        for p in (OUT/label/'code').rglob('*'):
            if p.is_file():
                b=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==by[p.relative_to(OUT/label/'code').as_posix()]['sha'];code_blobs+=1
    m.update(completed=True,code_blob_hashes_checked=code_blobs,recovery={'date':datetime.now(timezone.utc).isoformat(),'offline':True,'redownloaded':False,'initial_failure_preserved':ident(failed),'script':ident(Path(__file__))})
    MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'source_files':len(m['files']),'source_bytes':sum(r['bytes'] for r in m['files']),'derived':len(m['derived']),'pages':m['paper_pages'],'code_blobs':code_blobs,'paired_unicode_scalars':m['unicode_reading_aids'][0]['paired_scalars'],'initial_failure_preserved':True}))

if __name__=='__main__':main()
