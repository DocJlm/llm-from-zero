"""Exercise 1205 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1205,'study small-updates',[
        'docs/.vitepress/theme/utils/small-updates.mjs',
        'docs/.vitepress/theme/components/SmallUpdates.vue',
        'tests/small-updates.test.mjs',
        'labs/32-training-upgrade/training_upgrade.py',
        'research/first-edition-review/part12e-goals-20261229-labs.py',
        'research/first-edition-review/part12_bundle.py',
        'research/first-edition-review/part12-replay-67-70-20261229.py',
        'research/first-edition-review/part12-replay-67-70-20261229.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],292,4)
