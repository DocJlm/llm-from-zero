from acquire import *
rows=batch([('adoption/transformers-head.json','https://api.github.com/repos/huggingface/transformers/commits/main')])
if rows[0].get('status')==200:
 rev=json.loads((C/'adoption/transformers-head.json').read_bytes())['sha']
 rows+=batch([('adoption/transformers-tree.json','https://api.github.com/repos/huggingface/transformers/git/trees/'+rev+'?recursive=1')])
 if rows[-1].get('status')==200:
  tree=json.loads((C/'adoption/transformers-tree.json').read_bytes());matches=[x['path'] for x in tree['tree'] if any(s in x['path'].lower() for s in ['hyv4','hy_v4','hunyuan_v4'])]
  save('adoption-discovery.json',{'repository':'huggingface/transformers','head':rev,'tree_truncated':tree.get('truncated'),'matches':matches,'reading':'Path discovery only, no implementation reading credit','config_version_tag_request':'adoption-heads.json records HTTP422; no inferred native compatibility'})
save('acquisition-adoption.json',rows)
