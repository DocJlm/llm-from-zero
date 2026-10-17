"""Record actual adopted file/range readings, never turn acquisition into reading."""
from pathlib import Path
from datetime import datetime,timezone
import json,hashlib
ROOT=Path(__file__).resolve().parents[1]
BASE='.references/multimodal-image-diffusion/c-open-v1/'
entries=[]
def add(rel,ranges,tools,observations,visual_gap=None):
    p=ROOT/BASE/rel;b=p.read_bytes();lines=b.decode('utf-8').splitlines()
    assert all(1<=a<=z<=len(lines) for a,z in ranges)
    whole=ranges==[[1,len(lines)]]
    entries.append({'source':{'path':BASE+rel,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()},
        'total_lines':len(lines),'ranges_inclusive':ranges,'lines_read':sum(z-a+1 for a,z in ranges),
        'status':'full_text' if whole else 'partial_text','tools':tools,'observations':observations,
        'linked_images_not_viewed':visual_gap or []})
def full(rel,tools,obs,gap=None):add(rel,[[1,len((ROOT/BASE/rel).read_text(encoding='utf-8').splitlines())]],tools,obs,gap)
for rel,obs in [
 ('model/README.md',['Apache-2.0 is declared in front matter; no independent model LICENSE exists in this snapshot.','Card FID3.17 and IS9.46 quote the original paper; they do not prove this converted weight with this library reproduces them.','Model is unconditional; linked Colab notebooks and four sample images were not opened.']),
 ('model/config.json',['Four widths128/256/256/256, two layers down and three up, GN32 eps1e-6, sin-first and frequency shift1.','attention_head_dim=null is resolved to channel width, yielding one head; asymmetric downsample padding0 is material.']),
 ('model/model_index.json',['Built-in DDPMPipeline and UNet2DModel/DDPMScheduler mapping, with legacy _module metadata.','C design uses explicit built-in components from local files; it does not execute model-repository Python.']),
 ('model/scheduler_config.json',['1000 linear steps1e-4 to.02 with fixed_large variance and clip_sample true.','Not the library fixed_small default and not B posterior-variance protocol.']),
 ('model/modeling_ddpm.py',['Legacy DDPM class expects obsolete noise_scheduler sample_noise/get_alpha methods and unet.resolution.','Ignores supplied torch_device by selecting CUDA if available; no reason to execute this legacy file in the adopted path.'])]:
    full(rel,['00ce8e'],obs,['four linked sample PNGs'] if rel.endswith('README.md') else None)
full('diffusers/src/diffusers/pipelines/ddpm/pipeline_ddpm.py',['2f2a53'],[
 'Call signature has batch_size/generator/steps/output_type, no prompt; public auto-generated text example is inapplicable.',
 'no_grad decorator is present, eval mode is not set in this call; explicitly set unet.eval in adapter.',
 'Final tensor is shifted/clamped to[0,1] then NHWC; output_type=np is already postprocessed, not raw reverse state.'])
full('diffusers/src/diffusers/pipelines/ddim/pipeline_ddim.py',['2f2a53'],[
 'Constructor converts supplied scheduler to DDIMScheduler; eta defaults0 and use_clipped_model_output defaultsNone.',
 'Call returns ImagePipelineOutput; embedded example calling image.cpu is stale for the actual default return.',
 'eta1 matches posterior-variance member under matching steps/clip conventions, not universally the checkpoint fixed_large DDPM.'])
full('diffusers/src/diffusers/schedulers/scheduling_ddpm.py',['98ee45','e8966f'],[
 'Float32 betas; previous_timestep consults actual selected list, while fixed_large uses current_beta=1-a_t/a_prev.',
 'Noise branch tests t>0 rather than prev_t>=0: trailing50 ends at code19 and still injects fixed_large noise when previous=-1.',
 'Full1000 leading ends at0 and avoids that branch; custom time validation is not a complete nonnegative/integer/schema guard.',
 'add_noise broadcasts selected coefficients across CHW; prediction_type=sample branch treats output as clean x0 despite imprecise doc wording.'])
full('diffusers/src/diffusers/schedulers/scheduling_ddim.py',['dd9a1a','644b20'],[
 'set_timesteps supports leading/linspace/trailing, but step computes previous=t-T//S, independent of actual next listed time.',
 '50/100 trailing divide1000 and align;50linspace has19 mismatched intervals,333trailing has1, confirmed by finite library probe.',
 'set_alpha_to_one true supplies clean endpoint; epsilon is recomputed after clipping only when use_clipped_model_output is truthy.',
 'eta0 draws no variance noise; positive eta permits either generator or externally supplied variance_noise, not both.'])
