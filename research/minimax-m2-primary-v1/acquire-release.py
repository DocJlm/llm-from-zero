from pathlib import Path
import concurrent.futures,json
from acquire import fetch
R=Path(__file__).resolve().parents[2];D=Path(__file__).resolve().parent;C=R/'.references/minimax-m2-primary-v1';m=json.loads((D/'release-metadata.json').read_bytes());g=m['github']['sha'];h=m['huggingface']['sha']
names=[x['path'] for x in m['github']['tree'] if x['path']=='LICENSE' or x['path'].endswith('.md') or x['path']=='figures/Bench.png']
targets=[('github/'+n,f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-M2/{g}/{n}') for n in names]
hf=['README.md','config.json','configuration_minimax_m2.py','modeling_minimax_m2.py','generation_config.json','tokenizer_config.json','chat_template.jinja','docs/transformers_deploy_guide.md','docs/transformers_deploy_guide_cn.md']
assert all(n in m['huggingface']['files'] for n in hf)
targets += [('hf/'+n,f'https://huggingface.co/MiniMaxAI/MiniMax-M2/resolve/{h}/{n}') for n in hf]
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:rows=list(pool.map(fetch,targets))
(D/'release-acquisition.json').write_text(json.dumps(rows,ensure_ascii=False,indent=2)+'\n',encoding='utf8');print(json.dumps(rows,ensure_ascii=False))
