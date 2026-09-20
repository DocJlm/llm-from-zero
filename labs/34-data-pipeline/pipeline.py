"""A traceable, deliberately imperfect data pipeline for 22 original fixtures.

Standard library only. No networking/model training. Default prints a report;
--output creates a new directory and never overwrites an existing one.
"""
from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import hashlib
import itertools
import json
from pathlib import Path
import re
import sys
import unicodedata

HERE = Path(__file__).resolve().parent
DATA = HERE/'data'


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding='utf-8'))


def read_jsonl(path: Path) -> list[dict]:
    records=[]
    for number,line in enumerate(path.read_text(encoding='utf-8').splitlines(),1):
        if not line.strip(): raise ValueError(f'{path.name}:{number}: empty JSONL line')
        row=json.loads(line)
        if not isinstance(row,dict):raise ValueError(f'{path.name}:{number}: expected object')
        records.append(row)
    return records


def bounded_path(directory: Path, relative: str) -> Path:
    if not isinstance(relative,str) or not relative or Path(relative).is_absolute():
        raise ValueError('raw_path must be a nonempty relative path')
    root=directory.resolve()
    path=(root/relative).resolve()
    if not path.is_relative_to(root):raise ValueError('raw_path escapes data directory')
    return path


def validate_config(config: dict) -> None:
    if config.get('normalization')!='NFC':raise ValueError('this pipeline only implements NFC')
    for key in ['min_nonspace_chars','ngram','near_numerator','near_denominator','contamination_ngram']:
        if type(config.get(key)) is not int or config[key]<=0:raise ValueError(f'{key} must be positive integer')
    if config['near_numerator']>config['near_denominator']:raise ValueError('near threshold must be <= 1')
    lines=config.get('drop_exact_lines')
    if not isinstance(lines,list) or not all(isinstance(x,str) and x.strip()==x and x for x in lines):
        raise ValueError('drop_exact_lines must contain nonempty stripped strings')
    if not isinstance(config.get('split_salt'),str) or not config['split_salt']:raise ValueError('missing split_salt')
    buckets=config.get('split_buckets')
    if not isinstance(buckets,dict) or set(buckets)!={'train','validation','test'}:
        raise ValueError('split_buckets requires train/validation/test')
    if any(type(x) is not int or x<=0 for x in buckets.values()):raise ValueError('split buckets must be positive integers')


def compact(text: str) -> str:
    """Whitespace is ignored for comparison only, never rewritten in the output."""
    return ''.join(ch for ch in text if not ch.isspace())


def shingles(text: str, n: int) -> set[str]:
    if type(n) is not int or n<=0:raise ValueError('n must be a positive integer')
    text=compact(text)
    return {text[i:i+n] for i in range(len(text)-n+1)}


def similarity(left: set[str], right: set[str]) -> tuple[int,int,float]:
    intersection=len(left & right)
    union=len(left | right)
    # Empty evidence is not a match; this convention is used for all short texts.
    return intersection,union,intersection/union if union else 0.0


def clean(raw: bytes, config: dict) -> tuple[str,list[dict]]:
    text=raw.decode('utf-8',errors='strict')
    steps=[]
    normalized=unicodedata.normalize('NFC',text)
    if normalized!=text:steps.append({'operation':'unicode_NFC'})
    text=normalized.replace('\r\n','\n').replace('\r','\n')
    if text!=normalized:steps.append({'operation':'normalize_newlines'})
    output=[]
    for number,line in enumerate(text.split('\n'),1):
        if line.strip() in config['drop_exact_lines']:
            steps.append({'operation':'drop_exact_line','line':number,'text':line})
            continue
        stripped=line.rstrip(' \t')
        if stripped!=line:steps.append({'operation':'rstrip_horizontal','line':number})
        if not stripped and (not output or not output[-1]):continue
        output.append(stripped)
    # Leading indentation remains meaningful for code. Only empty edge lines go.
    result='\n'.join(output).strip('\n')
    return result,steps


class Components:
    def __init__(self, ids):self.parent={rid:rid for rid in ids}

    def find(self,rid):
        while self.parent[rid]!=rid:
            self.parent[rid]=self.parent[self.parent[rid]]
            rid=self.parent[rid]
        return rid

    def join(self,a,b):
        a,b=self.find(a),self.find(b)
        self.parent[max(a,b)]=min(a,b)

    def groups(self):
        groups=defaultdict(list)
        for rid in sorted(self.parent):groups[self.find(rid)].append(rid)
        return sorted(groups.values())


def split_for(groups: list[str], config: dict) -> tuple[str,int,str]:
    key='\n'.join(sorted(set(groups)))
    value=digest((config['split_salt']+'\n'+key).encode('utf-8'))
    bucket=int(value[:16],16)%sum(config['split_buckets'].values())
    limit=0
    for name in ['train','validation','test']:
        limit+=config['split_buckets'][name]
        if bucket<limit:return name,bucket,value
    raise AssertionError('unreachable')


