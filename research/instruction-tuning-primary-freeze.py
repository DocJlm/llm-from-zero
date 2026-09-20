"""Verify acquired identities; record actual read ranges; freeze the bounded research bundle."""
from pathlib import Path
import argparse
from datetime import datetime, timezone
import hashlib
import json
import re

ROOT=Path(__file__).resolve().parents[1]


def ident(path):
    data=path.read_bytes()
    return {'path':path.relative_to(ROOT).as_posix(),'bytes':len(data),
            'sha256':hashlib.sha256(data).hexdigest()}


def check(record):
    current=ident(ROOT/record['path'])
    assert current['sha256']==record['sha256'],current['path']
    assert current['bytes']==record['bytes'],current['path']


def write_new(path,obj):
    with path.open('x',encoding='utf-8') as f:
        json.dump(obj,f,ensure_ascii=False,indent=2)
        f.write('\n')


def reading():
    acquisition=json.loads((ROOT/'research/manifests/instruction-tuning-primary-acquisition.json').read_text(encoding='utf-8'))
    projects=json.loads((ROOT/'research/manifests/instruction-tuning-primary-projects.json').read_text(encoding='utf-8'))
    ledger=(ROOT/'research/reading/instruction-tuning-primary-ledger.md').read_text(encoding='utf-8')
    sections=[ledger.split('## InstructGPT v1')[1].split('## LIMA v1')[0],
              ledger.split('## LIMA v1')[1].split('## 官方项目')[0]]
    papers=[]
    acquired=[]
    for paper,section in zip(acquisition['papers'],sections):
        rows={int(n):(scope,note) for n,scope,note in re.findall(r'^\|(\d+)\|([^|]+)\|([^|]+)\|$',section,re.M)}
        assert set(rows)==set(range(1,paper['page_count']+1))
        check(paper['pdf']);acquired.append(paper['pdf'])
        pages=[]
        for page in paper['pages']:
            for kind in ('text','image'):
                check(page[kind]);acquired.append(page[kind])
            n=page['physical_page'];scope,note=rows[n]
            assert 'TXT全文' in scope
            text_path=ROOT/page['text']['path']
            pages.append({'physical_page':n,'body_read':'full_extracted_text',
                'text_read_lines':[1,len(text_path.read_text(encoding='utf-8').splitlines())],
                'page_image_visually_read':'PNG' in scope,'text':page['text'],'image':page['image'],
                'concrete_observation':note})
        papers.append({'name':paper['name'],'arxiv_version':paper['arxiv_version'],
            'pdf':paper['pdf'],'full_text_pages_read':len(pages),
            'visual_pages':[p['physical_page'] for p in pages if p['page_image_visually_read']],
            'pages':pages})
    for record in projects['artifacts']:
        if 'path' in record:
            check(record);acquired.append({k:record[k] for k in ('path','bytes','sha256')})
    out={'recorded_utc':datetime.now(timezone.utc).isoformat(),'reader':'/root/olmo_lab_review',
        'papers':papers,'acquired_identity_checks':len(acquired),
        'official_project_read_scope':{
            'instructgpt':{'commit':projects['instructgpt_commit'],
                'README.md':{'lines':[1,15],'scope':'full'},'model-card.md':{'lines':[1,79],'scope':'full'},
                'tree.txt':{'lines':[1,10],'scope':'full file inventory only; eight CSV contents not read'},
                'training_code':'none in pinned public tree; no third-party implementation substituted'},
            'lima':{'revision':projects['lima_dataset_revision'],
                'author-project-index.html':{'lines':[644,670],'scope':'LIMA card and link only; other site projects not read'},
                'api_metadata':'full one-line JSON','tree':'full five-entry JSON',
                'public_card':'full short rendered web card; raw fixed README returned HTTP401, not acquired',
                'lima.py':'listed only; not read; no authentication/terms accepted','train_test_data':'not acquired/read'}},
        'boundaries':['References listed in papers are not counted as read original works.',
                      'Acquisition is separate from reading; original acquisition status is unchanged.',
                      'No model weights, training, cloud GPU, or product-quality reproduction.',
                      'Public model cards and file inventories are not official training source code.'],
        'checked_source_artifacts':acquired}
    dest=ROOT/'research/manifests/instruction-tuning-primary-reading.json'
    write_new(dest,out)
    print(json.dumps({'manifest':ident(dest),'source_checks':len(acquired),
        'papers':[{'name':p['name'],'text_pages':p['full_text_pages_read'],'visual_pages':len(p['visual_pages'])} for p in papers]},ensure_ascii=False))


def freeze():
    read=json.loads((ROOT/'research/manifests/instruction-tuning-primary-reading.json').read_text(encoding='utf-8'))
    for item in read['checked_source_artifacts']:
        check(item)
    paths=[]
    for folder in ('research','research/reading','research/manifests'):
        for p in (ROOT/folder).glob('instruction-tuning-primary-*'):
            if p.is_file() and p.name!='instruction-tuning-primary-freeze.json':
                paths.append(p)
    records=[ident(p) for p in sorted(paths)]
    result=json.loads((ROOT/'research/reading/instruction-tuning-primary-arithmetic.json').read_text(encoding='utf-8'))
    assert result['source_script_sha256']==ident(ROOT/'research/instruction-tuning-primary-arithmetic.py')['sha256']
    assert result['toy_causal_assistant_mask']['directional_error']<1e-9
    out={'frozen_utc':datetime.now(timezone.utc).isoformat(),'status':'bounded primary research complete; not a released chapter or training reproduction',
        'artifacts':records,'artifact_count':len(records),'checked_source_artifacts':len(read['checked_source_artifacts']),
        'reading_manifest':ident(ROOT/'research/manifests/instruction-tuning-primary-reading.json'),
        'remaining_unknowns':['Exact official prompt-token loss mask and padding/packing implementation for both papers.',
            'LIMA gated raw README/loader/data not obtained; no training implementation inspected.',
            'InstructGPT public evaluation CSV contents not inspected; no official training source exists in the pinned tree.']}
    target=ROOT/'research/reading/instruction-tuning-primary-freeze.json'
    write_new(target,out)
    # Verify immediately using the written manifest, not the in-memory source list.
    saved=json.loads(target.read_text(encoding='utf-8'))
    for item in saved['artifacts']:
        check(item)
    print(json.dumps({'freeze':ident(target),'artifact_checks':len(saved['artifacts']),
                      'source_identity_checks':saved['checked_source_artifacts']},ensure_ascii=False))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['reading','freeze'])
    args=p.parse_args()
    reading() if args.mode=='reading' else freeze()
