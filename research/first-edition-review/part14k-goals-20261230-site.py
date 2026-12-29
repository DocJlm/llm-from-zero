"""Exercise 1411 in isolation with the book renderer and inline data."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site
import part14_inline

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十四编')
    with patch.object(site.http,'PORT',site.http.PORT+14),patch.object(site,'CONFIG',config):
        part14_inline.preview(Path(__file__).resolve(),[1411],{1411:'study probe-patch'},[
            'docs/.vitepress/theme/utils/probe-patch.mjs',
            'docs/.vitepress/theme/components/ProbePatch.vue',
            'tests/probe-patch.test.mjs',
            'research/first-edition-review/part14k-goals-20261230-labs.py',
            'research/first-edition-review/part14_inline.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],120,4)
