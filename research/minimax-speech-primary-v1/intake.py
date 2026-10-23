from acquire import batch
batch([
 ('paper/abs.html','https://arxiv.org/abs/2505.07916v1'),
 ('paper/paper-v1.pdf','https://arxiv.org/pdf/2505.07916v1'),
 ('demo/index.html','https://minimax-ai.github.io/tts_tech_report/'),
 ('speech26/release.html','https://www.minimax.io/news/minimax-speech-26'),
 ('speech28/release.html','https://www.minimax.io/news/minimax-speech-28'),
 ('dataset/meta.json','https://huggingface.co/api/datasets/MiniMaxAI/TTS-Multilingual-Test-Set'),
 ('metadata/hf-model-search.json','https://huggingface.co/api/models?author=MiniMaxAI&search=Speech&limit=100'),
 ('metadata/github-pages-repo.json','https://api.github.com/repos/MiniMax-AI/MiniMax-AI.github.io'),
 ('docs/speech-intro.html','https://platform.minimax.io/docs/api-reference/speech-t2a-intro')
],'initial-acquisition')
