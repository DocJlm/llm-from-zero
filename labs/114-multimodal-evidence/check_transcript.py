"""Check two preserved ASR responses and look up exact, possibly overlapping, Unicode spans."""
from hashlib import sha256
from pathlib import Path
import argparse
import json

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT/'docs/.vitepress/theme/data/evidence-asr.json'
RECORDS = ROOT/'research/first-edition-review/part16-lab114-speech'


def spans(text, quote):
    if not quote:
        raise ValueError('empty quote')
    return [[i, i+len(quote)] for i in range(len(text)) if text.startswith(quote,i)]


def load():
    cases = json.loads(DATA.read_bytes())
    if set(cases) != {'B5','B6'}:
        raise ValueError('clip list')
    for key, case in cases.items():
        raw = (RECORDS/(key+'-response.json')).read_bytes()
        if sha256(raw).hexdigest()!=case['response_sha256']:
            raise ValueError('response SHA mismatch '+key)
        result = json.loads(raw)
        if result['language']!='zh' or result['text']!=case['transcript']:
            raise ValueError('stored text differs')
        if spans(result['text'],case['quote'])!=case['matching_characters'] or spans(result['text'],case['edited']):
            raise ValueError('recorded quote mismatch')
        if case['frames']!=[0,{'B5':302640,'B6':219840}[key]] or case['rate']!=16000:
            raise ValueError('incorrect parent window')
    return cases


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--clip',choices=['B5','B6'])
    p.add_argument('--quote')
    a=p.parse_args()
    if a.quote is not None and not a.clip:
        p.error('specify --clip with --quote')
    for key,c in load().items():
        if a.clip and key!=a.clip:
            continue
        for q in ([a.quote] if a.quote is not None else [c['quote'],c['edited']]):
            matches=spans(c['transcript'],q)
            print(json.dumps(dict(clip=key, quote=q, matches=matches, parent_sample_frames=c['frames'],
                                  word_timestamps=None, surrounding_text=[
                                      c['transcript'][max(0,i-6):j+6] for i,j in matches]),
                             ensure_ascii=False))


if __name__=='__main__':
    main()
