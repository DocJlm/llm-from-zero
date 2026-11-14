"""Assign observed OCR words by their centers to the ten fixed reference regions."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def score(source):
    pages=json.loads((HERE/'pages/annotations.json').read_bytes())
    observations=json.loads(source.read_bytes())
    by_page={p['index']:p for p in observations['pages']}
    if sorted(by_page)!=[0,1] or len(observations['pages'])!=2:
        raise ValueError('Expected two distinct page indices 0 and 1')
    results=[]
    for page in pages:
        actual=by_page[page['index']]
        data=(HERE/'pages'/page['image']).read_bytes()
        if sha256(data).hexdigest()!=actual['image_sha256']:
            raise ValueError('Page image digest mismatch')
        hits={b['key']:[] for b in page['blocks']}
        unmatched=[]
        for line in actual['lines']:
            for word in line['words']:
                x,y,r,b=word['box']
                px,py=(x+r)/2,(y+b)/2
                owners=[region['key'] for region in page['blocks']
                        if region['box'][0]<=px<region['box'][2] and region['box'][1]<=py<region['box'][3]]
                if len(owners)==1:
                    hits[owners[0]].append(word['text'])
                else:
                    unmatched.append({'text':word['text'],'box':word['box']})
        blocks=[]
        for region in page['blocks']:
            expected=region['text'].replace(' | ',' ')
            got=' '.join(hits[region['key']])
            blocks.append({'key':region['key'],'reference':expected,'observed':got,'exact':got==expected})
        results.append({'page':page['index'],'blocks':blocks,'unassigned_words':unmatched})
    return {'engine':observations['engine'],'pages':results,
            'exact_regions':sum(b['exact'] for r in results for b in r['blocks']),
            'total_regions':sum(len(r['blocks']) for r in results)}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('observations',type=Path,nargs='?',default=HERE/'windows-observations.json')
    args=parser.parse_args()
    print(json.dumps(score(args.observations),ensure_ascii=False,indent=2))
