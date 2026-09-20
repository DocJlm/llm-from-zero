"""Materialize the explicitly reviewed source inventory; never replace an old record."""
from pathlib import Path
import hashlib
import json

ROOT=Path(__file__).resolve().parents[2]
ROWS=[]
JAX='0513283af5afffa27390b6ede2facc35d0f16e08'
HF='c587bc884db2c2e31fc2b8102314656b17aa07b1'


def add(path,version,status,scope,points,caveats,url):
    raw=(ROOT/path).read_bytes()
    ROWS.append(dict(path=path,version=version,status=status,read_scope=scope,
                     knowledge_points=points,technical_caveats=caveats,
                     course_mapping=['model-gemma-4','paper-gemma-4','lab-gemma-4'],
                     url=url,bytes=len(raw),sha256=hashlib.sha256(raw).hexdigest()))


add('.references/google-primary/gemma-4/arxiv-2607.02770v2/report.pdf','2607.02770v2',
    'full_text_read','All 17 physical pages text; PNG pages 2,3,4,5,6,7,8,16,17, covering Figures1-2, Tables1-12, Algorithm1.',
    ['Separate effective, active and module counts; raw Unified inputs versus encoder route.',
     '37.5% applies to compact global KV representation; MTP/QAT target different costs.',
     'Thinking, resolution, language subsets and long-context tasks condition comparisons.'],
    ['References do not mean cited papers read; contributor pages are non-tutorial.',
     'Gb units, 35M module boundary and incomplete training/evaluation conditions retained.'],
    'https://arxiv.org/pdf/2607.02770v2')
for stem,points in [
    ('model-card',['E2/E4 effective versus total; 12B raw input; 26B active versus total.',
                   'CoVoST numbers differ from report; output is text; 30s audio and 60s video conditions.']),
    ('releases',['Four original sizes March31, MTP April16, Unified12B June3; report date is not release date.'])]:
    add(f'.references/google-primary/gemma-4/arxiv-2607.02770v2/{stem}.txt','2026-09-20 frozen HTML extraction',
        'full_text_read','Entire extracted article text',points,
        ['Linked pages not thereby read; release list does not imply coverage of each listed product.'],
        'https://ai.google.dev/gemma/docs/'+('core/model_card_4' if stem=='model-card' else 'releases'))

jax_records=[
('_gemma4.py','full_text_read','Entire file',['E2 doubled FFN only for shared layers; no12B class; text_only default.', 'K=V global only and excluded E2/E4.']),
('_modules.py','full_text_read','Entire file, paged 1-201/202-425/426-665/666-EOF',
 ['PLE table + projected input; GELU gate after FFN residual; block scale.', 'Shared raw KV then distinct norms/rotation; full cache tensors.', 'Dense and routed FFN branch norms separate.']),
('_layers.py','full_text_read','Entire file',['RMS eps1e-6, learned direct scale initialized ones; rsqrt precision distinction.']),
('_config.py','full_text_read','Entire file',['Last unshared local/global layers serve later shared layers.', 'init_cache allocates full specified length for every layer.']),
('_moe.py','full_text_read','Entire file',['Router takes raw residual, independent RMS and scales, selected probability renormalization.', 'Dense broadcast versus ragged dispatch/collect; per-expert scales.']),
('_transformer.py','partial','Lines109-200,350-436',['Block setup, PLE per-layer input, shared source KV in forward, cache delegation.'])]
for filename,status,scope,points in jax_records:
    add('.references/google-deepmind/gemma/gemma/gm/nn/gemma4/'+filename,JAX,status,scope,points,
        ['Read-only code, not executed; unlisted modules or ranges are not claimed read.'],
        f'https://github.com/google-deepmind/gemma/blob/{JAX}/gemma/gm/nn/gemma4/{filename}')
add('.references/google-deepmind/gemma/gemma/gm/math/_positional_embeddings.py',JAX,'full_text_read','Entire file',
    ['Half pairing; partial rotation retains full-head frequency denominator; unrotated pairs get zero angle.'],
    ['Original CPU experiment uses own float64 expression, not JAX execution.'],
    f'https://github.com/google-deepmind/gemma/blob/{JAX}/gemma/gm/math/_positional_embeddings.py')

