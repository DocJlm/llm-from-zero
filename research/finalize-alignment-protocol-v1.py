"""Record manually read ranges; verify existing evidence without rerunning models."""
from pathlib import Path
from datetime import datetime, timezone
import ast
import hashlib
import json
import re
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
LAB = ROOT/'labs/99-image-text-alignment'


def read(path):
    return json.loads(path.read_text(encoding='utf-8'))


def identity(path):
    raw=path.read_bytes()
    return dict(path=path.relative_to(ROOT).as_posix(), bytes=len(raw), sha256=hashlib.sha256(raw).hexdigest())


def verify(record, base=ROOT):
    actual=identity(base/record['path'])
    assert (actual['bytes'],actual['sha256']) == (record['bytes'],record['sha256']),record['path']
    return actual


def save(path, obj):
    raw=(json.dumps(obj,ensure_ascii=False,allow_nan=False,indent=2)+'\n').encode()
    if path.exists():
        assert path.read_bytes()==raw, 'preserve existing different record: '+str(path)
    else:
        with path.open('xb') as stream:stream.write(raw)


def main():
    checkpoints=read(ROOT/'research/manifests/multimodal-alignment-checkpoints-v1.json')
    assets=read(ROOT/'research/manifests/multimodal-alignment-token-assets-v1.json')
    portable={}
    metadata_read=[]
    observations={
        'clip':{
            'README.md':'Historic model card adapted from OpenAI; English/research scope; linked images not inspected.',
            'config.json':'Text eos=2 activates compatibility pooling; vision width768/text512/projection512, QuickGELU.',
            'preprocessor_config.json':'Legacy integer size224 becomes shortest edge; center crop; CLIP mean/std.',
            'tokenizer_config.json':'Maximum77 and SOT/EOT contract; padding token equals EOT.',
            'special_tokens_map.json':'BOS distinct, EOS/UNK/PAD share EOT string; this is not config eos=2.'},
        'siglip':{
            'README.md':'HF-authored card says no author card; resource claim cannot be bound to released40B-seen model without evidence.',
            'config.json':'Sparse text/vision configs rely on fixed-version defaults; projection width768.',
            'preprocessor_config.json':'Direct224 square resize, rescale1/255, mean/std0.5, no crop field.',
            'tokenizer_config.json':'Lowercase, max64, model_input_names only input_ids; EOS/PAD id1.',
            'special_tokens_map.json':'EOS/PAD </s>, UNK <unk>; actual tokens override assumptions from generic config.'}}
    for model in checkpoints['models']:
        key=model['key']
        files=[]
        for record in model['files']:
            item=verify(record['identity'])
            name=Path(item['path']).name
            files.append(dict(name=name,bytes=item['bytes'],sha256=item['sha256'],identity_scope='local_metadata_bytes_verified'))
            metadata_read.append(dict(model=key,source=item,full_text_read=True,
                                      lines=len((ROOT/item['path']).read_text(encoding='utf-8').splitlines()),
                                      tool='82cc3e' if key=='clip' else '67b8b4',observation=observations[key][name]))
        for asset in assets['assets']:
            if asset['model']==key:
                item=verify(asset['request']['identity'])
                files.append(dict(name=asset['name'],bytes=item['bytes'],sha256=item['sha256'],identity_scope='local_asset_bytes_verified_not_tokenizer_execution'))
        name='pytorch_model.bin' if key=='clip' else 'model.safetensors'
        weight=next(v for v in model['remote_weight_metadata'] if v['rfilename']==name)
        files.append(dict(name=name,bytes=weight['size'],sha256=weight['lfs']['sha256'],identity_scope='remote_LFS_declaration_not_downloaded'))
        portable[key]=dict(repository=model['repository'],revision=model['revision'],files=files)
    save(LAB/'real-model-spec.json',dict(schema_version=1,models=portable,
                                       scope='fixed download whitelist; weights are declarations, not measured local files',
                                       sources=['research/manifests/multimodal-alignment-checkpoints-v1.json','research/manifests/multimodal-alignment-token-assets-v1.json']))

    # These ranges/observations were recorded after the actual readings, not inferred by a scan.
    ranges={
      'models/clip/configuration_clip.py':([[1,411]],['f3f4a4','2e70d8'],'768 vision/512 text and projection; legacy EOS config retained; truncated250-323 re-read.'),
      'models/siglip/configuration_siglip.py':([[1,257]],['f3f4a4'],'Sparse checkpoint defaults require reading class; generic bos/eos IDs exceed vocab but pooling does not use them.'),
      'models/clip/processing_clip.py':([[1,73]],['2e70d8'],'Thin ProcessorMixin; AutoTokenizer selection must be pinned to slow/fast explicitly.'),
      'models/siglip/processing_siglip.py':([[1,44]],['2e70d8'],'Processor wrappers do not define text pooling; tokenizer input fields matter.'),
      'models/clip/image_processing_clip.py':([[1,351]],['c4cb80'],'Shortest-edge resize then center crop; CHW and RGB order explicit.'),
      'models/siglip/image_processing_siglip.py':([[1,245]],['5c5256'],'Direct square resize; RGB doc default differs from None argument default.'),
      'models/clip/tokenization_clip.py':([[1,519]],['17de7e','7b099c'],'ftfy-vs-fallback branch; byte BPE; special-token pair-builder code differs from informal doc phrasing.'),
      'models/siglip/tokenization_siglip.py':([[1,380]],['4d10a2','81b3b3'],'SentencePiece normalizer dummy prefix disabled; ASCII punctuation canonicalization; append EOS.'),
      'models/clip/modeling_clip.py':([[1,1025]],['3ed3e0','232983','8b2e97'],'Causal text/EOS argmax compatibility; CLS post-LN then projection; get_features raw; no forward clamp.'),
      'models/siglip/modeling_siglip.py':([[1,996]],['6618df','8012b3','6d8ba2'],'Bidirectional text/last-position head; probe pooling uses MHA; forward norm and learned bias; diagonal-only loss.'),
      'modeling_attn_mask_utils.py':([[1,198],[419,487]],['bfb4b1','dae578'],'Finite dtype-min additive masks; padding expands key mask, not query output-zeroing.'),
      'integrations/sdpa_attention.py':([[1,108]],['dae578'],'No attention weights returned; mask sliced by key length; kernel choice not asserted.'),
      'image_transforms.py':([[256,391],[455,536]],['9796f7'],'Resize long side floor; center crop floor offsets; small-input zero-padding branch.'),
      'image_processing_utils.py':([[125,162],[218,259]],['9796f7'],'Wrapper delegates center crop; integer size default_to_square controls semantics.'),
      'tokenization_utils.py':([[621,738],[984,1006]],['75b2c8'],'Lowercase excludes special tokens; split/tokenize before token-to-ID; added vocabulary checked first.')}
    source_records=[]
    for filename in ['multimodal-alignment-transformers-v1.json','multimodal-alignment-transformers-helpers-v1.json']:
        for record in read(ROOT/'research/manifests'/filename)['files']:
            installed=verify(record['installed'])
            upstream=verify(record['upstream']['identity'])
            assert installed['sha256']==upstream['sha256']
            live=ROOT/'.venv-dense/Lib/site-packages/transformers'/record['name']
            assert identity(live)['sha256']==installed['sha256']
            total=len((ROOT/installed['path']).read_text(encoding='utf-8').splitlines())
            intervals,tools,observation=ranges[record['name']]
            assert all(1<=a<=b<=total for a,b in intervals)
            source_records.append(dict(file=record['name'],source=installed,lines=total,ranges=intervals,
                                       full_file=intervals==[[1,total]],tools=tools,observation=observation))
    prior=read(ROOT/'research/reading/multimodal-vit-transformers-v1-ledger.json')
    reused=[]
    for item in prior['files']:
        if item['file'] in ['image_transforms.py','image_processing_utils.py','image_utils.py']:
            verify(item['source'])
            assert identity(ROOT/'.venv-dense/Lib/site-packages/transformers'/item['file'])['sha256']==item['source']['sha256']
            reused.append(dict(file=item['file'],source=item['source'],ranges=item['ranges'],
                               reading_scope='reuse previously recorded same-byte limited reading, not a new full read',
                               prior_ledger='research/reading/multimodal-vit-transformers-v1-ledger.json'))
    notes=ROOT/'research/reading/multimodal-alignment-transformers-v1.md'
    save(ROOT/'research/reading/multimodal-alignment-transformers-v1-ledger.json',dict(
        status='adopted_ranges_read',commit='47b0e478f324b54f177ea7998a0791870fdd0324',notes=identity(notes),
        files=source_records,metadata_text_reads=metadata_read,reused_limited_readings=reused,
        tokenizer_assets_scope='3 acquired byte identities, not vocabulary interpretation or tokenizer execution',
        unique_datawhale_full_reads_added=0))

    # Verify existing CPU probe outputs; do not rerun models to produce another apparent success.
    probe=ROOT/'research/alignment-transformers-contract-v1'
    probe_manifest=read(probe/'manifest.json')
    for item in probe_manifest['files']:verify(item,probe)
    assert (probe/'source.py.txt').read_bytes()==(ROOT/'research/check-alignment-transformers-contract-v1.py').read_bytes()
    report=read(probe/'report.json')
    assert report['status']=='passed' and report['checks_count']==43
    assert all(item['passed'] for item in report['checks'])
    assert report['trained'] is False and report['pretrained_weights_downloaded'] is False

    inputs=LAB/'real-model-inputs'
    material_manifest=read(inputs/'manifest.json')
    assert material_manifest['file_count_excluding_manifest']==len(material_manifest['files'])==15
    for item in material_manifest['files']:verify(item,inputs)
    data=read(inputs/'dataset.json')
    assert len(data['images'])==12 and len(data['captions'])==6 and len(data['positive_pairs'])==12
    actual_positive={(i['image_id'],t['caption_id']) for i in data['images'] for t in data['captions'] if i['concept_id']==t['concept_id']}
    assert actual_positive=={(v['image_id'],v['caption_id']) for v in data['positive_pairs']}
    decoded=[]
    for entry in data['images']:
        with Image.open(inputs/entry['file']) as image:
            image.load()
            assert image.mode=='RGB' and image.size==(entry['width'],entry['height'])
            raw=image.tobytes()
            assert hashlib.sha256(raw).hexdigest()==entry['decoded_rgb_sha256']
            counts={rgb:n for n,rgb in image.getcolors(maxcolors=3)}
            assert len(counts)==2
            assert counts[tuple(entry['foreground_rgb'])]==entry['foreground_pixels']
            assert sum(counts.values())==entry['width']*entry['height']
            decoded.append(dict(image_id=entry['image_id'],foreground_pixels=entry['foreground_pixels'],rgb_sha256=entry['decoded_rgb_sha256']))
    failed=ROOT/'research/alignment-real-inputs-development-v1'
    same=[]
    for file in failed.rglob('*'):
        if file.is_file() and file.name!='generator.py.txt':
            relative=file.relative_to(failed)
            assert file.read_bytes()==(inputs/relative).read_bytes()
            same.append(relative.as_posix())
    old_source=(failed/'generator.py.txt').read_bytes()
    assert old_source.replace(b'path.stat().st_size()',b'path.stat().st_size')==(ROOT/'research/build-alignment-real-inputs-v1.py').read_bytes()
    save(failed/'failure-record.json',dict(status='failed_before_manifest',tool='ea745d',exception='TypeError: int object is not callable',
                                         cause='stat.st_size property called as function in identity()',
                                         recovery='original directory preserved; corrected generator rerun into new target; 4f04a7',
                                         unchanged_content_files=same,original_source=identity(failed/'generator.py.txt')))

    protocol=LAB/'REAL_MODEL_PROTOCOL.md'
    text=protocol.read_text(encoding='utf-8')
    blocks=re.findall(r'^```python\s*\n(.*?)^```',text,re.M|re.S)
    assert len(blocks)==3
    for i,block in enumerate(blocks):ast.parse(block,filename=f'protocol-block-{i+1}')
    for script in ['acquire-alignment-checkpoints-v1.py','acquire-alignment-transformers-v1.py','acquire-alignment-token-assets-v1.py',
                   'check-alignment-transformers-contract-v1.py','build-alignment-real-inputs-v1.py','finalize-alignment-protocol-v1.py']:
        ast.parse((ROOT/'research'/script).read_text(encoding='utf-8'),filename=script)
    freeze=read(LAB/'input-freeze.json')
    for item in freeze['files']:verify(item)
    assert len(freeze['files'])==49
    save(ROOT/'research/multimodal-alignment-protocol-acceptance-v1.json',dict(
        status='author_source_protocol_and_tiny_contract_checks_accepted',created_utc=datetime.now(timezone.utc).isoformat(),
        scope='protocol complete; no pretrained inference, tokenizer/processor execution, training or GPU performance',
        protocol=identity(protocol),portable_spec=identity(LAB/'real-model-spec.json'),
        reading_ledger=identity(ROOT/'research/reading/multimodal-alignment-transformers-v1-ledger.json'),
        acquired_source_files_verified=len(source_records),full_source_reads=sum(v['full_file'] for v in source_records),
        limited_source_reads=sum(not v['full_file'] for v in source_records),metadata_full_text_reads=len(metadata_read),
        reuse_count=len(reused),probe_report=identity(probe/'report.json'),probe_manifest=identity(probe/'manifest.json'),
        probe_files_verified_excluding_manifest=len(probe_manifest['files']),probe_checks=43,
        material_manifest=identity(inputs/'manifest.json'),material_files_verified_excluding_manifest=15,decoded_images=decoded,
        first_generation_failure=identity(failed/'failure-record.json'),
        syntax_only_python_blocks=3,protocol_model_blocks_executed=False,
        math_freeze=identity(LAB/'input-freeze.json'),frozen_files_unchanged=49,
        reader_input_contact_sheet_viewed=True,independent_review=False,
        website_content_pages_unchanged=227,website_navigation_pages_unchanged=7,public_release=False,
        unique_datawhale_full_reads_added=0))
    print(json.dumps(dict(acceptance=identity(ROOT/'research/multimodal-alignment-protocol-acceptance-v1.json'),
                         source_files=len(source_records),full_reads=sum(v['full_file'] for v in source_records),
                         metadata_reads=len(metadata_read),tiny_checks=43,images_decoded=len(decoded),python_blocks=len(blocks),frozen_files=49),ensure_ascii=False))


if __name__=='__main__':
    main()
