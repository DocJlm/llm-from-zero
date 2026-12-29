"""Exercise 1507 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1507],{1507:'study vector-evidence'},[
            'docs/.vitepress/theme/utils/vector-evidence.mjs',
            'docs/.vitepress/theme/components/VectorEvidence.vue',
            'tests/vector-evidence.test.mjs',
            'docs/.vitepress/theme/data/vector-evidence.json',
            'research/first-edition-review/part15-ranking-replay-20261230.py',
            'research/first-edition-review/part15-ranking-replay-20261230-89.json',
            'research/first-edition-review/part15-reader-check.json',
            'docs/.vitepress/theme/components/CandidateBatch.vue',
            'docs/.vitepress/theme/utils/candidate-batch.mjs',
            'tests/candidate-batch.test.mjs',
            'research/first-edition-review/part15g-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],208,8)