unified=[
('image_processing_gemma4_unified.py','full_text_read','Entire file',
 ['Raw pixel reorder then padding; coordinate conventions; integer budget and skinny-image protection.']),
('feature_extraction_gemma4_unified.py','partial','Lines28-EOF, complete class; header/imports not separately read',
 ['640 samples per valid frame; last partial frame remains valid; parent batch padding not executed.']),
('modeling_gemma4_unified.py','partial','Lines764-875,912-980,1022-1085,1131-1161',
 ['Full two embedder classes; image selection, media scatter and audio feature method.',
  '35,176,704 before final output projection;49,922,304 full visual input.',
  'Zero padded raw input can yield nonzero vector; select valid slots before sequence replacement.']),
('processing_gemma4_unified.py','partial','Lines161-296',
 ['Audio placeholders use valid mask sum; ceil sample count; sampling_rate unused by count helper.'])]
for filename,status,scope,points in unified:
    add(f'.references/google-primary/gemma-4/transformers/{HF}/{filename}',HF,status,scope,points,
        ['No full model/framework execution; superclass behavior outside read range is not audited.'],
        f'https://github.com/huggingface/transformers/blob/{HF}/src/transformers/models/gemma4_unified/{filename}')

revisions={
 'E2B':'3e22461f65e89153144f8adb70e3b8c2cc9845a7',
 'E4B':'ee0ef6023621cff504d758262d4e04895a5af4a2',
 '12B':'707f0a3b8a3c7ad586ed01e27eafbad8a27dd0f7',
 '26B-A4B':'4d7ae4984b7db7de8f8457170b3f1a419ee76d52',
 '31B':'842da3794eaa0b77d5f08bae87a17459d91ff475'}
for size,revision in revisions.items():
    repository='google/gemma-4-'+size+'-it'
    folder=f'.references/google-primary/gemma-4/configs/gemma-4-{size}-it/{revision}/'
    for filename in ['config.json','generation_config.json','chat_template.jinja']:
        duplicate=filename=='chat_template.jinja' and size in ['E4B','26B-A4B','31B']
        if filename=='config.json':
            points=[f'{size} exact layer types, head widths, KV heads, PLE and modality flags.']
            caveats=['Architecture dimensions and flags, not weights or measured resource use.']
        elif filename=='generation_config.json':
            points=['Temperature1/topk64/topp.95; stop list includes50;12B suppresses EOA/EOI.']
            caveats=['Token50 meaning not established; sampling recommendations are not evaluation settings.']
        else:
            points=['E2/E4 lack empty-thought prefix;12/26/31 add it when thinking disabled.',
                    'Historical thought stripping, mapped tool args and same-turn tool response continuation.']
            caveats=['No tokenizer or remote model execution; full app tool reliability not tested.']
        add(folder+filename,revision,'duplicate' if duplicate else 'full_text_read',
            ('SHA-equal to E2B template' if size=='E4B' else 'SHA-equal to12B template') if duplicate else
            ('Entire file; E2 template truncated middle was completed with lines261-305 and301-EOF' if filename=='chat_template.jinja' and size=='E2B' else 'Entire file'),
            points,caveats,f'https://huggingface.co/{repository}/blob/{revision}/{filename}')


def exact_write(path,text):
    if path.exists():
        if path.read_text(encoding='utf-8')!=text: raise ValueError(f'Existing record differs: {path}')
    else:
        with path.open('x',encoding='utf-8',newline='\n') as out: out.write(text)


if __name__=='__main__':
    exact_write(ROOT/'research/reading/gemma4-topic-source-records.jsonl',
                ''.join(json.dumps(r,ensure_ascii=False)+'\n' for r in ROWS))
    exact_write(ROOT/'labs/40-gemma4/sources.json',
                json.dumps(dict(scope='Explicitly read source list only; detailed notes in gemma4-topic-primary.md',sources=ROWS),ensure_ascii=False,indent=2)+'\n')
    print(f'{len(ROWS)} source records; SHA and actual ranges saved.')
