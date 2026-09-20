"""Persist explicitly recorded reading scopes, never infer read status from acquisition."""
from hashlib import sha256
import json
from pathlib import Path
root = Path(__file__).resolve().parents[1]
full = {
 'README.md': 'Original repo superseded by core; 1B three anneal trials but selected seed42; checkpoint steps and token lineage.',
 'LICENSE': 'Apache2.0 terms read; no source copied into labs in this batch.',
 'olmo/model.py': 'Full-projection QK RMSNorm; unrotated K cache; norm-after updated residual; combined SwiGLU width; tied-head FLOPs boundary.',
 'olmo/config.py': 'Defaults versus released configuration; independent restore/reset switches, mixed precision and scheduler units.',
 'olmo/tokenizer.py': 'Wrapper EOS/truncation versus backend postprocessor; vocabulary count alone cannot detect tokenizer regression.',
 'olmo/data/iterable_dataset.py': 'Global order and start index before rank stride; batch-preserving workers; raw memmap despite .npy extension.',
 'olmo/data/memmap_dataset.py': 'Per-file remainder dropped; mask chunk counts; metadata cloning and incomplete option preservation on add.',
 'olmo/data/__init__.py': 'Dataset labels sorted, within-label paths preserved; loader construction is not cursor restoration.',
 'evaluation/README.md': 'Historical Tango/Catwalk model-task combinations; no credentials or remote evaluations used.',
 'olmo/initialization.py': 'Optional truncated normal applies to intended tensors; bias zero.',
 'olmo/data/util.py': 'Periodic sequences over periods 1-13; EOS document lengths with nonempty CPU assumptions.',
 'olmo/data/collator.py': 'Pad and masks have distinct semantics; mixed optional field presence not automatically filled for all rows.',
 'olmo/train.py': 'Loss sum divided by BT; auxiliary config not forwarded in fixed chain; cached RNG/data offsets, stop and logging boundaries.',
 'olmo/optim.py': 'Hybrid-shard gradient norms; clipped norm EMA; AdamW alternate update path; sorted groups and time units.',
 'scripts/train.py': 'Configuration overrides and resets; distributed wrapping, checkpoint upfront; no auxiliary loss binding injected.',
 'scripts/beaker/peteish/peteish13-highlr.sh': 'Fixed startup script overrides base LR with 9e-4, pinned flash2.5.9.post1, stops85050; not executed.',
 'scripts/augusta/peteish13.sh': 'Google 13B launch overrides LR9e-4 and epoch1; cluster-specific transport settings read but not adopted.',
}
partial = {
 'configs/official-0724/OLMo-1B.yaml': (88, '1B cosine warmup2000, tied head; later data/eval lists unread.'),
 'configs/official-0724/OLMo-7B.yaml': (94, '7B nonaffine norm, linear warmup5000; data/eval unread.'),
 'configs/official-0724/OLMo-7B-0424.yaml': (97, '4k context, clip8, token warmup equivalent2500 steps; remainder unread.'),
 'configs/official-1124/OLMo2-7B-stage1.yaml': (130, 'QK RMSNorm and norm-after; LR3e-4, warmup2000 steps; remainder unread.'),
 'configs/official-1124/OLMo2-13B-stage1.yaml': (103, 'Published LR3e-4 overridden by launcher; token warmup gives1000 steps, not paper2000.'),
 'configs/official-1124/OLMo2-7B-stage2-seed42.yaml': (112, '50B branch starts named stage1 checkpoint but resets token cursor; remainder unread.'),
 'configs/official-1124/OLMo2-13B-stage2-seed1110-100B.yaml': (112, '100B branch LR9e-5; separate actual lineage versus aggregate budget.'),
 'configs/official-1124/OLMo2-13B-stage2-seed2662-300B.yaml': (112, '300B branch and selected start step; remainder unread.'),
 'configs/official-0425/OLMo2-1B-stage1.yaml': (119, 'Untied head and warmup4000 step equivalent; published precision/flags differ from checkpoint.'),
 'configs/official-0425/OLMo2-1B-stage2-seed42.yaml': (130, 'Selected 50B branch; README also lists other trial seeds.'),
 'configs/peteish13-google.yaml': (110, '5e12T max duration, LR overridden by launcher; actual named run config unavailable.'),
}
selected_fields = ['optimizer','scheduler','max_duration','global_train_batch_size',
                   'device_train_microbatch_size','auxiliary_loss_multiplier','fused_loss','fsdp','tokenizer']
