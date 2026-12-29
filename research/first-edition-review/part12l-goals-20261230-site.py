"""Exercise 1212 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1212,'study rank-groups',[
        'docs/.vitepress/theme/utils/rank-groups.mjs',
        'docs/.vitepress/theme/components/RankGroups.vue',
        'tests/rank-groups.test.mjs',
        'research/first-edition-review/part12l-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-74.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],136,4)
