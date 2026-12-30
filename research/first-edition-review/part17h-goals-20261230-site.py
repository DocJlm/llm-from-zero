"""Exercise 1708 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十七编')
    with patch.object(site.http,'PORT',site.http.PORT+17),patch.object(site,'CONFIG',config):
        site.preview(Path(__file__).resolve(),[1708],{1708:'answer-pairs'},[
            'docs/.vitepress/theme/utils/capability-project.mjs',
            'docs/.vitepress/theme/components/CapabilityProjectLab.vue',
            'docs/.vitepress/theme/components/AnswerPairs.vue',
            'docs/.vitepress/theme/utils/answer-pairs.mjs',
            'tests/support/sparse-inputs.mjs',
            'docs/.vitepress/theme/data/capability-project-examples.json',
            'docs/.vitepress/theme/data/answer-pairs.json',
            'research/first-edition-review/part17-answer-replay-20261230.py',
            'research/first-edition-review/part17-answer-replay-20261230.json',
            'tests/capability-project.test.mjs',
            'tests/answer-pairs.test.mjs',
            'research/first-edition-review/part17h-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],1076,4)
