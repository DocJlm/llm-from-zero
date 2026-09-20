"""Record root's actual file/range reading; acquisition is never promoted automatically."""
from hashlib import sha256
import json
from pathlib import Path

root = Path(__file__).resolve().parents[1]
observations = {
    'README.md': 'Installation and optional backends, dotted overrides, checkpoint and evaluation workflow read. Logo/media and linked dependencies not read.',
    'LICENSE': 'Apache 2.0 full text including initially omitted middle reread; no upstream execution or license applicability advice.',
    'src/scripts/official/README.md': 'Official launch framework supports torchrun/Beaker and dry runs; examples are cluster-dependent.',
    'src/scripts/official/OLMo2/README.md': '32B three listed anneal branches total500B, versus report four branches600B. Selected checkpoint6056B differs scheduler horizon.',
    'src/scripts/official/OLMo2/OLMo-2-0325-32B-train.py': 'Global batch2048*4096 tokens; LR6e-4, warm2000, z1e-5; horizon6.5T; HSDP and activation policy vary with world size. DataMix naming requires lookup.',
    'src/scripts/official/OLMo2/OLMo-2-0325-32B-anneal.py': 'Starting LR from checkpoint, linear100B default, branch seed34521 default; mix opens relative src/scripts/train/anneal path, needs fixed-tree check.',
    'src/scripts/official/OLMo3/README.md': 'Stage1 tokens versus all branch cost; 32B two mid runs soup then final three LC checkpoints soup. 7B LC50B stated, fixed script disagrees.',
    'src/scripts/official/OLMo3/OLMo-3-1025-7B-pretrain-1.py': '8k sequence, batch2^22 tokens, cosine5T horizon, hardstop597046; FP8 false, synchronous checkpoints, gold-BPB evaluations not generated accuracy.',
    'src/scripts/official/OLMo3/OLMo-3-1025-7B-pretrain-2.py': 'Restores step596047, 999 below previous script hardstop; half-cosine schedule7T horizon but hardstop1epoch. Actual selected5.93T not7T.',
    'src/scripts/official/OLMo3/OLMo-3-1025-7B-midtrain.py': '100B, batch2^21 tokens, LR.00020712352850360292, seed1337; restorestep1413814 with optimizer but reset trainer; FFN activation checkpointing.',
    'src/scripts/official/OLMo3/OLMo-3-1025-7B-long-context.py': '64k YaRN8, CP8, packed document mask, FP8 true, restoremidstep47684; max5T/hardstop597046 and7T comment conflict with README50B. Not a verified final release command.',
    'src/scripts/official/OLMo3/OLMo-3-1025-32B-pretrain.py': '8k batch2^23 tokens, LR6e-4 warm2000, one epoch, HSDP shard64, activation budget.5, FP8 false.',
    'src/scripts/official/OLMo3/OLMo-3-1025-32B-midtrain-ingredient-1.py': '100B ingredient1, seed42069, batch2^22, LR.0002071235285, from pretrainstep656000; optimizer restored, trainer reset.',
    'src/scripts/official/OLMo3/OLMo-3-1025-32B-midtrain-ingredient-2.py': 'Same seed and budget as ingredient1 but different mixture; independent branch, not next sequential100B.',
    'src/scripts/official/OLMo3/OLMo-3-1025-32B-long-context.py': '100B64k YaRN8 CP8 shard8 budget.3 FP8false; active restore points to pretrain656000, mid soup only commented, unlike README pipeline.',
    'src/olmo_core/nn/functional/cross_entropy_loss.py': 'Ordinary CE castsFP32; z mean divides valid count versus old total-row denominator; none reduction z unmasked. Liger dependency not read/executed.',
    'src/olmo_core/nn/cross_entropy_loss.py': 'Explicit z multiplier passed, but multiplier or1e-4 makes zero use default; None disables. Labels same shape required, no target shift here.',
    'src/olmo_core/nn/attention/base.py': 'SequenceMixer interface allows attention/recurrent/convolution; class naming is not a guarantee of softmax attention.',
    'src/olmo_core/nn/layer_norm.py': 'Affine ones, FP32 internal math then cast; Qwen/Nemotron variants cast before affine, same symbolic RMS formula can round differently. Optional fused backends not run.',
}
partial = {
    'src/olmo_core/nn/transformer/config.py': (
        [[661,777],[948,1046],[1158,1201],[1645,1770]],
        'Read selected OLMo2 760M/1B/3B/7B/13B/32B and OLMo3 1B/3B/7B/13B/32B constructors plus llama2 helpers/llama_like. Full-projection QKnorm, reordered norm; OLMo3 pattern3local4096:1global with last forced global. Other architectures/config internals unread.'),
    'src/olmo_core/nn/transformer/block.py': (
        [[1,310]],
        'Base, standard block, LNS and ReorderedNorm complete; reordered branch normalizes output before residual add and FFN receives updated h. Later PeriNorm/MoE/hybrid unread.'),
    'src/olmo_core/nn/attention/__init__.py': (
        [[242,982]],
        'Window config, attention config/build, causal-pair count and default constructor/QKV/forward read. Norm before head split by default; K norm spans KV projection. Window size includes current position. Later TP/fused paths and actual backends unread.'),
}
records=[]
for source in json.loads((root/'research/manifests/olmo-core.json').read_text(encoding='utf8'))['sources']:
    name=source['id'].removeprefix('olmo-core/')
    assert sha256((root/source['path']).read_bytes()).hexdigest()==source['sha256'],name
    if name in observations:
        status='full_text_read'; ranges=[[1,source['lines']]]; observation=observations[name]
    else:
        ranges,observation=partial[name]; status='partial'
    records.append({k:source[k] for k in ['id','url','commit','path','sha256']} | dict(
        status=status,reader='root',read_date='2026-09-20',lines_read=ranges,
        observation=observation,notes='research/reading/olmo-core-primary.md'))
with (root/'research/reading/olmo-core-reading.jsonl').open('x',encoding='utf8') as out:
    for row in records:out.write(json.dumps(row,ensure_ascii=False)+'\n')
print(json.dumps(dict(records=len(records),full=sum(r['status']=='full_text_read' for r in records),partial=sum(r['status']=='partial' for r in records))))
