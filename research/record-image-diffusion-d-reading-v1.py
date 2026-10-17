"""Record adopted resource-contract readings, with code and documentation scope separated."""
from pathlib import Path
from datetime import datetime,timezone
import hashlib,json
ROOT=Path(__file__).resolve().parents[1]
BASE='.references/multimodal-image-diffusion/d-resources-v1/'
def identity(p):
    b=(ROOT/p).read_bytes();return {'path':p,'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest()}
entries=[]
def code(path,ranges,tools,observations):
    n=len((ROOT/path).read_text(encoding='utf-8').splitlines());assert all(1<=a<=b<=n for a,b in ranges)
    entries.append({'kind':'code','source':identity(path),'status':'partial','total_lines':n,'ranges_inclusive':ranges,
                    'lines_read':sum(b-a+1 for a,b in ranges),'tools':tools,'observations':observations})
code(BASE+'torch/amp/grad_scaler.py',[[53,157],[190,233],[288,466],[468,538],[606,658]],['7dfffd','bf36eb'],[
 'A single scale is used through accumulation; unscale is limited to once after the whole optimizer window.',
 'Nonfinite gradients skip optimizer.step; returned value can be None on either skipped or normal steps, so it is not a success flag.',
 'Automatic update consumes found-inf flags and resets per-optimizer state. Manual new_scale fills scale but bypasses the ordinary growth-tracker update path; the D protocol does not use that shortcut.',
 'Library does not promise scale>=1; D explicitly declares its own stopping condition below1 and a bounded retry count.',
 'state_dict contains scale/growth/backoff/interval/tracker and must be saved after update; it is distinct from model/optimizer state.'])
code(BASE+'torch/nn/parallel/distributed.py',[[651,735],[817,870],[1434,1463],[1537,1555]],['bf36eb','a93575'],[
 'init_sync validates shapes and broadcasts parameters/buffers; do not confuse construction synchronization with per-update gradient reduction.',
 'Bucket cap is converted using1024*1024, i.e. MiB; gradient bucket handling can affect cold-start peak.',
 'no_sync changes require_backward_grad_sync within a context that must include forward and backward.',
 'Forward may rebuild buckets once; a new process can revisit cold reducer state. Weight/RNG saving alone does not prove bitwise DDP resume.'])
code('.references/multimodal-image-diffusion/c-open-v1/wheel-package/diffusers/models/modeling_utils.py',[[282,310],[1801,1817]],['566c04'],[
 'enable_gradient_checkpointing accepts a custom function; default wrapper calls module.__call__ and selects non-reentrant mode on supported Torch.',
 '_set_gradient_checkpointing walks modules exposing the flag; only the adopted block paths using this callback are recomputed, not automatically every attention operation.',
 'These46 lines add to the earlier C selected ranges, without claiming the entire1926-line file was read.'])
docs=[]
def doc(path,url,scope,tools,obs,status='adopted_sections_read'):
    docs.append({'source':identity(path),'url':url,'status':status,'scope':scope,'tools':tools,'observations':obs})
doc('.references/multimodal-video/d-resources-v1/ddp-2.9.html',
 'https://docs.pytorch.org/docs/2.9/generated/torch.nn.parallel.DistributedDataParallel.html',
 'construction/input-sharding/gradient-average contract; no_sync; initialization sync, buckets/views/static-graph fields; reused HTML plus live same-version spot-check',
 ['turn795view0','turn796view0','turn798view2'],[
 'DDP does not split user input; the project must define each slot owner.',
 'Default rank averaging needs W/global_count times each local loss sum for unequal counts.',
 'Bucket-view benefit starts after first iteration; custom hooks/join can alter the assumed reduction semantics.'])
doc(BASE+'amp.html','https://docs.pytorch.org/docs/2.9/notes/amp_examples.html',
 'Working with Unscaled Gradients/Gradient Clipping and Gradient Accumulation', ['turn796view1'],[
 'Unscale/inf-check/step/update belong to the effective-batch boundary; changing scale mid-accumulation mixes incompatible gradients.',
 'D scopes AMP to network forward, keeps loss/state inFP32 and does not equate autocast with model.half.'])
doc(BASE+'distributed.html','https://docs.pytorch.org/docs/2.9/distributed.html',
 'backend/platform recommendations and initialization contract, not2840-line full page',['turn796view2'],[
 'Linux CUDA adopts NCCL; CPU uses Gloo. Windows distributed support is documented as prototype and NCCL is not its normal backend.',
 'Initialization blocks until ranks join; process-group setup needs coherent rank/world/endpoint and bounded failure handling.'])
doc(BASE+'cuda.html','https://docs.pytorch.org/docs/2.9/notes/cuda.html',
 'TF32 new fp32_precision fields, asynchronous timing and allocator allocated/reserved distinctions',
 ['turn797view2','turn797view3','turn799view2'],[
 'New/old TF32 control APIs should not be mixed; D fixes2.9 ieee choices rather than depending on device defaults.',
 'Unsynchronized host time can measure enqueue rather than completed GPU work; separate wall and CUDA-event scopes.',
 'reserved includes unused cache, empty_cache does not release live tensors; steady and cold peaks must be distinguished.'])
doc(BASE+'reproducibility.html','https://docs.pytorch.org/docs/2.9/notes/randomness.html',
 'intro/platform limits, Python/Torch/NumPy dedicated RNGs, cuDNN benchmark and deterministic-algorithm distinction; local extracted-text first170 fragments plus live adopted paragraph',
 ['turn798view0','1ec2da','turn799view1'],[
 'Equal seeds do not guarantee cross-version/platform or CPU/GPU identity.',
 'Dedicated NumPy/Torch generators need their own state; disabling benchmark alone does not guarantee deterministic convolution.'])
doc(BASE+'checkpoint.html','https://docs.pytorch.org/docs/2.9/checkpoint.html',
 'RNG preservation/device caveat, non-reentrant choice and explicit use_reentrant argument; remaining API not fully read',
 ['turn798view1','1ec2da'],[
 'Activation recomputation trades compute for activation storage; it is different from training-state recovery.',
 'Random device changes/global state changes in recomputed function can break equivalence; D retains RNG and uses non-reentrant wrapper.'])
doc(BASE+'profiler.html','https://docs.pytorch.org/docs/2.9/profiler.html',
 'activities, shape/memory/stack options, export and overhead notes; not full page', ['turn799view0'],[
 'record_shapes may retain tensors and add copies; profiled timing/peak is not the uninstrumented benchmark.',
 'FLOPs estimates cover selected operators; eager module hierarchy is not fully supplied by with_modules.',
 'Local text selector failed with StopIteration in1ec2da before showing profiler content; targeted official web reading succeeded afterward. No model job failed or started.'])
doc(BASE+'sdpa.html','https://docs.pytorch.org/docs/2.9/generated/torch.nn.attention.sdpa_kernel.html',
 'complete article body excluding navigation', ['56f8f5'],[
 'Context selects specified SDPA backends and restores prior flags afterward; D selects MATH around relevant forward calls.',
 'Priority-option wording differs from the displayed signature; D does not use that optional field.'],status='article_text_read')
doc(BASE+'deterministic.html','https://docs.pytorch.org/docs/2.9/generated/torch.use_deterministic_algorithms.html',
 'deterministic contract, limitations and CUDA CUBLAS_WORKSPACE_CONFIG options, not full operator audit',['turn800view1'],[
 'Setting chooses deterministic implementations or raises; warn_only false cannot silently accept an unsupported path.',
 'Documented CUDA settings include:4096:8/:16:8; flag alone does not prevent aliasing/global-state mistakes.'])
assert len(entries)==3 and sum(e['lines_read'] for e in entries)==686 and len(docs)==9
value={'created_at':datetime.now(timezone.utc).isoformat(),'code_entries':entries,'code_files_partial':3,'code_lines_read':686,
       'code_files_full':0,'documentation_entries':docs,'documentation_pages':9,'reused_document_pages':1,
       'new_paper_or_Datawhale_full_readings':0,
       'unread':['remaining ranges of Torch GradScaler and DDP source','remaining Diffusers ModelMixin ranges',
                 'unadopted parts of large distributed/CUDA/profiler/checkpoint docs','NCCL C++ implementation and actual device traces'],
       'scope':'adopted API/source contracts only, no runtime DDP/AMP/recovery validation'}
with (ROOT/'research/reading/multimodal-image-diffusion-d-resources-v1-ledger.json').open('x',encoding='utf-8') as f:json.dump(value,f,ensure_ascii=False,indent=2);f.write('\n')
print(json.dumps({'code_files_partial':3,'code_lines':686,'doc_pages_selected':9,'full_papers_Datawhale':0}))
