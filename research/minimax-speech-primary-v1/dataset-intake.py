from acquire import batch,C
import json
x=json.loads((C/'dataset/meta.json').read_bytes());rev=x['sha'];head=json.loads((C/'metadata/github-pages-head.json').read_bytes())['sha'];names=[r['rfilename'] for r in x['siblings'] if r['rfilename'].endswith('.txt')]
batch([('dataset/'+n,f'https://huggingface.co/datasets/MiniMaxAI/TTS-Multilingual-Test-Set/resolve/{rev}/{n}') for n in names]+[
 ('metadata/github-pages-tree.json',f'https://api.github.com/repos/MiniMax-AI/MiniMax-AI.github.io/git/trees/{head}?recursive=1'),
 ('demo/index-fixed.html',f'https://raw.githubusercontent.com/MiniMax-AI/MiniMax-AI.github.io/{head}/tts_tech_report/index.html')
],'dataset-acquisition')
