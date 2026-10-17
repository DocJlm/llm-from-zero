"""Snapshot the formal DDPM paper, supplement and selected author code; no execution."""
from pathlib import Path
from datetime import datetime, timezone
import hashlib
import json
import subprocess
import urllib.request
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-image-diffusion/ddpm-v1'
REV = '1e0dceb3b3495bbe19116a5e1b3596cd0706c543'
BASE = 'https://papers.nips.cc/paper_files/paper/2020/file/4c5bcfec8584af0d967f1ab10179ca4b-'
CODE = ['README.md', 'requirements.txt', 'diffusion_tf/diffusion_utils.py',
        'diffusion_tf/diffusion_utils_2.py', 'diffusion_tf/models/unet.py', 'diffusion_tf/nn.py',
        'diffusion_tf/utils.py', 'scripts/run_cifar.py', 'diffusion_tf/tpu_utils/datasets.py',
        'diffusion_tf/tpu_utils/tpu_utils.py']

def main():
    assert not OUT.exists(), 'Preserve prior snapshot'
    OUT.mkdir(parents=True)
    manifest = {'acquired_at': datetime.now(timezone.utc).isoformat(),
                'scope': 'Acquisition and PDF extraction/rendering only, not reading or model execution',
                'repository': 'hojonathanho/diffusion', 'commit': REV,
                'weights_or_datasets_requested': False, 'files': [], 'derived': []}
    items = [('paper.pdf', BASE+'Paper.pdf', 40000000), ('supplement.pdf', BASE+'Supplemental.pdf', 80000000),
             ('author-project.html', 'https://hojonathanho.github.io/diffusion/', 200000),
             ('publication.html', 'https://papers.nips.cc/paper_files/paper/2020/hash/4c5bcfec8584af0d967f1ab10179ca4b-Abstract.html', 200000),
             ('commit.json', 'https://api.github.com/repos/hojonathanho/diffusion/commits/'+REV, 1000000),
             ('tree.json', 'https://api.github.com/repos/hojonathanho/diffusion/git/trees/'+REV+'?recursive=1', 1000000)]
    items += [('code/'+p, 'https://raw.githubusercontent.com/hojonathanho/diffusion/'+REV+'/'+p, 1000000) for p in CODE]
    for name,url,limit in items:
        p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
        req=urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-source-audit/1.0'})
        with urllib.request.urlopen(req,timeout=45) as response:
            data=response.read(limit+1); effective=response.url
        assert len(data)<=limit, name
        p.write_bytes(data)
        manifest['files'].append({'path':p.relative_to(ROOT).as_posix(),'url':url,'effective_url':effective,
                                  'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'reading_state':'not_read'})
        print(json.dumps({'acquired':name,'bytes':len(data)}),flush=True)
    tree=json.loads((OUT/'tree.json').read_text(encoding='utf-8'))
    assert not tree.get('truncated')
    manifest['root_license_files']=[x['path'] for x in tree['tree'] if '/' not in x['path'] and 'license' in x['path'].lower()]
    for stem in ['paper','supplement']:
        folder=OUT/stem;folder.mkdir()
        subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(OUT/(stem+'.pdf')),str(folder/'all.txt')],check=True)
        doc=fitz.open(OUT/(stem+'.pdf'))
        page_text=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
        assert len(page_text)==len(doc)+1 and not page_text[-1].strip()
        for i,page in enumerate(doc,1):
            (folder/f'page-{i:02}.txt').write_text(page_text[i-1],encoding='utf-8')
            page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
        for p in sorted(folder.iterdir()):
            b=p.read_bytes();manifest['derived'].append({'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()})
        manifest[stem+'_pages']=len(doc)
        print(json.dumps({'rendered':stem,'pages':len(doc)}),flush=True)
    target=ROOT/'research/manifests/multimodal-image-diffusion-ddpm-v1.json'
    with target.open('x',encoding='utf-8') as f:json.dump(manifest,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'source_files':len(manifest['files']),'source_bytes':sum(x['bytes'] for x in manifest['files']),
                      'derived_files':len(manifest['derived']),'root_license_files':manifest['root_license_files']}))

if __name__=='__main__': main()
