from pathlib import Path
import concurrent.futures,hashlib,json,urllib.request
R=Path(__file__).resolve().parents[2];D=Path(__file__).parent;C=R/'.references/hunyuan-mt-code-v1';PIN='ff1903ecaa724e10951a23c16817a2413c752b35'
tree=json.loads((R/'.references/hunyuan-mt-primary-v1/metadata/Hy-MT2-tree.json').read_text('utf8'));by={r['path']:r for r in tree['tree'] if r['type']=='blob'}
selected=['IFMTBench/'+p for p in ['config.py','run_eval.py','eval/__init__.py','eval/scoring.py','eval/rule_validators.py','eval/llm_judge.py','requirements.txt','data/sample_output.jsonl','data/test_single_constraint.jsonl','data/test_multi_constraint.jsonl']]
selected+=['LICENSE-IFMTBench.txt','train/README.md','train/requirements.txt','train/data/example_data.jsonl']
selected+=['train/deepspeed_support/'+p for p in ['train.py','train_dense.py','train_dense.sh','train_dense_lora.sh','train.sh','train_lora.sh','ds_zero2_no_offload.json','ds_zero3_no_offload.json','ds_zero3_offload.json']]
selected+=['train/llama_factory_support/'+p for p in ['hy_dense_1_8b_full_sft.yaml','hy_dense_1_8b_lora_sft.yaml','hy_v3_full_sft.yaml','hy_v3_lora_sft.yaml','hy_dense_template.py','hy_v3_template.py','train_hy_dense.py','train_hy_v3.py','hy_v3_patches.py','dataset_info.json']]
def run(path):
    url=f'https://raw.githubusercontent.com/Tencent-Hunyuan/Hy-MT2/{PIN}/{path}'
    op=urllib.request.build_opener(urllib.request.ProxyHandler({'https':'http://127.0.0.1:7897'}))
    with op.open(url,timeout=45) as response:raw=response.read()
    assert len(raw)==by[path]['size'] and hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()==by[path]['sha']
    p=C/path;p.parent.mkdir(parents=True,exist_ok=True)
    with p.open('xb') as f:f.write(raw)
    return {'path':p.relative_to(R).as_posix(),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':by[path]['sha'],'commit':PIN,'url':url,'reading_at_acquisition':'not_read'}
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(run,selected))
(D/'acquisition.json').write_text(json.dumps({'files':rows,'source_tree':'.references/hunyuan-mt-primary-v1/metadata/Hy-MT2-tree.json','scope':'adopted code/data only; acquisition not reading; no weights'},ensure_ascii=False,indent=2)+'\n',encoding='utf8')
print(json.dumps({'passed':True,'files':len(rows),'bytes':sum(r['bytes'] for r in rows),'weights':0}))
