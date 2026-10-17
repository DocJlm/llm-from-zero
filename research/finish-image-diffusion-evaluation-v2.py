"""Offline recovery: combine only adjacent valid surrogate pairs, visibly escape unmatched units."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,subprocess
import fitz

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-image-diffusion/evaluation-v1'
MANIFEST=ROOT/'research/manifests/multimodal-image-diffusion-evaluation-v1.json'
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def reading_copy(text):
    result=[];paired=0;unmatched=[];i=0
    while i<len(text):
        code=ord(text[i])
        if 0xd800<=code<=0xdbff and i+1<len(text) and 0xdc00<=ord(text[i+1])<=0xdfff:
            result.append(chr(0x10000+((code-0xd800)<<10)+(ord(text[i+1])-0xdc00)));paired+=1;i+=2
        elif 0xd800<=code<=0xdfff:
            result.append(f'[PDF-U+{code:04X}]');unmatched.append({'offset':i,'code_unit':f'U+{code:04X}'});i+=1
        else:result.append(text[i]);i+=1
    return ''.join(result),paired,unmatched

def main():
    m=json.loads(MANIFEST.read_text(encoding='utf-8'));assert not m['completed']
    first=ROOT/'research/image-diffusion-evaluation-acquisition-failure-v1.json';assert first.exists()
    second=ROOT/'research/image-diffusion-evaluation-unicode-recovery-failure-v1.json';assert not second.exists()
    second.write_text(json.dumps({'tool':'e8258a','exit_code':1,'script':ident(ROOT/'research/finish-image-diffusion-evaluation-v1.py'),'failure':'Strict UTF-16 decoding rejected a surrogate pair separated by an inserted dollar sign in Poppler layout text.','diagnosis_tool':'5c2310','correction_to_initial_diagnosis':'20 surrogate units comprise9 adjacent valid pairs plus two unmatched units separated by $. Initial10-valid-pairs diagnosis was too broad.','resolution':'Do not infer/reorder glyphs. Combine only9 adjacent pairs; keep2 unmatched units as visible PDF-U+ markers; verify figure labels in original page image.'},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    for r in m['files']+m['derived']:
        v=ident(ROOT/r['path']);assert v['bytes']==r['bytes'] and v['sha256']==r['sha256']
    for name in ['clean','bias']:
        folder=OUT/name/'paper';folder.mkdir(parents=True,exist_ok=True);raw=folder/'all.txt'
        if name=='bias':
            assert not raw.exists();subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(OUT/(name+'.pdf')),str(raw)],check=True)
        decoded=raw.read_bytes().decode('utf-8',errors='surrogatepass');text,paired,unmatched=reading_copy(decoded)
        if paired or unmatched:
            copy=folder/'all-readable-unicode.txt';assert not copy.exists();copy.write_bytes(text.encode('utf-8'))
            m.setdefault('unicode_reading_aids',[]).append({'raw':ident(raw),'reading_copy':ident(copy),'adjacent_pairs_combined':paired,'unmatched_units_visibly_escaped':unmatched,'characters_silently_dropped':0,'requires_original_page_visual_check':[3,5]})
        doc=fitz.open(OUT/(name+'.pdf'));texts=text.split('\f');assert len(texts)==len(doc)+1 and not texts[-1].strip()
        for i,page in enumerate(doc,1):
            p=folder/f'page-{i:02}.txt';assert not p.exists();p.write_bytes(texts[i-1].encode('utf-8'))
            p=folder/f'page-{i:02}.png';assert not p.exists();page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(p)
        m['derived'] += [ident(p) for p in sorted(folder.iterdir())];m['paper_pages'][name]=len(doc)
    checked=0
    for label in ['ttur','clean']:
        tree=json.loads((OUT/label/'tree.json').read_text(encoding='utf-8'));by={x['path']:x for x in tree['tree'] if x['type']=='blob'}
        for p in (OUT/label/'code').rglob('*'):
            if p.is_file():
                b=p.read_bytes();assert hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()==by[p.relative_to(OUT/label/'code').as_posix()]['sha'];checked+=1
    m.update(completed=True,code_blob_hashes_checked=checked,recovery={'date':datetime.now(timezone.utc).isoformat(),'offline':True,'redownloaded':False,'failures_preserved':[ident(first),ident(second)],'script':ident(Path(__file__))})
    MANIFEST.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'source_files':len(m['files']),'source_bytes':sum(r['bytes'] for r in m['files']),'derived_files':len(m['derived']),'pages':m['paper_pages'],'code_blobs':checked,'combined_pairs':9,'visible_unmatched_markers':2,'both_failures_preserved':True}))

if __name__=='__main__':main()
