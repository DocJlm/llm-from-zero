"""Independently recompute small saved decisions; do not import production code."""
import argparse
from collections import Counter, defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unicodedata

HERE=Path(__file__).resolve().parent
SAVED=HERE/'outputs/formal-20260920'


def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()
def load(path):return json.loads(path.read_text(encoding='utf-8'))


def pairs(groups):return {tuple(sorted(pair)) for group in groups for pair in itertools.combinations(group,2)}


def connected(ids,edges):
    adjacency={rid:set() for rid in ids}
    for a,b in edges:adjacency[a].add(b);adjacency[b].add(a)
    groups=[];left=set(ids)
    while left:
        stack=[min(left)];visited=set()
        while stack:
            rid=stack.pop()
            if rid in visited:continue
            visited.add(rid);stack.extend(adjacency[rid]-visited)
        groups.append(sorted(visited));left-=visited
    return sorted(groups)


def gramset(text,n):
    characters=[ch for ch in text if not ch.isspace()]
    return {''.join(characters[i:i+n]) for i in range(max(0,len(characters)-n+1))}


def verify():
    report=load(SAVED/'report.json');details=load(SAVED/'details.json')
    for name,value in load(SAVED/'sha256.json').items():assert sha(SAVED/name)==value,name
    for name,value in load(HERE/'predeclared-inputs.json')['sha256'].items():assert sha(HERE/name)==value,name
    assert report['identity']['program_sha256']==sha(HERE/'pipeline.py')
    config=load(HERE/'config.json')
    assert report['config']==config
    rawrows=[json.loads(line) for line in (HERE/'data/records.jsonl').read_text(encoding='utf-8').splitlines()]
    lookup={row['id']:row for row in rawrows}
    cleaned={}
    preliminary={}
    for row in rawrows:
        rid=row['id'];path=HERE/'data'/row['raw_path'];assert sha(path)==row['raw_sha256']
        if row['scenario_review']['status']!='allowed_for_exercise':
            preliminary[rid]='quarantine_provenance';continue
        try:text=path.read_bytes().decode('utf-8')
        except UnicodeDecodeError:preliminary[rid]='quarantine_encoding';continue
        # Independently derive this fixed fixture's resulting nonempty paragraphs.
        normalized=unicodedata.normalize('NFC',text).replace('\r\n','\n').replace('\r','\n')
        lines=[line.rstrip(' \t') for line in normalized.split('\n') if line.strip() not in config['drop_exact_lines']]
        output=[]
        for line in lines:
            if line or (output and output[-1]):output.append(line)
        text='\n'.join(output).strip('\n')
        if sum(not ch.isspace() for ch in text)<config['min_nonspace_chars']:
            preliminary[rid]='drop_short';continue
        cleaned[rid]=text
    assert {x['id']:x['text'] for x in details['cleaned']}==cleaned
    exact=defaultdict(list)
    for rid,text in cleaned.items():exact[text].append(rid)
    exact_groups=sorted(sorted(x) for x in exact.values())
    assert exact_groups==details['exact_groups']
    exact_reps=sorted(group[0] for group in exact_groups)
    edges=[]
    for group in exact_groups:edges.extend((group[0],rid) for rid in group[1:])
    compared=[]
    for a,b in itertools.combinations(exact_reps,2):
        ga,gb=gramset(cleaned[a],config['ngram']),gramset(cleaned[b],config['ngram'])
        inter,union=len(ga&gb),len(ga|gb)
        match=bool(union and inter*config['near_denominator']>=union*config['near_numerator'])
        compared.append({'left':a,'right':b,'kind':'near','intersection':inter,'union':union,
                         'score':inter/union if union else 0.0,'matched':match})
        if match:edges.append((a,b))
    assert compared==details['comparisons']
    components=connected(cleaned,edges)
    assert components==details['duplicate_groups']
    refs=[json.loads(line) for line in (HERE/'data/evaluation-reference.jsonl').read_text(encoding='utf-8').splitlines()]
    overlaps=[]
    for rid,text in cleaned.items():
        for ref in refs:
            common=sorted(gramset(text,8)&gramset(unicodedata.normalize('NFC',ref['text']),8))
            if common:overlaps.append({'id':rid,'reference_id':ref['id'],'matching_shingles':common})
    assert overlaps==details['overlaps']
    hits={x['id'] for x in overlaps}
    decisions=preliminary.copy();kept=set()
    exact_rep={rid:group[0] for group in exact_groups for rid in group}
    for group in components:
        for rid in group:
            if hits&set(group):decisions[rid]='quarantine_overlap'
            elif rid==min(group):decisions[rid]='keep';kept.add(rid)
            else:decisions[rid]='drop_exact' if exact_rep[rid]!=rid else 'drop_near'
    assert decisions=={x['id']:x['decision'] for x in details['audit']}
    assert dict(Counter(decisions.values()))==report['counts']
    sources=defaultdict(list)
    for rid in cleaned:sources[lookup[rid]['source_group']].append(rid)
    for group in sources.values():edges.extend((group[0],rid) for rid in group[1:])
    splits={}
    for group in connected(cleaned,edges):
        keys=sorted({lookup[rid]['source_group'] for rid in group})
        raw=(config['split_salt']+'\n'+'\n'.join(keys)).encode('utf-8')
        h=hashlib.sha256(raw).hexdigest();bucket=int(h[:16],16)%10
        split='train' if bucket<7 else 'validation' if bucket<9 else 'test'
        for rid in group:splits[rid]=split
    assert {x['id']:x['split'] for x in details['kept']}=={rid:splits[rid] for rid in kept}
    for split in ['train','validation','test']:
        rows=[json.loads(x) for x in (SAVED/f'{split}.jsonl').read_text(encoding='utf-8').splitlines()]
        assert rows==[x for x in details['kept'] if x['split']==split]
        assert len(rows)==report['split_counts'][split]
    oracle=load(HERE/'data/oracle.json')
    predicted,expected=pairs(components),pairs(oracle['duplicate_families'])
    tp,fp,fn=predicted&expected,predicted-expected,expected-predicted
    manual=load(HERE/'outputs/formal-20260920-oracle-review.json')
    assert manual['duplicate_pairs']['true_positive']==[list(x) for x in sorted(tp)]
    assert manual['duplicate_pairs']['false_positive']==[list(x) for x in sorted(fp)]
    assert manual['duplicate_pairs']['false_negative']==[list(x) for x in sorted(fn)]
    assert manual['duplicate_pairs']['precision']==len(tp)/len(predicted)
    assert manual['duplicate_pairs']['recall']==len(tp)/len(expected)
    assert manual['lost_required_ids']==sorted(set(oracle['content_to_keep'])-kept)
    assert manual['retained_reject_ids']==sorted(set(oracle['content_to_reject'])&kept)
    assert manual['contamination']=={'true_positive':sorted(hits&set(oracle['contaminated'])),
                                     'false_positive':sorted(hits-set(oracle['contaminated'])),
                                     'false_negative':sorted(set(oracle['contaminated'])-hits)}
    with tempfile.TemporaryDirectory() as tmp:
        output=Path(tmp)/'new-output'
        cmd=[sys.executable,'-X','utf8',str(HERE/'pipeline.py'),'--output',str(output)]
        result=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding='utf-8',check=True)
        archived=load(SAVED/'sha256.json')
        reproduced=load(output/'sha256.json')
        assert reproduced.keys()==archived.keys()
        for filename,value in reproduced.items():
            assert sha(output/filename)==value,filename
        replay_report=load(output/'report.json')
        assert replay_report['python']==sys.version.split()[0]
        for filename in archived:
            if filename=='report.json' and report['python']!=replay_report['python']:
                # Keep Unicode version, all identities, decisions and counts in the comparison.
                assert replay_report==dict(report,python=sys.version.split()[0]),filename
            else:
                assert reproduced[filename]==archived[filename],filename
        repeated=subprocess.run(cmd,cwd=tmp,capture_output=True,text=True,encoding='utf-8')
        assert repeated.returncode==2 and 'already exists' in repeated.stderr
    return {'status':'passed','report_sha256':sha(SAVED/'report.json'),
            'python_versions':{'archive':report['python'],'replay':replay_report['python']},
            'independent_checks':['raw/config hashes','strict decoding and normalized paragraphs','all pairwise set arithmetic',
                                  'independent graph traversal','known-reference spans','per-record decisions',
                                  'source components and split hash','saved split files','hand-labelled errors',
                                  'foreign cwd rerun; decision and split files byte identical','reject existing output'],
            'duplicate_tp_fp_fn':[len(tp),len(fp),len(fn)],
            'lost_required':manual['lost_required_ids'],'retained_reject':manual['retained_reject_ids'],
            'model_training_executed':False,'scope':'fixed constructed corpus; no web-scale quality or contamination guarantee'}


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('--output',type=Path)
    args=parser.parse_args();result=verify()
    if args.output:
        with args.output.open('x',encoding='utf-8',newline='\n') as stream:json.dump(result,stream,ensure_ascii=False,indent=2);stream.write('\n')
    print(json.dumps(result,ensure_ascii=False,indent=2))