full('diffusers/src/diffusers/models/unets/unet_2d.py',['6a6c06'],[
 'Config constructor builds eight down residuals, two middle residuals, twelve up residuals with time width512.',
 'None head dimension resolved per block before factory call; no class embedding means class_labels explicitly rejected.',
 'Forward consumes residual tuples in reverse and returns sample of input shape; center_input_sample false avoids double normalization.'])
full('diffusers/examples/unconditional_image_generation/train_unconditional.py',['2c7b51','2d0e65'],[
 'model_config_name_or_path initializes random weights via from_config; it does not load pretrained weights for fine tuning.',
 'No seed argument or explicit seeding in file; DataLoader shuffle and device randn/randint share runtime random state.',
 'Default six-scale model64 is not the four-scale CIFAR checkpoint; default scheduler fixed_small differs from model fixed_large.',
 'epsilon uses mean float32 MSE; sample prediction uses SNR-weighted x0 error; AdamW defaults beta1.95 and weight_decay1e-6.',
 'EMA warmup is enabled; updates count on accelerator.sync_gradients, not every microbatch.',
 'Resume uses basename within output_dir and iteration skipping; this file alone does not establish exact data/RNG resume.',
 'hub_private_repo and overwrite_output_dir flags are parsed but not applied to create_repo/output-dir gate; no script launch or Hub push occurred.',
 'Checkpoint retention uses deletion and default examples push to Hub; adopted book adapter uses new local output dirs and no automatic publication.',
 'Sampling is called while model remains in training mode; current adopted dropout0/GN path does not imply this is harmless for arbitrary configs.',
 'Example requires image column and unpinned dataset load; C binary CIFAR adapter must supply its own precise layout/split contract.'])
full('diffusers/src/diffusers/utils/torch_utils.py',['d8a847'],[
 'randn_tensor allows CPU generators with later transfer; per-sample generator lists use shape(1,C,H,W), enabling fixed-slot streams.',
 'Batch_size1 list is treated as scalar generator; length checks must be explicit in adapter.',
 'Remaining FreeU/device helper functions were text-read but are not adopted or executed.'])
full('diffusers/LICENSE',['f5ea9e'],['Apache2.0 text including redistribution, changed-file notices, attribution/NOTICE and trademark limits read. Source/wheel remain ignored upstream snapshots; no source vendoring this batch.'])
full('diffusers/examples/unconditional_image_generation/README.md',['f5ea9e'],[
 'Examples target flowers/Pokemon at64 and include push_to_hub; not copied into CIFAR protocol.',
 'Two hours on4V100 is an upstream example claim with different workload, not a measured or transferable budget for this book.',
 'ImageFolder description supplies image column; no need to invent captions for an unconditional model.'],['flowers sample image','Pokemon sample image'])
full('diffusers/examples/unconditional_image_generation/requirements.txt',['f5ea9e'],['Only lower bound for accelerate and unpinned torchvision/datasets; not a locked reproduction environment.'])
full('diffusers/docs/source/en/training/unconditional_training.md',['d2ef76'],[
 'Explains unconditional nature and selected example configuration; full source rather than excerpts required for resume/seeding audit.',
 'Moving-main links and deployment commands are references only; selected commit and local artifact outputs are fixed separately.'])
add('diffusers/setup.py',[[208,301]],['d2ef76'],['Package version0.35.2, Python>=3.8 declaration, training extras and basic install dependencies read; earlier dependency definitions not read.'])
add('diffusers/src/diffusers/models/unets/unet_2d_blocks.py',[[1,125],[327,473],[589,748],[1018,1144],[1294,1369],[2185,2311],[2474,2572]],['2473f0','ae89db','30afe1','ca392d'],[
 'Selected factories and all five adopted block classes read; cross-attention and other architectures remain outside adopted scope.',
 'Middle defaults to one attention between two residuals; down attention follows each residual; each up block concatenates a saved skip before its residual.',
 'add_downsample/add_upsample false disables final sampler; plain up supports optional FreeU but adopted config does not enable it.'])