def load_inputs(data: Path, config_path: Path):
    config=read_json(config_path)
    validate_config(config)
    rows=read_jsonl(data/'records.jsonl')
    if not rows:raise ValueError('records must not be empty')
    seen=set()
    for row in rows:
        for key in ['id','source_group','source_version','locator','origin','author','acquired_at','artifact_license','raw_path','raw_sha256']:
            if not isinstance(row.get(key),str) or not row[key]:raise ValueError(f'missing string field: {key}')
        if row['id'] in seen:raise ValueError(f'duplicate id: {row["id"]}')
        seen.add(row['id'])
        if not re.fullmatch(r'[A-Za-z0-9_-]+',row['id']):raise ValueError('invalid id')
        if not re.fullmatch(r'[A-Za-z0-9_-]+',row['source_group']):raise ValueError('invalid source_group')
        review=row.get('scenario_review')
        if not isinstance(review,dict) or review.get('status') not in {'allowed_for_exercise','unknown','excluded'}:
            raise ValueError(f'{row["id"]}: unknown review status')
        if not isinstance(review.get('basis'),str) or not review['basis']:raise ValueError('missing review basis')
        path=bounded_path(data,row['raw_path'])
        raw=path.read_bytes()
        if digest(raw)!=row['raw_sha256']:raise ValueError(f'{row["id"]}: raw SHA256 mismatch')
    refs=read_jsonl(data/'evaluation-reference.jsonl')
    ref_ids=set()
    for row in refs:
        if not isinstance(row.get('id'),str) or row['id'] in ref_ids:raise ValueError('bad reference id')
        if not isinstance(row.get('text'),str) or not compact(row['text']):raise ValueError('empty reference text')
        ref_ids.add(row['id'])
    return config,sorted(rows,key=lambda x:x['id']),sorted(refs,key=lambda x:x['id'])


