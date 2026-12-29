"""Check the reviewed Part X pages, including the reader package and the lesson controls."""
from pathlib import Path
from part10_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(), [1009,1010], {1009:'study retained-scores',1010:'study retained-scores'}, [
        'docs/.vitepress/theme/components/RetainedScores.vue',
        'docs/.vitepress/theme/utils/retained-scores.mjs',
        'docs/.vitepress/theme/data/retained-scores.json',
        'research/first-edition-review/part10_examples.py',
        'docs/.vitepress/theme/components/study-controls.css',
        'research/first-edition-review/part10-replay-20261229.py',
        'research/first-edition-review/part10-replay-20261229.json',
        'tests/retained-scores.test.mjs',
        'tests/course-directory.test.mjs',
        'tests/lab-directory.test.mjs',
        'tests/math-rendering.test.mjs',
    ], 548, 8)
