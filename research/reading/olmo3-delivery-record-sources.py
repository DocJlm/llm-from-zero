"""Serialize manually recorded reading scopes and hash their existing snapshots.

This does not read/interpret documents or assign reading status from downloads.
"""
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[2]
CORE = "0589a034f721f13383d4c1a519df9e6880691212"
entries = []


def add(repository, commit, path, status, scope, points, observations, caveats, mapping, url):
    p = ROOT / path
    entries.append(dict(repository=repository, commit=commit, path=path, status=status,
        read_scope=scope, knowledge_points=points, writing_observations=observations,
        technical_caveats=caveats, course_mapping=mapping, url=url,
        sha256=hashlib.sha256(p.read_bytes()).hexdigest(), reading_date="2026-09-20"))


add("Ai2/Olmo 3 report", "arXiv:2512.13961v2; 2026-04-14 (not a Git commit)",
    ".references/olmo-family/olmo-3-v2/source.pdf", "duplicate",
    "Reuse frozen olmo3-report-reading.jsonl: all 118 pages/text and 120 rendered images were actually read; no new full-paper count. This production pass directly reread complete text pages 7,38,45,109. Full original reading and render hashes remain in the frozen report package.",
    ["p45 uses training-old/rollout correction then current/training-old update ratio", "p109 Table49 cap2 applies to 32B Think and 7B RL-Zero; group8", "p38 Table14 GPQA3.0→3.1 is58.1→56.7; p7 Table1 has57.5, so do not mix tables", "p7 $2.75M is conditional1024×24×56×$2 cluster budget, excludes later3.1"],
    ["Explain two ratios with four fixed responses before system complexity", "Use same-table comparisons rather than an errata catalogue"],
    ["No Open-Instruct implementation or underlying raw RL traces read for this lab", "Group size4 and all input probabilities are original teaching constructions"],
    ["model-olmo-3", "paper-olmo-3", "lab-olmo-rl"], "https://arxiv.org/abs/2512.13961v2")

cards = [
    ("Olmo-3-1025-7B", "a81bae42db3975be1671e27b9c9a56da1a9f980f", "config.json", "full_text_read", "complete JSON",
     ["32 layers,d4096,32Q/32KV,FFN11008,vocab100278,untied", "65536 positions/4096 local window/YaRN factor8; format-specific config"], ["Start with one-position Q/K widths before memory formula"]),
    ("Olmo-3-1125-32B", "c2b61dae89a1ad10e4ad5653d0e46b590902607b", "config.json", "full_text_read", "complete JSON",
     ["64 layers,d5120,40Q/8KV,FFN27648,vocab100278,untied", "same local/global pattern; conditionalKV9.5GiB vs4.75GiB is not total memory"], ["Larger weight model can have smaller KV because KV head counts differ"]),
    ("Olmo-3.1-32B-Think", "832c3f543499af8fe68b88359501de9cb7840544", "config.json", "full_text_read", "complete JSON",
     ["backbone sizes match32B; use_cache false in this stored config", "declared model_type and config alone do not execute backend"], ["Do not assume all family stages have identical deployment settings"]),
    ("Olmo-3-32B-Think", "f2edda15216e738ef2bb73771e11890e152b2112", "chat_template.jinja", "full_text_read", "complete16-line template",
     ["defaultsystem/no-functions format; system/user/assistant/environment roles", "generation prompt opensassistant+<think>; finalassistant usesEOS,intermediateim_end"], ["Template is structured input, not merely prefixing 用户："]),
    ("Olmo-3-32B-Think", "f2edda15216e738ef2bb73771e11890e152b2112", "generation_config.json", "full_text_read", "complete9-line JSON",
     ["stored generation defaults are artifact facts, not all evaluation settings"], ["Separate template, generation defaults and paper evaluation protocol"]),
    ("Olmo-3.1-32B-Think", "832c3f543499af8fe68b88359501de9cb7840544", "generation_config.json", "full_text_read", "complete10-line JSON",
     ["stored3.1 generation settings checked directly rather than inferred"], ["Avoid copying3.0 chat-template claims to3.1"]),
    ("Olmo-3-1025-7B", "a81bae42db3975be1671e27b9c9a56da1a9f980f", "README.md", "partial", "lines1–88 only: metadata, introduction/table, stages and inference/revision section",
     ["English base model positioning; Apache2 metadata only applies to artifact licensing scope", "stage links and checkpoints distinguish training stage from deployment artifact"], ["A modelcard is an index with conditions; its firstsection is not whole-card reading"]),
    ("Olmo-3-1125-32B", "c2b61dae89a1ad10e4ad5653d0e46b590902607b", "README.md", "partial", "lines1–100 and276–313 only: introduction/table and complete selected stage/merge/limitation section",
     ["5.5Tpretrain,two100Bmid branches,100BLC", "modelcard says final4 checkpoints vs reportp35 final3; preserve source difference"], ["Make branch exposure distinct from a single optimizer path"]),
    ("Olmo-3.1-32B-Think", "832c3f543499af8fe68b88359501de9cb7840544", "README.md", "partial", "lines1–93 only: introduction,stage links,inference and beginning of format section",
     ["3.1 post-training branch introduced with prior stage references"], ["Do not mark whole family or whole card read from intro"]),
]
for model, revision, name, status, scope, points, obs in cards:
    add("allenai/" + model, revision, f".references/olmo-family/model-cards/{model}/{name}", status,
        scope, points, obs,
        ["No weights loaded or inference run", "README images and remaining README sections not adopted or counted; configs are not weight-content verification"],
        ["model-olmo-3"], f"https://huggingface.co/allenai/{model}/blob/{revision}/{name}")

