"""Use the local VitePress renderer with the verified reinforcement-learning ZIP."""
from pathlib import Path
from unittest.mock import patch
import part10_preview as site

if __name__=='__main__':
    with patch.object(site.http,'PORT',site.http.PORT+11),patch.object(site,'CONFIG',site.CONFIG.replace('第十编','第十一编')):
        site.preview(Path(__file__).resolve(),[1103],{1103:'study gae-bias'},[
            'docs/.vitepress/theme/utils/gae-bias.mjs',
            'docs/.vitepress/theme/components/GaeBias.vue',
            'tests/gae-bias.test.mjs',
            'research/first-edition-review/part11c-goals-20261229-labs.py',
            'docs/.vitepress/theme/components/EpisodeStop.vue',
            'docs/.vitepress/theme/data/episode-stop.json',
            'tests/reverse-records.test.mjs',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
        ],148,4)
