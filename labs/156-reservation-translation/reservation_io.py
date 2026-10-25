"""Inference-safe inputs, prompts and training-only vocabulary; no truth/generator imports."""
from pathlib import Path
import hashlib,json,re
from protocol_contract import ContractError

INPUT_KEYS={'id','instruction_lang','direction','source','context','glossary','output_contract'}
PATTERN=re.compile(r'\{(?:booking_id|pass_id)\}| ?[A-Za-z]+| ?[0-9]|[^\S\r\n]+|\r\n|\r|\n|[^\s]')
SPECIAL=['<pad>','<bos>','<eos>','<unk>']
def read_jsonl(path):
    with Path(path).open('r',encoding='utf8') as f:return [json.loads(s) for s in f if s.strip()]
def validate_input(row):
    if set(row)!=INPUT_KEYS:raise ContractError('input key set does not match inference contract')
    if row['direction'] not in {'en-zh','zh-en'} or row['instruction_lang'] not in {'en','zh'}:raise ContractError('direction/language')
    if row['direction'].split('-')[0]!=row['instruction_lang']:raise ContractError('instruction language contract')
    for k in ['id','source','context']:
        if not isinstance(row[k],str) or not row[k].strip():raise ContractError('missing input string')
    if not isinstance(row['glossary'],dict) or any(not isinstance(k,str) or not isinstance(v,str) or not k or not v for k,v in row['glossary'].items()):raise ContractError('invalid glossary')
    c=row['output_contract'];allowed={'format','require_terms','preserve_placeholders','translate_fields'}
    if not isinstance(c,dict) or not set(c)<=allowed or not {'format','require_terms','preserve_placeholders'}<=set(c):raise ContractError('output contract keys')
    if c['format'] not in {'text','json'} or type(c['require_terms']) is not bool or type(c['preserve_placeholders']) is not bool:raise ContractError('output contract values')
    if c['format']=='json' and c.get('translate_fields')!=['notice']:raise ContractError('JSON notice field required')
    if c['require_terms'] and not row['glossary']:raise ContractError('required glossary missing')
    return row

def prompt(row):
    validate_input(row);lang=row['instruction_lang'];target=row['direction'].split('-')[1];c=row['output_contract']
    if lang=='en':
        parts=[f"Translate to {'Chinese' if target=='zh' else 'English'}. Output only the translation.",'Context: '+row['context'],'Source: '+row['source']]
        if row['glossary']:parts.append('Terms: '+json.dumps(row['glossary'],ensure_ascii=False,sort_keys=True,separators=(',',':')))
        if c['format']=='json':parts.append('Format: JSON. Translate notice only; preserve all other keys and values.')
        if c['preserve_placeholders']:parts.append('Preserve placeholders.')
    else:
        parts=[f"译为{'英语' if target=='en' else '中文'}，仅输出译文。",'背景：'+row['context'],'原文：'+row['source']]
        if row['glossary']:parts.append('术语：'+json.dumps(row['glossary'],ensure_ascii=False,sort_keys=True,separators=(',',':')))
        if c['format']=='json':parts.append('格式：JSON，仅翻译notice字符串，其余键和值保持不变。')
        if c['preserve_placeholders']:parts.append('保留占位符。')
    return '\n'.join(parts)

def tokenize(text):
    tokens=PATTERN.findall(text)
    if ''.join(tokens)!=text:raise ContractError('tokenization must preserve original text')
    return tokens
class Vocabulary:
    def __init__(self,tokens):
        if tokens[:4]!=SPECIAL or len(tokens)!=len(set(tokens)):raise ContractError('invalid vocabulary')
        self.tokens=tokens;self.to_id={s:i for i,s in enumerate(tokens)}
    @classmethod
    def from_training(cls,inputs,targets):
        by={(t['id'],t['instruction_lang']):t['reference'] for t in targets}
        if len(by)!=len(targets) or set(by)!={(r['id'],r['instruction_lang']) for r in inputs}:raise ContractError('training target identity mismatch')
        values=set()
        for r in inputs:
            values.update(tokenize(prompt(r)));values.update(tokenize(by[(r['id'],r['instruction_lang'])]))
        return cls(SPECIAL+sorted(values-set(SPECIAL)))
    def encode(self,text,limit,bos=False,eos=True):
        ids=([1] if bos else [])+[self.to_id.get(t,3) for t in tokenize(text)]+([2] if eos else [])
        if len(ids)>limit:raise ContractError(f'sequence length {len(ids)} exceeds {limit}; no silent truncation')
        return ids
    def save(self,path,train_hashes):
        value={'version':'reservation-word-char-v2','tokens':self.tokens,'training_files':train_hashes,'policy':'lossless whitespace-preserving word/character pieces; training prompts/targets only; unknown retained'}
        Path(path).write_text(json.dumps(value,ensure_ascii=False,indent=2)+'\n',encoding='utf8',newline='\n')
    def decode(self,ids):
        result=[]
        for i in ids:
            if type(i) is not int or not 0<=i<len(self.tokens):raise ContractError('invalid token id')
            if i==2:break
            if i not in (0,1):result.append(self.tokens[i])
        return ''.join(result)

def length_report(vocab,inputs,targets):
    by={(t['id'],t['instruction_lang']):t['reference'] for t in targets};lengths=[];unknown_input=unknown_target=0
    for r in inputs:
        x=tokenize(prompt(r));y=tokenize(by[(r['id'],r['instruction_lang'])]);lengths.append((len(x)+1,len(y)+2))
        unknown_input+=sum(t not in vocab.to_id for t in x);unknown_target+=sum(t not in vocab.to_id for t in y)
    return {'rows':len(inputs),'max_input_with_EOS':max(x for x,y in lengths),'max_target_with_BOS_EOS':max(y for x,y in lengths),'unknown_input_tokens':unknown_input,'unknown_target_tokens':unknown_target}
