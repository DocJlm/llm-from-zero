"""Check the reviewed Part X pages, including the reader package and the lesson controls."""
from pathlib import Path
from part10_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(), [1008], {1008:'study prefix-gradient'}, [
        'docs/.vitepress/theme/components/PrefixGradient.vue',
        'docs/.vitepress/theme/utils/prefix-gradient.mjs',
        'docs/.vitepress/theme/data/prefix-gradient.json',
        'research/first-edition-review/part10_examples.py',
        'docs/.vitepress/theme/components/study-controls.css',
        'research/first-edition-review/part10-replay-20261229.py',
        'research/first-edition-review/part10-replay-20261229.json',
        'tests/prefix-gradient.test.mjs',
        'tests/course-directory.test.mjs',
        'tests/lab-directory.test.mjs',
        'tests/math-rendering.test.mjs',
    ], 76, 4)
