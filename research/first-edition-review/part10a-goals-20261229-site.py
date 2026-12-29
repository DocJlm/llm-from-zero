"""Three adaptation pages with two distinct ZIP downloads."""
from pathlib import Path
from part10_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(), [1001,1002,1003], {1002:'chat-labels',1003:'sft-answers'}, [
        'docs/.vitepress/theme/components/SftAnswers.vue',
        'docs/.vitepress/theme/utils/sft-answers.mjs',
        'docs/.vitepress/theme/data/sft-answers.json',
        'docs/.vitepress/theme/components/AssistantTargets.vue',
        'docs/.vitepress/theme/components/AnswerBoundaries.vue',
        'docs/.vitepress/theme/components/ChatLabelsLab.vue',
        'docs/.vitepress/theme/utils/assistant-targets.mjs',
        'docs/.vitepress/theme/utils/answer-boundaries.mjs',
        'docs/.vitepress/theme/data/answer-boundaries.json',
        'tests/sft-answers.test.mjs',
        'tests/answer-boundaries.test.mjs',
        'tests/assistant-targets.test.mjs',
        'tests/course-directory.test.mjs',
        'tests/lab-directory.test.mjs',
        'tests/math-rendering.test.mjs',
        'tests/reading-position.test.mjs',
        'tests/finetuning-prefix.test.mjs',
        'research/first-edition-review/part10a-goals-20261229-tokens.py',
        'research/first-edition-review/part10a-goals-20261229-tokens.json',
        'research/first-edition-review/part10-replay-20261229.py',
        'research/first-edition-review/part10-replay-20261229.json',
    ], (3+26+7+8+9+24)*4, 4)
