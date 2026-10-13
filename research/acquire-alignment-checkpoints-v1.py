"""Pin two public encoder repositories; acquire small metadata, never weights."""
import importlib.util
import json
from pathlib import Path
from datetime import datetime, timezone

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT/'.references/multimodal-alignment/checkpoints-v1'
MANIFEST = ROOT/'research/manifests/multimodal-alignment-checkpoints-v1.json'


def main():
    if MANIFEST.exists():
        raise RuntimeError('preserve existing manifest')
    spec = importlib.util.spec_from_file_location('acquire', ROOT/'research/acquire-clip-primary-v1.py')
    acquire = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(acquire)
    models = []
    names = ['README.md', 'config.json', 'preprocessor_config.json', 'tokenizer_config.json', 'special_tokens_map.json']
    for key, repo in [('clip', 'openai/clip-vit-base-patch32'), ('siglip', 'google/siglip-base-patch16-224')]:
        raw, metadata = acquire.fetch(f'https://huggingface.co/api/models/{repo}?blobs=true', OUT/key/'model-info.json')
        info = json.loads(raw)
        revision = info['sha']
        by_name = {f['rfilename']:f for f in info['siblings']}
        records = []
        for name in names:
            if name not in by_name:
                continue
            if by_name[name].get('size',0)>2_000_000:
                raise RuntimeError('metadata exceeds size limit')
            _, record = acquire.fetch(f'https://huggingface.co/{repo}/resolve/{revision}/{name}', OUT/key/name)
            records.append(record)
        weight_entries = [v for n,v in by_name.items() if n.endswith(('.safetensors','.bin','.h5','.msgpack','.npz'))]
        tokenizer_entries = [v for n,v in by_name.items() if any(w in n for w in ['tokenizer','vocab','merges','spiece','special_tokens'])]
        models.append(dict(key=key,repository=repo,revision=revision,metadata=metadata,files=records,
                           repository_file_names=list(by_name),remote_weight_metadata=weight_entries,
                           remote_tokenizer_metadata=tokenizer_entries,card_metadata=info.get('cardData'),
                           weight_downloaded=False,tokenizer_assets_downloaded=False,code_executed=False))
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='metadata_acquired_not_read',models=models,
                scope='model metadata only; no weights, no tokenizer vocabulary assets, no models executed')
    acquire.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(json.dumps({'manifest':acquire.identity(MANIFEST),'models':[{'repository':m['repository'],'revision':m['revision'],'files':m['repository_file_names'],'weight_metadata':m['remote_weight_metadata']} for m in models]},ensure_ascii=False))


if __name__ == '__main__':
    main()
