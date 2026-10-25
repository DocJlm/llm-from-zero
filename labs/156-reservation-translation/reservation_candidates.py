"""Input-only candidate preparation and contract-based selection. No semantic oracle."""
from collections import Counter
from pathlib import Path
import copy,hashlib,json,re,time
from reservation_io import validate_input,read_jsonl,tokenize
from protocol_contract import check_json_contract,strict_json,ContractError,PLACEHOLDER

COUNT=4
def canonical(x):return json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'),allow_nan=False)
def sha_bytes(data):return hashlib.sha256(data).hexdigest()
def content_hash(row):return sha_bytes(canonical({k:v for k,v in row.items() if k!='id'}).encode())
def write_rows(path,rows):
    with Path(path).open('x',encoding='utf8',newline='\n') as f:
        for row in rows:f.write(canonical(row)+'\n')
def validate_candidates(row,record):
    validate_input(row)
    if set(record)!={'id','instruction_lang','input_content_sha256','origin','candidates'}:raise ValueError('candidate record schema')
    if (record['id'],record['instruction_lang'])!=(row['id'],row['instruction_lang']) or record['input_content_sha256']!=content_hash(row):raise ValueError('candidate input identity/content mismatch')
    if record['origin'] not in {'neural','synthetic_edits','handwritten_control'} or len(record['candidates'])!=COUNT:raise ValueError('candidate count/origin')
    for index,candidate in enumerate(record['candidates']):
        if set(candidate)!={'index','raw_response','response','generation_status','generated_tokens','provider','change'}:raise ValueError('candidate fields')
        if candidate['index']!=index or candidate['generation_status'] not in {'eos','budget_exhausted','error','supplied'}:raise ValueError('candidate index/status')
        if not all(isinstance(candidate[k],str) for k in ['raw_response','response','provider']):raise ValueError('candidate text fields')
        if type(candidate['generated_tokens']) is not int or candidate['generated_tokens']<0:raise ValueError('candidate generation count')
        if candidate['generation_status'] in {'budget_exhausted','error'} and candidate['response']!='':raise ValueError('unfinished candidate submitted as finished')
        if candidate['generation_status'] in {'eos','supplied'} and candidate['response']!=candidate['raw_response']:raise ValueError('completed candidate text mismatch')
        if record['origin']=='neural' and (candidate['change'] is not None or candidate['generation_status']=='supplied'):raise ValueError('neural candidate cannot hide manual edits')
    return record

def align_candidates(inputs,records):
    by={}
    for record in records:
        key=(record['id'],record['instruction_lang'])
        if key in by:raise ValueError('duplicate candidate identity')
        by[key]=record
    keys=[(r['id'],r['instruction_lang']) for r in inputs]
    if len(set(keys))!=len(keys) or set(keys)!=set(by):raise ValueError('candidate/input identity set mismatch')
    return [validate_candidates(row,by[key]) for row,key in zip(inputs,keys)]

def selection_features(row,candidate):
    complete=candidate['generation_status'] in {'eos','supplied'} and bool(candidate['response'].strip())
    text=candidate['response'];source=row['source'];structural=bool(text.strip())
    if row['output_contract']['format']=='json':
        try:
            structural=check_json_contract(source,text,{('notice',)})['valid'];value=strict_json(text)
            text=value.get('notice','') if isinstance(value,dict) else '';source=strict_json(source)['notice']
        except ContractError:structural=False;text='';source=strict_json(source)['notice']
    if not isinstance(text,str):text='';structural=False
    placeholders=Counter(PLACEHOLDER.findall(source))==Counter(PLACEHOLDER.findall(text))
    terms=all(term in text for term in row['glossary'].values())
    # Unicode word boundaries treat Chinese letters and digits as the same word.
    # Exclude ASCII identifier characters explicitly so "8小时" and "证R01" remain visible.
    numbers=Counter(re.findall(r'(?<![A-Za-z0-9_])\d+(?![A-Za-z0-9_])',source))==Counter(re.findall(r'(?<![A-Za-z0-9_])\d+(?![A-Za-z0-9_])',text))
    identifiers=Counter(re.findall(r'(?<![A-Za-z0-9_])R\d{2}(?![A-Za-z0-9_])',source))==Counter(re.findall(r'(?<![A-Za-z0-9_])R\d{2}(?![A-Za-z0-9_])',text))
    return {'complete':complete,'structure':structural,'placeholders':placeholders,'terms':terms,'numbers':numbers,'identifiers':identifiers}

def select_candidate(row,record):
    validate_candidates(row,record);features=[selection_features(row,c) for c in record['candidates']]
    eligible=[i for i,f in enumerate(features) if f['complete']]
    chosen=max(eligible,key=lambda i:(sum(features[i][k] for k in ['structure','placeholders','terms','numbers','identifiers']),-i)) if eligible else None
    response=record['candidates'][chosen]['response'] if chosen is not None else ''
    return {'id':row['id'],'instruction_lang':row['instruction_lang'],'response':response,'chosen_index':chosen,'features':features,
            'policy':'completed candidates only, input-visible contract checks, stable index tie break; no semantic truth'}

