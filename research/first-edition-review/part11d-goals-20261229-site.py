"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1104],{1104:'study kl-gradient'},[
            'docs/.vitepress/theme/utils/kl-gradient.mjs',
            'docs/.vitepress/theme/components/KlGradient.vue',
            'tests/kl-gradient.test.mjs',
            'research/first-edition-review/part11d-goals-20261229-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],76,4)
