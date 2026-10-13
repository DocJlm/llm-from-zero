"""Fix HF conversion metadata and historical author commit; no weight downloads."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-connector/model-intake-v1'
MANIFEST=ROOT/'research/manifests/multimodal-connector-model-intake-v1.json'
REPO='llava-hf/llava-1.5-7b-hf'
SMALL=['README.md','config.json','generation_config.json','processor_config.json','preprocessor_config.json',
       'tokenizer_config.json','special_tokens_map.json','added_tokens.json','chat_template.jinja','chat_template.json',
       'tokenizer.json','tokenizer.model','model.safetensors.index.json']


def main():
    assert not MANIFEST.exists()
    spec=importlib.util.spec_from_file_location('acquire',ROOT/'research/acquire-clip-primary-v1.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    raw,metadata_record=helper.fetch(f'https://huggingface.co/api/models/{REPO}?blobs=true',OUT/'model-metadata.json')
    metadata=json.loads(raw);revision=metadata['sha'];assert metadata.get('private') is False and metadata.get('gated') is False
    siblings={s['rfilename']:s for s in metadata['siblings']};records=[]
    for name in SMALL:
        item=siblings[name];assert item['size']<10_000_000
        raw,record=helper.fetch(f'https://huggingface.co/{REPO}/resolve/{revision}/{name}',OUT/'model'/name)
        assert len(raw)==item['size']
        if 'lfs' in item:
            assert hashlib.sha256(raw).hexdigest()==item['lfs']['sha256'];kind='lfs_sha256'
        else:
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==item['blobId'];kind='git_blob_sha1'
        record.update(name=name,upstream_identity=item,identity_verified=kind)
        records.append(record)
    weights=[dict(name=name,bytes=item['size'],sha256=item['lfs']['sha256'],local_downloaded=False,
                  identity_status='remote_LFS_declaration_only') for name,item in siblings.items() if name.endswith('.safetensors')]
    index=json.loads((OUT/'model/model.safetensors.index.json').read_text(encoding='utf-8'))
    assert set(index['weight_map'].values())=={w['name'] for w in weights}
    # A reproducible historical source checkpoint, not an assertion of exact paper training provenance.
    raw,commit_record=helper.fetch('https://api.github.com/repos/haotian-liu/LLaVA/commits?until=2023-10-13T00%3A00%3A00Z&per_page=1',OUT/'author-commit.json')
    selected=json.loads(raw)[0];commit=selected['sha']
    raw,tree_record=helper.fetch(f'https://api.github.com/repos/haotian-liu/LLaVA/git/trees/{commit}?recursive=1',OUT/'author-tree.json')
    tree=json.loads(raw);assert tree.get('truncated') is False
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='metadata_and_selected_small_files_acquired_not_read',
                repository=REPO,revision=revision,model_type='HF conversion of original LLaVA1.5; exact equivalence not inferred',
                metadata=metadata_record,files=records,weights=weights,
                author_commit=commit,author_commit_date=selected['commit']['committer']['date'],author_commit_message=selected['commit']['message'],
                author_selection='last author repository commit before2023-10-13T00:00:00Z; not exact experiment commit claim',
                author_metadata=[commit_record,tree_record],author_tree_entries=len(tree['tree']),
                weights_downloaded=False,tokenizer_or_processor_executed=False,models_executed=False)
    helper.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST),revision=revision,
                         small_files=[dict(name=r['name'],bytes=r['identity']['bytes']) for r in records],
                         weights=weights,author_commit=commit,author_date=result['author_commit_date'],author_message=result['author_commit_message'])))


if __name__=='__main__':main()
