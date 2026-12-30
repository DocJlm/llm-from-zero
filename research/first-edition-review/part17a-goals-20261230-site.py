"""Exercise 1701 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1701],{1701:'reversal'},[
            'docs/.vitepress/theme/utils/research-question.mjs',
            'docs/.vitepress/theme/components/ResearchQuestionLab.vue',
            'tests/research-question.test.mjs',
            'docs/.vitepress/theme/components/WeightReversal.vue',
            'docs/.vitepress/theme/data/research-question-examples.json',
            'labs/115-research-question/compare_weights.py',
            'labs/115-research-question/summarize_v1.py',
            'labs/115-research-question/test_summary_v1.py',
            'labs/115-research-question/author-cases-v1.json',
            'labs/115-research-question/study-question-v1.json',
            'research/research-question-ui-oracles-v1/oracles.json',
            'research/first-edition-review/part17a-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],368,4)
