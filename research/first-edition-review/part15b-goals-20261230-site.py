"""Exercise 1502 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十五编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+15),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1502],{1502:'study prompt-capacity'},[
            'docs/.vitepress/theme/utils/prompt-capacity.mjs',
            'docs/.vitepress/theme/components/PromptCapacity.vue',
            'tests/prompt-capacity.test.mjs',
            'research/first-edition-review/part13-conversion.json',
            'research/first-edition-review/part15b-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],156,4)
