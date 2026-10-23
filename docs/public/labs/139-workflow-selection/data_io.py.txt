from pathlib import Path
from common import load,read_lines,file_sha,digest,VOCAB

def verify_package(root):
    root=Path(root);manifest=load(root/'split-manifest.json')
    expected={s+'/'+f for s in ['train','dev','test'] for f in ['worlds.jsonl','tasks.jsonl','answer-keys.jsonl']}
    if manifest['schema']!='archive-data-v1' or set(manifest['files'])!=expected:raise ValueError('Manifest file set')
    for rel,sha in manifest['files'].items():
        if file_sha(root/rel)!=sha:raise ValueError('Dataset SHA mismatch: '+rel)
    if load(root/'vocab.json')!=VOCAB or manifest['vocab_sha256']!=digest(VOCAB):raise ValueError('Vocabulary mismatch')
    return manifest
def visible(root,split):
    if split not in ['train','dev','test']:raise ValueError('Unknown split')
    root=Path(root)/split
    return {w['world_id']:w for w in read_lines(root/'worlds.jsonl')},read_lines(root/'tasks.jsonl')
def answer_keys(root,split):
    if split not in ['train','dev','test']:raise ValueError('Unknown split')
    rows=read_lines(Path(root)/split/'answer-keys.jsonl')
    if len({x['task_id'] for x in rows})!=len(rows):raise ValueError('Duplicate answer key')
    return {x['task_id']:x['answer'] for x in rows}
