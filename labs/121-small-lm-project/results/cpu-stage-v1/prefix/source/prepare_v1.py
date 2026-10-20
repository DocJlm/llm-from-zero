"""Prepare both exact-duplicate conditions and common byte-level evaluation documents."""
from pathlib import Path,PurePosixPath
from array import array
import argparse,hashlib,json,math,sys,unicodedata
BOS,EOS,PAD,VOCAB=256,257,258,259
SPLITS=('train','validation','test')

def need(ok,message):
    if not ok:raise ValueError(message)
def sha(raw):return hashlib.sha256(raw).hexdigest()
def dump(obj):return (json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+'\n').encode('utf-8')
def pairs(items):
    result={}
    for k,v in items:need(k not in result,'duplicate JSON key');result[k]=v
    return result
def reject_constant(value):raise ValueError('non-finite JSON number')
def finite_float(value):
    parsed=float(value);need(math.isfinite(parsed),'non-finite JSON number');return parsed
def load(raw):return json.loads(raw,object_pairs_hook=pairs,parse_constant=reject_constant,parse_float=finite_float)
def inside(root,name):
    need(type(name) is str and name and '\\' not in name and ':' not in name,'bad relative path')
    p=PurePosixPath(name)
    need(not p.is_absolute() and p.as_posix()==name and '..' not in p.parts,'bad relative path')
    root=Path(root).resolve();path=root
    for part in p.parts:path=path/part;need(not path.is_symlink(),'symlink input not allowed')
    need(path.resolve().is_relative_to(root),'path outside input')
    return path
def normalize(text):
    return unicodedata.normalize('NFC',text.replace('\r\n','\n').replace('\r','\n')).strip('\n')
def encode_document(text):return [BOS,*text.encode('utf-8'),EOS]
def decode_document(ids):
    need(len(ids)>=2 and ids[0]==BOS and ids[-1]==EOS,'document markers')
    need(all(type(x) is int and 0<=x<256 for x in ids[1:-1]),'document byte IDs')
    return bytes(ids[1:-1]).decode('utf-8',errors='strict')
def evaluation_chunks(text,context):
    need(type(context) is int and context>0,'context must be positive integer')
    ids=encode_document(text);chunks=[]
    for start in range(0,len(ids)-1,context):
        part=ids[start:start+context+1];x=part[:-1];y=part[1:]
        chunks.append({'start':start,'x':x,'y':y,'byte_targets':sum(v<256 for v in y),'eos_targets':sum(v==EOS for v in y)})
    return chunks
def read_records(index):
    index=Path(index).resolve();rows=[];ids=set();groups={};raw_paths=set()
    for line_number,line in enumerate(index.read_bytes().splitlines(),1):
        need(line.strip(),'blank metadata line')
        row=load(line)
        need(type(row) is dict,'record object')
        for key in ['id','source_group','source_ref','license','provenance']:
            need(type(row.get(key)) is str and bool(row[key].strip()),'missing metadata '+key)
        need(row['id'] not in ids,'duplicate record ID');ids.add(row['id'])
        need(row['split'] in SPLITS,'unknown split')
        previous=groups.setdefault(row['source_group'],row['split']);need(previous==row['split'],'source group crosses splits')
        need(row['path'] not in raw_paths,'duplicate raw path');raw_paths.add(row['path'])
        raw=inside(index.parent,row['path']).read_bytes()
        need(sha(raw)==row['raw_sha256'],'raw SHA mismatch')
        text=normalize(raw.decode('utf-8',errors='strict'));need(bool(text.strip()),'empty normalized document')
        clean=text.encode('utf-8')
        rows.append({**row,'text':text,'normalized_sha256':sha(clean),'normalized_bytes':len(clean),'raw_bytes':len(raw)})
    need(rows,'no records');return sorted(rows,key=lambda r:r['id'])
def analyze(rows):
    by_hash={}
    for row in rows:by_hash.setdefault(row['normalized_sha256'],[]).append(row)
    quarantined=[];representatives={};decisions={}
    for digest,group in sorted(by_hash.items()):
        need(len({r['text'] for r in group})==1,'digest collision with unequal text')
        group=sorted(group,key=lambda r:r['id'])
        splits={r['split'] for r in group}
        if len(splits)>1:
            quarantined.extend(r['id'] for r in group)
            for r in group:decisions[r['id']]={'decision':'quarantine_cross_split_exact','members':[g['id'] for g in group]}
        else:
            representatives[digest]=group[0]['id']
            for r in group:decisions[r['id']]={'decision':'canonical' if r['id']==group[0]['id'] else 'exact_copy','representative':group[0]['id']}
    quarantine_set=set(quarantined)
    allowed=[r for r in rows if r['id'] not in quarantine_set]
    split_rows={s:[r for r in allowed if r['split']==s] for s in SPLITS}
    canonical={s:[r for r in split_rows[s] if r['id']==representatives[r['normalized_sha256']]] for s in SPLITS}
    need(all(canonical[s] for s in SPLITS),'each split must retain at least one document')
    need(set(r['normalized_sha256'] for r in canonical['train']).isdisjoint(r['normalized_sha256'] for r in canonical['validation']+canonical['test']),'exact leakage')
    variants={'retain':split_rows['train'],'dedup':canonical['train']}
    return variants,canonical,{'cross_split_quarantined_ids':sorted(quarantined),'decisions':decisions,
                               'exact_groups':[{'sha256':h,'ids':sorted(r['id'] for r in g)} for h,g in sorted(by_hash.items()) if len(g)>1],
                               'near_duplicate_detection':False,'semantic_independence_proved':False}
