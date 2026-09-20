"""Record actual bounded reading and source identities for chapter 1010."""
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / 'research/reading/retention-review-evidence.json'
SCOPES = {
    'research/curriculum-adaptation.md': 'Full chapter plan read, especially 1010; plan is not completed evidence.',
    'docs/zh-cn/course/10-finetuning/small-sft-training.md': 'Full formal1003 read; truncated first combined display supplemented with lines221-295. No code blocks executed here.',
    'research/reading/sft-training-lab-handoff.md': 'Full colleague handoff read; source/result scope inherited, not repeated independent Lab54 validation.',
    'labs/54-small-sft/outputs/comparison-v2/report.json': 'Partial: config keys, selection/training/coverage/evaluation-history, old-domain probe, three new-test NLL/count summaries; 36 stored test generation records programmatically counted. No model loaded and not all180 trajectories manually reread.',
    'research/reading/instruction-tuning-primary-instructgpt.md': 'Full colleague note read; does not count as personal68-page full paper reading.',
    'research/reading/olmo-2-primary.md': 'Lines1-80 read, covering architecture budget, stability, mid/post-training and evaluation definitions. Later lines not counted; no full paper reread.',
    'research/reading/onpolicy-engineering-notes.md': 'Already full-read during1008; here reread lines84-118 and adopted documented boundaries; not counted as new original blog full reading.',
    'research/reading/onpolicy-engineering-figure-ledger.md': 'Partial relevant personalization/table entries located; not fresh reading of every figure.',
    '.references/instruction-tuning-primary/instructgpt-v1/2203.02155v1.pdf': 'Identity only; directly read pages are listed separately.',
    '.references/instruction-tuning-primary/instructgpt-v1/page-009.txt': 'Full page text: equation2 and independent KL/pretraining-gradient roles.',
    '.references/instruction-tuning-primary/instructgpt-v1/page-009.png': 'Full page image viewed: equation2 and definitions.',
    '.references/instruction-tuning-primary/instructgpt-v1/page-042.txt': 'Full page text: C3/C4, separate example ratio and gamma, selected PPO initialization, gradient accumulation.',
    '.references/instruction-tuning-primary/instructgpt-v1/page-056.txt': 'Full page text: Table14 and E7/E8. Chapter adopts only DROP175B zero/few-shot rows, not suspicious summary rows.',
    '.references/instruction-tuning-primary/instructgpt-v1/page-056.png': 'Full page image viewed: verify DROP columns and table14 header.',
    '.references/olmo-family/olmo-2-v3/source.pdf': 'Identity only; directly read pages separately listed.',
    '.references/olmo-family/olmo-2-v3/page-027.txt': 'Full page text: Table15 metrics and MATH4shot/CoT/AE2 length control/Safety composite scope.',
    '.references/olmo-family/olmo-2-v3/page-028.txt': 'Full page text: Table16 stage values and final Instruct=RLVR. This is32B, not13B PPO details.',
    '.references/olmo-family/olmo-2-v3/page-028.png': 'Full page image viewed: Table16 32B DPO/final rows and metric labels.',
    '.references/olmo-family/olmo-2-v3/page-048.txt': 'Full page text: Table20 GSM8K final1319 instances and evaluated forms.',
    '.references/olmo-family/olmo-2-v3/page-049.txt': 'Full page text: A1 GSM*200 used during development; no claim final full set is disjoint.',
    '.references/onpolicy-engineering/blog-2026-09-20.html': 'Identity only for fixed webpage; no full rawHTML reading this turn.',
    '.references/onpolicy-engineering/blog-2026-09-20.txt': 'Lines505-578 directly read: personalization setup,70/30 mixture, original model teacher, full QA/IF table. Rest not reread this turn.',
}


def entry(path, scope):
    raw = (ROOT / path).read_bytes()
    return {'path': path, 'bytes': len(raw), 'sha256': sha256(raw).hexdigest(), 'actual_scope': scope}


payload = {
    'schema': 'retention-review-evidence-v1', 'date': '2026-09-20',
    'status': 'bounded_source_reading_completed_not_full_research_repeat',
    'entries': [entry(path, scope) for path, scope in SCOPES.items()],
    'primary_reading_this_round': {'full_text_pages': 7, 'full_page_images': 3, 'new_whole_papers': 0,
                                  'blog_text_lines_inclusive': [505, 578]},
    'claims': [
        {'claim': 'Lab54 old198targets and new45targets; content/EOT/generation distinct',
         'source': 'comparison-v2/report.json', 'where': 'old_domain_probe.models.*.test;new_task.*.test',
         'limit': 'Stored author results, fixed output protocol; not general forgetting or independent rerun'},
        {'claim': 'ptx mitigates selected DROP175B regression but not full recovery',
         'source': '2203.02155v1', 'where': 'p56 Table14 DROP zero/fewshot; p9 equation2;p42 C4',
         'values': {'zero_shot': [27.53,13.08,15.23], 'few_shot': [35.27,27.78,33.34]},
         'limit': 'F1 under respective shot protocols; no all-ability percentage'},
        {'claim': 'OLMo232B rounded average unchanged while metrics move differently',
         'source': '2501.00656v3', 'where': 'p28 Table16; p27 Table15',
         'values': {'DPO': {'AVG':68.8,'MATH':46.8,'AE2':44.1,'Safety':91.9},
                    'final_Instruct_RLVR': {'AVG':68.8,'MATH':49.7,'AE2':42.8,'Safety':85.9}},
         'limit': 'Composite Safety is not deployment safety probability; point scores no empirical significance claim'},
        {'claim': 'Development GSM*200 overlaps final1319 GSM8K suite', 'source': '2501.00656v3',
         'where': 'p48 Table20 and p49 A1', 'limit': 'Model-selection exposure distinct from training contamination'},
        {'claim': 'HistoricalQwen3-8B QA/IF recover partly after distillation',
         'source': 'ThinkingMachines2025 On-Policy Distillation fixed2026-09-20 snapshot',
         'where': 'personalization section and table, text505-578',
         'values': [[18,85],[36,79],[41,83]],
         'limit': 'Private QA/documents; no reproduced full quality result; historical scores not2026replacement models'},
    ],
    'limits': ['No new paper downloaded merely to expand sources', 'No upstream execution/model/data downloads/API/training/GPU',
               'No whole previous research packages counted as personal full reading',
               'Synthetic arithmetic is distinct from all quoted measured results'],
}
encoded = json.dumps(payload, ensure_ascii=False, indent=2) + '\n'
if OUT.exists():
    assert OUT.read_text(encoding='utf-8') == encoded, 'Preserve existing evidence record'
else:
    OUT.write_text(encoded, encoding='utf-8')
print(json.dumps({'entries': len(SCOPES), 'source_pages_read': 7, 'page_images_viewed': 3, 'sha256': sha256(OUT.read_bytes()).hexdigest()}))
