"""Freeze independent 1009 reading, revisions, and report-only checks."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DEST = ROOT/'research/reading/merging-lab-independent-chapter-freeze.json'
PRODUCTS = [
    'research/merging-lab-independent-chapter-check.py',
    'research/merging-lab-independent-chapter-freeze.py',
    'research/reading/merging-lab-independent-chapter-results.json',
    'research/reading/merging-lab-independent-chapter-review.md',
    'research/reading/merging-lab-independent-chapter-read-v1.md',
    'research/reading/merging-lab-independent-chapter-read-v2.md',
]
MERGEKIT = '.references/mergekit-engineering/source/9eeb539892c6753b032ea164e818b44a8c7a401b/mergekit/'
SOURCES = [
    ('research/reading/merging-lab-independent-freeze.json','prior_independent_audit_freeze_identity'),
    ('research/reading/merging-lab-independent-core-freeze.json','prior_core_review_freeze_identity'),
    ('labs/57-model-merging/results/reference-v1/holdout/selection.json','parsed_saved_fields_only_no_Lab_execution'),
    ('labs/57-model-merging/results/reference-v1/holdout/holdout.json','parsed_saved_fields_only_no_Lab_execution'),
    ('.references/merging-primary/task-arithmetic-v3/page-005.txt','full_selected_physical_page'),
    ('.references/merging-primary/task-arithmetic-v3/page-005.png','full_selected_physical_page'),
    ('.references/ties-primary/neurips-2023/page-017.txt','full_selected_physical_page'),
    ('.references/ties-primary/neurips-2023/page-017.png','full_selected_physical_page'),
    (MERGEKIT+'merge_methods/registry.py','lines_60_95_only'),
    (MERGEKIT+'sparsify.py','lines_23_74_and_114_130_only'),
    (MERGEKIT+'merge_methods/generalized_task_arithmetic.py','lines_91_174_only'),
    ('research/reading/mergekit-engineering-notes.md','search_hits_and_lines_88_109_only'),
    ('research/reading/task-arithmetic-primary-notes.md','98.9_percent_search_hit_only'),
]


def identity(path, scope):
    b=(ROOT/path).read_bytes()
    return {'path':path,'sha256':sha256(b).hexdigest(),'bytes':len(b),'scope':scope}


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('--verify',action='store_true')
    args=parser.parse_args()
    if args.verify:
        saved=json.loads(DEST.read_text(encoding='utf-8'))
        for kind in ('products','sources'):
            for item in saved[kind]:
                assert identity(item['path'],item['scope'])==item
        print(json.dumps({'status':'verified','products':len(saved['products']),'sources':len(saved['sources'])}))
        return
    assert not DEST.exists()
    results=json.loads((ROOT/PRODUCTS[2]).read_text(encoding='utf-8'))
    assert results['status']=='passed' and results['check_count']==30
    assert identity(PRODUCTS[4],'')['sha256']=='1271d31817940bb66b01aca36c9b096eb4578a31d5aa6b3cf358e73fed81b844'
    assert identity(PRODUCTS[5],'')['sha256']=='c5182eab7241ffe08c4f27de559dbb41088d371f2e11403644471f4a984a664c'
    saved={
        'schema':'merging-lab-independent-chapter-review-v1','date':'2026-09-20',
        'status':'full v1 chapter read; 30 report-only/small-arithmetic checks passed; all five author revision hunks reviewed; no remaining revision request',
        'reviewed_candidate_original_path':'research/reading/merging-drafts/combining-adapted-models.md',
        'products':[identity(p,'independent_authored_record_or_reviewed_byte_archive') for p in PRODUCTS],
        'sources':[identity(p,scope) for p,scope in SOURCES],
        'limits':['No modification of candidate, Lab, old audit freezes, docs or formal results.','No Lab rerun, upstream API, model download, code-fence execution or website verification.','Only two additional selected original pages read; no new whole-paper or whole-upstream-code reading claim.'],
    }
    with DEST.open('x',encoding='utf-8',newline='\n') as f:
        json.dump(saved,f,ensure_ascii=False,indent=2);f.write('\n')
    print(json.dumps({'status':'created','products':len(saved['products']),'sources':len(saved['sources']),'sha256':sha256(DEST.read_bytes()).hexdigest()}))


if __name__=='__main__':
    main()
