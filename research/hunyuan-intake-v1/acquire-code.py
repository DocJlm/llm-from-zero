import json,concurrent.futures
from acquire import fetch,R,D,C
def main():
 head=json.loads((C/'large/github-head.json').read_bytes())['sha'];tree=json.loads((C/'large/tree.json').read_bytes());paths={r['path'] for r in tree['tree'] if r['type']=='blob'}
 selected=['models/configuration_hunyuan.py','models/modeling_hunyuan.py','models/tokenization_hy.py','models/tokenizer_config.json','models/generation_config.json','models/README.md','models/test.py','train/train.py','train/train.sh','examples/README.md','benchmark/README.md']
 assert set(selected)<=paths
 targets=[(f'large/repo/{name}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/Tencent-Hunyuan-Large/{head}/{name}') for name in selected]
 targets += [('large/hf-canonical-meta.json','https://huggingface.co/api/models/tencent/Tencent-Hunyuan-Large')]
 with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:rows=list(pool.map(fetch,targets))
 p=R/'research/manifests/hunyuan-intake-v1.json';meta=json.loads(p.read_bytes());meta['sources'].extend(rows);meta['wrong_hf_paths_note']='Initial two inferred sibling repositories returned401; actual README points to subdirectories of tencent/Tencent-Hunyuan-Large; no auth attempt or absence/gating inference.';p.write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
 for row in rows:print(json.dumps({k:row[k] for k in ['path','status','bytes','error'] if k in row},ensure_ascii=False))
 if (C/'large/hf-canonical-meta.json').exists():
  model=json.loads((C/'large/hf-canonical-meta.json').read_bytes());print(json.dumps({k:model.get(k) for k in ['id','sha','private','gated']},ensure_ascii=False));print(json.dumps([x['rfilename'] for x in model.get('siblings',[]) if any(t in x['rfilename'] for t in ['config.json','README','LICENSE'])],ensure_ascii=False))
if __name__=='__main__':main()
