from fetch_primary import batch,save
targets=[
 ('papers/foley-v1.pdf','https://arxiv.org/pdf/2508.16930v1'),
 ('papers/auk-v1.pdf','https://arxiv.org/pdf/2609.08936v1'),
 ('papers/foley-abstract.html','https://arxiv.org/abs/2508.16930v1'),
 ('papers/auk-abstract.html','https://arxiv.org/abs/2609.08936v1'),
 ('foley/project.html','https://szczesnys.github.io/hunyuanvideo-foley/'),
 ('auk/project.html','https://auk-project.github.io/'),
 ('hf/foley-api.json','https://huggingface.co/api/models/tencent/HunyuanVideo-Foley'),
 ('hf/auk-api.json','https://huggingface.co/api/models/tencent/AuK'),
 ('hf/auk-flash-api.json','https://huggingface.co/api/models/tencent/AuK-Flash')]
for family,repo,sha,files in [
 ('foley','HunyuanVideo-Foley','df7b005b5023df2a9b73e1d66dd51d452799884e',['LICENSE','NOTICE','INSTALL.md','pyproject.toml','configs/hunyuanvideo-foley-xl.yaml','configs/hunyuanvideo-foley-xxl.yaml','assets/pan_chart.png','assets/data_pipeline.png','assets/model_arch.png']),
 ('auk','AuK','370b4d922157289d33ca19dbd566c741e67146c0',['LICENSE','pyproject.toml','docs/COOKBOOK.md','docs/FINETUNING.md','docs/DISTILL.md','assets/performance.png','assets/arch.png'])]:
 for file in files:targets.append((family+'/'+file,f'https://raw.githubusercontent.com/Tencent-Hunyuan/{repo}/{sha}/{file}'))
rows=batch(targets);save('acquisition-v1.json',rows)
assert all('error' not in row for row in rows)
