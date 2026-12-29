"""Exercise 1206 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1206,'study replay-closure',[
        'docs/.vitepress/theme/utils/recompute-closure.mjs',
        'docs/.vitepress/theme/components/RecomputeClosure.vue',
        'tests/recompute-closure.test.mjs',
        'research/first-edition-review/part12f-goals-20261229-labs.py',
        'research/first-edition-review/part12_bundle.py',
        'research/first-edition-review/part12-replay-67-70-20261229.py',
        'research/first-edition-review/part12-replay-67-70-20261229.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],["docs/public/images/training-systems/recompute-segments.svg"],36,4)
