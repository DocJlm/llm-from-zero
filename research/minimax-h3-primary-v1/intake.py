from acquire import batch
batch([
 ('h3/release.html','https://www.minimax.io/blog/minimax-h3'),
 ('h3/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-H3'),
 ('music3/release.html','https://www.minimax.io/blog/minimax-music-3-0-next-generation-open-weights-production-ready-versatile-music-model'),
 ('music3/hf-meta.json','https://huggingface.co/api/models/MiniMaxAI/MiniMax-Music3'),
 ('music3/github-head.json','https://api.github.com/repos/MiniMax-AI/MiniMax-Music3/commits/main'),
 ('speech28/release.html','https://www.minimax.io/news/minimax-speech-28'),
 ('speech/hf-search.json','https://huggingface.co/api/models?author=MiniMaxAI&search=Speech&limit=100'),
 ('maxproof/release.html','https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution')
],'initial-acquisition')
