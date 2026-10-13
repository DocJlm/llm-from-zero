"""Pin adopted CLIP/SigLIP source to installed Transformers 4.57.3."""
import importlib.util
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'.references/multimodal-alignment/transformers-4.57.3-v1'
PACKAGE = ROOT/'.venv-dense/Lib/site-packages/transformers'
MANIFEST = ROOT/'research/manifests/multimodal-alignment-transformers-v1.json'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve source manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT/'research/acquire-clip-primary-v1.py')
    acquire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acquire)
    prior = ROOT/'research/manifests/multimodal-vit-transformers-4.57.3-v1.json'
    release = json.loads(prior.read_text(encoding='utf-8'))
    commit = release['commit']
    assert commit == '47b0e478f324b54f177ea7998a0791870fdd0324'
    files = [f'models/{model}/{stem}_{model}.py' for model in ['clip','siglip']
             for stem in ['configuration','image_processing','tokenization','processing','modeling']]
    files += ['modeling_attn_mask_utils.py','integrations/sdpa_attention.py']
    records = []
    for name in files:
        local = (PACKAGE/name).read_bytes()
        acquire.save(OUT/'installed'/name,local)
        upstream, request = acquire.fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/src/transformers/{name}', OUT/'upstream'/name)
        records.append(dict(name=name,installed=acquire.identity(OUT/'installed'/name),
                            upstream=request,byte_identical=local==upstream,
                            lines=len(local.decode('utf-8').splitlines()),reading_status='acquisition_only'))
    if not all(r['byte_identical'] for r in records):
        raise RuntimeError('installed package differs from adopted release')
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),version='4.57.3',commit=commit,
                release_provenance=acquire.identity(prior),files=records,all_installed_match_upstream=True,
                weights_downloaded=False,upstream_code_executed=False,reading_status='not_read_by_acquisition')
    acquire.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'manifest':acquire.identity(MANIFEST),'files':[{'name':r['name'],'lines':r['lines'],'matches':r['byte_identical']} for r in records]},ensure_ascii=False))


if __name__ == '__main__':
    main()