records=[]
all_sources=[]
for name in ['olmo-code.json','olmo-code-stage2.json','olmo-code-stage3.json']:
 all_sources += json.loads((root/'research/manifests'/name).read_text(encoding='utf8'))['sources']
for source in all_sources:
 p = source['id'].removeprefix('olmo-code/')
 extra={}
 if p in full:
  status='full_text_read'; observation=full[p]; extra['lines_read']=[[1,source['lines']]]
 elif p in partial:
  status='partial'; end,observation=partial[p]; extra['lines_read']=[[1,end]]
 elif p=='configs/official-0724/OLMo-7B-0724.yaml':
  status='duplicate_of_partially_read_source'; observation='Byte identical to 0424 file; only mapped prefix1-97 read, remainder remains unread.'
  extra.update(duplicate_of='olmo-code/configs/official-0724/OLMo-7B-0424.yaml', mapped_read_lines=[[1,97]])
 elif p in ['configs/peteish13-s3.yaml','configs/peteish13-weka.yaml']:
  status='partial'; observation='Selected training fields match except duration/path context; data/eval lists unread.'; extra['fields_read']=selected_fields
 elif p=='olmo_data/tokenizers/allenai_dolma2.json':
  status='partial'; observation='Complete pretokenizer regex,22 added_tokens, controls/decoder read;100278 vocab and100000 merges not itemwise read.'
  extra['fields_read']=['all except model.vocab and model.merges values; lengths only for these two']
 else: raise AssertionError(p)
 assert sha256((root/source['path']).read_bytes()).hexdigest()==source['sha256']
 records.append({k:source[k] for k in ['id','url','commit','path','sha256']} | dict(status=status,reader='root',read_date='2026-09-20',observation=observation,notes='research/reading/olmo-code-primary.md',**extra))
source=json.loads((root/'research/manifests/olmo-loss-evidence.json').read_text(encoding='utf8'))
assert sha256((root/source['path']).read_bytes()).hexdigest()==source['sha256']
records.append({k:source[k] for k in ['url','commit','path','sha256']} | dict(id='flash-attn-2.5.9.post1-cross-entropy',status='full_text_read',reader='root',read_date='2026-09-20',lines_read=[[1,318]],observation='First returned loss includes z; second is nondifferentiable logging. Static reading, no Triton execution.',notes='research/reading/olmo-code-primary.md'))
for source in json.loads((root/'research/manifests/olmo-run-configs.json').read_text(encoding='utf8'))['sources']:
 if 'sha256' not in source: continue
 assert sha256((root/source['path']).read_bytes()).hexdigest()==source['sha256']
 records.append({k:source[k] for k in ['id','url','path','sha256']} | dict(status='partial',reader='root',read_date='2026-09-20',fields_read=selected_fields+['model','precision','softmax_auxiliary_loss'],observation='Named checkpoint training fields only, not all data paths or a complete run history;1B flash/fused false,warmup4000;7B true,warmup2000.',notes='research/reading/olmo-code-primary.md'))
target=root/'research/reading/olmo-code-reading.jsonl'
with target.open('x',encoding='utf8') as out:
 for row in records: out.write(json.dumps(row,ensure_ascii=False)+'\n')
print(json.dumps({'records':len(records),'full':sum(r['status']=='full_text_read' for r in records),'all_recorded_hashes_verified':True}))