add('diffusers/src/diffusers/models/resnet.py',[[1,42],[189,375]],['ae89db'],[
 'Adopted residual uses GN->activation->conv, activated time projection added before second GN, dropout and conv, then shortcut.',
 'Separate down/up modules carry resampling; default initialization is ordinary PyTorch, not original TF near-zero final projection.'])
add('diffusers/src/diffusers/models/embeddings.py',[[27,79],[1254,1319]],['2473f0'],[
 'Time sinusoid denominator half_dim-freq_shift, sin then cos under checkpoint flip=false; here128 channels imply denominator63.',
 'TimestepEmbedding has two affine layers128->512->512 and intermediate SiLU, no default post-activation.'])
add('diffusers/src/diffusers/models/attention_processor.py',[[50,307],[533,611],[2694,2785]],['ca392d'],[
 'Constructor makes GN and q/k/v/output affine projections with bias for adopted residual self-attention.',
 'Torch2 SDPA processor is default, reshapes NCHW to sequences, normalizes channels, then residual-adds output.',
 'upcast_softmax field is not explicitly used by this SDPA processor; backend/dtype behavior must be recorded instead of inferred from legacy processor.'])
add('diffusers/src/diffusers/training_utils.py',[[398,730]],['43fa38'],[
 'Complete EMAModel class read; step1 decay0 copies current parameter; warmup power.75 reaches varying decay rather than fixed .999.',
 'Even warmup=false uses(1+step)/(10+step) before cap, so disabling warmup is not a fixed-decay EMA.',
 'state_dict includes optimization_step/warmup parameters and shadow tensors by reference; store uses CPU clones, restore clears temporary storage.'])
add('wheel-package/diffusers/models/downsampling.py',[[69,149]],['30afe1'],['Downsample2D padding0 explicitly pads only right/bottom by1 before stride2 convolution, material to pretrained spatial alignment.'])
add('wheel-package/diffusers/models/upsampling.py',[[76,192]],['30afe1'],['Upsample2D adopted branch nearest interpolation by2 then3x3 convolution; no transposed convolution or normalization.'])
add('wheel-package/diffusers/models/modeling_utils.py',[[940,990],[1245,1275],[1819,1874]],['ba9ea2'],['Explicit use_safetensors=True prevents the optional pickle fallback; output_loading_info and ignore_mismatched_sizes defaults inspected.', 'Nonsharded load invokes key migration before loaded-key accounting. Deprecated query/key/value/proj_attn become to_q/to_k/to_v/to_out.0, retaining tensors.', 'C01 must record this allowed migration and check final names/shapes; no complete pretrained loader execution was performed.'])
whole=[e for e in entries if e['status']=='full_text'];partial=[e for e in entries if e['status']=='partial_text']
assert len(whole)==16 and len(partial)==9
assert sum(e['lines_read'] for e in whole)==3395 and sum(e['lines_read'] for e in partial)==2401
ledger={'created_at':datetime.now(timezone.utc).isoformat(),'entries':entries,'full_text_files':16,'full_text_lines':3395,
        'partial_text_files':9,'partial_text_lines':2401,'total_actual_file_lines':5796,
        'web_reading':[{'url':'https://cave.cs.toronto.edu/kriz/cifar.html','tool':'turn793view2','scope':'CIFAR10 definition/counts, Python/binary layout, checksums, citation requirement; linked images/report not read',
                        'observations':['Binary rows3073B=label plus3072 planar RGB bytes,10000 rows/file.','Official page gives archive MD5/citation; no explicit redistribution license was found in cached page.']},
                       {'url':'https://huggingface.co/google/ddpm-cifar10-32','tool':'turn793view0','scope':'model page text and generated use snippet, not images',
                        'observations':['Auto-generated prompt example conflicts with unconditional fixed pipeline signature; actual README snippet is prompt-free.']}],
        'new_full_papers':0,'new_Datawhale_full_readings':0,'unread':['model sample PNGs and linked Colab notebooks','README two sample images','unlisted ranges of acquired large modules','most of703 extracted wheel files','CIFAR technical report and images','complete inherited loading/configuration/distributed infrastructure'],
        'prior_evaluation_source_reconsultation':'6d6f27 reread two already-read Clean-FID helper files, not new unique reading'}
with (ROOT/'research/reading/multimodal-image-diffusion-c-open-v1-ledger.json').open('x',encoding='utf-8') as f:json.dump(ledger,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'full_text_files':16,'full_text_lines':3395,'partial_files':9,'partial_lines':2401,'total_lines':5796}))
