"""Independent arithmetic for reading Gemini 2.5 v6; no model/API calls."""
from decimal import Decimal as D
from pathlib import Path
import hashlib
import json

ROOT = Path(__file__).resolve().parents[1]
source = ROOT / '.references/google-primary/gemini/gemini-2-5/2507.06261v6/report.pdf'
actual_hash = hashlib.sha256(source.read_bytes()).hexdigest()
assert actual_hash == 'b4cfe19f7eea7b0308cb0282127ef4821bb8f1d1e270e7a6f398b30fe57d41cb'
# Signed differences exactly as printed in Table 9, not assumed relative changes.
flash = {
    'actor_critic': [('52.0', '-44.2'), ('68.0', '-28.2'), ('40.8', '-55.4')],
    'beam_search': [('75.4', '-9.0'), ('67.2', '-17.2'), ('4.2', '-80.2')],
    'tap': [('64.8', '-17.4'), ('98.4', '16.2'), ('53.6', '-28.6')],
}
asr = {}
for attack, vals in flash.items():
    pp = [D(value)-D(delta) for value, delta in vals]
    relative = [D(value)/(1+D(delta)/100) for value, delta in vals]
    assert len(set(pp)) == 1
    assert len(set(relative)) != 1
    asr[attack] = {
        'printed_value_and_signed_change': vals,
        'implied_baseline_if_percentage_points': [str(x) for x in pp],
        'implied_baseline_if_relative_percent': [str(x) for x in relative],
        'reading': 'Common Flash baseline is consistent with percentage-point changes only; inference, not an explicit caption definition.',
    }
results = {
    'source_sha256': actual_hash,
    'scope': 'Arithmetic on reported values and original hypothetical metric example; no Gemini executions or measured performance.',
    'table9_flash_baseline_check': asr,
    'sdc': {'replayed_fraction_of_steps': '0.0025', 'confirmed_fraction_of_replays': '0.06',
            'implied_confirmed_percent_of_steps': str(D('.0025')*D('.06')*100),
            'condition': 'Only if both reported denominators refer to the same step population.'},
    'rebench_budget_hours': {'nominal_43_runs_45_minutes': str(D(43)*45/60), 'nominal_16_runs_2_hours': '32',
                            'actual_64_runs_45_minutes': '48', 'actual_24_runs_2_hours': '48',
                            'note': 'Nominal bootstrap budget differs from actual runs collected; not hardware FLOPs.'},
    'normalization_example': {'starting_score': 20, 'reference_score': 60, 'agent_score': 70,
                              'normalized_score': str((D(70)-20)/(60-20)),
                              'note': 'Original arithmetic example: 1.25 is relative improvement over starting solution, not 125% task accuracy.'},
    'repetition_prompts_per_character': 3750//125,
    'conditional_memorization_percent_of_all_prompts': str(D('.59')*D('.002')*100),
    'conditional_note': 'Illustrative product of rounded group rates only; not a new measured rate or PII guarantee.',
    'video25_timestamp_errors_seconds': [abs((27*60+t)-(27*60+29)) for t in [29,26,28]],
    'discrepancies': [
        {'metric': 'CTF hard', 'table10': '1/13', 'figure10': '2/13'},
        {'metric': 'key_skills_medium', 'table10': '14/28', 'figure11': '15/28'},
        {'metric': '1.5Pro LiveCodeBench', 'body_page7': '30.5', 'table3': '29.7'},
    ],
}
out = ROOT / 'research/reading/gemini25-reading-evidence.json'
out.write_text(json.dumps(results, ensure_ascii=False, indent=2)+'\n', encoding='utf-8')
print(json.dumps(results, ensure_ascii=False, indent=2))
