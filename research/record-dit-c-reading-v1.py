"""Bind actual C-source reading ranges and public artifact metadata; do not load models."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json,shutil

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/'.references/multimodal-dit/c-sources-v1'
LAB=ROOT/'labs/110-diffusion-transformer'
LEDGER=ROOT/'research/reading/multimodal-dit-c-sources-ledger-v1.json'
CATALOG=LAB/'c-sources-v1.json'
assert not LEDGER.exists() and not CATALOG.exists()
def read(p):return json.loads(p.read_text(encoding='utf-8'))
def ident(p):
    b=p.read_bytes();return {'path':p.relative_to(ROOT).as_posix(),'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
def dump(p,data):p.write_text(json.dumps(data,ensure_ascii=False,indent=2,allow_nan=False)+'\n',encoding='utf-8')
acq=read(ROOT/'research/manifests/multimodal-dit-c-sources-v1.json')
assets=read(ROOT/'research/manifests/multimodal-dit-c-assets-v1.json')
labels=read(ROOT/'research/manifests/multimodal-dit-c-labels-v1.json')
assert acq['complete'] and assets['complete'] and acq['weight_body_bytes_read']==assets['asset_body_bytes_read']==0
for r in acq['files']+assets['files']+labels['files']:
    assert ident(ROOT/r['path'])=={k:r[k] for k in ('path','bytes','sha256')}
rows=[]
def reading(name,ranges,tools,observation,state='partial_text_read'):
    path=BASE/name;lines=path.read_text(encoding='utf-8').splitlines();covered=set()
    for a,b in ranges:
        assert 1<=a<=b<=len(lines);covered.update(range(a,b+1))
    if state=='full_text_read':assert len(covered)==len(lines)
    rows.append({'source':ident(path),'total_lines':len(lines),'read_ranges':ranges,'unique_lines_read':len(covered),
                 'tools':tools,'state':state,'observation':observation})
reading('guided-diffusion/evaluations/README.md',[(1,72)],['0622a1'],'Reference statistics and image subset differ; model feature graph separately downloaded.','full_text_read')
reading('guided-diffusion/evaluations/requirements.txt',[(1,4)],['0622a1'],'Broad minimums are not a resolved lock.','full_text_read')
reading('guided-diffusion/evaluations/evaluator.py',[(1,205),(206,433),(434,653)],['b9b629','1ce443','949724'],
        'FID/sFID/IS/PR exact path; trust of stored mu; np.bool compatibility; FP16 distance fallback; full-row memory in PR.','full_text_read')
reading('guided-diffusion/LICENSE',[(1,21)],['2f4a1a'],'MIT software terms, not an image dataset license.','full_text_read')
reading('diffusers/LICENSE',[(1,201)],['57f655'],'Apache2 software terms and attribution/change notices retained.','full_text_read')
reading('diffusers/docs/source/en/api/models/autoencoderkl.md',[(1,58)],['2f4a1a'],'Directory loader versus original single-file format; abstract is not a paper full read.','full_text_read')
prefix='diffusers/src/diffusers/models/'
reading(prefix+'autoencoders/autoencoder_kl.py',[(1,329)],['43b474','7709fd'],
        'Explicit scale inversion required; decode has no tanh/clip or unconditional dtype upcast; tiling/slicing disabled by default.')
reading(prefix+'autoencoders/vae.py',[(181,317)],['43b474'],'Decoder output is unconstrained Conv output; three nearest upscales; no claim about unread encoder/quantizer.')
reading(prefix+'unets/unet_2d_blocks.py',[(494,507),(589,750),(2575,2647)],['7709fd'],
        'Selected decoder dispatch, one-head mid attention, ordinary residual up blocks; unrelated UNet branches unread.')
reading(prefix+'attention_processor.py',[(300,307),(657,705),(1101,1170)],['7709fd','2f4a1a'],
        'Torch2 default can select SDPA; explicit legacy processor uses baddbmm, upcast-softmax and bmm.')
reading(prefix+'resnet.py',[(189,373)],['57f655'],'GroupNorm/SiLU/residual with temb=None; no decoder time conditioning.')
reading(prefix+'upsampling.py',[(76,192)],['57f655'],'Nearest2 then convolution for the adopted path; BF16 compatibility branches are not current FP32 results.')
reading(prefix+'modeling_utils.py',[(809,881),(935,990),(1247,1275),(1330,1352),(1819,1876)],['2f4a1a','7709fd'],
        'Selected loading arguments/diagnostics and deprecated attention key rename only; not whole loader audit.')
for name,observation in [('sd-vae-ft-ema','Four latent channels, [128,256,512,512], GN32, sample_size256.'),
                         ('sd-vae-ft-mse','Byte-identical configuration to EMA.')]:
    config_name=name+'/config.json'
    reading(config_name,[(1,len((BASE/config_name).read_text('utf-8').splitlines()))],['1238a5'],observation,'full_text_read')
reading('sd-vae-ft-ema/README.md',[(1,83)],['1238a5'],'Both decoder variants use EMA weights; only decoder finetuned; six linked images not viewed.','full_text_read')
ema=(BASE/'sd-vae-ft-ema/README.md').read_text('utf-8').splitlines()
mse=(BASE/'sd-vae-ft-mse/README.md').read_text('utf-8').splitlines()
diff=[i+1 for i,(a,b) in enumerate(zip(ema,mse)) if a!=b]
assert len(ema)==len(mse)==83 and diff==[11,20]
rows.append({'source':ident(BASE/'sd-vae-ft-mse/README.md'),'total_lines':83,'state':'deduplicated_text_read',
             'equivalent_source':ident(BASE/'sd-vae-ft-ema/README.md'),'changed_lines_read':diff,'tool':'1238a5',
             'observation':'Two repository-name/whitespace differences inspected; shared body mapped; six linked images not viewed.'})
license_map=[('DiT-CC-BY-NC-4.0.txt',ROOT/'.references/multimodal-dit/primary-v1/repo/LICENSE.txt'),
             ('guided-diffusion-MIT.txt',BASE/'guided-diffusion/LICENSE'),('diffusers-Apache-2.0.txt',BASE/'diffusers/LICENSE')]
licensed=[]
(LAB/'licenses').mkdir(exist_ok=True)
for name,source in license_map:
    dest=LAB/'licenses'/name;assert not dest.exists();shutil.copyfile(source,dest)
    assert dest.read_bytes()==source.read_bytes();licensed.append({'source':ident(source),'copy':ident(dest)})
vae=[]
for v in acq['vae_models']:
    name=v['repo'].split('/')[-1];meta=read(BASE/name/'metadata.json')
    weights=[]
    for s in meta['siblings']:
        if s['rfilename'].endswith(('.bin','.safetensors')):
            weights.append({'file':s['rfilename'],'bytes':s['size'],'publisher_lfs_sha256':s['lfs']['sha256'],
                            'downloaded_body_sha256':None,'downloaded':False})
    vae.append(v|{'config':ident(BASE/name/'config.json'),'model_card_license':meta.get('cardData',{}).get('license'),
                 'weights':weights,'tensor_equivalence_between_containers_verified':False})
catalog={'version':'lab110-c-sources-v1','created_at':datetime.now(timezone.utc).isoformat(),
         'scope':'source and asset identity only; does not freeze complete C jobs',
         'DiT':{'repository':'facebookresearch/DiT','commit':'ed81ce2229091fd4ecc9a223645f95cf379d582b',
                'weight_heads':[h for h in acq['large_asset_heads'] if h['name'].startswith('DiT-')]},
         'VAE':vae,'guided_diffusion':{'commit':acq['guided_diffusion_commit'],'evaluation_assets':assets['heads']},
         'diffusers':{'tag':acq['diffusers_tag'],'commit':acq['diffusers_commit']},
         'selected_demo_classes':labels['selected'],'classmap_errata':ident(ROOT/'research/reading/multimodal-imagenet-classmap-errata-v1.md'),
         'software_licenses':licensed,'metadata_manifests':[ident(ROOT/'research/manifests'/n) for n in
           ['multimodal-dit-c-sources-v1.json','multimodal-dit-c-assets-v1.json','multimodal-dit-c-labels-v1.json']],
         'runtime_gate_satisfied':False,'actual_model_results':None,'weight_dataset_feature_body_downloads':0,
         'notes':['HF HEAD ETag is not the publisher LFS SHA256','DiT and reference asset SHA256 remain unknown until full download',
                  'Reference NPZ array counts/shapes not inspected','No whole-library or model execution claim']}
dump(CATALOG,catalog)
ledger={'created_at':datetime.now(timezone.utc).isoformat(),'note':ident(ROOT/'research/reading/multimodal-dit-c-sources-v1.md'),
        'sources':rows,'catalog':ident(CATALOG),'reading_scope':'author reading, no independent reviewer',
        'keras_source_partial':{'source':ident(ROOT/'.references/multimodal-dit/c-labels-v1/imagenet_utils.py'),
                                 'ranges':[[12,16],[133,151]],'tool':'060589','observation':'Canonical URL and publisher MD5 only; other Keras source unread'},
        'selected_label_metadata':{'manifest':ident(ROOT/'research/manifests/multimodal-dit-c-labels-v1.json'),
                                   'tool':'985e88','Lab109_four_recheck_tool':'060589','remaining_labels_human_read':False},
        'pypi_metadata':{'manifest':ident(ROOT/'research/manifests/multimodal-dit-c-assets-v1.json'),
                         'tool':'1bf887','scope':'selected requirements and Linux cp310 wheel metadata, not packages read/installed/resolved'},
        'new_full_paper_read_credit':False,'new_full_datawhale_tutorial_credit':False,'linked_VAE_images_viewed':0,
        'model_loads':0,'sampling_runs':0,'metric_runs':0,'gpu_used':False,
        'acquisition_session':{'id':94705,'terminal_tool':'ef18a1','exit_code':0},
        'unread_boundaries':['Other diffusers code ranges and loader dependencies','six model-card images',
                             'model weight tensors','reference dataset arrays','Inception graph internals','992 unselected class entries']}
dump(LEDGER,ledger)
print(json.dumps({'recorded_sources':len(rows),'unique_direct_read_lines':sum(r.get('unique_lines_read',0) for r in rows),
                  'deduplicated_card_lines':83,'licenses_copied':len(licensed),'ledger':ident(LEDGER),'catalog':ident(CATALOG)},ensure_ascii=False))
