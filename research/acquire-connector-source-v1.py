"""Snapshot selected author and installed HF paths without executing upstream code."""
from datetime import datetime,timezone
import hashlib
import importlib.util
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'.references/multimodal-connector/source-v1'
MANIFEST=ROOT/'research/manifests/multimodal-connector-source-v1.json'
AUTHOR_FILES=['LICENSE','pyproject.toml','llava/constants.py','llava/mm_utils.py','llava/conversation.py',
 'llava/model/multimodal_projector/builder.py','llava/model/multimodal_encoder/builder.py',
 'llava/model/multimodal_encoder/clip_encoder.py','llava/model/llava_arch.py',
 'llava/model/language_model/llava_llama.py','llava/train/train.py',
 'scripts/v1_5/pretrain.sh','scripts/v1_5/finetune.sh','scripts/zero2.json','scripts/zero3.json']
HF_FILES=['models/llava/configuration_llava.py','models/llava/processing_llava.py','models/llava/modeling_llava.py',
 'models/llama/configuration_llama.py','models/llama/modeling_llama.py','models/llama/tokenization_llama_fast.py',
 'processing_utils.py','loss/loss_utils.py']


def main():
    assert not MANIFEST.exists()
    spec=importlib.util.spec_from_file_location('acquire',ROOT/'research/acquire-clip-primary-v1.py')
    helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
    intake_path=ROOT/'research/manifests/multimodal-connector-model-intake-v1.json'
    intake=json.loads(intake_path.read_text(encoding='utf-8'));author_commit=intake['author_commit']
    tree=json.loads((ROOT/'.references/multimodal-connector/model-intake-v1/author-tree.json').read_text(encoding='utf-8'))
    blobs={r['path']:r for r in tree['tree'] if r['type']=='blob'};author=[]
    for name in AUTHOR_FILES:
        entry=blobs[name]
        raw,record=helper.fetch(f'https://raw.githubusercontent.com/haotian-liu/LLaVA/{author_commit}/{name}',OUT/'author'/name)
        sha=hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()
        assert sha==entry['sha'] and len(raw)==entry['size']
        author.append(dict(name=name,request=record,git_blob_sha1=sha,lines=len(raw.decode('utf-8').splitlines()),reading_status='acquired_not_read'))
    release_path=ROOT/'research/manifests/multimodal-alignment-transformers-v1.json'
    release=json.loads(release_path.read_text(encoding='utf-8'));commit=release['commit'];hf=[]
    assert commit=='47b0e478f324b54f177ea7998a0791870fdd0324'
    for name in HF_FILES:
        installed=(ROOT/'.venv-dense/Lib/site-packages/transformers'/name).read_bytes()
        helper.save(OUT/'installed'/name,installed)
        raw,record=helper.fetch(f'https://raw.githubusercontent.com/huggingface/transformers/{commit}/src/transformers/{name}',OUT/'upstream'/name)
        assert raw==installed,name
        hf.append(dict(name=name,installed=helper.identity(OUT/'installed'/name),upstream=record,
                       byte_identical=True,lines=len(raw.decode('utf-8').splitlines()),reading_status='acquired_not_read'))
    result=dict(created_utc=datetime.now(timezone.utc).isoformat(),status='selected_sources_acquired_not_read',
                author_intake=helper.identity(intake_path),author_commit=author_commit,author=author,
                transformers_release_provenance=helper.identity(release_path),transformers_commit=commit,transformers_version='4.57.3',hf=hf,
                upstream_code_executed=False,weights_downloaded=False,tokenizer_or_processor_executed=False,models_executed=False)
    helper.save(MANIFEST,(json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode('utf-8'))
    print(json.dumps(dict(manifest=helper.identity(MANIFEST),author_commit=author_commit,transformers_commit=commit,
                         author=[dict(name=r['name'],lines=r['lines']) for r in author],
                         hf=[dict(name=r['name'],lines=r['lines']) for r in hf])))


if __name__=='__main__':main()
