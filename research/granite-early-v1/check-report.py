"""Recalculate printed Granite report tables from the pinned PDFs, with no model weights."""
from hashlib import sha256
from pathlib import Path
import json
import re

import fitz

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
manifest = json.loads((ROOT/'research/manifests/granite-early-20261114.json').read_bytes())
snapshot = ROOT/manifest['snapshot']


def open_report(name):
    entry = next(item for item in manifest['files'] if item['file'] == name)
    path = snapshot/name
    assert sha256(path.read_bytes()).hexdigest() == entry['sha256']
    return fitz.open(path)


with open_report('granite-foundation-models.pdf') as early:
    text = early[8].get_text()
    checkpoints = [
        dict(billion_tokens=int(n), zero_shot=float(z), few_shot=float(f))
        for n, z, f in re.findall(r'granite\.13b \(base\)\s+(\d+)\s+([\d.]+)\s+([\d.]+)', text)
    ]
    assert [r['billion_tokens'] for r in checkpoints] == list(range(100, 1001, 100))
    declines = [b['billion_tokens'] for a,b in zip(checkpoints, checkpoints[1:]) if b['zero_shot'] < a['zero_shot']]
    assert declines == [400, 800]
    assert all(a['few_shot'] < b['few_shot'] for a,b in zip(checkpoints, checkpoints[1:]))
    changes = ' '.join(early[15].get_text().split())
    assert 'Grouped-query attention (GQA)' in changes and 'instead of Multi-query attention (MQA)' in changes

with open_report('granite-3-report.pdf') as later:
    text = later[14].get_text()
    sft_text, align_text = text.split('Table 5:', 1)
    groups = {}
    for name, rate, turns, tokens, ratio in re.findall(
            r'(General English|Code|Tools|Math|Multilingual|Safety)\s+(\d+)%\s+([\d.]+)\s+([\d,.]+)\s+([\d.]+)', sft_text):
        groups[name] = dict(sample_percent=int(rate), tokens_per_sample=float(tokens.replace(',', '')))
    assert len(groups) == 6 and sum(r['sample_percent'] for r in groups.values()) == 100
    average = sum(r['sample_percent']*r['tokens_per_sample']/100 for r in groups.values())
    for r in groups.values():
        r['implied_token_percent'] = round(r['sample_percent']*r['tokens_per_sample']/average, 4)
    alignment = {k:int(v) for k,v in re.findall(r'(General English|Code|Math|Safety)\s+(\d+)%', align_text.split('Table 6:')[1])}
    assert alignment == {'General English':40,'Code':25,'Math':5,'Safety':30}
    energy = []
    for name, watts, hours, mwh, tonnes in re.findall(
            r'Granite 3\.0 ([\w-]+)\s+(\d+)W\s+([\d,]+)\s+([\d.]+)\s+([\d.]+)', later[17].get_text()):
        h = int(hours.replace(',', ''))
        energy.append(dict(model=name, printed_gpu_hours=h, printed_watts=int(watts), printed_mwh=float(mwh),
                           formula_mwh=round(h*int(watts)*1.3/1_000_000, 5), printed_tonnes=float(tonnes)))
    assert len(energy) == 4
    assert 'the ground truth accuracy' in later[11].get_text()

result = dict(early_table_II=checkpoints, lower_zero_shot_at=declines, table_5_sft=groups,
              implied_mean_tokens_per_sample=round(average, 4), table_6_alignment_percent=alignment,
              table_7_published_and_recomputed=energy)
(HERE/'report-tables.json').write_bytes((json.dumps(result, indent=2)+'\n').encode())
print(json.dumps(result))
