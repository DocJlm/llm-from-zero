"""Strict response join and published literal-recall rule. No model calls or dataset download."""
from pathlib import Path
import argparse,ast,hashlib,json,sys

PINNED_SCORER_SHA256='446bfeee5dfbbbb7a6d7fe098b1d8c39229d95b9bd9522469b68cb1d23ffed40'

def sha(data):return hashlib.sha256(data).hexdigest()
def jsonl(path):
    rows=[]
    for line_number,line in enumerate(Path(path).read_text(encoding='utf-8').splitlines(),1):
        if not line.strip():raise ValueError(f'blank JSONL row at {line_number}')
        row=json.loads(line)
        if not isinstance(row,dict):raise ValueError(f'JSONL row {line_number} must be object')
        rows.append(row)
    if not rows:raise ValueError('empty JSONL file')
    return rows

def case_id(row):
    if set(row)!={'messages','label','length_class'}:raise ValueError('dataset requires exactly messages,label,length_class')
    messages=row['messages']
    if not isinstance(messages,list) or not messages:raise ValueError('nonempty messages list required')
    for m in messages:
        if not isinstance(m,dict) or set(m)!={'role','content'} or m['role'] not in {'user','assistant','system'} or not isinstance(m['content'],str):raise ValueError('invalid message')
    if messages[-1]['role']!='user':raise ValueError('final message must be user')
    if not isinstance(row['label'],str) or not row['label']:raise ValueError('nonempty label required')
    if type(row['length_class']) is not int or row['length_class']<1:raise ValueError('positive integer length_class required')
    return sha(json.dumps(row,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode())

def load_parts(source):
    raw=Path(source).read_bytes()
    if sha(raw)!=PINNED_SCORER_SHA256:raise ValueError('upstream scorer does not match the fixed reviewed SHA256')
    tree=ast.parse(raw.decode('utf8'));fn=next(n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='modify_gt')
    match=fn.body[0];parts={}
    if not isinstance(match,ast.Match):raise ValueError('unrecognized label mapping')
    for c in match.cases:
        if not isinstance(c.pattern,ast.MatchValue):continue
        label=ast.literal_eval(c.pattern.value);assignment=c.body[0]
        if not isinstance(assignment,ast.Assign):raise ValueError('unrecognized component assignment')
        value=ast.literal_eval(assignment.value)
        if not isinstance(label,str) or not isinstance(value,list) or not value or any(not isinstance(x,str) or not x for x in value):raise ValueError('invalid component mapping')
        parts[label]=value
    if len(parts)!=20:raise ValueError('expected20 reviewed labels')
    return parts

def literal_recall(response,label,language,parts):
    if language not in {'english','chinese'}:raise ValueError('unsupported language')
    if label not in parts:raise ValueError('unknown label')
    if language=='english' and any(x in response.lower() for x in ['sorry','no previous conversation']):return 0.0
    if language=='chinese' and any(x in response for x in ['抱歉','没有之前的对话']):return 0.0
    return sum(component in response for component in parts[label])/len(parts[label])

def evaluate(dataset,responses,language,parts,response_kind):
    if not isinstance(dataset,list) or not dataset:raise ValueError('nonempty dataset list required')
    if not isinstance(responses,list):raise ValueError('responses must be a list')
    if response_kind not in {'synthetic_control','model_output'}:raise ValueError('explicit response kind required')
    cases={}
    for row in dataset:
        key=case_id(row)
        if key in cases:raise ValueError('duplicate dataset case_id')
        cases[key]=row
    by_id={}
    for row in responses:
        if set(row)!={'case_id','response'} or not isinstance(row['case_id'],str) or not isinstance(row['response'],str):raise ValueError('responses require exactly string case_id,response')
        if row['case_id'] in by_id:raise ValueError('duplicate response case_id')
        by_id[row['case_id']]=row['response']
    if set(by_id)!=set(cases):raise ValueError(f'response ID mismatch: missing={len(set(cases)-set(by_id))}, extra={len(set(by_id)-set(cases))}')
    scores=[]
    for key,row in cases.items():
        response=by_id[key];score=literal_recall(response,row['label'],language,parts)
        scores.append({'case_id':key,'length_class':row['length_class'],'response_sha256':sha(response.encode()),'empty_response':response=='','score':score})
    return {'response_kind':response_kind,'language':language,'cases':scores,'mean_literal_recall':sum(x['score'] for x in scores)/len(scores),
        'empty_responses':sum(x['empty_response'] for x in scores),'model_calls_by_this_program':0,'warning':'Synthetic controls are not model results. Literal matching is case sensitive, does not understand negation, and applies the reviewed apology override. length_class is an upstream bucket, not a measured token count.'}

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--dataset',required=True);ap.add_argument('--responses',required=True);ap.add_argument('--upstream-score',required=True)
    ap.add_argument('--language',choices=['english','chinese'],required=True);ap.add_argument('--response-kind',choices=['synthetic_control','model_output'],required=True);ap.add_argument('--out',required=True);args=ap.parse_args()
    target=Path(args.out)
    if target.exists():raise ValueError('output already exists; no overwrite')
    parts=load_parts(args.upstream_score);report=evaluate(jsonl(args.dataset),jsonl(args.responses),args.language,parts,args.response_kind)
    report['provenance']={name:sha(Path(getattr(args,name)).read_bytes()) for name in ['dataset','responses','upstream_score']};report['provenance']['script']=sha(Path(__file__).read_bytes())
    target.mkdir(parents=True);(target/'scores.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
    print(json.dumps({'cases':len(report['cases']),'response_kind':report['response_kind'],'mean_literal_recall':report['mean_literal_recall']}))

if __name__=='__main__':
    try:main()
    except (ValueError,KeyError,StopIteration,OSError) as e:raise SystemExit(str(e))
