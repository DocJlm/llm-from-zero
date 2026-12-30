"""Exercise 1616 in isolation with the book renderer and pinned reader packages."""
from pathlib import Path
from unittest.mock import patch
import part16_packages as site

if __name__=='__main__':
    config=site.CONFIG.replace('第十编','第十六编')
    entry=site.ENTRY
    with patch.object(site.http,'PORT',site.http.PORT+16),patch.object(site,'CONFIG',config),patch.object(site,'ENTRY',entry):
        site.preview(Path(__file__).resolve(),[1616],{1616:'motion-results'},[
            'docs/.vitepress/theme/utils/video-generation.mjs',
            'tests/seed-video.test.mjs',
            'tests/video-generation.test.mjs',
            'docs/.vitepress/theme/components/VideoGenerationLab.vue',
            'docs/.vitepress/theme/components/VideoSplitAudit.vue',
            'docs/.vitepress/theme/components/VideoMotionResults.vue',
            'docs/.vitepress/theme/data/video-generation-examples.json',
            'docs/.vitepress/theme/data/video-family-check.json',
            'labs/112-video-generation/b_flow_experiment_v1.py',
            'labs/112-video-generation/b_read_motion.py',
            'labs/112-video-generation/b_read_splits.py',
            'labs/112-video-generation/b_replay_motion.py',
            'labs/112-video-generation/a_mechanisms.py',
            'research/first-edition-review/part16-motion-replay-20261230.py',
            'research/first-edition-review/part16-motion-replay-20261230.json',
            'research/first-edition-review/part16_public.py',
            'tests/support/sparse-inputs.mjs',
            'docs/.vitepress/theme/utils/seed-video.mjs',
            'research/first-edition-review/part16p-goals-20261230-labs.py',
            'research/first-edition-review/part11_proof.py',
            'docs/.vitepress/theme/components/study-controls.css',
            'docs/.vitepress/theme/data/catalog.json',
            'docs/.vitepress/zip-sizes.mjs',
        ],3236,4)
