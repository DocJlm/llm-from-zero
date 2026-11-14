"""Recalculate differences from numeric chart series in the pinned announcement."""
from decimal import Decimal
from hashlib import sha256
import json
from pathlib import Path
from bs4 import BeautifulSoup

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
m = json.loads((ROOT/'research/manifests/voxtral3-intake-20261114.json').read_bytes())
raw = (ROOT/m['snapshot']/'announcement.html').read_bytes()
assert sha256(raw).hexdigest() == m['files']['announcement.html']['sha256']
page = BeautifulSoup(raw,'html.parser')
plots = {d['title']:d for tag in page.select('mistral-block-chart script') if (d:=json.loads(tag.get_text()))}
assert len(plots)==9
def series(title):
    d=plots[title]
    return {s['name']:dict(zip(d['categories'], s['values'], strict=True)) for s in d['series']}

recall=series('Keyphrase Recall')
gains={model:str(Decimal(str(after))-Decimal(str(recall['Without Context'][model])))
       for model,after in recall['With Context'].items()}
assert gains['Voxtral Small Transcribe 3']=='13.2'
forced=series('FLEURS 45 Forced vs Inferred')
assert (forced['Forced']['Voxtral Small Transcribe 3'],forced['Inferred']['Voxtral Small Transcribe 3'])==(4,4.1)
tts={name:next(p['y'] for p in d['points'] if p['label']=='Voxtral TTS') for name,d in plots.items() if d['type']=='scatter'}
assert len(tts)==4 and tts['Pronunciation control: quality per dollar']==86.83
out=dict(titles=list(plots), term_recall_gain_points=gains, tts_plotted_scores=tts,
         offline_languages=plots['FLEURS 45 Forced vs Inferred']['source'].split('Languages: ')[1].split(', '),
         realtime_languages=plots['FLEURS 35']['source'].split('Languages: ')[1].split(', '))
assert len(out['offline_languages'])==45 and len(out['realtime_languages'])==35
(HERE/'chart-results.json').write_bytes((json.dumps(out,indent=2)+'\n').encode())
print(gains,tts)
