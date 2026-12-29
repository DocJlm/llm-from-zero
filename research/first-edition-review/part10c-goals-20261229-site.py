"""Check the reviewed Part X pages, including the reader package and the lesson controls."""
from pathlib import Path
from part10_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(), [1006,1007], {1006:'study preference-weights',1007:'study preference-weights'}, [
        'docs/.vitepress/theme/components/PreferenceWeights.vue',
        'docs/.vitepress/theme/utils/preference-weights.mjs',
        'docs/.vitepress/theme/data/preference-weights.json',
        'research/first-edition-review/part10_examples.py',
        'docs/.vitepress/theme/components/study-controls.css',
        'research/first-edition-review/part10-replay-20261229.py',
        'research/first-edition-review/part10-replay-20261229.json',
        'tests/preference-weights.test.mjs',
        'tests/course-directory.test.mjs',
        'tests/lab-directory.test.mjs',
        'tests/math-rendering.test.mjs',
    ], 72, 4)
