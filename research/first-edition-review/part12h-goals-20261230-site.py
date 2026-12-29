"""Exercise 1208 with the book renderer and the actual experiment download."""
from pathlib import Path
from part12_preview import preview

if __name__=='__main__':
    preview(Path(__file__).resolve(),1208,'study attention-steps',[
        'docs/.vitepress/theme/utils/attention-steps.mjs',
        'docs/.vitepress/theme/components/AttentionSteps.vue',
        'tests/attention-steps.test.mjs',
        'research/reading/training-systems-flash-attention-design.md',
        'research/reading/training-systems-flash-attention-execution-design.md',
        'research/first-edition-review/part12h-goals-20261230-labs.py',
        'research/first-edition-review/part12_bundle.py',
        'research/first-edition-review/part12-replay-67-70-20261229.py',
        'research/first-edition-review/part12-replay-67-70-20261229.json',
        'research/first-edition-review/part11_proof.py',
        'docs/.vitepress/theme/components/study-controls.css',
    ],[],204,4)