code = [
    ("nn/transformer/config.py", "partial", "lines730–779,988–1046,1175–1196,1651–1756; constructor chains only",
     ["OLMo3 constructor modifies OLMo2 model; first_layer_full_attention false,pattern3local1global", "llama_like default use_head_qk_norm false,FFN bias false; read13B constructor is not evidence13B release"],
     ["Resolve dimensions through constructors instead of copying family labels"]),
    ("nn/transformer/block.py", "partial", "lines293–333; ReorderedNorm forward complete and beginning of PeriNorm class",
     ["x+norm(attention(x)), thenh+norm(ffn(h)); norm is not over residual sum"],
     ["Short two-line computation graph removes pre/postnorm ambiguity"]),
    ("nn/attention/__init__.py", "partial", "lines242–304,647–684,694–724,822–870; also read imports1–138 but no whole-file claim",
     ["QK norm across full projections then head reshape", "window_size_tuple=(window_size-1,0), inclusive means4096 includes current", "backend/cache allocation remains separate fromvisibility"],
     ["Attach each tensor dimension to the normalization axis"]),
    ("nn/residual_stream.py", "full_text_read", "complete19-line file",
     ["default residual alpha1/dropout0; torch.add combinesbranch andresidual"],
     ["State assumptions under simplified residual equations"]),
    ("nn/feed_forward.py", "partial", "lines142–174; FeedForward init/forward",
     ["SiLU(w1(x))*w3(x), thenw2; dimensions andbias inherited fromconfig"],
     ["Explain two projected streams before SwiGLU name"]),
    ("data/tokenizer.py", "partial", "lines77–96 only",
     ["dolma2 vocab100278,EOS100257,PAD100277; padded_vocab_size rounding formula", "CORE padded100352 differs fromHF rowcount100278"],
     ["Count parameters per artifact format; do not silently equate padded rowcount"]),
]
for path, status, scope, points, obs in code:
    relative = "src/olmo_core/" + path
    add("allenai/OLMo-core", CORE, ".references/olmo-family/olmo-core/" + relative,
        status, scope, points, obs,
        ["Read fixed source only; did not execute upstream", "Selected slices do not prove production launch overrides or actual cache implementation"],
        ["model-olmo-3"], f"https://github.com/allenai/OLMo-core/blob/{CORE}/{relative}")

target = ROOT / "research/reading/olmo3-delivery-reading.jsonl"
target.write_text("".join(json.dumps(e, ensure_ascii=False) + "\n" for e in entries), encoding="utf8")
print(json.dumps({"entries": len(entries), "path": str(target), "scope": "manual scopes serialized; download/hash not reading evidence"}, ensure_ascii=False))
