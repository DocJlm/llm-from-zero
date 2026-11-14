"""Recalculate macro WER from printed per-task values and check the paper's comparisons."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path

from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sources = ROOT / 'research/manifests'
config = json.loads((sources / 'voxtral-understanding-config-20261114.json').read_bytes())
report = config['report']
raw = (ROOT / report['snapshot']).read_bytes()
assert sha256(raw).hexdigest() == report['sha256']
for name in ('figures', 'code'):
    filename = 'voxtral-understanding-figures-20261114.json' if name == 'figures' else 'voxtral-processor-code-20261114.json'
    inventory = json.loads((sources / filename).read_bytes())
    for file, row in inventory['files'].items():
        data = (ROOT / inventory['snapshot'] / file).read_bytes()
        assert len(data) == row['bytes'] and sha256(data).hexdigest() == row['sha256'], file
html = BeautifulSoup(raw, 'html.parser')


def rows(id):
    return [[cell.get_text(' ', strip=True) for cell in tr.select('td,th')]
            for tr in html.find(id=id).select('tr')]


def average(values):
    return str((sum(map(Decimal, values)) / len(values)).quantize(Decimal('0.00001')))


comparison = {}
for model, *values in rows('A1.T3')[2:]:
    comparison[model] = dict(english_short=average(values[:7]), english_long=average(values[7:]))
for column, id in [('fleurs', 'A1.T4'), ('mcv', 'A1.T5'), ('mls', 'A1.T6')]:
    for model, *values in rows(id)[1:]:
        name = {'Scribe': 'ElevenLabs Scribe', 'GPT-4o mini Transcribe': 'GPT4o mini Transcribe'}.get(model, model)
        entry = comparison[name]
        if column == 'mcv':
            entry['mcv_all_nine'] = average(values)
            values = values[1:]
        entry[column] = average(values)
assert Decimal(comparison['Voxtral Small']['mcv']) < Decimal(comparison['ElevenLabs Scribe']['mcv'])
assert Decimal(comparison['Voxtral Small']['mcv_all_nine']) > Decimal(comparison['ElevenLabs Scribe']['mcv_all_nine'])
table8 = rows('A1.T8')
tasks = table8[0][1:]
scores = {r[0]: list(map(Decimal, r[1:])) for r in table8[1:]}
wins = [task for task, a, b in zip(tasks, scores['Voxtral Small'], scores['GPT-4o mini Audio'], strict=True) if a > b]
assert len(wins) == 3
result = dict(scope='Arithmetic on published rounded values, no per-record predictions.', macro_wer=comparison,
              table8_small_above_gpt4o_mini_audio=wins)
(HERE / 'comparison.json').write_bytes((json.dumps(result, indent=2, ensure_ascii=False) + '\n').encode())
print(comparison['Voxtral Small'], comparison['ElevenLabs Scribe'], wins)