def synthetic_edits(inputs,records):
    output=[]
    for row,record in zip(inputs,align_candidates(inputs,records)):
        changed=copy.deepcopy(record);changed['origin']='synthetic_edits'
        for i,candidate in enumerate(changed['candidates']):
            text=candidate['raw_response'];before=text;rule=['drop_negation_if_present','change_number_if_present','append_variable','prepend_explanation'][i]
            if i==0:
                for old,new in [('must not','may'),('are not allowed to','are allowed to'),('不得','可以'),('禁止','允许')]:text=text.replace(old,new)
            elif i==1:text=re.sub(r'\b\d+\b',lambda m:str(int(m.group())+1),text,count=1)
            elif i==2:text+=' {booking_id}'
            else:text=('说明：' if row['direction'].endswith('zh') else 'Explanation: ')+text
            candidate['raw_response']=text
            if candidate['generation_status'] in {'eos','supplied'}:candidate['response']=text
            candidate['change']={'rule':rule,'changed':text!=before,'parent_raw_sha256':sha_bytes(before.encode()),'model_generation_tokens_unchanged':True}
        output.append(validate_candidates(row,changed))
    return output

def prepare_neural(input_path,model_paths,out,batch_size=8,max_new_tokens=127,threads=2):
    # Queue imports PyTorch only in this producer path; selection/prompt validation needs no Torch.
    from reservation_queue import run_queue,unseal
    if len(model_paths)!=COUNT:raise ValueError('exactly four provider models required')
    out=Path(out);out.mkdir(parents=True,exist_ok=True);inputs=read_jsonl(input_path)
    expected=[(r['id'],r['instruction_lang']) for r in inputs]
    if len(set(expected))!=len(expected) or not expected:raise ValueError('empty/duplicate candidate inputs')
    started=time.perf_counter();providers=[];outputs=[];invocations=[]
    for i,path in enumerate(model_paths):
        result=run_queue(path,input_path,out/f'provider-{i}',batch_size,max_new_tokens,threads);invocations.append(result)
        if not result['summary']['complete']:raise ValueError('provider queue incomplete')
        responses=read_jsonl(out/f'provider-{i}/responses.jsonl')
        if [(r['id'],r['instruction_lang']) for r in responses]!=expected:raise ValueError('provider identity ordering changed')
        outputs.append(responses);manifest=unseal(out/f'provider-{i}/manifest.json')
        providers.append({'index':i,'model_sha256':manifest['signature']['model_sha256'],'model':manifest['model_metadata'],
                          'queue_signature':manifest['signature'],'summary':result['summary'],
                          'committed_seconds':sum(unseal(p)['seconds'] for p in (out/f'provider-{i}/shards').glob('*.json'))})
    records=[]
    for index,row in enumerate(inputs):
        candidates=[]
        for i in range(COUNT):
            response=outputs[i][index]
            candidates.append({k:response[k] for k in ['raw_response','response','generation_status','generated_tokens']}|
                              {'index':i,'provider':providers[i]['model_sha256'],'change':None})
        records.append(validate_candidates(row,{'id':row['id'],'instruction_lang':row['instruction_lang'],'input_content_sha256':content_hash(row),'origin':'neural','candidates':candidates}))
    # Reopen compares complete deterministic payloads; never silently replace earlier candidates.
    candidate_path=out/'candidates.jsonl'
    if candidate_path.exists():
        if read_jsonl(candidate_path)!=records:raise ValueError('candidate artifact differs from committed providers')
    else:write_rows(candidate_path,records)
    manifest={'format':'reservation-candidates-1','inputs_sha256':sha_bytes(Path(input_path).read_bytes()),'candidate_file_sha256':sha_bytes(candidate_path.read_bytes()),
              'rows':len(inputs),'candidates_per_input':COUNT,'providers':providers,'origin':'neural','source':'input-only frozen provider generation; no references/truth',
              'sources':{name:sha_bytes((Path(__file__).parent/name).read_bytes()) for name in ['reservation_candidates.py','candidate_cli.py']}}
    manifest_path=out/'candidates-manifest.json'
    if manifest_path.exists():
        if json.loads(manifest_path.read_text('utf8'))!=manifest:raise ValueError('candidate provenance changed')
    else:manifest_path.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    return {'rows':len(inputs),'providers':COUNT,'new_provider_calls':[r['new_calls'] for r in invocations],'new_provider_rows':sum(r['new_rows'] for r in invocations),
            'seconds_this_invocation':time.perf_counter()-started,'manifest':str(manifest_path)}
