"""Pin public papers/source text for reading; never fetch weights or datasets."""
from pathlib import Path
from datetime import datetime, timezone
from urllib.request import Request, urlopen
import hashlib
import json
import subprocess
import fitz

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / '.references/multimodal-latent-image/implementation-v1'
MANIFEST = ROOT / 'research/manifests/multimodal-latent-image-implementation-v1.json'
assert not OUT.exists() and not MANIFEST.exists()
OUT.mkdir(parents=True)
m = dict(started_at=datetime.now(timezone.utc).isoformat(), complete=False,
         scope='Fixed primary PDF and selected source/config/license text; acquisition is not reading',
         files=[], derived=[], repositories=[], failures=[], page_counts={},
         weights_downloaded=False, datasets_downloaded=False, source_executed=False)


def ident(p):
    b = p.read_bytes()
    return dict(path=p.relative_to(ROOT).as_posix(), bytes=len(b), sha256=hashlib.sha256(b).hexdigest())


def save():
    MANIFEST.write_bytes((json.dumps(m, ensure_ascii=False, indent=2)+'\n').encode('utf-8'))


def fetch(rel, url, tree_row=None):
    try:
        with urlopen(Request(url, headers={'User-Agent':'llm-from-zero-reading/1.0'}), timeout=60) as response:
            data=response.read(50000001); final=response.url; mime=response.headers.get('Content-Type')
        assert len(data)<=50000000
        if tree_row:
            git_hash=hashlib.sha1(b'blob '+str(len(data)).encode()+b'\0'+data).hexdigest()
            assert git_hash==tree_row['sha'], rel
        p=OUT/rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data)
        row=dict(**ident(p), url=url, final_url=final, mime=mime, reading_state='acquired_not_read')
        if tree_row: row['git_blob_sha1']=tree_row['sha']
        m['files'].append(row); save()
        return p
    except Exception as exc:
        m['failures'].append(dict(path=rel,url=url,error=repr(exc)));save();raise


fetch('lpips-project.html','https://richzhang.github.io/PerceptualSimilarity/')
fetch('lpips-arxiv-abs.html','https://arxiv.org/abs/1801.03924v2')
p=fetch('lpips-arxiv1801.03924v2.pdf','https://arxiv.org/pdf/1801.03924v2')
assert p.read_bytes().startswith(b'%PDF-')
doc=fitz.open(p); folder=OUT/p.stem; folder.mkdir()
subprocess.run(['pdftotext','-enc','UTF-8','-layout',str(p),str(folder/'all.txt')],check=True)
pages=(folder/'all.txt').read_text(encoding='utf-8').split('\f')
assert len(pages)==len(doc)+1 and not pages[-1].strip()
for i,page in enumerate(doc,1):
    (folder/f'page-{i:02}.txt').write_bytes(pages[i-1].encode('utf-8'))
    page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False).save(folder/f'page-{i:02}.png')
m['page_counts'][p.stem]=len(doc);m['derived'] += [ident(f) for f in sorted(folder.iterdir())];save()
print(json.dumps(dict(pdf_pages=len(doc),reading_claim=False)),flush=True)

repos=[
 ('ldm','CompVis/latent-diffusion','a506df5756472e2ebaf9078affdde2c4f1502cd4',[
 'LICENSE','README.md','environment.yaml','setup.py','main.py','ldm/util.py',
 'ldm/models/autoencoder.py','ldm/models/diffusion/ddpm.py','ldm/models/diffusion/ddim.py',
 'ldm/modules/attention.py','ldm/modules/distributions/distributions.py',
 'ldm/modules/encoders/modules.py','ldm/modules/losses/__init__.py','ldm/modules/losses/contperceptual.py','ldm/modules/losses/vqperceptual.py',
 'ldm/modules/diffusionmodules/model.py','ldm/modules/diffusionmodules/openaimodel.py','ldm/modules/diffusionmodules/util.py',
 'configs/autoencoder/autoencoder_kl_32x32x4.yaml','configs/latent-diffusion/lsun_churches-ldm-kl-8.yaml',
 'configs/latent-diffusion/cin256-v2.yaml','configs/latent-diffusion/txt2img-1p4B-eval.yaml']),
 ('taming','CompVis/taming-transformers','3ba01b241669f5ade541ce990f7650a3b8f65318',[
 'License.txt','taming/models/vqgan.py','taming/modules/losses/lpips.py','taming/modules/losses/vqperceptual.py',
 'taming/modules/vqvae/quantize.py','taming/modules/discriminator/model.py','taming/util.py']),
 ('lpips','richzhang/PerceptualSimilarity','082bb24f84c091ea94de2867d34c4544f68e0963',[
 'LICENSE','README.md','lpips/__init__.py','lpips/lpips.py','lpips/pretrained_networks.py'])]
for alias,repo,sha,paths in repos:
    metadata={}
    for name,endpoint in [('commit',f'repos/{repo}/commits/{sha}'),('tree',f'repos/{repo}/git/trees/{sha}?recursive=1')]:
        b=subprocess.check_output(['gh','api',endpoint]);obj=json.loads(b);metadata[name]=obj
        p=OUT/alias/f'{name}.json';p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b)
        m['files'].append(dict(**ident(p),url='https://api.github.com/'+endpoint,reading_state='metadata_only'))
    assert metadata['commit']['sha']==sha and not metadata['tree']['truncated']
    tree={r['path']:r for r in metadata['tree']['tree'] if r['type']=='blob'}
    for path in paths:
        assert path in tree, path
        fetch(alias+'/'+path,f'https://raw.githubusercontent.com/{repo}/{sha}/{path}',tree[path])
    m['repositories'].append(dict(repository=repo,sha=sha,commit_date=metadata['commit']['commit']['committer']['date'],selected_paths=paths,whole_repository_read=False))
    save();print(json.dumps(dict(repository=repo,sha=sha,files=len(paths),reading_claim=False)),flush=True)
m['complete']=True;m['finished_at']=datetime.now(timezone.utc).isoformat();save()
print(json.dumps(dict(complete=True,files=len(m['files']),pages=m['page_counts'],reading_claim=False)))
