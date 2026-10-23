from acquire import R,D,C,batch,save
import json
names=['Hunyuan-0.5B','Hunyuan-1.8B','Hunyuan-4B'];rows=batch([(f'{name}/head.json',f'https://api.github.com/repos/Tencent-Hunyuan/{name}/commits/main') for name in names]);save('acquisition-small-heads.json',rows);targets=[]
for name,row in zip(names,rows):
 if row.get('status')!=200:continue
 h=json.loads((C/name/'head.json').read_bytes())['sha'];targets += [(f'{name}/tree.json',f'https://api.github.com/repos/Tencent-Hunyuan/{name}/git/trees/{h}?recursive=1')];targets += [(f'{name}/{file}',f'https://raw.githubusercontent.com/Tencent-Hunyuan/{name}/{h}/{file}') for file in ['README.md','README_CN.md']]
save('acquisition-small-docs.json',batch(targets))
names=['Hunyuan-7B-Instruct-0124','Hunyuan-7B-Pretrain-0124'];save('acquisition-hf-history.json',batch([(f'hf/{name}/history.json',f'https://huggingface.co/api/models/tencent/{name}/commits/main') for name in names]))
