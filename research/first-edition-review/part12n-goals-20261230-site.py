"""Exercise 1214 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1214,'study expert-route',[
        'docs/.vitepress/theme/utils/expert-route.mjs',
        'docs/.vitepress/theme/components/ExpertRoute.vue',
        'tests/expert-route.test.mjs',
        'research/first-edition-review/part12n-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-76.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],36,4)
