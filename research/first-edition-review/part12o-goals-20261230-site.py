"""Exercise 1215 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1215,'study training-budget',[
        'docs/.vitepress/theme/utils/training-budget.mjs',
        'docs/.vitepress/theme/components/TrainingBudget.vue',
        'tests/training-budget.test.mjs',
        'research/first-edition-review/part12-parallel-replay-20261230-73.json',
        'docs/.vitepress/theme/components/ResumeCursor.vue',
        'docs/.vitepress/theme/utils/resume-cursor.mjs',
        'tests/resume-cursor.test.mjs',
        'research/first-edition-review/part12o-goals-20261230-labs.py',
        'research/first-edition-review/part12_parallel.py',
        'research/first-edition-review/part12-parallel-replay-20261230.py',
        'research/first-edition-review/part12-parallel-replay-20261230-72.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],100,4)
