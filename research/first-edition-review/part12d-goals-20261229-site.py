"""Exercise 1204 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1204,'study bmm-events',[
        'docs/.vitepress/theme/utils/profile-events.mjs',
        'docs/.vitepress/theme/components/ProfileEvents.vue',
        'tests/profile-events.test.mjs',
        'docs/.vitepress/theme/components/TrainingRates.vue',
        'docs/.vitepress/theme/utils/training-rates.mjs',
        'docs/.vitepress/theme/data/training-rates.json',
        'tests/training-rates.test.mjs',
        'docs/.vitepress/theme/data/lab67-bmm.json',
        'research/first-edition-review/part12-archives.json',
        'research/first-edition-review/part12d-goals-20261229-labs.py',
        'research/first-edition-review/part12_bundle.py',
        'research/first-edition-review/part12-replay-67-70-20261229.py',
        'research/first-edition-review/part12-replay-67-70-20261229.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],["docs/public/images/training-systems/profiler-t4-intervals.svg"],108,4)
