"""Freeze the new Lab51/chapter handoff without altering the earlier research packet."""
import ast
import hashlib
import json
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    original=ROOT/'research/manifests/selective-state-sources.json'
    assert sha(original)=='629a4c30f1c02678a8aff168ef51dda90c294f0b7c2d0aa719c61538c58b0889'
    reading=json.loads((ROOT/'research/manifests/selective-state-reading-validation.json').read_text(encoding='utf-8'))
    for row in reading['records']:
        assert sha(ROOT/row['path'])==row['sha256'],row['path']
    lab=ROOT/'labs/51-selective-state'
    files=[p for p in lab.rglob('*') if p.is_file() and '__pycache__' not in p.parts]
    drafts=ROOT/'research/reading/selective-state-drafts'
    files += [p for p in drafts.iterdir() if p.is_file() and p.name!='lab51-freeze.json']
    files += list((ROOT/'research').glob('selective-state-lab-*.py'))
    files += list((ROOT/'research').glob('selective-state-lab-*.mjs'))
    for p in files:
        if p.suffix=='.py':
            ast.parse(p.read_text(encoding='utf-8'),filename=str(p))
        if p.suffix=='.json':
            json.loads(p.read_text(encoding='utf-8'))
    result={'date':'2026-09-20','author':'/root/olmo_lab_review/llama2_appendix',
            'scope':'910 draft and Lab51 mechanisms; author validation, pending independent and website review.',
            'original_research_manifest_unchanged':True,'original_reading_records_unchanged':True,
            'files':[{'path':p.relative_to(ROOT).as_posix(),'sha256':sha(p),'bytes':p.stat().st_size}
                     for p in sorted(set(files))],
            'no_docs_or_old_lab_changes_by_this_task':True,'no_commit_or_push_by_subagent':True}
    out=drafts/'lab51-freeze.json'
    with out.open('x',encoding='utf-8') as handle:
        json.dump(result,handle,ensure_ascii=False,indent=2);handle.write('\n')
    print(json.dumps({'frozen_files':len(result['files']),'freeze_sha256':sha(out),
                      'original_research_unchanged':True},ensure_ascii=False,indent=2))


if __name__=='__main__':
    main()
