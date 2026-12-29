"""Two low-rank lessons with the optimizer and the NF4 exercise."""
from pathlib import Path
from part10_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(), [1004,1005], {1004:'study opt-objects',1005:'nf4-costs'}, [
        'docs/.vitepress/theme/components/Nf4Costs.vue',
        'docs/.vitepress/theme/data/nf4-costs.json',
        'docs/.vitepress/theme/utils/nf4-costs.mjs',
        'docs/.vitepress/theme/components/OptimizerObjects.vue',
        'docs/.vitepress/theme/utils/optimizer-objects.mjs',
        'docs/.vitepress/theme/data/optimizer-objects.json',
        'docs/.vitepress/theme/components/study-controls.css',
        'tests/nf4-costs.test.mjs',
        'tests/optimizer-objects.test.mjs',
        'tests/course-directory.test.mjs',
        'tests/lab-directory.test.mjs',
        'tests/math-rendering.test.mjs',
        'research/first-edition-review/part10-replay-20261229.py',
        'research/first-edition-review/part10-replay-20261229.json',
    ], (2+24+34)*4, 4)
