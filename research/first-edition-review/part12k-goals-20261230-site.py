"""Exercise 1211 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1211,'study shard-lifetime',[
        'docs/.vitepress/theme/utils/shard-lifetime.mjs',
        'docs/.vitepress/theme/components/ShardLifetime.vue',
        'tests/shard-lifetime.test.mjs',
        'research/first-edition-review/part12k-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-73.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],116,4)
