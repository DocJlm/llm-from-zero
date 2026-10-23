from acquire import C,D
import hashlib,json,urllib.request
tree=json.loads((C/'m31/hf-tree.json').read_bytes());entry=next(x for x in tree if x['path']=='model.safetensors.index.json');assert entry['size']==10864357
meta=json.loads((C/'m31/hf-meta.json').read_bytes());url='https://huggingface.co/'+meta['id']+'/resolve/'+meta['sha']+'/model.safetensors.index.json';p=C/'m31/hf/model.safetensors.index.json';assert not p.exists()
with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'llm-from-zero-primary-reading/1.0'}),timeout=45) as r:
 data=r.read(entry['size']+1);status=r.status;final=r.url
assert len(data)==entry['size'] and hashlib.sha256(data).hexdigest()==entry['lfs']['oid'];obj=json.loads(data);assert 'weight_map' in obj and 'metadata' in obj;p.write_bytes(data)
result={'path':p.relative_to(C.parents[1]).as_posix(),'url':url,'final_url':final,'status':status,'bytes':len(data),'sha256':hashlib.sha256(data).hexdigest(),'state_when_acquired':'structure_parsed_not_full_text_read','prior_failure':'8MiB boundedread rejected10864357-byte JSON;no partialfile saved;retryboundedtoexactpublishedsize+1 andLFS SHA verified','weight_tensors_downloaded':False}
(D/'m31-index-retry.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps({k:result[k] for k in ['path','status','bytes','sha256','prior_failure']}))
