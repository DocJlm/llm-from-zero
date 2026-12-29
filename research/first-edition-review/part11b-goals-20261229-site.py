"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1102],{1102:'study shared-logits'},[
            'docs/.vitepress/theme/utils/shared-logits.mjs',
            'docs/.vitepress/theme/components/SharedLogits.vue',
            'tests/shared-logits.test.mjs',
            'research/first-edition-review/part11b-goals-20261229-labs.py',
            'research/first-edition-review/part11-start-20261229.json',
            'research/first-edition-review/part11-start-20261229.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],112,4)