def run(data: Path=DATA, config_path: Path=HERE/'config.json') -> dict:
    """Never opens oracle.json: labels can only be used after producing decisions."""
    config,rows,refs=load_inputs(data,config_path)
    audit=[]
    documents={}
    for row in rows:
        item={'id':row['id'],'source_group':row['source_group'],'raw_sha256':row['raw_sha256'],
              'steps':[],'clean_sha256':None,'nonspace_chars':None,'decision':None}
        audit.append(item)
        if row['scenario_review']['status']!='allowed_for_exercise':
            item['decision']='quarantine_provenance'
            item['reason']=row['scenario_review']['basis']
            continue
        raw=bounded_path(data,row['raw_path']).read_bytes()
        try:text,steps=clean(raw,config)
        except UnicodeDecodeError as error:
            item.update(decision='quarantine_encoding',reason=f'UTF-8 invalid bytes [{error.start}, {error.end})')
            continue
        item.update(steps=steps,clean_sha256=digest(text.encode('utf-8')),nonspace_chars=len(compact(text)))
        item['clean_text']=text
        if item['nonspace_chars']<config['min_nonspace_chars']:
            item.update(decision='drop_short',reason=f'nonspace_chars < {config["min_nonspace_chars"]}')
            continue
        documents[row['id']]={'id':row['id'],'source_group':row['source_group'],'text':text,
                              'clean_sha256':item['clean_sha256'],'raw_sha256':row['raw_sha256']}
    by_id={item['id']:item for item in audit}
    exact=defaultdict(list)
    for rid,doc in documents.items():exact[(doc['clean_sha256'],doc['text'])].append(rid)
    exact_groups=sorted(sorted(group) for group in exact.values())
    exact_representative={rid:group[0] for group in exact_groups for rid in group}
    representatives=[group[0] for group in exact_groups]
    groups=Components(documents)
    edges=[]
    for group in exact_groups:
        for rid in group[1:]:
            groups.join(group[0],rid)
            edges.append({'left':group[0],'right':rid,'kind':'exact','intersection':None,'union':None,'score':1.0})
    grams={rid:shingles(documents[rid]['text'],config['ngram']) for rid in representatives}
    comparisons=[]
    for left,right in itertools.combinations(sorted(representatives),2):
        inter,union,score=similarity(grams[left],grams[right])
        matched=bool(union and inter*config['near_denominator']>=union*config['near_numerator'])
        record={'left':left,'right':right,'kind':'near','intersection':inter,'union':union,'score':score,'matched':matched}
        comparisons.append(record)
        if matched:groups.join(left,right);edges.append(record.copy())
    duplicate_groups=groups.groups()
    ref_grams={r['id']:shingles(unicodedata.normalize('NFC',r['text']),config['contamination_ngram']) for r in refs}
    overlaps=[]
    for rid,doc in documents.items():
        candidate=shingles(doc['text'],config['contamination_ngram'])
        for refid,target in ref_grams.items():
            common=sorted(candidate & target)
            if common:overlaps.append({'id':rid,'reference_id':refid,'matching_shingles':common})
    hit_ids={row['id'] for row in overlaps}
    kept=[]
    for group in duplicate_groups:
        representative=min(group)
        contaminated=sorted(hit_ids & set(group))
        for rid in group:
            item=by_id[rid]
            item['duplicate_component']=group
            item['representative']=representative
            if contaminated:
                item.update(decision='quarantine_overlap',reason='known reference overlap in detected duplicate component',
                            overlap_evidence_ids=contaminated)
            elif rid==representative:
                item.update(decision='keep',reason='representative under current rules')
                kept.append(documents[rid].copy())
            else:
                item.update(decision='drop_exact' if exact_representative[rid]!=rid else 'drop_near',
                            reason='one representative per detected duplicate component')
    # Build split components over every eligible original, including duplicates.
    # A discarded copy may connect its source group to another kept paragraph.
    split_components=Components(documents)
    for group in duplicate_groups:
        for rid in group[1:]:split_components.join(group[0],rid)
    by_source=defaultdict(list)
    for rid,doc in documents.items():by_source[doc['source_group']].append(rid)
    for group in by_source.values():
        for rid in group[1:]:split_components.join(group[0],rid)
    assignment={}
    for group in split_components.groups():
        sources=sorted({documents[rid]['source_group'] for rid in group})
        name,bucket,key=split_for(sources,config)
        for rid in group:assignment[rid]={'split':name,'split_component':group,'source_groups':sources,'bucket':bucket,'split_hash':key}
    for doc in kept:
        doc.update(assignment[doc['id']])
        by_id[doc['id']].update(assignment[doc['id']])
    kept.sort(key=lambda x:x['id'])
    counts=Counter(item['decision'] for item in audit)
    split_counts=Counter(doc['split'] for doc in kept)
    identity={'program_sha256':digest(Path(__file__).read_bytes()),'config_sha256':digest(config_path.read_bytes()),
              'records_sha256':digest((data/'records.jsonl').read_bytes()),
              'reference_sha256':digest((data/'evaluation-reference.jsonl').read_bytes()),
              'raw_sha256':{row['id']:row['raw_sha256'] for row in rows}}
    report={'schema':'lab34-report-v1','python':sys.version.split()[0],'unicode_version':unicodedata.unidata_version,
            'identity':identity,'config':config,'counts':dict(sorted(counts.items())),
            'split_counts':{name:split_counts[name] for name in ['train','validation','test']},
            'raw_records':len(rows),'clean_eligible':len(documents),'exact_representatives':len(representatives),
            'kept_records':len(kept),'known_reference_hit_ids':sorted(hit_ids),
            'scope':'original synthetic candidate data; oracle not used; no model training; heuristic scores are not quality probabilities'}
    return {'report':report,'audit':audit,'cleaned':list(documents.values()),'kept':kept,
            'edges':edges,'comparisons':comparisons,'overlaps':overlaps,'exact_groups':exact_groups,
            'duplicate_groups':duplicate_groups,'source_records':rows}


def write_json(path: Path, value):
    with path.open('x',encoding='utf-8',newline='\n') as stream:
        json.dump(value,stream,ensure_ascii=False,indent=2,allow_nan=False);stream.write('\n')


def save(output: Path, result: dict) -> None:
    output.mkdir(parents=True,exist_ok=False)
    write_json(output/'report.json',result['report'])
    write_json(output/'details.json',{key:value for key,value in result.items() if key!='report'})
    for name in ['train','validation','test']:
        with (output/f'{name}.jsonl').open('x',encoding='utf-8',newline='\n') as stream:
            for row in result['kept']:
                if row['split']==name:stream.write(json.dumps(row,ensure_ascii=False)+'\n')
    write_json(output/'sha256.json',{p.name:digest(p.read_bytes()) for p in sorted(output.iterdir()) if p.is_file()})


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,default=DATA)
    parser.add_argument('--config',type=Path,default=HERE/'config.json')
    parser.add_argument('--output',type=Path)
    args=parser.parse_args()
    try:
        if args.output and args.output.exists():raise ValueError('output directory already exists')
        result=run(args.data,args.config)
        if args.output:save(args.output,result)
        print(json.dumps(result['report'],ensure_ascii=False,indent=2,allow_nan=False))
    except (OSError,ValueError,KeyError) as error:
        parser.exit(2,f'Lab34 error: {error}\n')


if __name__=='__main__':main()
