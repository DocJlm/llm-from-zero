import json,concurrent.futures
from acquire import fetch,R,C
def main():
 model=json.loads((C/'large/hf-canonical-meta.json').read_bytes());head=model['sha'];paths={x['rfilename'] for x in model['siblings']}
 names=['config.json','Hunyuan-A52B-Pretrain/config.json','Hunyuan-A52B-Instruct/config.json','Hunyuan-A52B-Instruct-FP8/config.json'];assert set(names)<=paths
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,[(f'large/hf/{name}',f'https://huggingface.co/tencent/Tencent-Hunyuan-Large/resolve/{head}/{name}') for name in names]))
 p=R/'research/manifests/hunyuan-intake-v1.json';m=json.loads(p.read_bytes());m['large_hf_commit']=head;m['sources'].extend(rows);p.write_text(json.dumps(m,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False))
if __name__=='__main__':main()
