"""Remove temporary signed redirect query strings from publishable acquisition logs."""
from pathlib import Path
import hashlib,json,urllib.parse
D=Path(__file__).resolve().parent
records=[]
def walk(x,file):
    if isinstance(x,list):
        for row in x:walk(row,file)
    elif isinstance(x,dict):
        value=x.get('final_url')
        if isinstance(value,str):
            parts=urllib.parse.urlsplit(value);q=urllib.parse.parse_qs(parts.query)
            if any(any(w in k.lower() for w in ['signature','credential','token','secret']) for k in q):
                digest=hashlib.sha256(value.encode()).hexdigest()
                x['final_url']=urllib.parse.urlunsplit((parts.scheme,parts.netloc,parts.path,'',''))
                x['final_url_query_removed']=True;x['original_final_url_sha256']=digest
                records.append({'record':file,'source_path':x.get('path'),'original_url_sha256':digest,'removed_query':True})
        for v in list(x.values()):
            if isinstance(v,(dict,list)):walk(v,file)
for name in ['media-and-m31-doc-acquisition.json','m31-index-retry.json']:
    p=D/name;x=json.loads(p.read_bytes());walk(x,name)
    p.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
assert len(records)==2
(D/'url-query-redaction.json').write_text(json.dumps({'reason':'Temporary signed public-file redirect queries omitted;stable requested URLs,status,size,content SHA retained','redactions':records},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print('Removed two temporary signed redirect query strings; no source content changed.')
