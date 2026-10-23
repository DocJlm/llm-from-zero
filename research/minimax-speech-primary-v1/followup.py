from acquire import batch,C
import json
revision=json.loads((C/'dataset/meta.json').read_bytes())['sha']
batch([
 ('dataset/README.md',f'https://huggingface.co/datasets/MiniMaxAI/TTS-Multilingual-Test-Set/resolve/{revision}/README.md'),
 ('metadata/github-pages-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-AI.github.io/commits/main'),
 ('paper/html.html','https://arxiv.org/html/2505.07916v1')
],'followup-acquisition')
