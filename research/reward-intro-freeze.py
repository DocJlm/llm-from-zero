"""Freeze only this author's assigned 1006 package and exact consulted sources."""
from hashlib import sha256
import json
from pathlib import Path
import sys

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'research/reading/reward-intro-freeze.json'
PRODUCTS=[
    'research/reading/preference-drafts/preferences-and-reward-models.md',
    'research/reading/reward-intro-fixture.json',
    'research/reading/reward-intro-design.md',
    'research/reward-intro-experiment.py',
    'research/reading/reward-intro-results.json',
    'research/reward-intro-author-check.py',
    'research/reading/reward-intro-author-checks.json',
    'research/reward-intro-math.mjs',
    'research/reading/reward-intro-math.json',
    'research/reading/reward-intro-source-reading.md',
    'research/reading/reward-intro-handoff.md',
    'research/reward-intro-freeze.py',
]
PAPER='.references/instruction-tuning-primary/instructgpt-v1/'
PROJECT='.references/instruction-tuning-primary/projects/instructgpt/5c0534c78136809ab0118c5c1b74d159befa2467/'
SOURCES=[PAPER+'2203.02155v1.pdf']+[PAPER+f'page-{p:03}.txt' for p in [7,8,9,12,26,33,36,37,40,41,42]]+[PAPER+f'page-{p:03}.png' for p in [8,41,42]]+[PROJECT+'README.md',PROJECT+'model-card.md']
DEPENDENCIES=['research/reading/instruction-tuning-primary-instructgpt.md']

def entry(path):
    data=(ROOT/path).read_bytes()
    return {'path':path,'bytes':len(data),'sha256':sha256(data).hexdigest()}

def main():
    assert sys.argv[1:] in ([],['--verify'])
    chapter_sha=entry(PRODUCTS[0])['sha256']
    numerical=json.loads((ROOT/'research/reading/reward-intro-results.json').read_text(encoding='utf-8'))
    author=json.loads((ROOT/'research/reading/reward-intro-author-checks.json').read_text(encoding='utf-8'))
    maths=json.loads((ROOT/'research/reading/reward-intro-math.json').read_text(encoding='utf-8'))
    assert chapter_sha==author['chapter_sha256']==maths['chapter_sha256']
    assert entry(PRODUCTS[1])['sha256']==numerical['fixture_sha256']
    assert entry(PRODUCTS[3])['sha256']==numerical['experiment_sha256']
    assert entry(PRODUCTS[4])['sha256']==author['experiment_result_sha256']
    assert entry(PRODUCTS[5])['sha256']==author['checker_sha256']
    assert numerical['passed'] and numerical['check_count']==20 and len(numerical['finite_differences'])==13
    assert author['passed'] and author['check_count']==18 and len(author['printed_blocks'])==2
    assert maths['passed'] and [maths[k] for k in ['display','inline','answers']]==[15,53,6]
    assert entry(PRODUCTS[1])['sha256']=='322b3ae1fb9a4ebee61991d020317079142306cf9de2ae469815d2ef13a268b4'
    assert entry(PRODUCTS[2])['sha256']=='eb0a06a40e31efdeb60cdc991f69b9b8ca19963010da5f44d480803e34af1936'
    assert entry(SOURCES[0])['sha256']=='c1984bb50a5b90fddb895fdc3a0f72e5bc977148c9f63ef6040cbe7a3e1f0d98'
    assert entry(SOURCES[-2])['sha256']=='8ba860f7ffca02a147f4148589fc757391c94d6ba86fff94192de96c86b3ccb1'
    assert entry(SOURCES[-1])['sha256']=='4b71d6a227ebc045900efb3e4c37b7ec61de285d71fe26db5a6c6c5c45237ce1'
    payload={'schema':'reward-intro-freeze-v1','status':'author-frozen-root-review-pending',
             'products':[entry(p) for p in PRODUCTS],'sources':[entry(p) for p in SOURCES],
             'dependencies':[entry(p) for p in DEPENDENCIES],
             'checks':{'experiment_checks':20,'finite_difference_coordinates':13,'max_fd_error':max(r['error'] for r in numerical['finite_differences']),
                       'author_checks':18,'printed_python_blocks':2,'display_math':15,'inline_math':53,'answers':6},
             'actual_source_scope':{'paper_txt_full_pages':[7,8,9,12,26,33,36,37,40,41,42],'paper_png_full_pages':[8,41,42],
                                    'official_files_full':['README.md','model-card.md'],'paper_full_reread':False,'collaborator_full_read_not_claimed':True},
             'limits':['No real LLM training, model downloads or hardware measurement','No docs/labs/old freeze edits','Root content and website acceptance pending','No Git commit/push by this author']}
    encoded=json.dumps(payload,ensure_ascii=False,indent=2)+'\n'
    if OUT.exists():
        assert OUT.read_text(encoding='utf-8')==encoded,'Frozen package differs; do not overwrite'
        status='verified_existing'
    else:
        assert sys.argv[1:]!=['--verify'],'Freeze does not yet exist'
        OUT.write_text(encoded,encoding='utf-8');status='created'
    print(json.dumps({'status':status,'products':len(PRODUCTS),'sources':len(SOURCES),'dependencies':len(DEPENDENCIES),
                      'freeze_sha256':entry('research/reading/reward-intro-freeze.json')['sha256'],'chapter_sha256':chapter_sha},ensure_ascii=False))

if __name__=='__main__': main()
