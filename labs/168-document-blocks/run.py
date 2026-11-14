"""Audit the original notice against controlled variations of its block records."""
import argparse
from copy import deepcopy
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CASES = ('reference','missing_confidence','swapped_roles','wrong_page',
         'column_order','lost_colspan','wrong_time','missing_title')


def candidate(pages, case):
    blocks = deepcopy([b for page in pages for b in page['blocks']])
    for block in blocks:
        block['confidence'] = 0.99
    if case == 'missing_confidence':
        for block in blocks:
            del block['confidence']
    elif case == 'swapped_roles':
        blocks[0]['type'], blocks[1]['type'] = blocks[1]['type'], blocks[0]['type']
    elif case == 'wrong_page':
        blocks[6]['page'] = 0
    elif case == 'column_order':
        blocks[2], blocks[3] = blocks[3], blocks[2]
    elif case == 'lost_colspan':
        blocks[4]['cells'][0]['colspan'] = 1
    elif case == 'wrong_time':
        blocks[8]['text'] = '18:00'
    elif case == 'missing_title':
        del blocks[6]
    elif case != 'reference':
        raise ValueError(case)
    return blocks


def audit(pages, blocks):
    expected = [b for page in pages for b in page['blocks']]
    # Detection and matching are held fixed: the authored page/region ID is
    # retained even when the candidate's claimed page or role is incorrect.
    identifiers = [f"{b['page']}:{b['key']}" for b in expected]
    expected_by_id = dict(zip(identifiers, expected))
    submitted = [b['source_id'] for b in blocks]
    if len(set(submitted)) != len(submitted) or set(submitted) - set(identifiers):
        raise ValueError('Duplicate or unknown source region')
    errors = {'coverage':sorted(set(identifiers)-set(submitted)),
              'text':[], 'role':[], 'location':[], 'table':[], 'order':[]}
    for b in blocks:
        tag=b['source_id']
        original=expected_by_id[tag]
        for metric, field in [('text','text'),('role','type'),('table','cells')]:
            if b.get(field) != original.get(field):
                errors[metric].append(tag)
        if (b['page'], b['box']) != (original['page'], original['box']):
            errors['location'].append(tag)
    if submitted != identifiers:
        errors['order'] = [tag for i,tag in enumerate(identifiers)
                           if i >= len(submitted) or submitted[i] != tag]
    return {'errors':errors, 'present':len(submitted), 'expected':len(identifiers),
            'missing_confidence':sum('confidence' not in b for b in blocks)}


def evaluate(case):
    pages=json.loads((ROOT/'pages/annotations.json').read_bytes())
    for p in pages:
        for b in p['blocks']:
            b['source_id']=f"{p['index']}:{b['key']}"
    blocks=candidate(pages,case)
    return {'case':case, **audit(pages,blocks)}


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--case', choices=CASES)
    args=parser.parse_args()
    selected=[args.case] if args.case else CASES
    print(json.dumps([evaluate(name) for name in selected],indent=2))
