"""Check seven synthesis settings against text, preserve all outcomes, and bind the two selected examples."""
from pathlib import Path
import json
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from check import ROOT,HERE,SPEC,read,sha,provenance,check_clips,text_only

CHOICE={'speech-main':'read-d','speech-correction':'read-b'}


def compare(work):
    spec=provenance(work)
    path=HERE/'pilots.json'
    previous=read(path)
    assert previous['spec']==sha(SPEC)
    assert all(sha(HERE/k)==h for k,h in previous['code'].items())
    reports={label:check_clips(work,work/label,HERE/'cadence.py') for label in
             ('read-a','read-b','read-c','read-d')}
    result=dict(pilots=sha(path),runs=reports,selected={},human_review='not_in_this_check',
                program=sha(Path(__file__)),synthesizer=sha(HERE/'cadence.py'),
                selection_used_asr=True,word_alignment=False,public_release=False)
    for label in reports:
        data=read(work/label/'generation.json')
        assert data['helper']==sha(HERE/'synthesize.py') and data['audit']==sha(HERE/'check.py')
        for entry,script in zip(data['results'],read(ROOT/spec['source'])['items'],strict=True):
            assert entry['id']==script['id']
            assert text_only(''.join(c['text'] for c in entry['clauses']))==text_only(script['intended_text'])
    for key,label in CHOICE.items():
        repeat='repeat-'+label[-1]
        for name in ['generation.json','speech-main.wav','speech-correction.wav','sense.json']:
            assert (work/label/name).read_bytes()==(work/repeat/name).read_bytes()
        clip,=[r for r in reports[label]['clips'] if r['id']==key]
        assert clip['same_without_punctuation'] and clip['tiny']['text']!=clip['sense']
        assert clip['sha256'] not in {control['sha256'] for control in previous['controls']}
        chunks=read(work/label/'generation.json')['results']
        selected,=[r for r in chunks if r['id']==key]
        result['selected'][key]=dict(folder=label,repeated=repeat,sha256=clip['sha256'],
            samples=clip['samples'],frames=clip['frames'],positions=clip['positions'],
            text_calls=[{k:c[k] for k in ('text','start','end')} for c in selected['clauses']])
    candidates=[c for r in [*previous['runs'].values(),*reports.values()] for c in r['clips']]
    assert len(candidates)==len({c['sha256'] for c in candidates})==14
    result['matched_without_punctuation']={key:[label for label,run in {**previous['runs'],**reports}.items()
                                               if any(r['id']==key and r['same_without_punctuation'] for r in run['clips'])]
                                           for key in CHOICE}
    (HERE/'comparison.json').write_bytes((json.dumps(result,ensure_ascii=False,indent=2)+'\n').encode())
    print(result['matched_without_punctuation'])
    for key,value in result['selected'].items():
        print(key,value['samples'],value['frames'],value['positions'],value['sha256'])


if __name__=='__main__':
    if not __debug__ or len(sys.argv)!=2:
        raise SystemExit('Expected one private directory and assertions')
    compare(Path(sys.argv[1]).resolve(strict=True))
