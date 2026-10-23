from acquire import batch
batch([
 ('paper/abs.html','https://arxiv.org/abs/2606.13473v1'),
 ('paper/paper-v1.pdf','https://arxiv.org/pdf/2606.13473v1'),
 ('paper/paper-v1.html','https://arxiv.org/html/2606.13473v1'),
 ('blog/release.html','https://www.minimax.io/blog/minimax-maxproof-math-proof-evolution'),
 ('github-search.json','https://api.github.com/search/repositories?q=MaxProof+org%3AMiniMax-AI'),
], 'initial-acquisition')