def stream_data(rows):
    tokens=array('H');need(tokens.itemsize==2,'uint16 storage unavailable');offsets=[]
    for r in rows:
        ids=encode_document(r['text']);start=len(tokens);tokens.extend(ids)
        offsets.append({'id':r['id'],'start':start,'stop':len(tokens),'byte_count':r['normalized_bytes'],'normalized_sha256':r['normalized_sha256']})
    if sys.byteorder!='little':tokens.byteswap()
    raw=tokens.tobytes()
    return raw,{'dtype':'uint16','byte_order':'little','tokens':len(tokens),'stream_next_token_positions':max(0,len(tokens)-1),
                'document_byte_targets':sum(r['normalized_bytes'] for r in rows),'document_eos_targets':len(rows),
                'offsets':offsets,'scope':'training stream allows cross-document history and predicts boundary markers; evaluation resets at document/chunk boundaries'}
def prepare(index,output):
    index=Path(index).resolve();output=Path(output);need(not output.exists(),'output already exists')
    rows=read_records(index);variants,canonical,audit=analyze(rows)
    outputs={};stats={}
    for name,docs in {**{'train-'+k:v for k,v in variants.items()},'validation':canonical['validation'],'test':canonical['test']}.items():
        outputs[name+'.jsonl']=b''.join((json.dumps(r,ensure_ascii=False)+'\n').encode('utf-8') for r in docs)
        raw,info=stream_data(docs);outputs[name+'.u16']=raw;outputs[name+'-offsets.json']=dump(info)
        stats[name]={'documents':len(docs),'normalized_bytes':info['document_byte_targets'],'stream_tokens':info['tokens'],'document_eos_targets':len(docs)}
    tokenizer={'schema':'fixed-utf8-byte-tokenizer-v1','vocab_size':VOCAB,'byte_ids':[0,255],'bos':BOS,'eos':EOS,'pad':PAD,
               'learned_from_corpus':False,'reversible_for':'normalized UTF-8 text, not the original pre-normalization byte sequence',
               'evaluation':'sum NLL on byte labels / (byte count * ln(2)); EOS separately; no BOS or PAD in evaluation targets'}
    outputs['tokenizer.json']=dump(tokenizer)
    report={'schema':'small-lm-prepared-v1','normalization':'NFC; CRLF/CR to LF; strip only outer LF',
            'unicode_version':unicodedata.unidata_version,'raw_records':len(rows),'raw_index_sha256':sha(index.read_bytes()),
            'sources':[{'id':r['id'],'path':r['path'],'raw_sha256':r['raw_sha256'],'source_group':r['source_group'],'split':r['split'],'normalized_sha256':r['normalized_sha256']} for r in rows],
            'statistics':stats,'audit':audit,'model_executed':False,'heldout_scores_observed':False,
            'script_sha256':sha(Path(__file__).read_bytes()),'scientific_scope':'data preparation only; no quality claim from duplicate counts'}
    outputs['report.json']=dump(report)
    output.mkdir(parents=True,exist_ok=False)
    for name,raw in outputs.items():
        with (output/name).open('xb') as f:f.write(raw)
    manifest={'schema':'small-lm-prepared-manifest-v1','files':[{'path':name,'bytes':len(raw),'sha256':sha(raw)} for name,raw in sorted(outputs.items())]}
    with (output/'manifest.json').open('xb') as f:f.write(dump(manifest))
    return report
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--index',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
    try:
        result=prepare(args.index,args.output);print(json.dumps({'statistics':result['statistics'],'quarantine':result['audit']['cross_split_quarantined_ids'],'model_executed':False},ensure_ascii=False,indent=2));return 0
    except (ValueError,OSError,KeyError,TypeError) as e:print(type(e).__name__+': '+str(e),file=sys.stderr);return 1
if __name__=='__main__':raise SystemExit(main())
