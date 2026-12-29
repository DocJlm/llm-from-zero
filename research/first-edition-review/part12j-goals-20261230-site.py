"""Exercise 1210 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1210,'study ddp-coordinate',[
        'docs/.vitepress/theme/utils/ddp-coordinate.mjs',
        'docs/.vitepress/theme/components/DdpCoordinate.vue',
        'tests/ddp-coordinate.test.mjs',
        'docs/.vitepress/theme/data/ddp-coordinate.json',
        'docs/.vitepress/theme/components/RankShares.vue',
        'docs/.vitepress/theme/data/rank-shares.json',
        'research/first-edition-review/part12j-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-72.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],520,4)
